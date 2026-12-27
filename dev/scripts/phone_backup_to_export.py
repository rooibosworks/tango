"""Turn the phone backup (tango-phone-backup.json, made by phone-backup.js) into
the same folder export_azure.py makes, so Tango on the Mac can load it.

Use it on the Mac (only Python's own libraries, so the Mac's python3 is enough):
    python3 ~/.tango/setup/dev/scripts/phone_backup_to_export.py ~/Downloads/tango-phone-backup.json
or let the install script do it:
    pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/Downloads/tango-phone-backup.json

What you get: a folder tango-export-phone-<date>/ next to the backup, with
  tables.json   your account, your decks and every word in them
  blobs/users/<your id>/progress.json   your settings and study log
It keeps your old account ID, so the phone sees the same account afterwards.
Only your own account is in a phone backup (not anyone else's).
"""
import datetime
import hashlib
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

# The phone's saved settings that Tango syncs (the same list as SIMPLE_KEYS in accounts.js).
SYNCED_KEYS = ["tango-settings-v1", "tango-mascot-v1", "tango-study-mode-v1",
               "tango-level-size-v1", "tango-home-words-v1"]
BAG_PREFIX = "tango-study-shuffle-bag-v1"   # the study order of each deck, also synced
LOG_KEY = "tango-study-log-v1"              # every answer, for 記録 and the review times


# The same as normalize_word in tangoapp/accounts.py: ignore full/half width and spaces.
def normalize_word(word):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(word or "")))


# The same as word_key in tangoapp/accounts.py: the word's row ID in the table.
def word_key(word):
    return hashlib.sha1(normalize_word(word).encode("utf-8")).hexdigest()[:32]


# Read one saved item from the phone's storage as JSON (None if it isn't there).
def read_saved(storage, key):
    text = storage.get(key)
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


# The words of one deck as table rows, in the phone's order, skipping blanks and repeats.
def word_rows(user_id, deck_id, words):
    rows, seen = {}, set()
    for word in words:
        if not isinstance(word, dict) or not str(word.get("word") or "").strip():
            continue
        key = word_key(word["word"])
        if key in seen:
            continue
        seen.add(key)
        rows[key] = {
            "PartitionKey": f"{user_id}_{deck_id}",
            "RowKey": key,
            "word": word["word"],
            "pos": len(rows),
            "data": json.dumps(word, ensure_ascii=False),
        }
    return rows


# Build tables.json and progress.json from the backup. Returns (tables, progress, user_id).
def convert(backup):
    storage = backup.get("storage") or {}
    account = read_saved(storage, "tango-account-cache-v1") or {}
    sync_base = read_saved(storage, "tango-sync-base-v1") or {}
    user_id = account.get("id") or sync_base.get("user")
    email = str(account.get("email") or "").strip().lower()
    if not user_id or not email:
        sys.exit("This backup has no account in it (was Tango signed in on the phone?).")

    now = int(time.time())
    name = str(account.get("givenName") or "").strip()
    user_row = {"PartitionKey": "user", "RowKey": user_id, "email": email,
                "joined": now, "seen": now, "setup": True}
    if name:
        user_row["given_name"] = name
        user_row["name_asked"] = True

    # Decks: names, colours and order from the phone's account copy; words from the saved lists.
    deck_info = {deck["id"]: deck for deck in account.get("decks") or [] if deck.get("id")}
    words_by_deck = backup.get("decks") or {}
    decks, words = {}, {}
    for order, deck_id in enumerate(list(deck_info) + [d for d in words_by_deck if d not in deck_info]):
        info = deck_info.get(deck_id, {})
        rows = word_rows(user_id, deck_id, words_by_deck.get(deck_id) or [])
        decks[deck_id] = {
            "PartitionKey": user_id,
            "RowKey": deck_id,
            "name": info.get("name") or deck_id,
            "color": info.get("color") or "sakura",
            "lineMode": bool(info.get("lineMode")),
            "order": int(info.get("order", order)),
            "created": now,
            "count": len(rows),
        }
        if rows:
            words[f"{user_id}_{deck_id}"] = rows
        if deck_id not in words_by_deck:
            print(f"  Note: the phone had no saved word list for {decks[deck_id]['name']}; it will be empty.")

    tables = {"users": {"user": {user_id: user_row}}, "decks": {user_id: decks}, "words": words}

    # Progress: what the app syncs to /api/progress (settings, study order, study log).
    keys = {key: value for key, value in storage.items()
            if key in SYNCED_KEYS or key.startswith(BAG_PREFIX)}
    progress = {"keys": keys, "log": read_saved(storage, LOG_KEY), "savedAt": now * 1000}
    return tables, progress, user_id


# Read the backup, write the export folder next to it, and say what's in it.
def main():
    if len(sys.argv) != 2:
        sys.exit("Use: python3 phone_backup_to_export.py ~/Downloads/tango-phone-backup.json")
    source = Path(sys.argv[1]).expanduser()
    backup = json.loads(source.read_text(encoding="utf-8"))
    tables, progress, user_id = convert(backup)

    folder = source.parent / f"tango-export-phone-{datetime.date.today().isoformat()}"
    (folder / "blobs" / "users" / user_id).mkdir(parents=True, exist_ok=True)
    (folder / "tables.json").write_text(json.dumps(tables, ensure_ascii=False), encoding="utf-8")
    (folder / "blobs" / "users" / user_id / "progress.json").write_text(
        json.dumps(progress, ensure_ascii=False), encoding="utf-8")

    for deck in sorted(tables["decks"][user_id].values(), key=lambda d: d["order"]):
        print(f"  {deck['name']}: {deck['count']} words")
    answers = len((progress["log"] or {}).get("answers") or [])
    print(f"  Study log: {answers} answers; {len(progress['keys'])} saved settings")
    # The last line is the folder, so the install script can read it.
    print(folder.resolve())


if __name__ == "__main__":
    main()
