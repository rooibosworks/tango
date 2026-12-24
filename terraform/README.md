# Terraform: Tango on the Mac

These files create everything Tango needs on the Mac and at Cloudflare.
Don't run them by hand: `mac/2-install-tango.ps1` runs them with the right settings
(see `MIGRATION.md`).

| File | What it makes |
|---|---|
| `versions.tf` | which add-ons Terraform needs (Incus, Cloudflare, random) |
| `variables.tf` | the questions: domain, emails, tokens (answered by `2-install-tango.ps1`) |
| `incus.tf` | the `tango-data` volume (daily snapshots, kept 7 days) and the `tango` container (Debian 13, starts with Incus) |
| `cloudflare.tf` | the tunnel, the web address, and the email-code sign-in in front of `/login` (Tango keeps people signed in for 90 days after it) |
| `outputs.tf` | prints the address at the end |
| `container/` | the files copied into the container (below) |

## Inside the container

| File | What it does |
|---|---|
| `tango-setup.sh` | installs Python, git and cloudflared, downloads Tango, starts everything. Runs again whenever a file here changes |
| `tango.service` | Tango (gunicorn on port 8000, only reachable inside the container) |
| `cloudflared.service` | the tunnel to Cloudflare (connects outwards; no open ports) |
| `tango-update.sh` + `.timer` | every minute: new commits on `main`? Download, restart Tango. If Tango doesn't answer, go back to the version before and skip that commit |
| `tango-backup.sh` + `.timer` | every day at 04:00 UTC: the data as text into the private backup repo |
| `tango-ping.sh` + `.timer` | every 5 minutes: tells the alert service Tango is fine (optional) |
| `52tango-upgrades` | automatic security updates, cloudflared included |

Secrets reach the container as `/etc/tango/*.env` files that only root can read.
Terraform's state (which holds them too) is kept on the Mac in `~/.tango/`, never here.

## Looking inside (on the Mac)

- `incus exec tango -- journalctl -u tango -n 50` — Tango's last 50 log lines (`-u cloudflared`, `-u tango-update`, `-u tango-backup` for the others)
- `incus exec tango -- bash` — a terminal inside the container
- `incus storage volume snapshot list default tango-data` — the data's daily snapshots

## Cloudflare tokens

Make two tokens at Cloudflare (My Profile → API Tokens → Create Token → Custom):

1. **For Terraform:** Account · Cloudflare Tunnel · Edit; Account · Access: Apps and Policies · Edit; Account · Access: Organizations, Identity Providers, and Groups · Edit; Zone · DNS · Edit and Zone · Zone · Read (your domain only).
2. **For Tango's AI:** Account · Workers AI · Read.

## Not tested yet

Claude can't run Incus or a Mac in the cloud, so these files were checked (`terraform validate`, the scripts' logic with stand-ins) but not yet run for real. Expect a round of fixes on the first run.
