#!/usr/bin/env bash
# btogsOS Arch edition: build the live ISO (Budgie desktop + Calamares installer).
#
#   sudo ./arch/build.sh [--out DIR]
#
# Runs on Arch Linux as root (or in the archlinux container: ./arch/container-build.sh).
# Steps:
#   1. tools: archiso, base-devel, git, librsvg
#   2. AUR: build Calamares and its AUR-only dependencies into a local repo
#   3. btogsOS packages: btogsos-arch (desktop setup + branding), btogsos-keyring, btogs apps;
#      signed when BTOGSOS_SIGNING_KEY is set, and also written to out/repo/ for publishing
#   4. profile: Arch's own "releng" profile + the live-only overlay (arch/profile)
#   5. mkarchiso → out/btogsos-arch-x86_64.iso (+ .sha256)
set -Eeuo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
OUT="$ROOT/out-arch"
[[ ${1:-} == --out ]] && OUT=$(realpath -m "$2")
VERSION=$(cat "$HERE/VERSION")
W=${BTOS_ARCH_WORK:-/var/tmp/btogsos-arch}

log()  { printf '\033[38;5;208m==>\033[0m %s\n' "$*"; }
die()  { printf '\033[31mERROR:\033[0m %s\n' "$*" >&2; exit 1; }
trap 'die "failed at line $LINENO: $BASH_COMMAND"' ERR

((EUID == 0)) || die "Run as root (sudo), or use ./arch/container-build.sh on other systems."
[[ -f /etc/arch-release ]] || die "This needs Arch Linux. On other systems: ./arch/container-build.sh"

log "btogsOS Arch $VERSION → $OUT"
rm -rf "$W"; mkdir -p "$W" "$OUT"

# ── 1. tools ─────────────────────────────────────────────────────────────────
log "Installing build tools"
pacman -Syu --noconfirm --needed archiso base-devel git sudo python librsvg >/dev/null

# ── 2. AUR packages → local repo ─────────────────────────────────────────────
log "Building AUR packages (Calamares and what it needs from the AUR)"
id builder >/dev/null 2>&1 || useradd -m builder
echo "builder ALL=(ALL) NOPASSWD: ALL" >/etc/sudoers.d/90-builder
chmod 0440 /etc/sudoers.d/90-builder
mkdir -p "$W/repo"; chown builder: "$W/repo"
sudo -u builder env MAKEFLAGS="-j$(nproc)" PKGDEST= python3 "$HERE/aur/aur-build.py" "$HERE/aur/packages.txt" "$W/repo"
shopt -s nullglob

# ── 3. btogsOS packages → local repo (and out/repo for the published repository) ─
log "Building the btogsOS packages"
STAMP=$(date -u +%Y%m%d%H%M%S)
export BTOS_PKGVER="$VERSION.$STAMP"
PK="$W/pkg"; rm -rf "$PK"; mkdir -p "$PK"
cp -a "$HERE/pkg/." "$PK/"
RT="$PK/btogsos-arch/root"

# branding into the package: the same wallpapers and logo as the Debian edition
B="$RT/usr/share/btogsos"; mkdir -p "$B" "$RT/usr/share/backgrounds/btogsos" "$RT/usr/share/icons/hicolor/scalable/apps"
python3 - "$ROOT" "$RT/usr/share/backgrounds/btogsos" <<'PY'
import subprocess, sys
from pathlib import Path
root, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(root / "src/gen"))
from gen_branding import wallpaper_svg   # the same wallpapers as the Debian edition
for v in ("dark", "light"):
    svg = out / f"{v}.svg"
    svg.write_text(wallpaper_svg(v))
    subprocess.run(["rsvg-convert", "-w", "1920", "-h", "1080", "-o", str(out / f"ember-{v}.png"), str(svg)], check=True)
    svg.unlink()
