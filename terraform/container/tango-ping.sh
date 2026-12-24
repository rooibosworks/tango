#!/bin/bash
# The alert ping: runs every 5 minutes. When Tango and the tunnel are both
# running, it tells the alert service "all fine". If the pings stop (Mac off,
# no internet, Tango down), the alert service emails you.
set -uo pipefail

# No alert service set up: nothing to do.
if [ -z "${HEALTHCHECK_URL:-}" ]; then
    exit 0
fi

# Is Tango answering, and is the tunnel running?
code=$(curl -s -o /dev/null -w "%{http_code}" -m 10 http://127.0.0.1:8000/ || true)
if [ "$code" != "000" ] && [ "$code" -lt 500 ] && systemctl is-active --quiet cloudflared.service; then
    curl -fsS -m 10 --retry 3 -o /dev/null "$HEALTHCHECK_URL"
else
    # Tell the alert service right away that something is wrong.
    curl -fsS -m 10 --retry 3 -o /dev/null "$HEALTHCHECK_URL/fail"
fi
