#!/usr/bin/env bash
# Build the btogsOS Arch ISO on any Linux with docker or podman (uses the official
# archlinux image; needs sudo for a privileged container). Output: out-arch/
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
engine=$(command -v podman || command -v docker || true)
[[ -n $engine ]] || { echo "Install podman or docker first." >&2; exit 1; }
SUDO=(); ((EUID == 0)) || SUDO=(sudo --preserve-env=BTOGSOS_SIGNING_KEY)   # keep the signing key
"${SUDO[@]}" "$engine" run --rm --privileged \
  -e SUDO_UID="$(id -u)" -e SUDO_GID="$(id -g)" -e BTOGSOS_SIGNING_KEY \
  -v "$ROOT:/src" -w /src docker.io/library/archlinux:latest \
  bash /src/arch/build.sh --out /src/out-arch
echo "ISO: $ROOT/out-arch/btogsos-arch-x86_64.iso"
