#!/bin/bash
# The daily backup: copies Tango's data as text into the private GitHub repo
# named in /etc/tango/jobs.env. Git keeps every day's version, so any day can
# be brought back.
set -euo pipefail

DATA=/var/lib/tango/data
COPY=/var/lib/tango/backup-repo

# No backup repo set up: nothing to do.
if [ -z "${BACKUP_REPO:-}" ] || [ -z "${BACKUP_TOKEN:-}" ]; then
    echo "No backup repo set (BACKUP_REPO / BACKUP_TOKEN). Skipping."
    exit 0
fi

# The repo's address with the token in it. Only used for this run, never saved.
url="https://x-access-token:${BACKUP_TOKEN}@github.com/${BACKUP_REPO}.git"

# Get the backup repo the first time, or its newest version.
if [ ! -d "$COPY/.git" ]; then
    git clone --quiet "$url" "$COPY"
    git -C "$COPY" remote set-url origin "https://github.com/${BACKUP_REPO}.git"
else
    git -C "$COPY" pull --quiet --ff-only "$url" main || true
fi

# Copy the data in. The database is written out as text (SQL), so git can
# store each day's change small. Other files are copied as they are.
rm -rf "$COPY/data"
mkdir -p "$COPY/data"
cp -a "$DATA/." "$COPY/data/"
rm -f "$COPY/data/tango.db" "$COPY/data/tango.db-wal" "$COPY/data/tango.db-shm"
if [ -f "$DATA/tango.db" ]; then
    sqlite3 "$DATA/tango.db" .dump > "$COPY/data/tango.sql"
fi

# Save and send it, if anything changed since yesterday.
cd "$COPY"
git add --all
if git diff --cached --quiet; then
    echo "Nothing changed since the last backup."
    exit 0
fi
git -c user.name="Tango backup" -c user.email="backup@tango.invalid" \
    commit --quiet -m "Backup $(date -u +%Y-%m-%d)"
git push --quiet "$url" HEAD:main
echo "Backup sent to ${BACKUP_REPO}."
