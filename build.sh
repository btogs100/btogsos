#!/usr/bin/env bash
#  ____  _    ___  ____
# | __ )| |_ / _ \/ ___|   btogsOS build
# |  _ \| __| | | \___ \   "A Debian system, cut to fit."
# | |_) | |_| |_| |___) |
# |____/ \__|\___/|____/   Single entry point: ./build.sh [command]
#
# Safe by design: this script never partitions, formats, flashes or touches
# firmware. It only writes inside this project folder (build/, out/, repo/,
# keys/) and installs build tools with apt.

BTOS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BTOS_BUILD="$BTOS_ROOT/build"
BTOS_OUT="$BTOS_ROOT/out"
export BTOS_ROOT BTOS_BUILD BTOS_OUT

# shellcheck source=scripts/lib.sh
source "$BTOS_ROOT/scripts/lib.sh"
btos_setup_errexit
btos_load_config

# shellcheck source=scripts/isoboot.sh
source "$BTOS_ROOT/scripts/isoboot.sh"
for f in "$BTOS_ROOT"/scripts/stage-*.sh; do
  # shellcheck source=/dev/null
  source "$f"
done

usage() {
  cat <<EOF
${C_OR}${C_BOLD}btogsOS ${BTOS_VERSION}${C_RST} build system

Usage: ./build.sh [command] [options]

Commands (default: all)
  all        preflight → deps → check → packages → repo → iso → verify
  preflight  check host OS, disk space, privileges (changes nothing)
  deps       install build tools with apt (needs sudo; every other step also installs
             any that are missing, so you rarely need this on its own)
  check      verify every package name exists in Debian ${DEBIAN_SUITE}, estimate size
  packages   build the btogsos-*.deb packages into build/debs/
  repo       add the .debs to the signed APT repo in repo/
  iso        run live-build and write out/btogsos-${BTOS_VERSION}-${ARCH}.iso
  verify     inspect the finished ISO and print test commands
  boottest   boot the ISO in QEMU 4 ways (BIOS/UEFI+Secure Boot, DVD/USB), save screenshots
  bootfix    redo the boot setup of the last ISO (needs build/live from that build)
  clean      remove build/ (keeps out/, repo/, keys/)
  help       show this help

Options
  -y, --yes        don't ask for confirmation
  --skip-check     skip the package-name check (not recommended)

Logs go to build/logs/ (build/logs/latest.log is the newest).
EOF
}

main() {
  local cmd="all"
  BTOS_YES=0; BTOS_SKIP_CHECK=0
  while (($#)); do
    case "$1" in
      -y|--yes) BTOS_YES=1 ;;
      --skip-check) BTOS_SKIP_CHECK=1 ;;
      -h|--help|help) usage; exit 0 ;;
      all|preflight|deps|check|packages|repo|iso|verify|boottest|bootfix|clean) cmd=$1 ;;
      *) usage; die "Unknown argument: $1" ;;
    esac
    shift
  done
  export BTOS_YES BTOS_SKIP_CHECK

  mkdir -p "$BTOS_BUILD" "$BTOS_OUT"
  btos_start_log
  log "${C_OR}${C_BOLD}btogsOS ${BTOS_VERSION}${C_RST} · ${DEBIAN_SUITE}/${ARCH} · command: ${cmd}"
  local t0=$SECONDS

  case "$cmd" in
    all)
      stage_preflight
      stage_deps
      ((BTOS_SKIP_CHECK)) || stage_check
      stage_packages
      stage_repo
      stage_iso
      stage_verify
      ;;
    preflight) stage_preflight ;;
    deps)      stage_preflight; stage_deps ;;
    check)     ensure_deps; stage_check ;;
    packages)  ensure_deps; stage_packages ;;
    repo)      ensure_deps; stage_repo ;;
    iso)       stage_preflight; ensure_deps; stage_iso ;;
    verify)    ensure_deps; stage_verify ;;
    boottest)  ensure_pkgs "${BTOS_TEST_DEPS[@]}"
               boot_test "$BTOS_OUT/${BTOS_ID}-${BTOS_VERSION}-${ARCH}.iso" "$BTOS_OUT/boot-test" ;;
    bootfix)   [[ -d $BTOS_BUILD/live/chroot ]] || die "No build/live/chroot: run ./build.sh iso instead."
               ensure_deps
               local brand; brand=$(mktemp -d -p "$BTOS_BUILD")
               dpkg-deb -x "$(compgen -G "$BTOS_BUILD/debs/btogsos-branding_*.deb" | head -n1)" "$brand"
               iso_setup_boot "$BTOS_OUT/${BTOS_ID}-${BTOS_VERSION}-${ARCH}.iso" "$BTOS_BUILD/live/chroot" \
                 "$brand/usr/share/grub/themes/btogsos"
               rm -rf "$brand"
               sb_check_iso "$BTOS_OUT/${BTOS_ID}-${BTOS_VERSION}-${ARCH}.iso"
               (cd "$BTOS_OUT" && sha256sum "${BTOS_ID}-${BTOS_VERSION}-${ARCH}.iso" >"${BTOS_ID}-${BTOS_VERSION}-${ARCH}.iso.sha256") ;;
    clean)     stage_clean ;;
  esac

  ok "Done in $(((SECONDS - t0) / 60)) min $(((SECONDS - t0) % 60)) s. Log: ${BTOS_LOG#"$BTOS_ROOT"/}"
}

main "$@"
