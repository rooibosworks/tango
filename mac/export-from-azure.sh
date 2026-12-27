#!/bin/bash
# Copies all of Tango's data out of Azure into a folder tango-export-<date>/ in your
# home folder (dev/scripts/export_azure.py does the copying). Run it once, in Terminal,
# after 0-install-tools.sh:
#   bash ~/.tango/setup/mac/export-from-azure.sh
#
# It needs Python and the Azure command-line tool (az). They go into their own folder,
# ~/tango-export-env, so Tango and the rest of the Mac don't need them; delete that
# folder once the export is safe.
#   - Apple silicon Mac with Homebrew: brew install azure-cli python
#   - Intel Mac, or no Homebrew: uv (from Astral, on GitHub) downloads Python, then
#     the Azure tool and libraries are installed from PyPI (Homebrew has no ready-made
#     Intel versions any more)

set -euo pipefail

REPO_DIR="$HOME/.tango/setup"
ENV_DIR="$HOME/tango-export-env"
PY_DIR="$ENV_DIR/python"          # the Python with the Azure libraries

# Prints a step heading, so it's easy to see how far the script got.
step() {
    echo ""
    echo "==> $1"
}

# Says whether this Mac should use Homebrew (Apple silicon with Homebrew installed).
use_homebrew() {
    [ "$(uname -m)" = "arm64" ] && [ -x /opt/homebrew/bin/brew ]
}

if [ ! -f "$REPO_DIR/dev/scripts/export_azure.py" ]; then
    echo "Tango's repo isn't in $REPO_DIR. Run 0-install-tools.sh first."
    exit 1
fi

# Get the newest version of Tango's repo (and of this script's helpers).
git -C "$REPO_DIR" pull --quiet --ff-only || echo "Couldn't update $REPO_DIR. Using it as it is."

# 1. Python and the Azure tool, in ~/tango-export-env
step "Python and the Azure tool (in $ENV_DIR)"
if use_homebrew; then
    eval "$(/opt/homebrew/bin/brew shellenv)"
    brew install azure-cli python
    [ -d "$PY_DIR" ] || python3 -m venv "$PY_DIR"
    "$PY_DIR/bin/pip" install --quiet azure-identity azure-data-tables azure-storage-blob requests
else
    mkdir -p "$ENV_DIR/uv"
    if [ ! -x "$ENV_DIR/uv/uv" ]; then
        # uv: one small program that downloads Python and installs Python libraries.
        if [ "$(uname -m)" = "arm64" ]; then chip="aarch64"; else chip="x86_64"; fi
        curl -fL --progress-bar "https://github.com/astral-sh/uv/releases/latest/download/uv-$chip-apple-darwin.tar.gz" \
            | tar -xz -C "$ENV_DIR/uv" --strip-components 1
    fi
    [ -x "$PY_DIR/bin/python" ] || "$ENV_DIR/uv/uv" venv --quiet --python 3.13 "$PY_DIR"
    # --only-binary: take the newest versions that come ready-made for this Mac. Some
    # libraries (bcrypt, cryptography) stopped making Intel Mac builds, and building
    # them here would need Rust.
    "$ENV_DIR/uv/uv" pip install --quiet --only-binary :all: --python "$PY_DIR/bin/python" \
        azure-cli azure-identity azure-data-tables azure-storage-blob requests
fi
# The export script finds az through PATH.
export PATH="$PY_DIR/bin:$PATH"
az version --output none
echo "Ready."

# 2. Sign in to Azure with a code, unless the saved sign-in still works
step "Signing in to Azure"
# Asking for a token checks the sign-in really works (an old one can be saved but expired).
if az account get-access-token --output none 2> /dev/null; then
    echo "Already signed in as $(az account show --query user.name --output tsv)."
else
    az logout 2> /dev/null || true   # forget an expired sign-in
    # A code to type at microsoft.com/devicelogin, in any browser. (The browser sign-in
    # that opens by itself sometimes arrives incomplete: "AADSTS900144 ... client_id".)
    az login --use-device-code --output none
fi

# 3. The export, into your home folder
step "Exporting"
cd "$HOME"
"$PY_DIR/bin/python" "$REPO_DIR/dev/scripts/export_azure.py"

step "Done. Check the tango-export-<date> folder in your home folder, then install Tango:"
echo "  pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/tango-export-<date>"
