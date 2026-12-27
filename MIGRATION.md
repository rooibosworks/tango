# Moving Tango off Azure (plan)

Tango moves from Azure to the owner's Mac, behind Cloudflare.

**Status (2026-12-24):** the export (section 3), the two Mac scripts (sections 5 and 6, in `mac/`) and the Terraform files (section 7, in `terraform/`) are built, but checked only here, not yet run on a Mac. **Tango's own code changes (section 4) are not done yet**, and they are needed before moving day: until then Tango in the container doesn't know who signed in through Cloudflare.

## 1. What it will look like

```
iPhone ──► Cloudflare (email code sign-in) ──► tunnel ──┐
                                                         ▼
Mac (stays awake, starts everything after a reboot)
└─ Colima: a small Linux VM, started at login
   └─ Incus
      ├─ container "tango" (Debian 13, starts with Incus)
      │   ├─ Tango (gunicorn)            the app, as a background service
      │   ├─ cloudflared                 the tunnel; only connects outwards, no ports opened
      │   ├─ updater (every minute)      main changed on GitHub? download it, restart Tango
      │   └─ backup (daily)              data as text → private GitHub repo
      └─ volume "tango-data"             Tango's data (now the export's JSON files, later tango.db); kept apart from the container
```

- **Why a VM:** Incus only runs on Linux. On a Mac it runs inside a small Linux VM. Colima makes one with Incus already in it (`colima start --runtime incus`). Colima passes Incus's connection through to the Mac and sets up the `incus` command there, so `incus` and `terraform` on the Mac talk to it. Tango is a container, not a VM, so this works on the owner's **2020 iMac (Intel, with the T2 security chip)**.
- **Everything is code in this repo:** the setup scripts, the Terraform files and the container's setup. Secrets and Terraform's state file stay on the Mac only (`~/.tango/`), never in git.

## 2. Before you start (decisions and accounts)

