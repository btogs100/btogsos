# shellcheck shell=bash
# Stage: repo — a signed APT repository in repo/ (reprepro), ready for GitHub Pages.

# Create (once) or load the repo signing key. It lives in keys/gnupg, never in
# your personal ~/.gnupg, and is git-ignored. Back it up: losing it means
# every installed btogsOS must re-trust a new key.
btos_ensure_signing_key() {
  # The public key is committed (config/keys/btogsos-archive-keyring.asc), so every
  # build ships the same trusted key. The private key comes from, in order:
  #   1. $BTOGSOS_SIGNING_KEY (armored; the GitHub Actions secret of the same name)
  #   2. keys/gnupg (a local build that already has it)
  # Without it, packages and the ISO still build; only the APT repo can't be signed.
  need_cmd gpg "Run: ./build.sh deps"
  export GNUPGHOME="$BTOS_ROOT/keys/gnupg"
  mkdir -p "$GNUPGHOME"; chmod 700 "$BTOS_ROOT/keys" "$GNUPGHOME"
  local pub="$BTOS_ROOT/config/keys/btogsos-archive-keyring.asc"
  if [[ -n ${BTOGSOS_SIGNING_KEY:-} ]]; then
    printf '%s\n' "$BTOGSOS_SIGNING_KEY" | gpg --batch --import 2>/dev/null || warn "Could not import BTOGSOS_SIGNING_KEY."
  fi
  if [[ -f $pub ]]; then
    gpg --batch --import "$pub" 2>/dev/null || die "Could not read $pub."
    BTOS_KEY_FPR=$(gpg --batch --with-colons --import-options show-only --import "$pub" | awk -F: '/^fpr/ {print $10; exit}')
  else
    if ! gpg --batch --list-secret-keys "$GPG_KEY_EMAIL" >/dev/null 2>&1; then
      log "Creating a repo signing key (ed25519, valid 5 years)…"
      gpg --batch --pinentry-mode loopback --passphrase '' \
        --quick-gen-key "$GPG_KEY_NAME <$GPG_KEY_EMAIL>" ed25519 sign 5y || die "GPG key generation failed."
      warn "New signing key in keys/. Back it up, and commit its public half as $pub."
    fi
    BTOS_KEY_FPR=$(gpg --batch --with-colons --list-secret-keys "$GPG_KEY_EMAIL" | awk -F: '/^fpr/ {print $10; exit}')
  fi
  [[ -n $BTOS_KEY_FPR ]] || die "Could not read the signing key fingerprint."
  gpg --batch --yes --export "$BTOS_KEY_FPR" >"$BTOS_ROOT/keys/btogsos-archive-keyring.gpg"
  gpg --batch --yes --armor --export "$BTOS_KEY_FPR" >"$BTOS_ROOT/keys/btogsos-archive-keyring.asc"
  if gpg --batch --list-secret-keys "$BTOS_KEY_FPR" >/dev/null 2>&1; then BTOS_CAN_SIGN=1; else BTOS_CAN_SIGN=0; fi
  export BTOS_KEY_FPR BTOS_CAN_SIGN
}

stage_repo() {
  stage "APT repository"
  need_cmd reprepro
  compgen -G "$BTOS_BUILD/debs/*.deb" >/dev/null || die "No .deb files in build/debs." "Run: ./build.sh packages"
  btos_ensure_signing_key
  if [[ $BTOS_CAN_SIGN != 1 ]]; then
    warn "No private signing key (set BTOGSOS_SIGNING_KEY, see docs/UPDATING.md): skipping the APT repo."
    return 0
  fi

  local base="$BTOS_ROOT/repo"
  mkdir -p "$base/conf"
  cat >"$base/conf/distributions" <<EOF
Origin: $REPO_ORIGIN
Label: $REPO_ORIGIN
Suite: $REPO_SUITE
Codename: $REPO_SUITE
Architectures: $ARCH
Components: $REPO_COMPONENT
Description: btogsOS packages for Debian $DEBIAN_SUITE
SignWith: $BTOS_KEY_FPR
EOF
  printf 'verbose\n' >"$base/conf/options"

  local deb
  for deb in "$BTOS_BUILD"/debs/*.deb; do
    reprepro -b "$base" -C "$REPO_COMPONENT" includedeb "$REPO_SUITE" "$deb" >/dev/null \
      || die "reprepro could not add $(basename "$deb")." "If the version already exists, rebuild packages (versions are timestamped)."
  done
  reprepro -b "$base" export "$REPO_SUITE" >/dev/null

  cp "$BTOS_ROOT/keys/btogsos-archive-keyring.gpg" "$BTOS_ROOT/keys/btogsos-archive-keyring.asc" "$base/"
  sed -e "s|@REPO_URL@|${REPO_URL:-https://YOU.github.io/btogsos-repo}|g" \
      -e "s|@REPO_SUITE@|$REPO_SUITE|g" -e "s|@REPO_COMPONENT@|$REPO_COMPONENT|g" \
      "$BTOS_ROOT/scripts/repo-index.html" >"$base/index.html"
  touch "$base/.nojekyll"     # GitHub Pages: serve files as-is

  ok "Repo updated: $(reprepro -b "$base" list "$REPO_SUITE" | wc -l) packages in ${base#"$BTOS_ROOT"/}"
  reprepro -b "$base" list "$REPO_SUITE" >&2
  log "Publish with: ./scripts/publish-repo.sh   (see docs/UPDATING.md)"
}
