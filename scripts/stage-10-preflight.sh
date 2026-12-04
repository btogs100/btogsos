# shellcheck shell=bash
# Stage: preflight — read-only checks of the build host.

# The build needs a normal Linux filesystem mounted with exec and dev:
# FAT/exFAT/NTFS can't store permissions or device files, and USB sticks are
# usually mounted noexec/nodev. Shared with scripts/container-build.sh.
btos_check_filesystem() {
  local dir=$1 fstype opts
  command -v findmnt >/dev/null || return 0
  fstype=$(findmnt -n -o FSTYPE -T "$dir" 2>/dev/null || true)
  opts=$(findmnt -n -o OPTIONS -T "$dir" 2>/dev/null || true)
  case "$fstype" in
    vfat|msdos|exfat|ntfs|ntfs3|fuseblk|9p|drvfs)
      die "The project is on a $fstype filesystem ($dir), which can't hold Linux permissions or device files." \
          "Copy it to your home folder: cp -r \"$dir\" ~/btogsos && cd ~/btogsos" ;;
  esac
  if [[ ,$opts, == *,noexec,* || ,$opts, == *,nodev,* ]]; then
    die "The filesystem at $dir is mounted with noexec/nodev (typical for USB drives)." \
        "Copy the project to your home folder (cp -r \"$dir\" ~/btogsos), or remount: sudo mount -o remount,exec,dev,suid \"$(findmnt -n -o TARGET -T "$dir")\""
  fi
  ok "Filesystem ${fstype:-?} is usable"
}

stage_preflight() {
  stage "Preflight"

  ((BASH_VERSINFO[0] >= 5)) || die "Bash 5 or newer is required (found $BASH_VERSION)."

  # Debian 13 host (directly, in a container, VM, or WSL2).
  local id="" codename=""
  if [[ -r /etc/os-release ]]; then
    id=$(. /etc/os-release; echo "${ID:-}")
    codename=$(. /etc/os-release; echo "${VERSION_CODENAME:-}")
  fi
  if [[ $id != debian || $codename != "$DEBIAN_SUITE" ]]; then
    die "Build host is '${id:-unknown} ${codename:-?}', but btogsOS must be built on Debian ${DEBIAN_SUITE}." \
        "Use a Debian 13 container: ./scripts/container-build.sh (see README → Quick start)."
  fi
  ok "Host is Debian ${DEBIAN_SUITE}"

  local arch; arch=$(dpkg --print-architecture)
  [[ $arch == "$ARCH" ]] || die "Host architecture is $arch; this build targets $ARCH."

  # WSL: WSL1 cannot run debootstrap/chroot properly; the Windows drive is unusable.
  if grep -qi microsoft /proc/version 2>/dev/null; then
    if ! grep -qi 'WSL2\|microsoft-standard' /proc/version; then
      die "This looks like WSL1. live-build needs WSL2." "In PowerShell: wsl --set-version Debian 2"
    fi
    case "$BTOS_ROOT" in
      /mnt/[a-z]/*) die "The project is on a Windows drive ($BTOS_ROOT)." \
          "Copy it into the Linux filesystem first, e.g.: cp -r \"$BTOS_ROOT\" ~/btogsos && cd ~/btogsos" ;;
    esac
    ok "Running in WSL2 on the Linux filesystem"
  fi

  [[ $BTOS_ROOT != *" "* ]] || die "The project path contains a space: '$BTOS_ROOT'." \
    "live-build breaks on paths with spaces. Move the folder to e.g. ~/btogsos."
  if [[ $BTOS_ROOT =~ [^A-Za-z0-9._/+-] ]]; then
    warn "The project path has unusual characters ('$BTOS_ROOT'). If live-build fails, move it to e.g. ~/btogsos."
  fi
  btos_check_filesystem "$BTOS_ROOT"

  # Privileges.
  if ((EUID != 0)); then
    command -v sudo >/dev/null || die "Not root and sudo is not installed." "Run as root, or: su -c 'apt install sudo'"
    log "Some stages need root; sudo may ask for your password."
    sudo -v || die "sudo failed."
  fi

  # Disk space.
  local free_gb
  free_gb=$(df -P --block-size=1G "$BTOS_ROOT" | awk 'NR==2 {print $4}')
  if ((free_gb < MIN_FREE_GB)); then
    die "Only ${free_gb} GB free at $BTOS_ROOT; need at least ${MIN_FREE_GB} GB." \
        "Free space or move the project to a bigger disk."
  fi
  ok "${free_gb} GB free"

  # RAM (informational).
  local mem_gb; mem_gb=$(awk '/MemTotal/ {printf "%d", $2/1048576}' /proc/meminfo)
  ((mem_gb >= 4)) || warn "Only ${mem_gb} GB RAM; the squashfs step may be slow."

  # Network.
  local host=${MIRROR#*://}; host=${host%%/*}
  getent hosts "$host" >/dev/null || die "Cannot resolve $host (the Debian mirror)." "Check your network/DNS."
  ok "Mirror $host reachable by DNS"

  # Container privilege hint (live-build needs mount + mknod).
  if [[ -f /.dockerenv || -f /run/.containerenv ]]; then
    local capeff; capeff=$(awk '/^CapEff/ {print $2}' /proc/self/status)
    if (( (16#${capeff:-0} >> 21) & 1 )); then   # bit 21 = CAP_SYS_ADMIN
      ok "Container is privileged"
    else
      warn "Container lacks CAP_SYS_ADMIN; the ISO stage will fail. Start it with --privileged (container-build.sh does)."
    fi
  fi
}
