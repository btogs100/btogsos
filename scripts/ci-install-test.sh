#!/usr/bin/env bash
# Install test on a machine shaped like the Dell Chromebook 3100: 2 CPU cores, 4 GB RAM,
# a 32 GB disk (NVMe, which uses the same "p1, p2" partition naming as eMMC's mmcblk0p1)
# and UEFI firmware (OVMF, like MrChromebox).
#
#   scripts/ci-install-test.sh ISO OUTDIR debian|arch
#
# 1. Boots the live system with btogsos.ci-install: btogsos-ci-install starts the real
#    installer (preset user, "erase disk" preselected) and this script presses its buttons
#    (Alt+N … Alt+I, Alt+D), taking a screenshot after each step. The installer's own log
#    comes out on the serial console.
# 2. Boots the installed disk alone (no ISO) with the same firmware settings and checks that
#    it reaches the desktop.
# Writes OUTDIR/summary.txt (PASS/FAIL per step), serial logs and screenshots.
set -Eeuo pipefail
ISO=${1:?usage: $0 ISO OUTDIR debian|arch}; OUT=${2:?OUTDIR}; ED=${3:?debian|arch}
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$OUT"; echo "FAIL setup (the test stopped before it started)" >"$OUT/summary.txt"; work=$(mktemp -d); trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$work"' EXIT

code=$(ls /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd /usr/share/edk2/x64/OVMF_CODE.4m.fd 2>/dev/null | head -n1 || true)
vars=$(ls /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd /usr/share/edk2/x64/OVMF_VARS.4m.fd 2>/dev/null | head -n1 || true)
[[ -n $code && -n $vars ]] || { echo "OVMF (UEFI firmware for QEMU) not found: apt install ovmf" >&2; exit 1; }
cp "$vars" "$work/vars.fd"
truncate -s 32G "$work/disk.img"   # sparse: takes no real space until written

case $ED in
  debian)
    # shellcheck source=../config/build.conf
    source "$ROOT/config/build.conf"
    k=$(xorriso -indev "$ISO" -find /live -type f -name 'vmlinuz*' 2>/dev/null | sed -n "s/^'\(.*\)'$/\1/p" | sort | head -n1 || true)
    i=$(xorriso -indev "$ISO" -find /live -type f -name 'initrd.img*' 2>/dev/null | sed -n "s/^'\(.*\)'$/\1/p" | sort | head -n1 || true)
    append="boot=live components username=${LIVE_USER} hostname=${LIVE_HOSTNAME} locales=${LIVE_LOCALE}"
    append+=" keyboard-layouts=${LIVE_KEYBOARD} timezone=${LIVE_TIMEZONE}" ;;
  arch)
    k=/arch/boot/x86_64/vmlinuz-linux; i=/arch/boot/x86_64/initramfs-linux.img
    label=$(xorriso -indev "$ISO" -pvd_info 2>/dev/null | sed -n 's/^Volume Id *: *//p' | head -n1 || true)
    append="archisobasedir=arch archisolabel=$label" ;;
  *) echo "edition must be debian or arch" >&2; exit 2 ;;
esac
xorriso -osirrox on -indev "$ISO" -extract "$k" "$work/vmlinuz" -extract "$i" "$work/initrd" >/dev/null 2>&1
append+=" console=tty0 console=ttyS0,115200 systemd.show_status=1 btogsos.ci btogsos.ci-install"

accel=(); [[ -w /dev/kvm ]] && accel=(-enable-kvm -cpu host)
# shellcheck disable=SC2054  # the commas are QEMU option syntax
machine=("${accel[@]}" -machine q35 -m 4096 -smp 2 -vga virtio -display none
  -drive "if=pflash,format=raw,readonly=on,file=$code" -drive "if=pflash,format=raw,file=$work/vars.fd"
  -drive "file=$work/disk.img,if=none,id=emmc,format=raw" -device nvme,serial=btogsemmc,drive=emmc
  -netdev user,id=n0 -device virtio-net-pci,netdev=n0)

hmp() {   # send one QEMU monitor command
  python3 - "$work/mon" "$1" <<'PY' || true
import socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); s.recv(4096)
s.send((sys.argv[2] + "\n").encode()); time.sleep(0.8)
PY
}
shot() {
  rm -f "$work/s.ppm"; hmp "screendump $work/s.ppm"; sleep 1
  [[ -f $work/s.ppm ]] && python3 -c "from PIL import Image; Image.open('$work/s.ppm').save('$OUT/$1.png')" 2>/dev/null || true
}
key() { hmp "sendkey $1"; }
wait_for() {   # wait_for FILE PATTERN SECONDS
  local t=0
  while ((t < $3)); do
    grep -aq "$2" "$1" 2>/dev/null && return 0
    kill -0 "$q" 2>/dev/null || return 1
    sleep 5; t=$((t + 5))
  done
  return 1
}

# ── 1. install ──
log1=$OUT/install-serial.log
echo "Free space for the virtual disk: $(df -h --output=avail "$work" | tail -n1)" | tee "$OUT/progress.txt"
echo "Install: booting the live system (KVM: $([[ -w /dev/kvm ]] && echo yes || echo no))"
qemu-system-x86_64 "${machine[@]}" -kernel "$work/vmlinuz" -initrd "$work/initrd" -append "$append" \
  -drive "file=$ISO,media=cdrom,readonly=on" -serial "file:$log1" -monitor "unix:$work/mon,server,nowait" 2>"$OUT/qemu-install.err" &
