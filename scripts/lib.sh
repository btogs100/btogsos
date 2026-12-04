# shellcheck shell=bash
# btogsOS build library: logging, error handling, guarded helpers.
# Sourced by build.sh and every scripts/*.sh file. Never run directly.

# ── Colours (only on a terminal) ─────────────────────────────────────────
if [[ -t 2 ]]; then
  C_RST=$'\e[0m'; C_DIM=$'\e[2m'; C_BOLD=$'\e[1m'
  C_OR=$'\e[38;5;208m'; C_RED=$'\e[31m'; C_GRN=$'\e[32m'; C_YEL=$'\e[33m'
else
  C_RST=""; C_DIM=""; C_BOLD=""; C_OR=""; C_RED=""; C_GRN=""; C_YEL=""
fi

ts()    { date +%H:%M:%S; }
log()   { printf '%s %s\n' "${C_DIM}$(ts)${C_RST}" "$*" >&2; }
ok()    { printf '%s %s✔%s %s\n' "${C_DIM}$(ts)${C_RST}" "$C_GRN" "$C_RST" "$*" >&2; }
warn()  { printf '%s %s⚠ WARNING:%s %s\n' "${C_DIM}$(ts)${C_RST}" "$C_YEL" "$C_RST" "$*" >&2; }
stage() {
  printf '\n%s━━ %s %s━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━%s\n' "$C_OR$C_BOLD" "$*" "$C_RST$C_OR" "$C_RST" >&2
  BTOS_CURRENT_STAGE="$*"
}

# die "what went wrong" ["how to fix it"]
die() {
  printf '\n%s✖ ERROR%s %s\n' "$C_RED$C_BOLD" "$C_RST" "$1" >&2
  [[ -n ${2:-} ]] && printf '  %s→ %s%s\n' "$C_YEL" "$2" "$C_RST" >&2
  [[ -n ${BTOS_LOG:-} ]] && printf '  Full log: %s\n' "$BTOS_LOG" >&2
  exit 1
}

# Unexpected failures land here (set -E makes the trap fire inside functions).
_btos_on_err() {
  local rc=$? line=${BASH_LINENO[0]} src=${BASH_SOURCE[1]:-?} cmd=${BASH_COMMAND}
  trap - ERR
  printf '\n%s✖ FAILED%s in stage "%s"\n' "$C_RED$C_BOLD" "$C_RST" "${BTOS_CURRENT_STAGE:-startup}" >&2
  printf '  command : %s\n  at      : %s:%s\n  exit    : %s\n' "$cmd" "${src#"$BTOS_ROOT"/}" "$line" "$rc" >&2
  [[ -n ${BTOS_LOG:-} ]] && printf '  log     : %s\n' "$BTOS_LOG" >&2
  printf '  Paste the last ~40 lines of the log when asking for help.\n' >&2
  exit "$rc"
}

btos_setup_errexit() {
  set -Eeuo pipefail
  trap _btos_on_err ERR
}

# Start logging everything (stdout+stderr) to build/logs/<timestamp>.log.
btos_start_log() {
  mkdir -p "$BTOS_BUILD/logs"
  BTOS_LOG="$BTOS_BUILD/logs/build-$(date +%Y%m%d-%H%M%S).log"
  : >"$BTOS_LOG"
  ln -sfn "$(basename "$BTOS_LOG")" "$BTOS_BUILD/logs/latest.log"
  exec > >(tee -a "$BTOS_LOG") 2>&1
  export BTOS_LOG
  log "Logging to ${BTOS_LOG#"$BTOS_ROOT"/}"
}

# Run a command as root (directly if we are root, else via sudo).
as_root() {
  if ((EUID == 0)); then "$@"; else sudo --preserve-env=DEBIAN_FRONTEND "$@"; fi
}

# Remove a path, but only if it is inside the build directory. This is the
# only way scripts delete anything, so a bad variable can never wipe $HOME.
safe_rm() {
  local p
  for p in "$@"; do
    [[ -e $p || -L $p ]] || continue
    p=$(realpath -m -- "$p")
    case "$p" in
      "$BTOS_BUILD"/?*) as_root rm -rf --one-file-system -- "$p" ;;
      *) die "Refusing to delete '$p': it is outside $BTOS_BUILD" ;;
    esac
  done
}

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "Required command '$1' not found." "${2:-Run: ./build.sh deps}"
}

# Package lists: one name per line, '#' comments, blank lines ignored.
read_list() {
  local f
  for f in "$@"; do
    [[ -f $f ]] || die "Package list missing: $f"
    sed -e 's/#.*//' -e 's/[[:space:]]//g' -e '/^$/d' "$f"
  done
}

# Replace @KEY@ placeholders in a file using values from build.conf.
render_template() {
  local f=$1 k
  for k in BTOS_NAME BTOS_SHORT BTOS_ID BTOS_VERSION BTOS_CODENAME BTOS_TAGLINE \
           BTOS_HOME_URL BTOS_SUPPORT_URL BTOS_MAINTAINER DEBIAN_SUITE ARCH MIRROR \
           SECURITY_MIRROR ARCHIVE_AREAS LIVE_USER LIVE_HOSTNAME LIVE_LOCALE \
           LIVE_KEYBOARD LIVE_TIMEZONE SQUASHFS_COMPRESSION REPO_URL REPO_SUITE FOLDER_COLOR \
           REPO_COMPONENT; do
    local v=${!k-}
    v=${v//\\/\\\\}; v=${v//&/\\&}; v=${v//|/\\|}
    sed -i "s|@${k}@|${v}|g" "$f"
  done
}

btos_load_config() {
  # shellcheck source=../config/build.conf
  source "$BTOS_ROOT/config/build.conf"
  [[ -f $BTOS_ROOT/config/local.conf ]] && source "$BTOS_ROOT/config/local.conf"
  export BTOS_NAME BTOS_SHORT BTOS_ID BTOS_VERSION BTOS_CODENAME BTOS_TAGLINE \
         BTOS_HOME_URL BTOS_SUPPORT_URL BTOS_MAINTAINER DEBIAN_SUITE ARCH MIRROR \
         SECURITY_MIRROR ARCHIVE_AREAS FOLDER_COLOR REPO_URL REPO_SUITE REPO_COMPONENT
}
