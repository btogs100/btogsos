#!/bin/sh
# Turn on btogsOS updates on a system installed from an older ISO (0.1.11 and earlier).
# Usage:  curl -fsSL https://btogs100.github.io/btogsos/apt/enable-updates.sh | sudo sh
# It installs the btogsOS key package, which adds the btogsOS APT source, then updates
# the package lists. Your files, apps and settings are not touched.
set -eu
BASE="https://btogs100.github.io/btogsos/apt"
[ "$(id -u)" -eq 0 ] || { echo "Run it with sudo:  curl -fsSL $BASE/enable-updates.sh | sudo sh" >&2; exit 1; }
grep -q '^ID=debian' /etc/os-release || { echo "This is for the Debian (KDE) edition of btogsOS." >&2; exit 1; }
command -v curl >/dev/null || apt-get install -y curl
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
echo "› Downloading the btogsOS key package…"
curl -fsSL -o "$tmp/btogsos-archive-keyring.deb" "$BASE/btogsos-archive-keyring.deb"
echo "› Installing it (adds the btogsOS update source)…"
apt-get install -y "$tmp/btogsos-archive-keyring.deb"
/usr/lib/btogsos/btogsos-repo-enable
apt-get update
echo
echo "Done. Install the update now with:   sudo apt full-upgrade"
echo "(or open Discover → Updates). From now on btogsOS updates arrive with Debian's."
