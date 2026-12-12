# shellcheck shell=bash
# Stage: packages — build every btogsos-* .deb with dpkg-buildpackage.

# Build order matters only for humans reading the log; all are Architecture: all.
BTOS_PACKAGES=(
  btogsos-archive-keyring
  btogsos-branding
  btogsos-theme
  btogsos-settings
  btogsos-dock
  btogsos-chromebook
  btogsos-desktop
  btogsos-live
  btogs-cleaner      # optional apps: on the ISO, removable in the installer
  btogs-games
  btogs-papers
)

stage_packages() {
  stage "Build btogsos-* packages"
  need_cmd dpkg-buildpackage
  need_cmd python3
  need_cmd rsvg-convert

  # A monotonically increasing Debian version, so the APT repo never sees two
  # different files with the same version: 0.1.2+20261201121530
  BTOS_PKG_VERSION="${BTOS_VERSION}+$(date -u +%Y%m%d%H%M%S)"
  export BTOS_PKG_VERSION
  log "Package version: $BTOS_PKG_VERSION"

  local src="$BTOS_BUILD/pkgsrc" out="$BTOS_BUILD/debs"
  safe_rm "$src" "$out"
  mkdir -p "$src" "$out"

  btos_ensure_signing_key        # the keyring package ships the public key
  btos_fetch_ucm                 # vendor files for btogsos-chromebook
  btos_fetch_papers              # btogs Papers source for btogs-papers

  local p
  for p in "${BTOS_PACKAGES[@]}"; do
    btos_build_one "$p" "$src" "$out"
  done

  ok "Built ${#BTOS_PACKAGES[@]} packages → ${out#"$BTOS_ROOT"/}"
  ls -1sh "$out" >&2
}

btos_build_one() {
  local p=$1 src=$2 out=$3 d="$2/$1" plog="$BTOS_BUILD/logs/pkg-$1.log"
  log "Building $p…"
  [[ -d $BTOS_ROOT/packages/$p/debian ]] || die "packages/$p/debian is missing."

  cp -a "$BTOS_ROOT/packages/$p" "$d"
  # Shared inputs every package may use at build time (never installed as-is).
  cp -a "$BTOS_ROOT/src" "$d/_src"
  cp -a "$BTOS_ROOT/assets" "$d/_assets"
  cp -a "$BTOS_ROOT/config" "$d/_config"
  cp -a "$BTOS_ROOT/docs" "$d/_docs"
  cp -a "$BTOS_ROOT/keys/btogsos-archive-keyring.gpg" "$d/_config/"
  [[ $p == btogsos-chromebook && -d $BTOS_BUILD/vendor/ucm ]] && cp -a "$BTOS_BUILD/vendor/ucm" "$d/_vendor_ucm"
  [[ $p == btogs-papers ]] && cp -a "$BTOS_BUILD/vendor/btogs-papers" "$d/_vendor_papers"

  cat >"$d/debian/changelog" <<EOF
$p ($BTOS_PKG_VERSION) $DEBIAN_SUITE; urgency=medium

  * btogsOS $BTOS_VERSION automated build.

 -- $BTOS_MAINTAINER  $(date -R)
EOF

  # Fill @PLACEHOLDERS@ (version, names, URLs) in every text file.
  local f
  while IFS= read -r -d '' f; do
    render_template "$f"
    sed -i "s|@BTOS_PKG_VERSION@|$BTOS_PKG_VERSION|g" "$f"
  done < <(grep -rlIZ '@[A-Z_]*@' "$d" || true)

  (cd "$d" && dpkg-checkbuilddeps) >"$plog" 2>&1 \
    || { cat "$plog" >&2; die "Build dependencies for $p are missing." "Run: ./build.sh deps"; }

  if ! (cd "$d" && dpkg-buildpackage -us -uc -b --no-sign) >>"$plog" 2>&1; then
    tail -n 40 "$plog" >&2
    die "dpkg-buildpackage failed for $p." "Full package log: ${plog#"$BTOS_ROOT"/}"
  fi
  # every binary package this source builds (btogs-games also builds the transitional btogs-blocks)
  local built=()
  mapfile -t built < <(sed -n 's/^Package: *//p' "$d/debian/control")
  local b
  for b in "${built[@]}"; do
    mv "$src"/"${b}"_*.deb "$out"/
  done
  if command -v lintian >/dev/null; then
    for b in "${built[@]}"; do
      lintian --no-tag-display-limit --suppress-tags-from-file "$BTOS_ROOT/scripts/lintian-suppress" \
        "$out"/"${b}"_*.deb >>"$plog" 2>&1 || warn "lintian has remarks for $b (see ${plog#"$BTOS_ROOT"/}); not fatal."
    done
  fi
  ok "$p"
}