q=$!
started=no; finished=no
if wait_for "$log1" "BTOGSOS-CI-INSTALL: calamares starting" 600; then
  started=yes
  sleep 40; shot install-00-welcome
  # Next through welcome, location, keyboard, partition (erase is preselected), users (preset),
  # extra apps, up to the summary. Extra presses on the summary do nothing.
  for n in 01 02 03 04 05 06 07 08 09; do key alt-n; sleep 8; shot "install-$n-next"; done
  key alt-i; sleep 5; shot install-10-confirm      # "Install"
  key alt-i; sleep 10; shot install-11-installing  # "Install now" in the confirmation
  t=0
  while ((t < 2700)) && kill -0 "$q" 2>/dev/null && ! grep -aq "BTOGSOS-CI-INSTALL: calamares exited" "$log1"; do
    sleep 60; t=$((t + 60)); shot "install-progress-$(printf %04d $t)s"
    echo "  ${t}s: $(df -h --output=avail "$work" | tail -n1) free for the virtual disk" >>"$OUT/progress.txt"
    if ((t % 300 == 0)); then key ret; sleep 2; fi   # dismiss an error dialog, if there is one
    key alt-d   # "Done" once finished
  done
  grep -aq "BTOGSOS-CI-INSTALL: calamares exited" "$log1" && finished=yes
  wait_for "$log1" "BTOGSOS-CI-INSTALL: done" 120 || true
fi
for _ in $(seq 1 24); do kill -0 "$q" 2>/dev/null || break; sleep 5; done
kill "$q" 2>/dev/null || true; wait "$q" 2>/dev/null || true
sed -n '/=== CALAMARES SESSION LOG BEGIN/,/=== CALAMARES SESSION LOG END/p' "$log1" | sed 's/\x1b\[[0-9;]*m//g' >"$OUT/calamares.log" || true

# ── 2. boot the installed disk on its own ──
log2=$OUT/boot-serial.log; booted=no; desktop=no
if [[ $finished == yes ]]; then
  echo "Boot: starting the installed system from the disk alone"
  qemu-system-x86_64 "${machine[@]}" -serial "file:$log2" -monitor "unix:$work/mon,server,nowait" 2>"$OUT/qemu-boot.err" &
  q=$!
  wait_for "$log2" "Reached target.*Multi-User\|Reached target.*multi-user\| login:" 420 && booted=yes
  wait_for "$log2" "Reached target.*Graphical\|Reached target.*graphical\|Started.*Display Manager\|Started sddm\|Started.*sddm" 180 && desktop=yes
  sleep 90; shot boot-desktop
  # some editions don't log the display manager on the serial line: a screenshot with a real
  # picture on it (not a blank or text screen) counts as reaching the desktop too
  if [[ $desktop == no && -f $OUT/boot-desktop.png ]] && python3 - "$OUT/boot-desktop.png" <<'PY'
import sys
from PIL import Image, ImageStat
im = Image.open(sys.argv[1]).convert("RGB")
colours = len(set(im.resize((160, 100)).getdata()))
sys.exit(0 if colours > 400 and ImageStat.Stat(im.convert("L")).stddev[0] > 8 else 1)
PY
  then desktop=yes; fi
  kill "$q" 2>/dev/null || true; wait "$q" 2>/dev/null || true
fi

clean() { sed 's/\x1b\[[0-9;]*m//g' "$@"; }
result() { [[ $1 == yes ]] && echo "PASS" || echo "FAIL"; }
inst_ok=no
# "ran to the end" means the install jobs ran, not just that Calamares quit
grep -aqiE "Starting job|JobQueue|Running job|job.*finished" "$OUT/calamares.log" || finished=no
[[ $finished == yes ]] && ! grep -aqiE "Installation failed|job failed|Boost.Python error|Error in job" "$OUT/calamares.log" && inst_ok=yes
{
  echo "btogsOS install test ($ED): 2 CPUs, 4 GB RAM, 32 GB disk, UEFI — $(basename "$ISO")"
  echo
  echo "  $(result $started)  installer started"
  echo "  $(result $finished)  installer ran to the end"
  echo "  $(result $inst_ok)  no installer errors"
  echo "  $(result $booted)  installed system booted on its own (UEFI)"
  echo "  $(result $desktop)  installed system reached the desktop"
  echo
  echo "== Free space during the install"
  cat "$OUT/progress.txt" 2>/dev/null | tail -n 8
  echo
  echo "== Installer errors and warnings"
  grep -aiE "ERROR|WARNING|failed|Traceback|exit code" "$OUT/calamares.log" | grep -viE "QQmlApplicationEngine|qrc:|propagateSize|font|Qt\.|libpng" | head -80 || true
  echo
  echo "== Installer log (last 60 lines)"
  tail -n 60 "$OUT/calamares.log" || true
  if [[ -f $log2 ]]; then
    echo; echo "== Installed system: failures"
    clean "$log2" | grep -a -E "FAILED|Failed to start|emergency|Kernel panic|Dependency failed|grub|No bootable" | sort -u | head -40 || true
    echo; echo "== Installed system: last 40 lines"
    clean "$log2" | tail -n 40
  fi
} >"$OUT/summary.txt"
cat "$OUT/summary.txt" | head -n 12
[[ $inst_ok == yes && $booted == yes ]]
