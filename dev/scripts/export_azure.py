"""Copy all of Tango's account data out of Azure onto this computer.

What it copies:
  - the Cosmos DB tables users, decks and words (every account, deck and word)
  - every file in Blob storage (study logs, deck backups, undo files, visits.json)

What you get: a folder tango-export-<date>/ (in the folder you run it from) with
tables.json and blobs/. Tango on the Mac loads it into its SQLite file (tango.db)
the first time it starts with it (SqliteStore in accounts.py; 2-install-tango.ps1 -Import).
Nothing in Azure is changed except one thing: you are given permission to READ
the data (until now only the web app itself could).

How to run it, on the Mac: bash ~/.tango/setup/mac/export-from-azure.sh
(after mac/0-install-tools.sh). That installs a separate Python with the Azure
tool and libraries in ~/tango-export-env (Tango itself no longer needs them),
signs you in with az login (the account that owns the subscription), and runs
this script from your home folder.

The subscription must still be active. If it was disabled when the credits ran
out, switch it to pay-as-you-go first (Azure portal → Subscriptions), run this,
and check the folder before anything gets deleted.
"""
import base64
import datetime
import json
import sys
import time
import uuid
from pathlib import Path

import requests
from azure.data.tables import TableServiceClient
from azure.identity import DefaultAzureCredential
from azure.storage.blob import ContainerClient

MANAGEMENT = "https://management.azure.com"
TABLES = ["users", "decks", "words"]          # the three tables Tango uses (bicep/cosmos.bicep)
BLOB_CONTAINER = "tango-data"                 # Tango's Blob container (bicep/blob.bicep)
COSMOS_DATA_READER = "00000000-0000-0000-0000-000000000001"     # Cosmos "Built-in Data Reader"
STORAGE_BLOB_DATA_READER = "2a2b9908-6ea1-4ae2-8e65-a410df84e7d1"  # "Storage Blob Data Reader"

credential = DefaultAzureCredential()


# Ask Azure's management API something (or change something) and return the answer as JSON.
def management(method, path, body=None):
    token = credential.get_token(MANAGEMENT + "/.default").token
    response = requests.request(method, MANAGEMENT + path, json=body, timeout=60,
                                headers={"Authorization": "Bearer " + token})
    if response.status_code >= 400:
        raise RuntimeError(f"{method} {path} failed ({response.status_code}): {response.text[:400]}")
    return response.json() if response.text else {}


# The ID of the person who ran `az login`, read from their sign-in token.
def my_object_id():
    token = credential.get_token(MANAGEMENT + "/.default").token
    payload = token.split(".")[1]
    payload += "=" * (-len(payload) % 4)       # base64 needs padding to a multiple of 4
    return json.loads(base64.urlsafe_b64decode(payload))["oid"]


# Find the subscription that has Tango in it. Bicep names everything after the
# last 4 characters of the subscription ID, e.g. resource group tango-ab12.
def find_tango():
    for subscription in management("GET", "/subscriptions?api-version=2022-12-01")["value"]:
        sub_id = subscription["subscriptionId"]
        suffix = sub_id[-4:]
        group = f"tango-{suffix}"
        try:
            management("GET", f"/subscriptions/{sub_id}/resourceGroups/{group}?api-version=2022-09-01")
        except RuntimeError:
            continue                            # no Tango in this subscription
        print(f"Found Tango in subscription {subscription['displayName']} ({subscription['state']})")
        return {
            "group_path": f"/subscriptions/{sub_id}/resourceGroups/{group}",
            "cosmos": f"tangocosmos-{suffix}",
            "storage": f"tangodata{suffix}",
        }
    sys.exit("Couldn't find a resource group called tango-xxxx. Is `az login` using the right account?")


# Give yourself read access to the Cosmos tables (skipped if you already have it).
def allow_me_to_read_cosmos(tango, me):
    account = f"{tango['group_path']}/providers/Microsoft.DocumentDB/databaseAccounts/{tango['cosmos']}"
    assignment_id = uuid.uuid5(uuid.NAMESPACE_URL, account + me + "reader")   # same id every run
    management("PUT", f"{account}/tableRoleAssignments/{assignment_id}?api-version=2024-12-01-preview", {
        "properties": {
            "roleDefinitionId": f"{account}/tableRoleDefinitions/{COSMOS_DATA_READER}",
            "principalId": me,
            "scope": account,
        }
    })