PY
rsvg-convert -w 128 -h 128 -o "$B/logo-128.png" "$ROOT/assets/logo/btos-mark.svg"
rsvg-convert -w 256 -h 256 -o "$B/logo-256.png" "$ROOT/assets/logo/btos-mark.svg"
rsvg-convert -w 48 -h 48 -o "$B/launcher.png" "$HERE/branding/launcher.svg"
cp "$ROOT/assets/logo/btos-mark.svg" "$RT/usr/share/icons/hicolor/scalable/apps/btogsos.svg"
# btogs cursor themes (Ember, Ember Rounded, Frost and Mono; regenerate with src/gen/gen_cursors.py)
cp -a "$ROOT/assets/cursors/btogs-ember" "$ROOT/assets/cursors/btogs-ember-rounded" "$ROOT/assets/cursors/btogs-frost" "$ROOT/assets/cursors/btogs-mono" "$RT/usr/share/icons/"
# btogsOS icon theme: Papirus-Dark plus our own tray icons (Wi-Fi, sound, battery, Bluetooth)
IT="$RT/usr/share/icons/btogsos-dark"
python3 "$ROOT/src/gen/gen_status_icons.py" "$IT/scalable/status"
cat >"$IT/index.theme" <<'THEME'
[Icon Theme]
Name=btogsOS Dark
Comment=Papirus Dark with btogsOS tray icons
Inherits=Papirus-Dark,Adwaita,hicolor
Hidden=false
Directories=scalable/status

[scalable/status]
Size=16
MinSize=8
MaxSize=512
Context=Status
Type=Scalable
THEME

# the keyring package: the committed public key, fully trusted
KEYASC="$ROOT/config/keys/btogsos-archive-keyring.asc"
gpg --batch --dearmor <"$KEYASC" >"$PK/btogsos-keyring/btogsos.gpg"
FPR=$(gpg --batch --with-colons --import-options show-only --import "$KEYASC" | awk -F: '/^fpr/ {print $10; exit}')
echo "$FPR:4:" >"$PK/btogsos-keyring/btogsos-trusted"

# btogs apps: Cleaner and Blocks from src/apps, Papers from its own repository
for d in "$PK"/btogs-cleaner "$PK"/btogs-blocks; do
  rm -rf "$d/src-apps"; cp -a "$ROOT/src/apps" "$d/src-apps"
done
PAPERS_REPO=$(. "$ROOT/config/build.conf"; echo "$PAPERS_REPO"); PAPERS_REF=$(. "$ROOT/config/build.conf"; echo "${PAPERS_REF:-main}")
git clone -q --depth 1 --branch "$PAPERS_REF" "$PAPERS_REPO" "$PK/btogs-papers/papers-src" || die "Could not clone $PAPERS_REPO"

chown -R builder: "$PK"
mkdir -p "$OUT/repo/x86_64"; rm -f "$OUT"/repo/x86_64/*
for d in "$PK"/*/; do
  [[ -f $d/PKGBUILD ]] || continue
  (cd "$d" && sudo -u builder env BTOS_PKGVER="$BTOS_PKGVER" PKGDEST="$W/repo" makepkg -f --nodeps >/dev/null) \
    || die "makepkg failed in $d"
done

# sign them when the private key is available (the BTOGSOS_SIGNING_KEY secret in CI)
SIGN=0
if [[ -n ${BTOGSOS_SIGNING_KEY:-} ]]; then
  export GNUPGHOME="$W/gnupg"; mkdir -p "$GNUPGHOME"; chmod 700 "$GNUPGHOME"
  printf '%s\n' "$BTOGSOS_SIGNING_KEY" | gpg --batch --import 2>/dev/null && \
    gpg --batch --list-secret-keys "$FPR" >/dev/null 2>&1 && SIGN=1 || log "BTOGSOS_SIGNING_KEY is not the committed key; not signing"
