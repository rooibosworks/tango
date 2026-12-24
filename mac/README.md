# Scripts for the Mac that runs Tango

Run them in PowerShell (`pwsh`) on the Mac, in this order. The `irm … | iex` lines download and run the newest version from GitHub; options like `-Import` or `-Undo` need the downloaded copy in `~/tango` (`pwsh ~/tango/mac/<script> -Undo`). The full plan is in `MIGRATION.md`.

1. **`1-prepare-mac.ps1`** — never sleep, no Power Nap, start again after a power cut (the display may still sleep); turns FileVault off and helps you turn on automatic login; turns on Screen Sharing (VNC, for use at home only). `-Undo` puts it all back. **Run this one first.**
   `irm https://raw.githubusercontent.com/komorebidev/tango/main/mac/1-prepare-mac.ps1 | iex`
2. **`2-install-tango.ps1`** — installs Colima, Incus and Terraform, starts Colima at every login (keeping the Mac awake while it runs), then creates the Tango container, the tunnel and the sign-in with `terraform/`. Safe to run again.
   `irm https://raw.githubusercontent.com/komorebidev/tango/main/mac/2-install-tango.ps1 | iex`
   With the Azure export: `pwsh ~/tango/mac/2-install-tango.ps1 -Import ~/tango-export-<date>`. To answer the questions again: `-ChangeSettings`.

## Optional: an email when Tango goes down

Tango runs at home, so nothing tells you if the Mac loses power, the internet drops or Tango stops. A free service like **healthchecks.io** can watch for that:

1. Make a free account at healthchecks.io and add a check called "Tango". Set its **period to 5 minutes** and **grace time to 10 minutes**.
2. It gives the check a secret address (a "ping address"), like `https://hc-ping.com/0a1b2c3d-…`.
3. When `2-install-tango.ps1` asks for the alert ping address, paste it. **Skip it** with Enter or `-`; add it later with `-ChangeSettings`.

The container then opens that address every 5 minutes while Tango and the tunnel run (or its `/fail` version when something is wrong). If the visits stop, healthchecks.io emails you, and again when Tango is back. Keep the address private: anyone with it could send fake "all fine" pings.

Settings: `~/.tango/settings.json`. Tokens: the macOS Keychain (`tango-…`). Colima's log: `~/.tango/colima.log`.
