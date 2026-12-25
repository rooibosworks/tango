#!/bin/bash
# Sets up the Tango container: installs what's needed, downloads Tango and
# starts every service. Terraform runs it after copying the files in; it runs
# again whenever one of them changes, so every step is safe to repeat.
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/rooibosworks/tango.git}"
export DEBIAN_FRONTEND=noninteractive

# Install Python, git and the other tools Tango and the jobs use.
apt-get update -q
apt-get install -y -q python3 python3-venv git curl ca-certificates sqlite3 unattended-upgrades

# Install cloudflared from Cloudflare's own package source.
if [ ! -f /etc/apt/sources.list.d/cloudflared.list ]; then
    curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg -o /usr/share/keyrings/cloudflare-main.gpg
    echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" \
        > /etc/apt/sources.list.d/cloudflared.list
    apt-get update -q
fi
apt-get install -y -q cloudflared

# Run a command as the tango user, with its own home folder.
as_tango() {
    runuser -u tango -- env HOME=/opt/tango "$@"
}

# A user just for Tango, so the app can't change the rest of the container.
if ! id tango >/dev/null 2>&1; then
    useradd --system --home-dir /opt/tango --shell /usr/sbin/nologin tango
fi
mkdir -p /opt/tango /var/lib/tango/data
chown tango:tango /opt/tango /var/lib/tango /var/lib/tango/data

# Download Tango's code the first time (the updater keeps it up to date after that).
if [ ! -d /opt/tango/app/.git ]; then
    as_tango git clone --quiet --branch main "$REPO_URL" /opt/tango/app
fi

# Python's add-ons for Tango, in their own folder (a "virtual environment").
if [ ! -x /opt/tango/venv/bin/python ]; then
    as_tango python3 -m venv /opt/tango/venv
fi
as_tango /opt/tango/venv/bin/pip install --quiet --upgrade pip
as_tango /opt/tango/venv/bin/pip install --quiet -r /opt/tango/app/tangoapp/requirements.txt gunicorn

# Start everything now, and at every start of the container.
systemctl daemon-reload
systemctl enable --now tango.service cloudflared.service
systemctl enable --now tango-update.timer tango-backup.timer tango-ping.timer
# Settings files may have changed: restart so the services read them again.
systemctl restart tango.service cloudflared.service

echo "Tango container is set up."
