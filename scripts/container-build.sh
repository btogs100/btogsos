#!/usr/bin/env bash
# Run the whole btogsOS build inside a throwaway Debian 13 container.
# Use this on any Linux that is not Debian 13 (Ubuntu, Fedora, Arch…), or on
# Windows inside WSL2 with Docker/Podman. Arguments go straight to build.sh:
#
#   ./scripts/container-build.sh            # full build
#   ./scripts/container-build.sh packages   # one stage
#
# --privileged is required: live-build mounts /proc, /sys and creates device
# files INSIDE the container. It does not partition or write any disk.
# The container always runs as real root (sudo is used for you): debootstrap
# cannot create device files in rootless podman. Run it as your normal user.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="docker.io/library/debian:trixie"

if command -v podman >/dev/null; then ENGINE=podman
elif command -v docker >/dev/null; then ENGINE=docker
else
  echo "ERROR: neither podman nor docker is installed." >&2
  echo "  Debian/Ubuntu: sudo apt install podman   ·   Fedora: sudo dnf install podman" >&2
  exit 1
fi

case "$ROOT" in
  /mnt/[a-z]/*) echo "ERROR: project is on a Windows drive ($ROOT). Copy it to ~/ inside WSL first." >&2; exit 1 ;;
esac
if command -v findmnt >/dev/null; then
  fstype=$(findmnt -n -o FSTYPE -T "$ROOT" || true); opts=$(findmnt -n -o OPTIONS -T "$ROOT" || true)
  case "$fstype" in
    vfat|msdos|exfat|ntfs|ntfs3|fuseblk)
      echo "ERROR: $ROOT is on $fstype, which can't hold Linux permissions or device files." >&2
      echo "  Copy it first: cp -r \"$ROOT\" ~/btogsos && cd ~/btogsos" >&2; exit 1 ;;
  esac
  if [[ ,$opts, == *,noexec,* || ,$opts, == *,nodev,* ]]; then
    echo "ERROR: $ROOT is mounted noexec/nodev (typical for USB drives). Copy it to ~/btogsos first." >&2; exit 1
  fi
fi

# Whose files are these? (also correct when you started this script with sudo)
OWNER_UID=${SUDO_UID:-$(id -u)}
OWNER_GID=${SUDO_GID:-$(id -g)}

SUDO=()
if ((EUID != 0)); then
  if [[ $ENGINE == podman ]]; then
    SUDO=(sudo --preserve-env=BTOGSOS_SIGNING_KEY)   # rootful podman: debootstrap needs real device nodes
  elif ! docker info >/dev/null 2>&1; then
    SUDO=(sudo --preserve-env=BTOGSOS_SIGNING_KEY)
  fi
fi
TTY=(-i)
[[ -t 0 && -t 1 ]] && TTY=(-it)

echo "› Using $ENGINE with $IMAGE (privileged). Project: $ROOT"
"${SUDO[@]}" "$ENGINE" pull "$IMAGE"

# Run as root inside; hand file ownership back to you at the end.
exec "${SUDO[@]}" "$ENGINE" run --rm "${TTY[@]}" --privileged \
  -v "$ROOT":/btogsos -w /btogsos \
  -e HOST_UID="$OWNER_UID" -e HOST_GID="$OWNER_GID" -e BTOGSOS_SIGNING_KEY \
  "$IMAGE" bash -c '
    set -e
    apt-get update -qq && apt-get install -y -qq --no-install-recommends ca-certificates sudo >/dev/null
    rc=0; ./build.sh --yes "$@" || rc=$?
    chown -R "$HOST_UID:$HOST_GID" build out repo keys 2>/dev/null || true
    exit $rc
  ' bash "$@"
