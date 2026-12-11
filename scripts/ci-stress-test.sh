#!/usr/bin/env bash
# Stability test on a machine shaped like the Dell Chromebook 3100: 2 CPU cores, 4 GB RAM,
# a 32 GB disk (NVMe, which uses the same "p1, p2" partition naming as eMMC's mmcblk0p1)
# and UEFI firmware (OVMF, like MrChromebox).
#
#   scripts/ci-stress-test.sh ISO OUTDIR debian|arch [papers]
#   (papers: also turn on btogs Papers, Aurora + thunderstorm, and measure CPU, frame rate, RAM)
#
# Boots the live system with btogsos.ci-stress: src/installer/btogsos-ci-stress opens the
# everyday apps three times over, pushes memory past 4 GB, idles for 20 minutes and reports.
# This script takes a screenshot every few minutes and writes OUTDIR/summary.txt.
set -Eeuo pipefail
ISO=${1:?usage: $0 ISO OUTDIR debian|arch}; OUT=${2:?OUTDIR}; ED=${3:?debian|arch}
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$OUT"; echo "FAIL setup (the test stopped before it started)" >"$OUT/summary.txt"; work=$(mktemp -d); trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$work"' EXIT

code=$(ls /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd /usr/share/edk2/x64/OVMF_CODE.4m.fd 2>/dev/null | head -n1 || true)
vars=$(ls /usr/share/OVMF/OVMF_VARS_4M.fd /usr/share/OVMF/OVMF_VARS.fd /usr/share/edk2/x64/OVMF_VARS.4m.fd 2>/dev/null | head -n1 || true)
[[ -n $code && -n $vars ]] || { echo "OVMF (UEFI firmware for QEMU) not found: apt install ovmf" >&2; exit 1; }
cp "$vars" "$work/vars.fd"
truncate -s 32G "$work/disk.img"   # empty disk, like a fresh Chromebook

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
append+=" console=tty0 console=ttyS0,115200 systemd.show_status=1 btogsos.ci btogsos.ci-stress${4:+ btogsos.ci-$4}"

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

# ── run ──
log=$OUT/stress-serial.log
echo "Stability: booting the live system (KVM: $([[ -w /dev/kvm ]] && echo yes || echo no))"
qemu-system-x86_64 "${machine[@]}" -kernel "$work/vmlinuz" -initrd "$work/initrd" -append "$append" \
  -drive "file=$ISO,media=cdrom,readonly=on" -serial "file:$log" -monitor "unix:$work/mon,server,nowait" 2>"$OUT/qemu.err" &
q=$!
started=no; done_=no
if wait_for "$log" "BTOGSOS-CI-STRESS: started" 600; then
  started=yes; sleep 20; shot stress-00-desktop
  t=0
  while ((t < 3300)) && kill -0 "$q" 2>/dev/null && ! grep -aq "BTOGSOS-CI-STRESS: done" "$log"; do
    sleep 150; t=$((t + 150)); shot "stress-$(printf %04d $t)s"
  done
  grep -aq "BTOGSOS-CI-STRESS: done" "$log" && done_=yes
fi
for _ in $(seq 1 24); do kill -0 "$q" 2>/dev/null || break; sleep 5; done
kill "$q" 2>/dev/null || true; wait "$q" 2>/dev/null || true

clean() { sed 's/\x1b\[[0-9;]*m//g' "$@"; }
result() { [[ $1 == yes ]] && echo "PASS" || echo "FAIL"; }
lines() { clean "$log" | grep -a "BTOGSOS-CI-STRESS: $1" | sed 's/.*BTOGSOS-CI-STRESS: //' || true; }
report=$(clean "$log" | sed -n '/=== STRESS REPORT BEGIN/,/=== STRESS REPORT END/p' || true)
survived=no; [[ $done_ == yes ]] && lines "desktop processes gone" | grep -q ": none" && survived=yes
section() { sed -n "/^--- $1/,/^---\|^===/p" <<<"$report" | sed '1d;/^---\|^===/d'; }
nocrash=no; [[ $done_ == yes ]] && ! section "crashes" | grep -qE "^[A-Z][a-z]{2} [0-9]{4}-" \
  && [[ -z $(section "programs that crashed") ]] && nocrash=yes
nooom=no; [[ $done_ == yes ]] && ! section "kernel" | grep -qiE "oom-kill|killed process|out of memory" \
  && [[ -z $(section "systemd-oomd") ]] && nooom=yes
{
  echo "btogsOS stability test ($ED${4:+, with btogs Papers: Aurora + thunderstorm}): 2 CPUs, 4 GB RAM, UEFI — $(basename "$ISO")"
  echo
  echo "  $(result $started)  desktop started"
  echo "  $(result $done_)  test ran to the end (apps x3, memory pressure, 20 min soak)"
  echo "  $(result $survived)  desktop survived everything"
  echo "  $(result $nocrash)  no crashes"
  echo "  $(result $nooom)  nothing killed for lack of memory"
  echo
  echo "== Steps"
  lines "" 
  echo
  echo "== Report"
  echo "$report"
} >"$OUT/summary.txt"
head -n 9 "$OUT/summary.txt"
[[ $survived == yes ]]
