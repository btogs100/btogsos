# shellcheck shell=bash
# Stage: deps — install the build tools (apt only, nothing else on the host changes).

BTOS_BUILD_DEPS=(
  # packaging
  build-essential dpkg-dev debhelper fakeroot lintian
  # asset + theme generation (python3 stdlib only, rsvg for PNGs)
  python3 librsvg2-bin fonts-dejavu-core grub-common papirus-icon-theme
  # ISO + its boot setup (scripts/isoboot.sh)
  live-build debootstrap squashfs-tools xorriso mtools dosfstools sbsigntool isolinux syslinux-common
  # repo
  reprepro gnupg
  # misc
  git ca-certificates curl zstd zip file debian-archive-keyring
)

# Only for ./build.sh boottest (booting the ISO in a VM); not installed otherwise.
# shellcheck disable=SC2034  # used by build.sh (boottest)
BTOS_TEST_DEPS=(qemu-system-x86 ovmf python3-pil xorriso mtools sbsigntool)

_missing_pkgs() {  # names... -> the ones not installed
  local p
  for p in "$@"; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q "install ok installed" || echo "$p"
  done
}

# Called at the start of every command that needs build tools: installs whatever is
# missing (e.g. tools added in a newer btogsOS version), so running a single step like
# "./build.sh iso" never fails for lack of a tool. Does nothing when all are present.
ensure_deps() { ensure_pkgs "${BTOS_BUILD_DEPS[@]}" "$@"; }

# Install just these packages if missing (boottest uses this: it needs no build tools).
ensure_pkgs() {
  local missing
  mapfile -t missing < <(_missing_pkgs "$@")
  ((${#missing[@]})) || return 0
  log "Installing missing build tools: ${missing[*]}"
  export DEBIAN_FRONTEND=noninteractive
  as_root apt-get update || die "apt-get update failed." "Check /etc/apt/sources.list(.d) and your network."
  as_root apt-get install -y --no-install-recommends "${missing[@]}" \
    || die "Could not install: ${missing[*]}" "Look for the first 'E:' line above."
  ok "Build tools installed"
}

stage_deps() {
  stage "Build dependencies"
  log "Installing: ${BTOS_BUILD_DEPS[*]}"
  export DEBIAN_FRONTEND=noninteractive
  as_root apt-get update || die "apt-get update failed." "Check /etc/apt/sources.list(.d) and your network."
  as_root apt-get install -y --no-install-recommends "${BTOS_BUILD_DEPS[@]}" \
    || die "Could not install build dependencies." "Look for the first 'E:' line above."
  local lbv; lbv=$(dpkg-query -W -f='${Version}' live-build)
  ok "Build tools installed (live-build $lbv)"
}
