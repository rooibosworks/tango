# Scripts for the Mac that runs Tango

Run them in PowerShell (`pwsh`) on the Mac, in this order. The `irm … | iex` lines download and run the newest version from GitHub; options like `-Import` or `-Undo` need the downloaded copy in `~/tango` (`pwsh ~/tango/mac/<script> -Undo`). The full plan is in `MIGRATION.md`.

1. **`1-prepare-mac.ps1`** — never sleep, no Power Nap, start again after a power cut (the display may still sleep); turns FileVault off and helps you turn on automatic login; turns on Screen Sharing (VNC, for use at home only). `-Undo` puts it all back. **Run this one first.**
   `irm https://raw.githubusercontent.com/komorebidev/tango/main/mac/1-prepare-mac.ps1 | iex`
2. **`2-install-tango.ps1`** — installs Colima, Incus and Terraform, starts Colima at every login (keeping the Mac awake while it runs), then creates the Tango container, the tunnel and the sign-in with `terraform/`. Safe to run again.
   `irm https://raw.githubusercontent.com/komorebidev/tango/main/mac/2-install-tango.ps1 | iex`
   With the Azure export: `pwsh ~/tango/mac/2-install-tango.ps1 -Import ~/tango-export-<date>`. To answer the questions again: `-ChangeSettings`.

Settings: `~/.tango/settings.json`. Tokens: the macOS Keychain (`tango-…`). Colima's log: `~/.tango/colima.log`.
