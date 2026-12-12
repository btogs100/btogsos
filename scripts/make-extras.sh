#!/usr/bin/env bash
# Build the downloads on the website's Extras page: btogsOS apps, themes and cursors for
# people who don't run btogsOS.
#
#   scripts/make-extras.sh OUTDIR [DEB_DIR]
#
# OUTDIR gets apps/, themes/, cursors/ and manifest.json. DEB_DIR (default build/debs) holds
# this build's .debs: the app .debs are copied as they are, and the theme downloads are
# unpacked from btogsos-theme / btogsos-branding so they match what ships in btogsOS.
# (The Arch workflow adds apps/*.pkg.tar.zst.)
set -Eeuo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:?usage: $0 OUTDIR [DEB_DIR]}
DEBS=${2:-$ROOT/build/debs}
VERSION=$(. "$ROOT/config/build.conf"; echo "$BTOS_VERSION")
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
mkdir -p "$OUT"/{apps,themes,cursors}
latest_deb() { ls -t "$DEBS"/"$1"_*.deb 2>/dev/null | head -n1; }
# Reproducible archives: same content → byte-identical file, so unchanged downloads don't
# add a new copy to the website's git history on every build.
tgz() {   # tgz OUTFILE DIR NAME…
  local out=$1 dir=$2; shift 2
  tar -C "$dir" --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - "$@" | gzip -9n >"$out"
}