# Give yourself read access to the Blob files (skipped if you already have it).
def allow_me_to_read_blobs(tango, me):
    account = f"{tango['group_path']}/providers/Microsoft.Storage/storageAccounts/{tango['storage']}"
    assignment_id = uuid.uuid5(uuid.NAMESPACE_URL, account + me + "reader")   # same id every run
    sub_path = tango["group_path"].split("/resourceGroups/")[0]
    try:
        management("PUT", f"{account}/providers/Microsoft.Authorization/roleAssignments/{assignment_id}"
                          "?api-version=2022-04-01", {
            "properties": {
                "roleDefinitionId": f"{sub_path}/providers/Microsoft.Authorization/roleDefinitions/{STORAGE_BLOB_DATA_READER}",
                "principalId": me,
                "principalType": "User",
            }
        })
    except RuntimeError as error:
        if "RoleAssignmentExists" not in str(error):   # already there from an earlier run: fine
            raise


# Turn one table row into plain JSON values (Azure wraps big numbers and dates).
def plain_row(entity):
    row = {}
    for key, value in dict(entity).items():
        if hasattr(value, "value"):            # an EntityProperty, e.g. a 64-bit number
            value = value.value
        if isinstance(value, (datetime.datetime, datetime.date)):
            value = value.isoformat()
        if isinstance(value, bytes):
            value = base64.b64encode(value).decode("ascii")
        row[key] = value
    return row


# Read every row of the three tables, in LocalStore's layout: {table: {PartitionKey: {RowKey: row}}}.
def read_tables(tango):
    service = TableServiceClient(endpoint=f"https://{tango['cosmos']}.table.cosmos.azure.com:443/",
                                 credential=credential)
    tables = {}
    for name in TABLES:
        count = 0
        for entity in service.get_table_client(name).list_entities():
            row = plain_row(entity)
            tables.setdefault(name, {}).setdefault(row["PartitionKey"], {})[row["RowKey"]] = row
            count += 1
        print(f"  table {name}: {count} rows")
    return tables


# Download every file in the Blob container into blobs/ (same names, same folders).
def read_blobs(tango, folder):
    container = ContainerClient(account_url=f"https://{tango['storage']}.blob.core.windows.net",
                                container_name=BLOB_CONTAINER, credential=credential)
    count = 0
    for blob in container.list_blobs():
        path = folder / "blobs" / blob.name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(container.download_blob(blob.name).readall())
        count += 1
    print(f"  blob files: {count}")


# Asks for read access. A disabled or cancelled subscription is read-only and refuses
# (ReadOnlyDisabledSubscription); then say so and go on with the access you already have.
def try_to_allow(step, tango, me):
    try:
        step(tango, me)
        return True
    except RuntimeError as error:
        if "ReadOnlyDisabledSubscription" not in str(error):
            raise
        print("  The subscription is read-only (disabled), so no access can be added. Trying to read anyway.")
        return False


# Reads once, with the access you already have; on failure, says why and what to do.
def read_once(what, step, *args):
    try:
        return step(*args)
    except Exception as error:
        print(f"  Couldn't read the {what}: {type(error).__name__}: {str(error)[:300]}")
        print("  Reactivate the subscription (MIGRATION.md section 3), or back up the iPhone's")
        print("  copy (dev/scripts/phone-backup.js).")
        return None


# New permissions take a few minutes to work, so try a step again until it does (max ~10 min).
def keep_trying(step, *args):
    for attempt in range(20):
        try:
            return step(*args)
        except Exception as error:   # usually "not authorized" while the new permission spreads
            if attempt == 19:
                raise
            print(f"  not allowed yet, trying again in 30 s ({type(error).__name__})")
            time.sleep(30)


# The whole export, step by step.
def main():
    tango = find_tango()
    me = my_object_id()
    print("Giving you read access (only needed once)...")
    can_tables = try_to_allow(allow_me_to_read_cosmos, tango, me)
    can_files = try_to_allow(allow_me_to_read_blobs, tango, me)

    folder = Path(f"tango-export-{datetime.date.today().isoformat()}")
    folder.mkdir(exist_ok=True)
    print("Copying the tables...")
    # With new access, wait for it to work; without, try once.
    tables = keep_trying(read_tables, tango) if can_tables else read_once("tables", read_tables, tango)
    if tables is None:
        sys.exit("No tables could be read, so nothing was exported.")
    (folder / "tables.json").write_text(json.dumps(tables, ensure_ascii=False), encoding="utf-8")
    print("Copying the files...")
    if can_files:
        keep_trying(read_blobs, tango, folder)
    else:
        read_once("files (study logs, backups)", read_blobs, tango, folder)

    people = len(tables.get("users", {}).get("user", {}))
    print(f"\nDone: {people} account(s) saved in {folder.resolve()}")
    print("Keep this folder safe (copy it somewhere else too) before deleting anything in Azure.")


if __name__ == "__main__":
    main()
