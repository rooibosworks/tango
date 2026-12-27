# bicep

> **Since 2026-12-24 the code on `main` no longer uses Cosmos DB, Blob storage or App Service sign-in.** Tango is moving to the owner's Mac (SQLite + Cloudflare sign-in, `MIGRATION.md`). These files only describe the old Azure setup, kept until Azure is deleted. Don't deploy new code to Azure.

* entra.bicep is separated because it needs to be deploy at tenant level
* Deploy main.bicep first and then entra.bicep

## Important Note

### ⚠️ FUTURE WORK: sign-in has no client secret

* Accounts sign-in currently runs **without a client secret** (ID-token / implicit flow): nothing expires, but it is not Microsoft's recommended setup
* To switch to the recommended code flow, see "Future work: client secret" in ACCOUNTS-SETUP.md (`setup-accounts.ps1 -UseClientSecret`)
* Staying signed in no longer depends on it: Tango keeps its own 90-day login cookie (key in Blob `app/login-cookie-key.txt`, made automatically). See "Staying signed in for 90 days" in ACCOUNTS-SETUP.md

### Secrets live in Key Vault

* The app settings point at Key Vault (`@Microsoft.KeyVault(...)`), so redeploying no longer blanks them
* Deploy with `setup-accounts.ps1` (see ACCOUNTS-SETUP.md): it keeps the accounts and sign-in settings too

### Accounts setup: read ACCOUNTS-SETUP.md

