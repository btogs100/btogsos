#!/usr/bin/env bash
# Upgrade test: install the btogsos-* packages of an older release in a clean Debian 13
# container, then upgrade to the new ones with apt, the way an installed system would.
#   scripts/ci-upgrade-test.sh OLD_DEBS_DIR NEW_DEBS_DIR OUT_DIR
# Fails if apt can't upgrade, a package is left half-configured, or a version didn't change.
set -Eeuo pipefail
OLD=$(realpath "$1"); NEW=$(realpath "$2"); OUT=$(realpath -m "$3")
mkdir -p "$OUT"
ENGINE=$(command -v podman || command -v docker)
"$ENGINE" run --rm -v "$OLD":/old:ro -v "$NEW":/new:ro -v "$OUT":/out debian:trixie bash -c '
  set -Eeuo pipefail
  export DEBIAN_FRONTEND=noninteractive
  exec > >(tee /out/upgrade.log) 2>&1
  # the same archive sections as the ISO (firmware and microcode live in non-free-firmware)
  sed -i "s/^Components: main$/Components: main contrib non-free non-free-firmware/" /etc/apt/sources.list.d/debian.sources
  grep -q non-free-firmware /etc/apt/sources.list.d/debian.sources || { echo "could not enable non-free-firmware"; exit 1; }
  apt-get update -qq
  # no live/ISO-only packages: an installed system never has btogsos-live
  old=$(ls /old/*.deb | grep -v btogsos-live_); new=$(ls /new/*.deb | grep -v btogsos-live_)
  echo "== installing the OLD btogsOS packages"
  apt-get install -y -qq --no-install-recommends $old >/dev/null
  dpkg-query -W -f="\${Package} \${Version}\n" "btogsos-*" | tee /out/before.txt
  # a user setting that must survive (configs in /etc/xdg are defaults, never overwritten by users)
  mkdir -p /home/u/.config && echo "[KDE]
LookAndFeelPackage=user-choice" > /home/u/.config/kdeglobals
  echo "== upgrading to the NEW packages"
  apt-get install -y -qq --no-install-recommends -o Dpkg::Options::=--force-confold $new >/dev/null
  dpkg-query -W -f="\${Package} \${Version}\n" "btogsos-*" | tee /out/after.txt
  echo "== checks"
  bad=$(dpkg --audit || true); [ -z "$bad" ] || { echo "FAIL dpkg --audit:"; echo "$bad"; exit 1; }
  while read -r p v; do
    nv=$(awk -v p="$p" "\$1==p{print \$2}" /out/after.txt)
    [ -n "$nv" ] && [ "$nv" != "$v" ] || { echo "FAIL $p stayed at $v"; exit 1; }
    dpkg --compare-versions "$nv" gt "$v" || { echo "FAIL $p went from $v to $nv"; exit 1; }
  done < /out/before.txt
  grep -q user-choice /home/u/.config/kdeglobals || { echo "FAIL user settings changed"; exit 1; }
  echo "PASS: every btogsos package upgraded, nothing half-installed, user settings kept"
'