fi
ours=()
for f in "$W"/repo/btogsos-*.pkg.tar.* "$W"/repo/btogs-*.pkg.tar.*; do [[ $f == *.sig ]] || ours+=("$f"); done
((${#ours[@]})) || die "The btogsOS packages weren't built."
# sign only the published copies: the local repo the ISO is built from stays unsigned, since
# the build's pacman doesn't know the btogsOS key yet
for f in "${ours[@]}"; do
  cp "$f" "$OUT/repo/x86_64/"
  if ((SIGN)); then gpg --batch --yes --detach-sign --no-armor -u "$FPR" "$OUT/repo/x86_64/${f##*/}"; fi
done
if ((SIGN)); then
  repo-add -q --sign --key "$FPR" "$OUT/repo/x86_64/btogsos.db.tar.gz" "$OUT"/repo/x86_64/*.pkg.tar.zst
  # GitHub Pages doesn't serve symlinks: make the .db/.files names real files
  for n in db files; do
    for e in "" .sig; do
      [[ -L $OUT/repo/x86_64/btogsos.$n$e ]] && cp --remove-destination "$(readlink -f "$OUT/repo/x86_64/btogsos.$n$e")" "$OUT/repo/x86_64/btogsos.$n$e"
    done
  done
  log "Signed btogsOS repository in $OUT/repo (publish to GitHub Pages under arch/)"
else
  rm -rf "$OUT/repo"
  log "No signing key: the btogsOS packages go on the ISO, but no repository is published"
fi

pkgs=("$W"/repo/*.pkg.tar.zst)
repo-add -q "$W/repo/btogsos-local.db.tar.gz" "${pkgs[@]}"

# ── 4. profile: releng + the live-only overlay ─────────────────────────────────────
log "Assembling the profile"
P="$W/profile"
cp -a /usr/share/archiso/configs/releng "$P"
A="$P/airootfs"

# Things from releng that a desktop live system shouldn't have: root autologin on
# tty1 (SDDM logs the live user in), its own network stack (we use NetworkManager),
# sshd and cloud-init.
rm -f "$A/etc/systemd/system/getty@tty1.service.d/autologin.conf"
for u in iwd.service systemd-networkd.service sshd.service cloud-init.service cloud-init-local.service \
         cloud-config.service cloud-final.service; do
  find "$A/etc/systemd/system" -name "$u" -type l -delete 2>/dev/null || true
done
find "$A/etc/systemd/system" \( -name 'systemd-networkd.socket' -o -name 'systemd-networkd-wait-online.service' \) -type l -delete 2>/dev/null || true
rm -rf "$A/etc/systemd/network" "$A/etc/systemd/network.conf.d" 2>/dev/null || true

# our files
cp -a "$HERE/profile/airootfs/." "$A/"
# installer: the "Extra apps" page and the job that removes unticked btogs apps
mkdir -p "$A/usr/share/btogsos/calamares/modules"
cp -a "$ROOT/src/installer/btogsapps" "$A/usr/share/btogsos/calamares/modules/"
cp "$ROOT/src/installer/netinstall.conf" "$ROOT/src/installer/btogsapps.conf" "$A/etc/calamares/modules/"
# automated install test (only acts with btogsos.ci-install on the kernel command line)
install -Dm755 "$ROOT/src/installer/btogsos-ci-install" "$A/usr/lib/btogsos/btogsos-ci-install"
install -Dm644 "$ROOT/src/installer/btogsos-ci-install.desktop" "$A/etc/xdg/autostart/btogsos-ci-install.desktop"
install -Dm755 "$ROOT/src/installer/btogsos-ci-stress" "$A/usr/lib/btogsos/btogsos-ci-stress"
install -Dm644 "$ROOT/src/installer/btogsos-ci-stress.desktop" "$A/etc/xdg/autostart/btogsos-ci-stress.desktop"

# services: SDDM as the display manager, NetworkManager, Bluetooth, the live setup
mkdir -p "$A/etc/systemd/system/multi-user.target.wants"
ln -sf /usr/lib/systemd/system/sddm.service "$A/etc/systemd/system/display-manager.service"
for u in NetworkManager.service bluetooth.service power-profiles-daemon.service earlyoom.service btogsos-live.service; do
  src=/usr/lib/systemd/system/$u
  [[ $u == btogsos-* ]] && src=/etc/systemd/system/$u
  ln -sf "$src" "$A/etc/systemd/system/multi-user.target.wants/$u"
done
ln -sf /usr/lib/systemd/system/graphical.target "$A/etc/systemd/system/default.target"
# automated tests only (btogsos.ci): runs after the desktop is up, so it hangs off graphical.target
mkdir -p "$A/etc/systemd/system/graphical.target.wants"
ln -sf /etc/systemd/system/btogsos-ci-report.service "$A/etc/systemd/system/graphical.target.wants/btogsos-ci-report.service"
# btogsOS updates: turn the btogsOS repository on once it is online (installed systems)
mkdir -p "$A/etc/systemd/system/timers.target.wants"
ln -sf /usr/lib/systemd/system/btogsos-repo-enable.timer "$A/etc/systemd/system/timers.target.wants/btogsos-repo-enable.timer"

# packages: releng's list (what the live boot itself needs) + ours
{ grep -v '^\s*#' "$P/packages.x86_64"; grep -v '^\s*#' "$HERE/profile/packages.x86_64"; } \
  | sed 's/\s*#.*//; /^\s*$/d' | sort -u >"$W/packages"
grep -vxFf <(sed 's/\s*#.*//; /^\s*$/d' "$HERE/profile/packages.remove") "$W/packages" >"$P/packages.x86_64"

# pacman.conf for the build: releng's + our local repo (Calamares)
cat >>"$P/pacman.conf" <<EOF

[btogsos-local]
SigLevel = Optional TrustAll
Server = file://$W/repo
EOF

# profiledef: our name, version, permissions, faster-to-unpack compression
sed -i -e "s/^iso_name=.*/iso_name=\"btogsos-arch\"/" \
       -e "s/^iso_label=.*/iso_label=\"BTOS_ARCH_\$(date --date=\"@\${SOURCE_DATE_EPOCH:-\$(date +%s)}\" +%Y%m)\"/" \
       -e "s/^iso_publisher=.*/iso_publisher=\"btogsOS <https:\/\/btogs100.github.io\/btogsos\/>\"/" \
       -e "s/^iso_application=.*/iso_application=\"btogsOS Arch live\/installer\"/" \
       -e "s/^iso_version=.*/iso_version=\"$VERSION\"/" "$P/profiledef.sh"
cat "$HERE/profile/profiledef.append" >>"$P/profiledef.sh"

# installer branding (live only)
CB="$A/usr/share/calamares/branding/btogsos"; mkdir -p "$CB"
cp "$B/logo-128.png" "$CB/logo.png"; cp "$B/logo-256.png" "$CB/welcome.png"

# boot menus: name, and the BIOS splash
log "Boot menus"
# drop the "with speech" entries (espeakup/brltty are not on this ISO)
find "$P/efiboot" -name '*speech*' -delete 2>/dev/null || true
for f in "$P"/grub/*.cfg; do
  [[ -f $f ]] && python3 - "$f" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s = re.sub(r"\nmenuentry [^\n]*speech[^\n]*\{.*?\n\}\n", "\n", s, flags=re.S)
open(p, "w").write(s)
PY
done
for f in "$P"/syslinux/*.cfg; do
  [[ -f $f ]] && python3 - "$f" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s = re.sub(r"\nLABEL [^\n]*speech[^\n]*\n(?:(?!LABEL )[^\n]*\n)*", "\n", s)
open(p, "w").write(s)
PY
done
{ grep -rl "Arch Linux" "$P/efiboot" "$P/grub" "$P/syslinux" 2>/dev/null || true; } | while read -r f; do
  sed -i 's/Arch Linux install medium/btogsOS Arch '"$VERSION"' (live)/g; s/Arch Linux/btogsOS Arch/g' "$f"
done
if [[ -f $P/syslinux/splash.png ]]; then
  rsvg-convert -w 640 -h 480 -o "$P/syslinux/splash.png" "$HERE/branding/splash.svg"
fi

# ── 5. build ─────────────────────────────────────────────────────────────────
log "Checking that every package exists"
pacman --config "$P/pacman.conf" -Sy >/dev/null
missing=$(while read -r p; do pacman --config "$P/pacman.conf" -Sp --print-format %n "$p" >/dev/null 2>&1 || echo "$p"; done <"$P/packages.x86_64")
[[ -z $missing ]] || die "Packages not found in the repositories: $(echo $missing)"

log "mkarchiso (this is the long part)"
mkarchiso -v -r -w "$W/work" -o "$W/iso" "$P"
iso=$(ls "$W"/iso/*.iso | head -n1)
mv -f "$iso" "$OUT/btogsos-arch-x86_64.iso"
(cd "$OUT" && sha256sum btogsos-arch-x86_64.iso >btogsos-arch-x86_64.iso.sha256)
[[ -n ${SUDO_UID:-} ]] && chown "$SUDO_UID:${SUDO_GID:-$SUDO_UID}" "$OUT"/* || true
log "Done: $OUT/btogsos-arch-x86_64.iso ($(du -h "$OUT/btogsos-arch-x86_64.iso" | cut -f1))"
