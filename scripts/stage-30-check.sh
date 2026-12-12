# shellcheck shell=bash
# Stage: check — prove that every package we name exists in Debian ${DEBIAN_SUITE},
# then estimate the installed size from a real dependency resolution.
#
# Uses a private APT state in build/apt/ (its own sources, lists and an EMPTY
# dpkg status), so it never touches the host's APT configuration and always
# sees exactly the archive areas the ISO will use.

btos_private_apt() {
  BTOS_APT="$BTOS_BUILD/apt"
  mkdir -p "$BTOS_APT"/{lists/partial,cache/archives/partial,etc}
  : >"$BTOS_APT/status"
  local key=/usr/share/keyrings/debian-archive-keyring.gpg
  [[ -r $key ]] || die "Missing $key." "sudo apt install debian-archive-keyring"
  cat >"$BTOS_APT/etc/sources.list" <<EOF
deb [signed-by=$key] $MIRROR $DEBIAN_SUITE $ARCHIVE_AREAS
deb [signed-by=$key] $MIRROR $DEBIAN_SUITE-updates $ARCHIVE_AREAS
deb [signed-by=$key] $SECURITY_MIRROR $DEBIAN_SUITE-security $ARCHIVE_AREAS
EOF
  BTOS_APT_OPTS=(
    -o "Dir::Etc::sourcelist=$BTOS_APT/etc/sources.list" -o "Dir::Etc::sourceparts=-"
    -o "Dir::Etc::preferences=/dev/null" -o "Dir::Etc::preferencesparts=-"
    -o "Dir::State::Lists=$BTOS_APT/lists" -o "Dir::State::status=$BTOS_APT/status"
    -o "Dir::Cache=$BTOS_APT/cache" -o "Debug::NoLocking=1" -o "APT::Sandbox::User=$(id -un)"
    -o "APT::Architecture=$ARCH" -o "APT::Architectures::=$ARCH"
    -o "APT::Install-Recommends=false" -o "Acquire::Languages=none" -o "Acquire::GzipIndexes=false"
  )
  log "Refreshing private package index for $DEBIAN_SUITE ($ARCHIVE_AREAS)…"
  apt-get "${BTOS_APT_OPTS[@]}" -qq update || die "Could not download the $DEBIAN_SUITE package index." "Check network access to $MIRROR."
}

btos_all_listed_packages() {
  read_list "$BTOS_ROOT"/config/packages/{desktop,apps,system,live}.list
  # Runtime deps declared directly in our own debian/control files
  # (btogsos-* themselves and ${substvars} are skipped).
  python3 - "$BTOS_ROOT"/packages/*/debian/control <<'PY'
import re, sys
ours = set()   # packages we build ourselves (e.g. the transitional btogs-blocks depends on btogs-games)
for path in sys.argv[1:]:
    ours |= set(re.findall(r"^Package:\s*(\S+)", open(path, encoding="utf-8").read(), re.M))
for path in sys.argv[1:]:
    text = re.sub(r"\n[ \t]+", " ", open(path, encoding="utf-8").read())
    for m in re.finditer(r"^(?:Depends|Recommends|Pre-Depends):(.*)$", text, re.M):
        if "Build-" in text[max(0, m.start() - 6):m.start()]:
            continue
        for alt in m.group(1).split(","):
            for name in alt.split("|"):
                name = re.sub(r"\(.*?\)|\[.*?\]", "", name).strip()
                if name and not name.startswith(("${", "btogsos-")) and "@" not in name and name not in ours:
                    print(name)
PY
}

stage_check() {
  stage "Check package names against Debian ${DEBIAN_SUITE}"
  need_cmd apt-get
  btos_private_apt

  mapfile -t pkgs < <(btos_all_listed_packages | sort -u)
  log "Checking ${#pkgs[@]} package names…"

  local report="$BTOS_BUILD/package-check.txt"
  apt-cache "${BTOS_APT_OPTS[@]}" policy "${pkgs[@]}" 2>/dev/null | awk '
    /^[^ ].*:$/ { name=$0; sub(":$","",name); next }
    /^  Candidate:/ { print name, $2 }' >"$report"

  local missing=() p cand
  for p in "${pkgs[@]}"; do
    cand=$(awk -v n="$p" '$1==n {print $2}' "$report")
    if [[ -z $cand || $cand == "(none)" ]]; then missing+=("$p"); fi
  done
  if ((${#missing[@]})); then
    printf '  %s✖ not installable in %s:%s %s\n' "$C_RED" "$DEBIAN_SUITE" "$C_RST" "${missing[*]}" >&2
    die "${#missing[@]} package name(s) do not exist (or are virtual) in Debian ${DEBIAN_SUITE}." \
        "Fix them in config/packages/*.list. Search with: apt-cache ${BTOS_APT_OPTS[*]:0:2} search <word>  (or paste this error to me)"
  fi
  ok "All ${#pkgs[@]} names resolve (versions in ${report#"$BTOS_ROOT"/})"
  btos_estimate_size
}

# Resolve the full dependency closure on an empty system and add up Installed-Size.
btos_estimate_size() {
  local base=() lists
  # Everything debootstrap installs: Priority required + important.
  mapfile -t base < <(cat "$BTOS_APT"/lists/*_Packages 2>/dev/null | awk '
    /^Package:/ {p=$2} /^Priority: (required|important)$/ {print p}' | sort -u)
  mapfile -t lists < <(read_list "$BTOS_ROOT"/config/packages/{desktop,apps,system}.list; echo keyd; echo linux-image-amd64)

  local sim="$BTOS_BUILD/size-simulation.txt"
  apt-get "${BTOS_APT_OPTS[@]}" -s install "${base[@]}" "${lists[@]}" >"$sim" 2>&1 || {
    warn "Dependency simulation failed (see ${sim#"$BTOS_ROOT"/}); skipping size estimate."; return 0; }
  mapfile -t inst < <(awk '/^Inst / {print $2}' "$sim")

  apt-cache "${BTOS_APT_OPTS[@]}" show --no-all-versions "${inst[@]}" 2>/dev/null | awk '
    /^Package:/ {p=$2} /^Installed-Size:/ {print $2, p}' | sort -rn >"$BTOS_BUILD/size-by-package.txt"

  local total_kb; total_kb=$(awk '{s+=$1} END {print s+0}' "$BTOS_BUILD/size-by-package.txt")
  local gb; gb=$(awk -v k="$total_kb" 'BEGIN {printf "%.1f", k/1048576}')
  ok "Estimated installed system: ${#inst[@]} packages, ~${gb} GB of package contents"
  log "  + ~0.4–0.8 GB for initramfs, locales, apt cache and logs → target 6–8 GB: $( \
      awk -v k="$total_kb" 'BEGIN {print (k/1048576 < 6.5) ? "OK" : "OVER, see build/size-by-package.txt"}')"
  log "  Largest packages:"
  head -n 12 "$BTOS_BUILD/size-by-package.txt" | awk '{printf "    %7.1f MB  %s\n", $1/1024, $2}' >&2
}
