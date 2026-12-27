#!/bin/bash
# Gets a Mac ready for Tango's other scripts. Run it first, in Terminal:
#   bash -c "$(curl -fsSL https://raw.githubusercontent.com/rooibosworks/tango/main/mac/0-install-tools.sh)"
#
# It installs:
#   - Apple's command-line tools (they include git)
#   - PowerShell (pwsh), which the other scripts run in
#   - Tango's setup files in ~/.tango/setup
#
# Where PowerShell comes from:
#   - an Apple silicon Mac with Homebrew: Homebrew (brew install powershell)
#   - an Intel Mac, or a Mac without Homebrew: Microsoft's own installer from GitHub
#     (Homebrew has no ready-made Intel versions any more, so it would build from source)
#
# Safe to run again: it skips what is already there and updates ~/.tango/setup.

set -euo pipefail

REPO_URL="https://github.com/rooibosworks/tango.git"
SETUP_DIR="$HOME/.tango/setup"

# Prints a step heading, so it's easy to see how far the script got.
step() {
    echo ""
    echo "==> $1"
}

# Says whether this Mac should use Homebrew (Apple silicon with Homebrew installed).
use_homebrew() {
    [ "$(uname -m)" = "arm64" ] && [ -x /opt/homebrew/bin/brew ]
}

# 1. This Mac
step "Checking this Mac"
if [ "$(uname -s)" != "Darwin" ]; then
    echo "This script is for macOS."
    exit 1
fi
echo "Chip: $(uname -m) (x86_64 = Intel, arm64 = Apple silicon)"
if use_homebrew; then
    echo "Using Homebrew."
    eval "$(/opt/homebrew/bin/brew shellenv)"
else
    echo "Using the makers' own downloads (no Homebrew)."
fi

# 2. Apple's command-line tools (git comes with them)
step "Apple's command-line tools (git)"
if xcode-select -p > /dev/null 2>&1; then
    echo "Already installed."
else
    # This opens a window from Apple: click Install, then wait here.
    xcode-select --install || true
    echo "Click Install in the window that opened. Waiting for it to finish..."
    until xcode-select -p > /dev/null 2>&1; do
        sleep 10
    done
    echo "Installed."
fi
git --version

# 3. PowerShell
step "PowerShell (pwsh)"
if command -v pwsh > /dev/null 2>&1; then
    echo "Already installed: $(pwsh --version)"
elif use_homebrew; then
    brew install powershell
else
    # Microsoft's installer for this chip, from PowerShell's newest release on GitHub.
    if [ "$(uname -m)" = "arm64" ]; then chip="arm64"; else chip="x64"; fi
    release="$(curl -fsSL https://api.github.com/repos/PowerShell/PowerShell/releases/latest)"
    # The address of the file named like powershell-7.5.4-osx-x64.pkg (not the -lts- copy).
    url="$(echo "$release" | grep -oE "https://[^\"]*/powershell-[0-9][^\"/]*-osx-$chip\.pkg" | head -n 1)"
    if [ -z "$url" ]; then
        echo "Couldn't find PowerShell's installer on GitHub. Ask Claude, with this message."
        exit 1
    fi
    echo "Downloading $url"
    pkg="$(mktemp -d)/powershell.pkg"
    curl -fL --progress-bar -o "$pkg" "$url"
    echo "Installing (your Mac password is asked; nothing shows while you type it)..."
    sudo installer -pkg "$pkg" -target /
    rm -f "$pkg"
fi
# The installer puts pwsh in /usr/local/bin; make sure this window finds it.
export PATH="/usr/local/bin:$PATH"
pwsh --version

# 4. The installed copy of the setup files. Nothing on this Mac needs a cloned folder after this.
step "The setup files in $SETUP_DIR"
DOWNLOAD="$HOME/.tango/download"
mkdir -p "$HOME/.tango"
rm -rf "$DOWNLOAD" "$SETUP_DIR.new"
git clone --quiet --depth 1 "$REPO_URL" "$DOWNLOAD"
mkdir -p "$SETUP_DIR.new/dev"
mv "$DOWNLOAD/mac" "$DOWNLOAD/terraform" "$SETUP_DIR.new/"
mv "$DOWNLOAD/dev/scripts" "$SETUP_DIR.new/dev/"
git -C "$DOWNLOAD" rev-parse HEAD > "$SETUP_DIR.new/VERSION"
rm -rf "$DOWNLOAD" "$SETUP_DIR"
mv "$SETUP_DIR.new" "$SETUP_DIR"
echo "Downloaded."

step "Done. Next steps (mac/README.md):"
echo "  1. Export from Azure:   bash ~/.tango/setup/mac/export-from-azure.sh"
echo "  2. Prepare the Mac:     pwsh ~/.tango/setup/mac/1-prepare-mac.ps1"
echo "  3. Install Tango:       pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/tango-export-<date>"