- [x] **Which Mac:** the 2020 iMac (Intel). A desktop, so no lid or battery to worry about. It has 8 GB of memory: enough, because Tango uses about 100–200 MB. The Colima VM gets 2 GB (the container up to 1 GB), and macOS keeps the other 6 GB.
- [x] **FileVault:** it's on now. With it on, after a reboot or power cut the Mac waits at the password screen and **nothing starts until someone logs in**. The owner decided: `1-prepare-mac.ps1` checks for it and turns it off, then turns on automatic login (section 6).
- [ ] **Domain** bought at Cloudflare (for example `tango.komorebi.dev`).
- [ ] **Cloudflare:** Zero Trust turned on (free plan; pick a team name), the account ID, and **two API tokens**: one for Terraform (tunnel, DNS, Access) and one for Tango's AI (Workers AI). The exact permissions are in `terraform/README.md`. `2-install-tango.ps1` asks for all of them and keeps the tokens in the Keychain.
- [ ] **GitHub:** a new **private** repo for backups, and a fine-grained token for only that repo (Contents: Read and write). Note when it expires.
- [ ] **AI:** Cloudflare Workers AI only (the reading passages were removed, so Azure OpenAI isn't needed).
- [ ] **Sign-up:** invite-only (a list of emails in Terraform) or open.
- [x] **Splash name:** done 2026-12-24 (option C): new people are asked once on Home (スキップ is fine); everyone changes it in 設定. People from Azure are asked once too (their first names weren't in the export).
- [ ] Run `mac/0-install-tools.sh` in Terminal first: Apple's command-line tools (git), PowerShell and `~/.tango/setup`. On an Apple silicon Mac with Homebrew it uses Homebrew; on the Intel iMac it uses Microsoft's own installer (Homebrew has no ready-made Intel versions any more).
- [ ] Update the iMac to macOS Tahoe 26 (the last macOS for Intel Macs, so it gets security updates the longest).

## 3. Get everything out of Azure (do this first, while Azure still works)

- [ ] Make the subscription active again if it was disabled (2026-12-24: "Azure for Students" is disabled, so read-only; the export's first step, giving you read access to Cosmos, fails with `ReadOnlyDisabledSubscription`). Portal → Subscriptions → Azure for Students → **Upgrade** to pay-as-you-go (needs a card), wait for **Active**, export, then delete resource group `tango-d3c0` (or at least its App Service plan) once the export is checked, so it stops billing. Azure keeps a disabled subscription's data about 90 days. It was already cancelled; Cosmos allows only Entra sign-in (no keys) and only the web app may read it, so every direct way in needs that one write. Ask Azure billing support to reactivate it. (Microsoft's docs, checked 2026-12-24: a billing ownership transfer, 課金所有権の移転, needs an active subscription, so it can't help first; Azure for Students can be upgraded to pay-as-you-go, and the resources come back on after the upgrade. Moving resources to another subscription also needs both subscriptions active and in the same Entra tenant. Support request type: **Subscription Management**; Microsoft has temporarily re-enabled disabled subscriptions for data migration.)
- [x] **Meanwhile, back up the iPhone's copy** (read-only; done 2026-12-25, full steps in `dev/PHONE-BACKUP.md`; load it with `pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/Downloads/tango-phone-backup.json`): the Home Screen app keeps every deck's word list it has opened (`/api/vocabulary` in the service worker's cache) and its progress (localStorage). iPhone in airplane mode → open Tango → Mac Safari → Develop → iPhone → Tango → Console → paste `dev/scripts/phone-backup.js` (`curl -fsSL https://raw.githubusercontent.com/rooibosworks/tango/main/dev/scripts/phone-backup.js | pbcopy`, then ⌘V) → tap the button it puts on the iPhone's screen → share `tango-phone-backup.json` with AirDrop to the Mac (Wi-Fi and Bluetooth on) or save it in Files. (Safari's `copy()` didn't reach the Mac's clipboard.) 2026-12-25: the owner's iPhone had main 1073, common 750, school 287, stations 216 words. Do the same on an iPad if it has newer words.
- [ ] Run `bash ~/.tango/setup/mac/export-from-azure.sh`: it installs its own Python and Azure tool in `~/tango-export-env` (Homebrew on Apple silicon; on Intel, uv from GitHub and the Azure tool from PyPI), signs you in to Azure and runs `dev/scripts/export_azure.py`. Check the counts it prints. Copy the `tango-export-<date>/` folder to two places.
- [ ] Write down the app settings (`az webapp config appsettings list -n tangoapp-d3c0 -g tango-d3c0`): owner email, allowed emails, sign-up mode, GitHub repo and paths.
- [x] 2026-12-25: GitHub backup token made new; the Workers AI token is the one Tango had on Azure (reused, so don't revoke it); the Terraform token expires after 7 days (`terraform/README.md`). Originally: secrets: make **new** ones (Cloudflare AI token, GitHub token) instead of copying them out of Key Vault, then revoke the old ones after the move.
- [x] First names: not needed. Tango asks each person once on Home (splash name, option C).
- [ ] Ask everyone to open Tango once while online before the move, so their study log is synced to their account. Things kept only on the phone (mascot, goal, sounds) belong to the old web address and don't come along.

## 4. Changes in Tango's code (in this repo, before the move)

**Done 2026-12-24:** 1–10 (6: 読解 replaced by ニュース, Azure OpenAI and `azure-identity` removed), and the splash name (option C: asked once on Home, changed in 設定).

1. **SQLite storage** (`tango.db` in the data folder): a `rows` table for the three tables and a `files` table for what Blob held (study logs, undo copies), all as text. Replaces the Azure storage code and the JSON files. The first time, it loads an export found in the same folder (`tables.json` + `blobs/`) and moves it to `imported/`.
2. **Sign-in from Cloudflare:** cloudflared checks Cloudflare's sign-in token, and Tango checks it again (PyJWT, Cloudflare's public keys) and reads the email from it. Tango finds the account **by email**, so people from Azure keep their old account ID and all their data; new people get an ID made from their email.
3. **Login and logout:** Cloudflare's email code guards only `/login`. ログアウト deletes Tango's cookie and goes to `/cdn-cgi/access/logout`.
4. **Keep Tango's 90-day cookie** (owner's choice, 2026-12-24; Cloudflare allows at most a month): after the email code, `/login` gives a signed `tango_login` cookie holding the email; every other page checks it, and each visit renews it. Cloudflare's own session (1 month) means signing in again within a month needs no new code.
5. **Expired sign-in while the app is open:** Tango answers "not signed in" (401) as before, and the app opens `/login`.
6. **Remove 読解 (AI reading passages)** and Azure OpenAI. Done 2026-12-24: the tab is now ニュース (NHK headlines, option A, from `news.web.nhk/n-data/conf/na/rss/catN.xml`); `/reading` sends old bookmarks to `/news`.
7. **Remove the Azure libraries;** `visits.json` becomes a local file.
8. **A health page** (`/api/health`, which already existed) so the setup script, the updater and the alert ping can check Tango is running.
9. **Deploys:** delete the GitHub Actions Azure workflow; the container's updater takes over.
10. Tests for all of the above; docs: README, CLAUDE.md (Bicep and deploy rules), LEARNINGS, HANDOVER; `bicep/` replaced by `terraform/`.

## 5. Second script: install Tango (`mac/2-install-tango.ps1`, built)

`irm https://raw.githubusercontent.com/rooibosworks/tango/main/mac/2-install-tango.ps1 | iex`

One command, safe to run again (it only changes what's missing):

1. Checks it's a Mac (Intel or Apple silicon) with git (from `0-install-tools.sh`), and picks where the programs come from: **Homebrew** on an Apple silicon Mac that has it, the **makers' own downloads** otherwise (the Intel iMac: Homebrew has no ready-made Intel versions since September 2026, so it would build everything from source).
2. Installs or updates `colima`, `lima`, `incus` (the client) and `terraform`. With Homebrew: `brew install` (Terraform from HashiCorp's tap). Without: the newest releases from GitHub (Colima, Lima, Incus) and HashiCorp's download site (Terraform), into `/usr/local/bin` (asks for the Mac password); `~/.tango/tools.json` remembers the versions, so a run downloads only what's newer.
3. Asks once for the secrets (Cloudflare token and account, domain, backup token, owner email) and keeps them in the **macOS Keychain**.
4. Adds a **login item** (launchd, `~/Library/LaunchAgents/com.komorebidev.tango.colima.plist`) that starts Colima with Incus (Apple's own virtual machines, `--vm-type vz`, so no QEMU is needed; 2 CPUs, 2 GB memory, 30 GB disk) after every login, and again if it crashes.
5. The same login item keeps the Mac awake **exactly while the VM runs**: it starts Colima through `caffeinate -i -s` (one item instead of two).
6. Downloads the setup files into `~/.tango/setup` (since 2026-12-27; no cloned folder needed).
7. Runs Terraform (`terraform/`, state in `~/.tango/`), which creates everything in section 7.
8. With `-Import <export folder>` (run the downloaded copy: `pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/tango-export-<date>`): copies the export into the container's data folder. The export is already in the file layout Tango reads (`tables.json` + `blobs/`); the SQLite step (section 4) loads it from there. Data already there is kept aside as `data.before-import`.
9. Checks it works: Tango answers inside the container, the tunnel says connected, the address's `/login` shows Cloudflare's sign-in page.

`irm … | iex` runs whatever is on `main`, so only run it from this repo. The script never contains secrets.

## 6. First script: prepare the Mac (`mac/1-prepare-mac.ps1`, built; run it before the other one)

`irm https://raw.githubusercontent.com/rooibosworks/tango/main/mac/1-prepare-mac.ps1 | iex`

Asks for your Mac password once (`sudo`), then:

| Setting | Value | Why |
|---|---|---|
| `pmset -a sleep 0` | never sleep | Tango must keep answering |
| `pmset -a powernap 0` | Power Nap off | no half-asleep state |
| `pmset -a standby 0`, `disksleep 0` | off | no deep sleep, disks stay on |
| `pmset -a displaysleep 10` | display sleeps after 10 min | saves power, doesn't stop Tango |
| `pmset -c autorestart 1` | start after a power cut | works on Intel iMacs; test it once by pulling the plug |
| `pmset -a womp 1` | wake for network | a second safety net only; staying awake is what counts |

It prints `pmset -g` and `pmset -g assertions` afterwards, so you can see the settings and that the keep-awake from `2-install-tango.ps1` is active.

Then **FileVault and automatic login**, so Tango starts by itself after a reboot:
1. Checks FileVault (`fdesetup status`). If it's on, explains what turning it off means and asks you to type `yes`.
2. Turns it off (`sudo fdesetup disable`, asks for your Mac password). Decrypting runs in the background; on the iMac's T2 chip it's quick, and the Mac stays usable.
3. Automatic login: macOS doesn't let scripts switch it on safely, so it opens System Settings → Users & Groups for you to pick your user (only possible once FileVault is fully off; run the script again then). It also opens Lock Screen settings, to ask for the password when the display turns off.
4. Shows the result, and that a restart is needed once to try it.

Last, **Screen Sharing** (the Mac's built-in VNC server), to see and use the iMac's screen from another device at home: the script turns it on (`launchctl`), checks it answers on port 5900, and opens System Settings → Sharing if macOS refuses. It prints the address (`vnc://<name>.local`; sign in with your Mac user name and password). Home network only: never forward port 5900 on the router. `-Undo` turns it off too.

What turning FileVault off means: the T2 chip still encrypts the disk, but it unlocks without your password. Anyone who takes the iMac can start it and see your files, and automatic login opens your account without a password. That's the price of an unattended server; keep the iMac somewhere safe. Run `1-prepare-mac.ps1` again later with `-Undo` to turn FileVault back on.

## 7. What Terraform creates (`terraform/`, built)

**Incus** (provider `lxc/incus`):
- volume `tango-data` with daily snapshots, kept 7 days
- container `tango` (Debian 13), set to start with Incus, 1 CPU and 512 MB memory
- its setup: Terraform copies the files in `terraform/container/` in and runs `tango-setup.sh` (Python, git, cloudflared, Tango from GitHub, the services and timers in section 1); the settings files with secrets are readable only by root

**Cloudflare** (provider `cloudflare/cloudflare`):
- a tunnel and its route: `tango.<domain>` → Tango inside the container
- the DNS record for that address
- an Access app for `/login` on that address: sign-in by email code, allowed emails, session 1 month; cloudflared checks the token on `/login`, Tango's 90-day cookie covers the rest
- the email-code sign-in itself; if the account already has one, `2-install-tango.ps1` adopts it (Cloudflare allows only one)

## 8. Moving day

**Done 2026-12-25:** Tango runs on the iMac at **https://tango.rooibosworks.com** (sign-in at `rooibosworks.cloudflareaccess.com`), loaded from the phone backup (main 1073, common 750, school 287, stations 216 words, 316 answers). All checks pass; the first daily backup reached `rooibosworks/tango-backup` (2,331 rows). Azure couldn't be frozen or exported (subscription cancelled), so step 3 was skipped. Still to do: step 2 on the iPhone, step 4, and the restart test (section 6). Keep the old Home Screen app until the new one is checked: it still holds the phone's copy.

1. Run `1-prepare-mac.ps1`, then `2-install-tango.ps1` with a fresh export: everything is set up and tested on the new address while Azure still runs.
2. Try it on your iPhone: sign in with the email code, study, check 記録.
3. **Freeze:** stop the Azure web app. Run the export once more and import it (so nothing written since is lost).
4. Add the new address to the Home Screen and delete the old Home Screen app. Tell the other users the new address.

## 9. After the move

- [ ] Keep Azure (stopped) for 1–2 weeks, then delete the resource group (`az group delete -n tango-d3c0`), the External ID tenant and app registration, and purge the Key Vault.
- [ ] Remove the `AZURE_*` secrets from GitHub and the federated credential.
- [ ] Revoke the old Cloudflare and GitHub tokens.
- [ ] Try one restore from the GitHub backup (and from MEGA, if added).

## 10. What can go wrong

- **The Mac is off, asleep, or has no internet:** Tango is down. Phones still study decks they've opened before; syncing and AI wait.
- **macOS updates reboot the Mac:** fine with automatic login; stuck at the password screen with FileVault.
- **The disk dies:** snapshots are on the same disk, so the daily GitHub backup (and MEGA) is what saves you.
- **Claude can't reach the Mac from a cloud session:** for logs and checks, connect the Mac with Remote Control, or run Claude Code on it.

### What the first real install taught (iMac, 2026-12-25)

How it was done: a cloud Claude session connected to the iMac's `tango` folder with Remote Control (the owner shares the folder in the Claude desktop app: Settings → Claude Code → Remote Control, and approves the cards). Claude ran the scripts there; the owner only typed passwords and tokens.
- **sudo without a Terminal:** Claude's commands have no Terminal to type a password into, so a small helper in `/tmp/tango-sudo/` shows a password box on the iMac's screen (`SUDO_ASKPASS`). The password goes to macOS, never to the chat. Delete `/tmp/tango-sudo/` afterwards.
- **Tokens:** the iMac doesn't let a cloud session touch its Keychain (good), so the install ran in a Terminal window on the iMac (`/tmp/tango-sudo/run-install.sh`, which logs to `/tmp/tango-install.log` with `script` so Claude can follow), and the owner pasted the tokens into its hidden prompts.
- **FileVault and automatic login** were switched in System Settings by the owner (the prepare script was answered "no" for FileVault, because `fdesetup` needs the password typed in a Terminal).
- **Three fixes** to the scripts on the way: Lima unpacked into a temporary folder first (unpacking into `/usr/local` failed); Colima restarted once when its first start stopped halfway; Terraform's Incus plugin pointed at the Mac's Incus settings (`INCUS_CONF`, remote `colima`). Details in `LEARNINGS.md` section 2.
- Terraform's plan prints the Zero Trust team's old display name (brizz) next to the read; that field isn't used. What counts is `team_name` in the plan (rooibosworks).

## 11. Also consider

- **Intel iMac support is running out.** macOS Tahoe 26 is the last macOS for Intel Macs; security updates are expected to end around 2028, so plan the next machine by then. **Homebrew** already has no ready-made Intel versions (checked 2026-12-24: PowerShell, Colima, Lima, Incus, Python and git have Apple silicon and Linux builds only), so `brew install` on the iMac builds from source or fails (PowerShell needs .NET built first). Fixed 2026-12-24: the scripts use the makers' own downloads on Intel Macs and keep Homebrew for Apple silicon (`0-install-tools.sh`, `export-from-azure.sh`, `2-install-tango.ps1`).
- **Plan the next machine now.** Everything is scripts and Terraform in this repo, so moving later is easy. A small Linux PC runs Incus directly (no VM) and would be simpler than the iMac.
- **Know when it's down (optional, built).** The container pings a free "dead man's switch" service (for example healthchecks.io) every 5 minutes; if the pings stop, you get an email. `2-install-tango.ps1` asks for the ping address and lets you skip it; how to set it up is in `mac/README.md`.
- **Keep software updated by itself:** automatic security updates in the Debian container (cloudflared included); macOS updates on the iMac (it logs in again by itself); Colima, Incus and Terraform updated by running `2-install-tango.ps1` again now and then.
- **Short power cuts:** a small UPS (battery box) keeps the iMac and router running through blips.
- **Lock the screen while staying logged in:** with automatic login, also set "require password after the display turns off". Tango keeps running, but nobody at the keyboard gets in.
- **GitHub account = deploy rights.** The updater runs whatever is on `main`, so keep two-step login on for GitHub. The container limits what bad code could reach.
- **Drop the no-accounts mode.** With Cloudflare sign-in always on, Tango no longer needs to read and write decks in this repo (`db.json` and friends, `GITHUB_TOKEN`). Less code and one secret fewer.
- **Electricity:** an iMac left on with its display asleep uses roughly 30–50 W, about the cost of the Azure plan or a bit less, depending on your rates.
- **Cloudflare:** Zero Trust's free plan covers up to 50 people, but may ask for a payment card. The email codes come from Cloudflare; tell other users to check their spam folder the first time.
- **A way back:** keep Azure stopped (not deleted) for 1–2 weeks after moving day. If the iMac setup fails, starting the web app again brings the old Tango back (it needs a paid subscription). The **`tango-azure` branch** keeps everything from before the move (the Azure app code, Bicep, the deploy workflow, the export script), frozen at 94b683b, the last commit before Tango's code changed for the Mac. Its app code is the same as the version running on Azure (deployed at 6621491).
- **First run will need fixes.** Claude can't run Incus or a Mac in the cloud, so `2-install-tango.ps1` is first really tested on the iMac. Expect a round or two of fixes; connecting the iMac with Remote Control makes that quick.