* Step-by-step for creating the External ID tenant by hand (it can't be done in Bicep), the app registration, claims (`email`, `given_name`) and the sign-in flow
* Run `setup-accounts.ps1` (Cloud Shell or a Codespace). **Don't deploy `main.bicep` by hand first**: the script saves the current secrets before deploying
* Its table "Problems we hit and how they were fixed" lists every issue from the first setup
* Its "Quick reference" at the top has the commands for later: close sign-up (`-SignupMode InviteOnly -AllowedEmails ...`), reopen (`-SignupMode Open`), add people. The script remembers everything else

### Known Bicep issues (Cosmos DB for Table)

* `Warning BCP081 ... tableRoleAssignments ... does not have types available`: harmless, deployment still runs
* `BadRequest: The API version used by you [2023-04-15] is invalid or too old to be used for RBAC support`: table role assignments need a preview API newer than 2024-08-15. `cosmos.bicep` uses `2024-12-01-preview`
* If a deployment fails, `setup-accounts.ps1` now stops in red (after saving secrets to Key Vault). Fix and re-run: it is safe to re-run

### Troubleshooting: Bicep Microsoft Graph Deployment Error (`403 Forbidden`)

Even as a Global Admin, deploying Bicep files that use Microsoft Graph from Cloud Shell fails with a `403 Forbidden` error because Cloud Shell's default session uses an Azure token instead of a Microsoft Graph token.

**The Fix (Azure CLI in Cloud Shell):**
```bash
az login --scope [https://graph.microsoft.com/.default](https://graph.microsoft.com/.default)
```

## Run commands

### Get subscription suffix

```powershell
$subscriptionId = az account show --query id -o tsv
$suffix = $subscriptionId.Substring($subscriptionId.Length - 4, 4)
```

### Get Entra tenant ID

```powershell
$entraTenantId = az account show --query tenantId -o tsv
```

### Get Entra app registration client ID

```powershell
$entraClientId = az ad app list --display-name "tango-auth-$suffix" --query "[0].appId" -o tsv
```

### Get App Service hostname
```powershell
$webAppHostName = az webapp show --name "tangoapp-$suffix" --resource-group "tango-$suffix" --query defaultHostName -o tsv
```

### Validate main.bicep

```powershell
az deployment sub validate --name tango-deployment --location japaneast --template-file main.bicep --parameters location=japaneast
```

### Validate entra.bicep
```powershell
az deployment tenant validate --name tango-entra-validation --location japaneast --template-file entra.bicep --parameters suffix=$suffix webAppHostName=$webAppHostName
```

### Deploy main.bicep
```powershell
az deployment sub create --name tango-deployment --location japaneast --template-file main.bicep --parameters location=japaneast --no-wait
```

### Deploy entra.bicep only when the app registration itself needs updating

```powershell
az deployment tenant create --name tango-entra-deployment --location japaneast --template-file entra.bicep --parameters suffix=$suffix webAppHostName=$webAppHostName
```

### Package zip command

* Inside the package directory (flask files)

```python
python -c "import os, zipfile; zip_path = '../app.zip'; zipf = zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED); [zipf.write(os.path.relpath(os.path.join(r, f), '.')) for r, d, fs in os.walk('.') for f in fs if os.path.relpath(os.path.join(r, f), '.') != '../app.zip']; zipf.close(); print(f'Successfully created zip at: {os.path.abspath(zip_path)}')"
```

### Flask deployment

```powershell
$subId = az account show --query id --output tsv; $suffix = $subId.Substring($subId.Length - 4); $rg = "tango-$suffix"; $app = "tangoapp-$suffix"; az webapp deploy --resource-group $rg --name $app --src-path "app.zip" --type zip
```

## Server size and speed

* The plan is **B1** (1 core, 1.75 GB). Memory sits at 75-80% even when idle; CPU is mostly 15-25% and hits 99% while a deploy builds
* Slow moments are start-ups after a deploy or after sleeping (`alwaysOn: false` in `flask.bicep`). Turning Always On on is the biggest speed win and costs nothing extra on B1
* Gunicorn runs **1 worker with 4 threads**, set in `tangoapp/gunicorn.conf.py` (gunicorn reads it by itself; it ships with a normal code push, no Bicep deploy needed). Keep 1 worker: AI job status lives in the app's memory
* Bigger sizes if memory keeps creeping (Linux, East US, Dec 2026): B2 2 cores / 3.5 GB about $26/month; P0v3 1 faster core / 4 GB about $57/month. Exact prices: portal > App Service plan > **Scale up**
* More in `LEARNINGS.md` at the repo root

## Check deploy status

```powershell
az webapp log tail --name tangoapp-d3c0 --resource-group tango-d3c0
```

## Change to free tier

```powershell
$p=(az webapp show -n tangoapp-d3c0 -g tango-d3c0 --query serverFarmId -o tsv).Split('/')[-1]; az appservice plan update -n $p -g tango-d3c0 --sku F1
```

## Change to B1 tier

```powershell
$p=(az webapp show -n tangoapp-d3c0 -g tango-d3c0 --query serverFarmId -o tsv).Split('/')[-1]; az appservice plan update -n $p -g tango-d3c0 --sku B1
```

## Turn Always On on or off (until the next setup run)

Needs B1 (not free tier). `setup-accounts.ps1` puts it back to what `flask.bicep` says (`false`). Check with the last line.

```powershell
az webapp config set -n tangoapp-d3c0 -g tango-d3c0 --always-on true
az webapp config set -n tangoapp-d3c0 -g tango-d3c0 --always-on false
az webapp config show -n tangoapp-d3c0 -g tango-d3c0 --query alwaysOn
```

## Copy all data out of Azure

> **Do this before the credit runs out.** Azure for Students cancels itself when the credit is used up, and a cancelled subscription is read-only: the export's first step (giving you read access to Cosmos and Blob storage) is then refused, and nothing else can read the data, since keys are switched off. Moving resources or transferring billing also needs an active subscription. See `LEARNINGS.md` section 1.

Before deleting anything (or when the credits run out), copy every account, deck, word and study log to your computer. The subscription must be active. On the Mac, after `mac/0-install-tools.sh`:

```bash
bash ~/.tango/setup/mac/export-from-azure.sh
```

It installs its own Python and Azure tool in `~/tango-export-env` (Homebrew on Apple silicon; uv and PyPI on Intel Macs, which Homebrew no longer has ready-made versions for), signs you in with `az login`, and runs `dev/scripts/export_azure.py`.

It gives you read access, then writes `tango-export-<date>/` (`tables.json` + `blobs/`). Tango on the Mac loads that folder into its SQLite file the first time (`mac/2-install-tango.ps1 -Import`). Tango itself no longer has the Azure libraries, so the export uses its own Python (`~/tango-export-env`).

## Cleanup

Export the data first (above).

```powershell
az group delete -n tango-d3c0 --yes --no-wait
```