# ── apps: "any Linux" archives with a per-user installer, plus the .debs ──
app_tar() {   # name, main script, files…
  local name=$1 main=$2; shift 2
  local d="$work/$name"; mkdir -p "$d/app"
  cp -a "$@" "$d/app/"
  find "$d/app" -name __pycache__ -prune -exec rm -rf {} +
  mv "$d/app/$name.desktop" "$d/app/$name.svg" "$d/"
  cat >"$d/install.sh" <<EOF
#!/bin/sh
# Install $name for your user only (no root needed): ./install.sh   Remove: ./install.sh --uninstall
set -e
cd "\$(dirname "\$0")"
DATA="\${XDG_DATA_HOME:-\$HOME/.local/share}"
DEST="\$DATA/btogs-apps/$name"; BIN="\$HOME/.local/bin/$name"
if [ "\${1:-}" = "--uninstall" ]; then
  rm -rf "\$DEST" "\$BIN" "\$DATA/applications/$name.desktop" "\$DATA/icons/hicolor/scalable/apps/$name.svg"
  echo "$name removed."; exit 0
fi
if ! python3 -c 'import PyQt6.QtWidgets' 2>/dev/null; then
  echo "$name needs Python 3 with PyQt6. Install it first:"
  echo "  Debian, Ubuntu, Mint:  sudo apt install python3-pyqt6"
  echo "  Fedora:                sudo dnf install python3-pyqt6"
  echo "  Arch, Manjaro:         sudo pacman -S python-pyqt6"
  echo "  openSUSE:              sudo zypper install python3-PyQt6"
  exit 1
fi
mkdir -p "\$DEST" "\$HOME/.local/bin" "\$DATA/applications" "\$DATA/icons/hicolor/scalable/apps"
cp -a app/. "\$DEST/"
chmod +x "\$DEST/$main" "\$DEST"/*-helper 2>/dev/null || true
ln -sf "\$DEST/$main" "\$BIN"
sed "s|^Exec=$name|Exec=\$BIN|" $name.desktop >"\$DATA/applications/$name.desktop"
cp $name.svg "\$DATA/icons/hicolor/scalable/apps/"
command -v update-desktop-database >/dev/null && update-desktop-database -q "\$DATA/applications" || true
echo "$name installed: find it in your app menu, or run \$BIN"
EOF
  chmod +x "$d/install.sh"
  cat >"$d/README.txt" <<EOF
$name from btogsOS $VERSION, for any Linux desktop.

Install for your user:   ./install.sh
Remove:                  ./install.sh --uninstall

Needs Python 3 with PyQt6 (install.sh tells you how if it's missing).
On Debian/Ubuntu you can use the .deb instead, on Arch the .pkg.tar.zst
(from https://btogs100.github.io/btogsos/#extras).
EOF
  tgz "$OUT/apps/$name.tar.gz" "$work" "$name"
}
A="$ROOT/src/apps"
app_tar btogs-games btogs_games.py "$A"/btogs-games/{btogs_games.py,common.py,blocks.py,fit.py,bubbles.py,merge.py,sweep.py,snake.py,discover.py,catalog.json,btogs-games-helper,btogs-games.desktop,btogs-games.svg}
app_tar btogs-cleaner btogs_cleaner.py "$A"/{btogs_cleaner.py,btogs-cleaner-helper,btogs-cleaner.desktop,btogs-cleaner.svg}
for p in btogs-games btogs-cleaner; do
  deb=$(latest_deb "$p") && [ -n "$deb" ] && cp "$deb" "$OUT/apps/$p.deb" || echo "make-extras: no $p .deb in $DEBS (skipped)" >&2
done

# ── cursors ──
for c in "$ROOT"/assets/cursors/btogs-*/; do
  n=$(basename "$c")
  tgz "$OUT/cursors/$n.tar.gz" "$ROOT/assets/cursors" "$n"
done

# ── themes, unpacked from this build's packages ──
theme_deb=$(latest_deb btogsos-theme || true); brand_deb=$(latest_deb btogsos-branding || true)
if [ -n "$theme_deb" ]; then
  x="$work/theme"; dpkg-deb -x "$theme_deb" "$x"
  t="$work/btogsos-plasma"; mkdir -p "$t"
  [ -d "$x/usr/share/color-schemes" ] && cp -a "$x/usr/share/color-schemes" "$t/"
  [ -d "$x/usr/share/plasma/desktoptheme" ] && { mkdir -p "$t/plasma"; cp -a "$x/usr/share/plasma/desktoptheme" "$t/plasma/"; }
  [ -d "$x/usr/share/aurorae" ] && cp -a "$x/usr/share/aurorae" "$t/"
  [ -d "$x/usr/share/konsole" ] && cp -a "$x/usr/share/konsole" "$t/"
  cat >"$t/install.sh" <<'EOF'
#!/bin/sh
# btogsOS look for KDE Plasma: colour schemes, Plasma styles, window borders, Konsole colours.
# Installs for your user: ./install.sh   Then pick them in System Settings → Colors & Themes.
set -e
cd "$(dirname "$0")"
D="${XDG_DATA_HOME:-$HOME/.local/share}"
for x in color-schemes plasma aurorae konsole; do
  [ -d "$x" ] && mkdir -p "$D/$x" && cp -a "$x/." "$D/$x/"
done
echo "Installed. Open System Settings → Colors & Themes: Colors (btogsOS Dark/Light),"
echo "Plasma Style (btogsOS) and Window Decorations (btogsOS)."
EOF
  chmod +x "$t/install.sh"
  tgz "$OUT/themes/btogsos-plasma-theme.tar.gz" "$work" btogsos-plasma
else
  echo "make-extras: no btogsos-theme .deb in $DEBS (Plasma theme skipped)" >&2
fi
if [ -n "$brand_deb" ]; then
  x="$work/brand"; dpkg-deb -x "$brand_deb" "$x"
  w="$x/usr/share/wallpapers/btogsOS"
  if [ -d "$w" ]; then
    z="$work/btogsos-wallpapers"; mkdir -p "$z"
    for f in "$w"/contents/images/*.png; do cp "$f" "$z/btogsOS-light-$(basename "$f")"; done
    for f in "$w"/contents/images_dark/*.png; do cp "$f" "$z/btogsOS-dark-$(basename "$f")"; done
    cp -a "$w" "$z/kde-wallpaper-package-btogsOS"
    find "$z" -exec touch -h -d @315532800 {} +
    (cd "$work" && find btogsos-wallpapers | LC_ALL=C sort | zip -qX -@ "$OUT/themes/btogsos-wallpapers.zip")
  fi
else
  echo "make-extras: no btogsos-branding .deb in $DEBS (wallpapers skipped)" >&2
fi

# tray icons: Wi-Fi, sound, battery and Bluetooth as an icon theme that falls back to Papirus,
# Breeze or Adwaita for everything else
for v in dark light; do
  n="btogs-tray-icons-$v"; d="$work/tray/$n"
  python3 "$ROOT/src/gen/gen_status_icons.py" "$d/scalable/status" >/dev/null
  [ $v = light ] && sed -i 's/color:#e2e3e5/color:#232428/' "$d"/scalable/status/*.svg
  inh=$([ $v = dark ] && echo "Papirus-Dark,breeze-dark,Adwaita,hicolor" || echo "Papirus-Light,Papirus,breeze,Adwaita,hicolor")
  printf '[Icon Theme]\nName=btogs Tray Icons (%s)\nComment=btogsOS Wi-Fi, sound, battery and Bluetooth icons; everything else from your usual theme\nInherits=%s\nDirectories=scalable/status\n\n[scalable/status]\nSize=16\nMinSize=8\nMaxSize=512\nContext=Status\nType=Scalable\n' \
    "${v^}" "$inh" >"$d/index.theme"
done
tgz "$OUT/themes/btogs-tray-icons.tar.gz" "$work/tray" btogs-tray-icons-dark btogs-tray-icons-light

# ── manifest: sizes and the version, for the page ──
python3 - "$OUT" "$VERSION" <<'PY'
import json, os, sys
out, version = sys.argv[1], sys.argv[2]
files = {}
for d in ("apps", "themes", "cursors"):
    for f in sorted(os.listdir(os.path.join(out, d))):
        files[f"{d}/{f}"] = os.path.getsize(os.path.join(out, d, f))
json.dump({"version": version, "files": files},
          open(os.path.join(out, "manifest.json"), "w"), indent=1)
PY
echo "make-extras: $(find "$OUT" -type f | wc -l) files in $OUT"
