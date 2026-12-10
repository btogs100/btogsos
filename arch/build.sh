#!/usr/bin/env bash
# btogsOS Arch edition: build the live ISO (Budgie desktop + Calamares installer).
#
#   sudo ./arch/build.sh [--out DIR]
#
# Runs on Arch Linux as root (or in the archlinux container: ./arch/container-build.sh).
# Steps:
#   1. tools: archiso, base-devel, git, librsvg
#   2. AUR: build Calamares and its AUR-only dependencies into a local repo
#   3. profile: Arch's own "releng" profile + btogsOS overlay (arch/profile)
#   4. branding: wallpaper, logos, boot splash rendered from the shared btogsOS assets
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
pkgs=("$W"/repo/*.pkg.tar.*)
((${#pkgs[@]})) || die "No AUR packages were built."
repo-add -q "$W/repo/btogsos-local.db.tar.gz" "${pkgs[@]}"

# ── 3. profile: releng + btogsOS overlay ─────────────────────────────────────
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

# services: SDDM as the display manager, NetworkManager, Bluetooth, the live setup
mkdir -p "$A/etc/systemd/system/multi-user.target.wants"
ln -sf /usr/lib/systemd/system/sddm.service "$A/etc/systemd/system/display-manager.service"
for u in NetworkManager.service bluetooth.service power-profiles-daemon.service earlyoom.service btogsos-live.service btogsos-ci-report.service; do
  src=/usr/lib/systemd/system/$u
  [[ $u == btogsos-* ]] && src=/etc/systemd/system/$u
  ln -sf "$src" "$A/etc/systemd/system/multi-user.target.wants/$u"
done
ln -sf /usr/lib/systemd/system/graphical.target "$A/etc/systemd/system/default.target"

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

# ── 4. branding ──────────────────────────────────────────────────────────────
log "Rendering branding"
B="$A/usr/share/btogsos"; mkdir -p "$B" "$A/usr/share/backgrounds/btogsos"
python3 - "$ROOT" "$A/usr/share/backgrounds/btogsos" <<'PY'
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
CB="$A/usr/share/calamares/branding/btogsos"; mkdir -p "$CB"
cp "$B/logo-128.png" "$CB/logo.png"; cp "$B/logo-256.png" "$CB/welcome.png"
mkdir -p "$A/usr/share/icons/hicolor/scalable/apps"
cp "$ROOT/assets/logo/btos-mark.svg" "$A/usr/share/icons/hicolor/scalable/apps/btogsos.svg"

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
