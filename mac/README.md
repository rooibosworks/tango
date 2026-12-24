# Scripts for the Mac that runs Tango

Run them in PowerShell (`pwsh`) on the Mac. The full plan is in `MIGRATION.md`.

1. **`mac-power.ps1`** — never sleep, no Power Nap, start again after a power cut (the display may still sleep); turns FileVault off and helps you turn on automatic login. `-Undo` puts it all back.
   `irm https://raw.githubusercontent.com/komorebidev/tango/main/mac/mac-power.ps1 | iex`
2. **`setup-mac.ps1`** — installs Colima, Incus and Terraform, starts Colima at every login (keeping the Mac awake while it runs), then creates the Tango container, the tunnel and the sign-in with `terraform/`. Safe to run again.
   `irm https://raw.githubusercontent.com/komorebidev/tango/main/mac/setup-mac.ps1 | iex`
   With the Azure export: `pwsh ~/tango/mac/setup-mac.ps1 -Import ~/tango-export-<date>`. To answer the questions again: `-ChangeSettings`.

Settings: `~/.tango/settings.json`. Tokens: the macOS Keychain (`tango-…`). Colima's log: `~/.tango/colima.log`.
