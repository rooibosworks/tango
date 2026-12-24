#!/bin/bash
# The updater: runs every minute. If main on GitHub has new commits, it
# downloads them and restarts Tango. If Tango then doesn't answer, it goes
# back to the version before, so a broken push never takes Tango down.
set -euo pipefail

APP=/opt/tango/app
# The last commit that didn't work, so it isn't tried again every minute.
BAD=/var/lib/tango/bad-commit

# Run a command as the tango user, with its own home folder.
as_tango() {
    runuser -u tango -- env HOME=/opt/tango "$@"
}

# Run git as the tango user, in Tango's folder.
git_tango() {
    as_tango git -C "$APP" "$@"
}

# Does Tango answer? (Any answer below 500 counts: the sign-in redirect is fine.)
tango_answers() {
    for _ in $(seq 1 20); do
        code=$(curl -s -o /dev/null -w "%{http_code}" -m 5 http://127.0.0.1:8000/ || true)
        if [ "$code" != "000" ] && [ "$code" -lt 500 ]; then
            return 0
        fi
        sleep 3
    done
    return 1
}

# Switch the code to one commit and restart Tango.
use_version() {
    # Keep the session counter (until Tango stores it in the data folder).
    if [ -f "$APP/tangoapp/visits.json" ]; then
        cp "$APP/tangoapp/visits.json" /var/lib/tango/visits.json.keep
    fi
    git_tango reset --quiet --hard "$1"
    if [ -f /var/lib/tango/visits.json.keep ]; then
        cp /var/lib/tango/visits.json.keep "$APP/tangoapp/visits.json"
        chown tango:tango "$APP/tangoapp/visits.json"
    fi
    as_tango /opt/tango/venv/bin/pip install --quiet -r "$APP/tangoapp/requirements.txt" gunicorn
    systemctl restart tango.service
}

# Ask GitHub for the newest main.
git_tango fetch --quiet origin main
current=$(git_tango rev-parse HEAD)
newest=$(git_tango rev-parse origin/main)

# Nothing new, or only the commit that already failed: done.
if [ "$current" = "$newest" ]; then
    exit 0
fi
if [ -f "$BAD" ] && [ "$(cat "$BAD")" = "$newest" ]; then
    exit 0
fi

echo "Updating Tango ${current:0:7} → ${newest:0:7}"
use_version "$newest"
if tango_answers; then
    echo "Tango ${newest:0:7} is running."
else
    echo "Tango ${newest:0:7} doesn't answer. Going back to ${current:0:7}."
    echo "$newest" > "$BAD"
    use_version "$current"
    exit 1
fi
