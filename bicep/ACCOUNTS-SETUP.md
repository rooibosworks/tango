# Turning on Tango accounts

> **Old setup (Azure).** Since 2026-12-24 Tango's code signs people in with Cloudflare Access and keeps data in SQLite on the owner's Mac (`MIGRATION.md`, `mac/`, `terraform/`). This guide only describes the Azure setup, kept until Azure is deleted.

> [!WARNING]
> ## ⚠️ FUTURE WORK: sign-in has NO client secret
>
> **For now, Tango's sign-in deliberately runs without a client secret** (App Service's "implicit" / ID-token flow), so nothing expires and there is nothing to renew.
>
> **This is not Microsoft's recommended setup.** The recommended one is the *authorization code flow with a client secret*: the proof of who you are goes straight from Microsoft to the server instead of passing through the browser.
>
> **To do in the future** (about 10 minutes, see [Future work: client secret](#future-work-client-secret) at the end):
> 1. Create a client secret on the `Tango` app registration (a 10-year one with `az ad app credential reset --years 10`, or 24 months in the portal).
> 2. Run `./setup-accounts.ps1 ... -UseClientSecret` and paste the value.
> 3. Put the expiry date in your calendar.

## Staying signed in for 90 days (no secret needed)

Without a client secret, Azure's own sign-in lapses after a few hours, and the Home Screen app asked for the email code again and again. So **Tango now keeps you signed in itself**:

- Each time Azure recognises you, Tango gives your browser its own signed login cookie (`tango_login`, good for 90 days, renewed on every visit).
- When Azure has forgotten you, Tango accepts that cookie instead, so you go straight in.
- The key that signs the cookie is made by Tango itself the first time and kept in Blob storage (`app/login-cookie-key.txt`). **Nothing to create, renew or put in a calendar.**
- ログアウト in 設定 removes the cookie. To sign **everyone** out at once, delete `app/login-cookie-key.txt` in the storage account's Tango container (the one in the app setting `AZURE_STORAGE_CONTAINER_NAME`) (Tango makes a new key, and every old cookie stops working).
- It does not help if the iPhone wipes the Home Screen app's data; then you sign in with the email code once more.
- No Azure or Bicep change was needed. The client secret below is still optional.

## Two separate deploys: code vs. Azure setup

| | **App code** (Python, pages, JS) | **Azure setup** (Bicep) |
|---|---|---|
| How | Automatic: GitHub Actions (`.github/workflows/deploy.yml`) on every push to `main` | By hand: `./setup-accounts.ps1` |
| What it changes | The Tango program running on `tangoapp-<suffix>` | Cosmos DB, Key Vault, Blob, the web app's **settings** (sign-up mode, allowed emails, owner, Key Vault links) and **sign-in** config |
| When | Every push (except root `*.json` / `*.md` changes) | Only when you change who can use Tango, the sign-in, or the Azure resources |

`setup-accounts.ps1` = **Bicep redeploy → save secrets and sign-in values to Key Vault → restart the app.** It does **not** upload the app code; that only comes from GitHub Actions.

**A Bicep redeploy never touches the app code.** It updates the existing resources in place (settings, sign-in, tables), so the running Tango stays exactly as it was. Your decks in Cosmos DB and progress in Blob are kept too.

**The one exception: a brand-new web app.** If `tangoapp-<suffix>` (or the whole `tango-<suffix>` resource group) is deleted and the Bicep creates it again, it starts **empty**: you see Azure's default "your app service is up and running" page instead of Tango. To put the code back:

1. If the whole resource group was deleted, first run `setup-github-deploy.ps1` again (GitHub's permission to deploy lived there).
2. Repo on GitHub → **Actions** → **Deploy to Azure** → **Run workflow** (or push anything to `main`). It finds the new app by its `github-repo` tag, which the Bicep sets.

(Deleting Cosmos DB loses the decks unless restored: see *Restoring decks* below.)

**Order doesn't matter.** If the script runs first, the new code reads the new settings when its deploy finishes. If the code deploys first, the script's restart picks up the settings. The only catch: if both touch the web app at the same moment, one can fail with a *conflict* error. Then wait for the green tick in the repo's **Actions** tab and re-run the script.

## Quick reference (after the first setup)

Run from the `bicep` folder (Cloud Shell or a Codespace, signed in to your **normal** Azure account, after `git pull`). The script **remembers** the owner email, sign-up mode and allowed list (app settings) and the client ID and issuer URL (saved in Key Vault as `auth-client-id` and `auth-issuer`) from the last run, so only pass what you want to change. It is always safe to re-run.

| I want to… | Run |
|---|---|
| See the current mode | Open `https://tangoapp-<suffix>.azurewebsites.net/api/health/accounts` → `signup_mode` is `open` or `invite` |
| **Close sign-up** (invite only) | `./setup-accounts.ps1 -SignupMode InviteOnly -AllowedEmails "friend1@…,friend2@…"` |
| Add someone while invite only | `./setup-accounts.ps1 -AllowedEmails "friend1@…,friend2@…,new@…"` (the full list: it replaces the old one) |
| **Reopen sign-up** | `./setup-accounts.ps1 -SignupMode Open` |
| Redeploy the Bicep without changing anything | `./setup-accounts.ps1` |
| Look up the client ID or issuer URL | `az keyvault secret show --vault-name tangokv-<suffix> --name auth-client-id --query value -o tsv` (or `--name auth-issuer`). Also in the portal: **tangokv-<suffix>** → **Objects → Secrets** |
| Change the client ID or issuer | `./setup-accounts.ps1 -ClientId "…" -Issuer "…"` (saved to Key Vault again) |
| Give someone a first name for the splash | External ID tenant → **Users** → the person → **Edit properties** → **First name** (step 1.9) |

- **Open** (the default): anyone who signs up gets their own private Tango profile.
- **Invite only:** you + `-AllowedEmails`. Everyone else sees 招待されていません and Tango stores nothing for them. When closing, list everyone who already uses Tango, or they lose access (their decks are kept and come back when you add them).
- Your own email is always allowed and is never in `-AllowedEmails`.
- Never deploy `main.bicep` by hand; always use the script.

The code is already deployed and stays **off** until step 4 finishes. Until then Tango works exactly as before.

You need: about 45 minutes, the Microsoft Entra admin center, and somewhere to run PowerShell (Azure Cloud Shell or a GitHub Codespace).

**Write these down as you go** (you need them in step 4):

| Value | Where it comes from | Looks like |
|---|---|---|
| Domain name | You choose it in 1.1 | `tangousers` |
| Tenant ID | External tenant → **Overview** | `1a2b3c4d-…` |
| Client ID | `Tango` app registration → **Overview** → *Application (client) ID* | `9f8e7d6c-…` |
| Issuer URL | Step 1.7 | `https://tangousers.ciamlogin.com/1a2b3c4d-…/v2.0` |

## 1. Create the External ID tenant (manual, in the Entra admin center)

Do all of step 1 at <https://entra.microsoft.com>. There are **two directories** from now on:

- your **normal** one (where the Azure subscription and `tangoapp-<suffix>` live), and
- the new **External ID** one (only for Tango's users and sign-in).

The gear icon (top right) → **Directories + subscriptions** shows which one you are in and lets you **Switch**. Most "I can't find that menu" moments come from being in the wrong one.

### 1.1 Create the tenant

1. In your **normal** directory: **Entra ID** → **Overview** → **Manage tenants** → **+ Create**.
2. Pick **External** → **Continue**.
3. **Basics** tab:
   - Tenant name: `Tango Users` (only a label)
   - Domain name: `tangousers` (becomes `tangousers.onmicrosoft.com`, and the sign-in page is `tangousers.ciamlogin.com`). It must be unique worldwide; try another if it is taken.
   - Location: **Japan** (or nearest). It can't be changed later.
4. **Subscription** tab: your Azure subscription and resource group `tango-<suffix>`. Billing is free up to 50,000 users a month.
5. **Review + create** → **Create**. It can take up to 30 minutes. A bell notification says when it's done.

### 1.2 Switch into it

Gear icon → **Directories + subscriptions** → find *Tango Users* → **Switch**. The top right of the page now shows the new tenant name. Copy the **Tenant ID** from **Entra ID** → **Overview**.

### 1.3 Check email codes are on

**Entra ID** → **External Identities** → **All identity providers** → **Email one-time passcode** should say **Configured**. (It is on by default in new External tenants.)

### 1.4 Register the app

**Entra ID** → **App registrations** → **+ New registration**:

- Name: `Tango`
- Supported account types: **Accounts in this organizational directory only** (*Single tenant*). This is right even for family and friends: everyone who signs up with an email code becomes a user *inside* this External tenant. The other choices are for work/school or personal Microsoft accounts.
- Redirect URI: platform **Web** (not SPA, not Public client), address
  `https://tangoapp-<suffix>.azurewebsites.net/.auth/login/aad/callback`
  (`<suffix>` = last 4 characters of your subscription ID, e.g. `tangoapp-d3c0`).
- **Register**. Copy the **Application (client) ID** from **Overview**.

### 1.5 Authentication

In the `Tango` app registration → **Authentication** → *Implicit grant and hybrid flows* → tick **ID tokens** → **Save**.

**Certificates & secrets**: skip (no client secret for now, see the ⚠️ FUTURE WORK note at the top).

### 1.6 Email and first name in the sign-in token ("Token configuration")

Tango needs the **email** to know who you are (and for the allowed list in invite-only mode), and the **given_name** (first name) for the splash greeting.

1. In the `Tango` app registration's left menu, under **Manage**: **Token configuration**. (It sits between *Certificates & secrets* and *API permissions*. On a narrow screen, widen the menu or scroll.)
2. **+ Add optional claim** → token type **ID** → tick **email** and **given_name** → **Add**.
3. A message says these claims *"require OpenID Connect scopes"* with a checkbox *"Turn on the Microsoft Graph email, profile permission"*: **tick it** → **Add**. This lets Microsoft put the email and name in the token.
4. **API permissions**: under Microsoft Graph you should now see **email**, **profile**, **openid** and **offline_access** (Delegated). Add any that are missing with **+ Add a permission** → **Microsoft Graph** → **Delegated permissions** → *OpenId permissions*. If there is a **Grant admin consent for Tango Users** button, click it → **Yes**, so nobody gets an "allow access?" screen.

Only **email** and **given_name** are used. (A language claim, `xms_pl`, was considered and is parked until accounts are finished: it is always empty unless set by hand per user.)

If **Token configuration** really isn't there: **Manifest** → set `"optionalClaims"` to
`{ "idToken": [ { "name": "email", "essential": false }, { "name": "given_name", "essential": false } ], "accessToken": [], "saml2Token": [] }` → **Save**.

### 1.7 Issuer URL

1. `Tango` app registration → **Overview** → **Endpoints** (button at the top; a panel opens on the right).
2. Copy **OpenID Connect metadata document**. It looks like
   `https://tangousers.ciamlogin.com/1a2b3c4d-…/v2.0/.well-known/openid-configuration`.
3. Open it in a browser: you should see text starting with `{`. That proves it is right.
4. Delete `/.well-known/openid-configuration` from the end. What's left is the **Issuer URL**.

If the address starts with `login.microsoftonline.com` instead of `ciamlogin.com`, build it yourself from **1.1** and **1.2**: `https://<domain>.ciamlogin.com/<Tenant ID>/v2.0`.

### 1.8 Sign-in flow

**Entra ID** → **External Identities** → **User flows** → **+ New user flow**:

- Name: `signin-email`
- Identity providers: **Email one-time passcode** only
- User attributes: **Email Address** and **Given Name** (sign-up asks for the first name once)
- **Create**, then open the flow → **Applications** → **+ Add application** → **Tango** → **Select**.

### 1.9 First names

First names live in the External tenant, not in Tango (there is no name field in 設定). People who signed up before **Given Name** was ticked have none: **Entra ID** → **Users** → pick the person → **Edit properties** → **First name** → **Save**. They see it after their next sign-in. No name = the normal splash.

### 1.10 Optional: branding

**Company branding** → add the Tango icon and pink background so the sign-in page looks like Tango.

## 2. Pick where to run the script

Switch back to your **normal** directory first. Either:

**A. Azure Cloud Shell (easiest).** <https://portal.azure.com> → `>_` icon → **PowerShell**. It is already signed in to Azure.

```powershell
gh auth login              # once: GitHub.com → HTTPS → Login with a web browser
gh repo clone komorebidev/tango
cd tango/bicep
```

If it is already cloned: `cd tango; git pull; cd bicep`.

**B. GitHub Codespace.** Open a terminal in the repo:

```bash
git pull
pwsh                          # switch to PowerShell
az login --use-device-code    # your NORMAL Azure account, not the External tenant
az bicep install              # once
cd bicep
```

If `pwsh` or `az` says *command not found*, use Cloud Shell instead.

**Check you are in the right Azure account** (either way):

```powershell
az account show --output table
```

The subscription ID must end in your `<suffix>` (e.g. `d3c0`). Otherwise `az account list --output table` and `az account set --subscription "<ID>"`. Signed in as the wrong user or tenant: `az logout`, then `az login --use-device-code`.

## 3. Don't deploy the Bicep by hand first

The script deploys `main.bicep` itself, **after** saving the current secrets (GitHub token, Cloudflare ID and token) from the web app. Deploying `main.bicep` some other way first can blank those secrets before they are saved.

## 4. Run the setup script

```powershell
./setup-accounts.ps1 `
    -OwnerEmail "you@example.com" `
    -AllowedEmails "family1@example.com,family2@example.com" `
    -ClientId "<Application (client) ID>" `
    -Issuer "<Issuer URL>"
```

- **Sign-up is open by default** (`-SignupMode Open`): anyone who signs up with an email code gets their own empty Tango profile, private from everyone else. To close it later, see step 6.
- `-AllowedEmails` only matters in invite-only mode. Your own email is always allowed. Leave it out to keep the current list.
- It does **not** ask for a secret (no client secret for now).
- It takes about 5–10 minutes.

It, in order:

1. Reads the current secrets from the web app (skipping any that are already in Key Vault).
2. Deploys the Bicep: Cosmos DB for Table (serverless, free 7-day backup), Key Vault, sign-in settings, Blob soft delete.
3. Writes the secrets into Key Vault. The app settings now point at Key Vault, so redeploying never blanks them again. It also saves the sign-in **client ID** and **issuer URL** there (`auth-client-id`, `auth-issuer`) so you never need to find them again.
4. Restarts the app and prints the health check address.

If the deployment fails, it says so in **red**, still saves the secrets to Key Vault (so nothing is lost), and stops before restarting. Fix the error and run it again: **it is safe to re-run**. On a re-run it says the secrets are *"kept as is in Key Vault"*; that is expected.

Lines starting with `Warning` are fine (see *Problems we hit* below).

Notes:
- The Bicep sets the App Service plan to **B1**. If you had switched to the free tier, switch back afterwards (see `README.md` in this folder).
- Later runs remember the owner email, client ID, issuer, sign-up mode and allowed list: pass only what changes (see *Quick reference* at the top).
- ⚠️ No client secret is used yet: see FUTURE WORK at the top and the last section.

## 5. Check it

1. Wait about 5 minutes (new permissions take time), then open `https://tangoapp-<suffix>.azurewebsites.net/api/health/accounts`. You want `"accounts": true`, `"sign_in": true`, `"storage_ok": true`. If `storage_ok` is false, wait 5 more minutes and reload.
2. **iPhone first:** open Tango from the Home Screen → **メールでログイン** → your email → the 6-digit code from Mail. The splash says おはよう / こんにちは / こんばんは、〇〇さん.
3. The first time **you** (the owner) sign in, your four decks are copied from GitHub into your account, and this device's streaks and history move into your account.
4. If you see 招待されていません, open `/api/health/whoami` while signed in. `email` is what Tango received: if it's empty, check **1.6**. `given_name` is the splash name: if it's empty, check **1.6** and the person's First name (**1.9**).
5. Then sign in on the iPad and in Safari. Their history is merged in.

## 6. Later: open or close sign-up

`/api/health/accounts` shows the current mode as `signup_mode`.

**Open (default).** Anyone who signs up gets their own Tango profile (one empty deck, their own progress). Nobody can see anyone else's decks.

**Invite only.** Only you and the emails you list can use Tango. Everyone else sees 招待されていません, and Tango stores nothing for them. To switch, run the script again:

```powershell
./setup-accounts.ps1 -SignupMode InviteOnly -AllowedEmails "friend1@example.com,friend2@example.com"
```

(The script remembers your owner email, client ID and issuer from the last run.)

List everyone who already uses Tango (except you) in `-AllowedEmails`, or they lose access. Their decks stay in Cosmos DB and come back if you add them later.

To reopen: the same command with `-SignupMode Open`. To add someone in invite-only mode: run it again with the longer `-AllowedEmails` list.

**Also stop new Microsoft sign-ins being created (optional).** Invite only keeps strangers out of Tango, but they can still create a sign-in in your External ID tenant (free, harmless). To stop that too, turn off sign-up on the `signin-email` user flow with Microsoft Graph (`isSignUpAllowed: false`): see "Disable sign-up in a sign-up and sign-in user flow" in the External ID docs. Then you add new people yourself under **Entra ID → Users**.

## Problems we hit and how they were fixed

| What happened | Why | Fix |
|---|---|---|
| Menus like **Token configuration** or **Endpoints** "missing" | Signed in to the normal directory, or looking at the wrong page | Switch to the External tenant (1.2), open **App registrations → Tango**. Token configuration is under **Manage**; Endpoints is a button at the top of **Overview** |
| Unsure which **Supported account type** | The names suggest work accounts | **Single tenant**: email-code users live inside the External tenant (1.4) |
| Unsure which **Redirect URI platform** | Several look plausible | **Web**, plus tick **ID tokens** (1.4, 1.5) |
| *"Some of these claims require OpenID Connect scopes"* | email and given_name need the `email` and `profile` permissions | Tick the checkbox and **Add**; grant admin consent (1.6) |
| Not sure what the Issuer URL is | Endpoints shows the metadata address, not the issuer | Remove `/.well-known/openid-configuration` from the end, or build it from domain + tenant ID (1.7) |
| Asked to type a client secret | Older instructions | No secret for now; the script no longer asks |
| Cloud Shell or Codespace? | Both can run it | Either; Cloud Shell needs no setup (2) |
| `Warning BCP329: The provided value can be as small as -4` (main.bicep line 18) | Bicep can't tell that the subscription ID is always longer than 4 characters when taking its last 4 (the `<suffix>`) | Harmless, ignore |
| `Warning BCP081: … tableRoleAssignments … does not have types available` | Bicep has no built-in description of this newer resource type | Harmless, ignore. It doesn't block the deployment |
| `BadRequest: The API version used by you [2023-04-15] is invalid or too old to be used for RBAC support` (Cosmos `tableRoleAssignments`) | Cosmos DB for Table permissions need a preview API newer than 2024-08-15 | `cosmos.bicep` now uses `2024-12-01-preview`. `git pull` and run the script again |
| Script printed **Deployed.** even though the deployment failed | It didn't check the result | Fixed: it now shows the failure in red, still saves secrets to Key Vault, and stops before the restart |
| Strangers could sign up but only saw 招待されていません | The first version was invite-only, with no way to open it | Added `-SignupMode Open` / `InviteOnly` (open is the default). See *Quick reference* |
| Worried the failed run lost the secrets | The old Bicep used to blank them | The secrets were saved to Key Vault; a re-run keeps them |

## Checking the Cosmos DB backup

Backups are automatic and continuous (free 7-day tier, set in `cosmos.bicep`). There is nothing to start or schedule; these checks just confirm it's working. Run in `pwsh` signed in to your normal Azure account (`$suffix` = the last 4 of your subscription ID, e.g. `d3c0`).

**1. The backup mode is on:**

```powershell
az cosmosdb show -g "tango-$suffix" -n "tangocosmos-$suffix" --query "backupPolicy.{type:type, tier:continuousModeProperties.tier}" -o table
```

You want `Continuous` and `Continuous7Days`.

**2. How far back you can restore** (the 7-day window):

```powershell
az cosmosdb restorable-database-account list --account-name "tangocosmos-$suffix" --query "[].{created:creationTime, oldest:oldestRestorableTime}" -o table
```

`oldest` is the earliest time you can restore to (UTC). It moves forward every day once the account is older than 7 days.

**3. The latest moment that is safely backed up, per table** (`users`, `decks`, `words`):

```powershell
az cosmosdb table retrieve-latest-backup-time -g "tango-$suffix" -a "tangocosmos-$suffix" -n words -l japaneast
```

The time is UTC (Japan = UTC + 9). It is normally within a few minutes of now. A date in 1970 means that table has new data that hasn't been backed up yet; check again in a few minutes.

**In the portal:** **tangocosmos-<suffix>** → **Settings** → **Backup & Restore** (or **Point In Time Restore**) shows the backup policy and the time range you can restore from.

## Restoring decks (Cosmos DB backup)

Azure portal → **tangocosmos-<suffix>** → **Point In Time Restore** → pick a time in the last 7 days → restore into a new account. Then set the web app setting `COSMOS_TABLE_ENDPOINT` to the new account's Table endpoint and give the app's identity the *Cosmos DB Built-in Data Contributor* role on it (same as `cosmos.bicep`).

## Future work: client secret

> [!IMPORTANT]
> **⚠️ Still to do.** Sign-in currently uses no client secret (ID-token / implicit flow). It works, and nothing expires, but it is weaker than Microsoft's recommended code flow.

**Why it matters:** with a secret, App Service swaps a one-time code for your identity directly with Microsoft, server to server. Without one, the signed ID token comes back through the browser. Tango only needs to know who you are (no access to Outlook, OneDrive, etc.), so the risk is small, but the code flow is the standard.

**How to switch (about 10 minutes):**

1. Create a secret on the `Tango` app registration in the External ID tenant. Either:
   - 10 years, from Cloud Shell (works unless a tenant policy blocks it):
     ```powershell
     az login --tenant <External ID tenant ID> --allow-no-subscriptions
     az ad app credential reset --id <client ID> --years 10 --append --query password -o tsv
     ```
   - or 24 months in the portal: **Certificates & secrets** → **New client secret**.
2. Back in your normal directory, from `tango/bicep`:
   ```powershell
   ./setup-accounts.ps1 -UseClientSecret
   ```
   Paste the secret when asked. It goes into Key Vault as `auth-client-secret`, and the sign-in settings switch to the code flow.
3. Put the secret's expiry date in your calendar. When it expires, new sign-ins stop working: create a new one and run step 2 again with `-NewClientSecret "<value>"`.

Nothing else in the app changes.
