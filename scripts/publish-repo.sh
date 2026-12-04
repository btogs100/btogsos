#!/usr/bin/env bash
# Copy repo/ (minus reprepro's private conf/ and db/) into a GitHub Pages
# checkout and commit it. You push yourself; this never pushes.
#
#   ./scripts/publish-repo.sh ~/src/btogsos-repo     # a clone of <you>/btogsos-repo
#
# One-time setup is in docs/UPDATING.md.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST=${1:-}

[[ -n $DEST ]] || { echo "Usage: $0 <path to your btogsos-repo git checkout>" >&2; exit 1; }
[[ -d $DEST/.git ]] || { echo "ERROR: $DEST is not a git checkout." >&2; exit 1; }
compgen -G "$ROOT/repo/dists/*/InRelease" >/dev/null \
  || { echo "ERROR: repo/ has no signed InRelease yet. Run ./build.sh repo first." >&2; exit 1; }
[[ -e $DEST/conf || -e $DEST/db ]] && { echo "ERROR: $DEST contains conf/ or db/ — refusing (wrong folder?)." >&2; exit 1; }

command -v rsync >/dev/null || { echo "ERROR: rsync missing (sudo apt install rsync)." >&2; exit 1; }
rsync -a --delete --exclude .git --exclude conf/ --exclude db/ --exclude README.md "$ROOT/repo/" "$DEST/"

cd "$DEST"
git add -A
if git diff --cached --quiet; then
  echo "Nothing changed."
else
  git commit -q -m "btogsOS repo update $(date -u +%Y-%m-%dT%H:%MZ)"
  echo "Committed. Review with 'git -C $DEST show --stat', then: git -C $DEST push"
fi
