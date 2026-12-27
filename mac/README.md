# Scripts for the Mac that runs Tango

Run them on the Mac in this order. The full plan is in `MIGRATION.md`.

**Where the programs come from:** on an Apple silicon Mac that has Homebrew, from **Homebrew**. On an Intel Mac (like the 2020 iMac), or a Mac without Homebrew, from the **makers' own downloads** (Microsoft, GitHub releases, HashiCorp): Homebrew has no ready-made Intel versions any more, so it would try to build everything from source. Your own Homebrew tools are left alone either way.

0. **`0-install-tools.sh`** — in **Terminal** (PowerShell isn't there yet). Apple's command-line tools (git), PowerShell, and Tango's setup files in `~/.tango/setup`. Safe to run again.
   `bash -c "$(curl -fsSL https://raw.githubusercontent.com/rooibosworks/tango/main/mac/0-install-tools.sh)"`
1. **`export-from-azure.sh`** — once, in Terminal, while Azure still works. Updates `~/tango`, installs its own Python and Azure tool in `~/tango-export-env` (on Intel Macs only versions that come ready-made, since some libraries stopped making Intel builds), signs you in to Azure with a code (it shows a code to type at microsoft.com/devicelogin, in any browser), and writes `~/tango-export-<date>/`. Delete `~/tango-export-env` once the export is safe.
   `bash ~/.tango/setup/mac/export-from-azure.sh`
2. **`1-prepare-mac.ps1`** — never sleep, no Power Nap, start again after a power cut (the display may still sleep); turns FileVault off and helps you turn on automatic login; turns on Screen Sharing (VNC, for use at home only). `-Undo` puts it all back.
   `pwsh ~/.tango/setup/mac/1-prepare-mac.ps1`
3. **`2-install-tango.ps1`** — installs or updates Colima, Lima, Incus and Terraform, starts Colima at every login (keeping the Mac awake while it runs), then creates the Tango container, the tunnel and the sign-in with `terraform/`. Safe to run again. Needs the domain and tokens from `MIGRATION.md` section 2 first.
   `pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/tango-export-<date>` (later runs without `-Import`). If Azure can't be read, use the phone backup instead: `-Import ~/Downloads/tango-phone-backup.json` (`dev/PHONE-BACKUP.md`). To answer the questions again: `-ChangeSettings`. The Terraform token expires after 7 days (the owner's choice): make a new one before each later run and paste it with `-ChangeSettings` (`terraform/README.md`).

The PowerShell scripts also run straight from GitHub (`irm https://raw.githubusercontent.com/rooibosworks/tango/main/mac/<script> | iex` inside `pwsh`), but options like `-Import` or `-Undo` need the copy in `~/tango`.

## Optional: an email when Tango goes down

Tango runs at home, so nothing tells you if the Mac loses power, the internet drops or Tango stops. A free service like **healthchecks.io** can watch for that:

1. Make a free account at healthchecks.io and add a check called "Tango". Set its **period to 5 minutes** and **grace time to 10 minutes**.
2. It gives the check a secret address (a "ping address"), like `https://hc-ping.com/0a1b2c3d-…`.
3. When `2-install-tango.ps1` asks for the alert ping address, paste it. **Skip it** with Enter or `-`; add it later with `-ChangeSettings`.

The container then opens that address every 5 minutes while Tango and the tunnel run (or its `/fail` version when something is wrong). If the visits stop, healthchecks.io emails you, and again when Tango is back. Keep the address private: anyone with it could send fake "all fine" pings.

Without it there is still GitHub's **Health check**, but that only looks after a push to `main` or when you start it by hand.

Settings: `~/.tango/settings.json`. Tokens: the macOS Keychain (`tango-…`). Colima's log: `~/.tango/colima.log`. Versions of the makers' downloads: `~/.tango/tools.json`.

**No cloned folder needed.** Everything uses the installed copy in `~/.tango/setup`; `2-install-tango.ps1 -Update` gets the newest one. A clone of this repo is only a place to work in: delete it whenever you like. Never delete `~/.tango` itself.