# WeirdTreeThing's ChromeOS UCM overlay (alsa-ucm-conf-cros), cloned at UCM_REF.
btos_fetch_papers() {
  local dst="$BTOS_BUILD/vendor/btogs-papers"
  need_cmd git
  if [[ -d $dst/.git ]]; then
    git -C "$dst" fetch --quiet --depth 1 origin "${PAPERS_REF:-main}" && git -C "$dst" reset --quiet --hard FETCH_HEAD \
      || warn "Could not update btogs Papers; using the cached copy."
  else
    git clone --quiet --depth 1 --branch "${PAPERS_REF:-main}" "$PAPERS_REPO" "$dst" \
      || die "Could not clone $PAPERS_REPO." "Check the network (btogs-papers needs it)."
  fi
  log "btogs Papers at commit $(git -C "$dst" rev-parse --short HEAD)"
}

btos_fetch_ucm() {
  local dst="$BTOS_BUILD/vendor/alsa-ucm-conf-cros" out="$BTOS_BUILD/vendor/ucm"
  safe_rm "$out"
  if ((SKIP_UCM)); then
    warn "SKIP_UCM=1: btogsos-chromebook is built WITHOUT audio UCM files."
    return 0
  fi
  need_cmd git
  if [[ ! -d $dst/.git ]]; then
    log "Cloning $UCM_REPO…"
    git clone --quiet "$UCM_REPO" "$dst" || die "Could not clone $UCM_REPO." "Check network, or set SKIP_UCM=1 in config/build.conf."
  fi
  git -C "$dst" fetch --quiet --tags origin || warn "git fetch failed; using the cached UCM checkout."
  git -C "$dst" remote set-head origin --auto >/dev/null 2>&1 || true
  local ref=${UCM_REF:-HEAD}    # empty = the repository's default branch
  git -C "$dst" -c advice.detachedHead=false checkout --quiet "origin/$ref" 2>/dev/null \
    || git -C "$dst" -c advice.detachedHead=false checkout --quiet "$ref" \
    || die "UCM_REF '$UCM_REF' not found in $UCM_REPO." "Use a branch, tag or commit that exists there, or leave UCM_REF empty."
  local rev; rev=$(git -C "$dst" rev-parse HEAD)
  log "alsa-ucm-conf-cros at commit $rev (pin it: UCM_REF=\"$rev\" in config/build.conf)"

  local need
  for need in ucm2 overrides; do
    [[ -d $dst/$need ]] || die "alsa-ucm-conf-cros has no '$need/' directory (layout changed upstream?)." \
      "Look at $dst and packages/btogsos-chromebook/files/chromebook-setup, or set SKIP_UCM=1."
  done
  mkdir -p "$out"
  cp -a "$dst"/{ucm2,overrides} "$out"/
  cp -a "$dst"/LICENSE* "$out"/ 2>/dev/null || warn "No LICENSE file in alsa-ucm-conf-cros; check its licence before publishing."
  printf '%s %s\n' "$UCM_REPO" "$rev" >"$out/SOURCE"
}
