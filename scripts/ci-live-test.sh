#!/usr/bin/env bash
# Boot the finished ISO's live system in QEMU and record what happens, so start-up
# problems can be seen without a real machine. Used by .github/workflows/build.yml,
# also runs on any Linux with qemu-system-x86 (KVM makes it much faster).
#
#   scripts/ci-live-test.sh ISO OUTDIR [SECONDS]
#
# Starts the ISO's kernel directly with the live system's options plus a serial console,
# so every kernel and systemd message lands in OUTDIR/serial.log. Takes a screenshot
# every 30 s (OUTDIR/screen-NNNs.png) and writes OUTDIR/summary.txt: failed units,
# whether the desktop session started, last messages.
set -Eeuo pipefail

ISO=${1:?usage: $0 ISO OUTDIR [SECONDS]}
OUT=${2:?usage: $0 ISO OUTDIR [SECONDS]}
SECS=${3:-420}
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../config/build.conf
source "$ROOT/config/build.conf"

mkdir -p "$OUT"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

kernel=$(xorriso -indev "$ISO" -find /live -type f -name 'vmlinuz*' 2>/dev/null | sed -n "s/^'\(.*\)'$/\1/p" | sort | head -n1)
initrd=$(xorriso -indev "$ISO" -find /live -type f -name 'initrd.img*' 2>/dev/null | sed -n "s/^'\(.*\)'$/\1/p" | sort | head -n1)
[[ -n $kernel && -n $initrd ]] || { echo "no kernel/initrd in $ISO" >&2; exit 1; }
xorriso -osirrox on -indev "$ISO" -extract "$kernel" "$work/vmlinuz" -extract "$initrd" "$work/initrd" >/dev/null 2>&1

append="boot=live components username=${LIVE_USER} hostname=${LIVE_HOSTNAME} locales=${LIVE_LOCALE}"
append+=" keyboard-layouts=${LIVE_KEYBOARD} timezone=${LIVE_TIMEZONE}"
append+=" console=tty0 console=ttyS0,115200 systemd.show_status=1 systemd.log_target=console btogsos.ci"

accel=(); [[ -w /dev/kvm ]] && accel=(-enable-kvm -cpu host)
echo "Booting $kernel (KVM: $([[ -w /dev/kvm ]] && echo yes || echo no)) for ${SECS}s…"
mon=$work/mon
qemu-system-x86_64 "${accel[@]}" -m 4096 -smp 2 -vga virtio -display none \
  -kernel "$work/vmlinuz" -initrd "$work/initrd" -append "$append" \
  -drive "file=$ISO,media=cdrom,readonly=on" \
  -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
  -serial "file:$OUT/serial.log" -monitor "unix:$mon,server,nowait" &
qpid=$!

shot() {
  python3 - "$mon" "$1" <<'PY' || true
import socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1])
s.send(f"screendump {sys.argv[2]}\n".encode()); time.sleep(1.5)
PY
}
t=0
while ((t < SECS)) && kill -0 "$qpid" 2>/dev/null; do
  sleep 30; t=$((t + 30))
  shot "$work/s.ppm"
  [[ -f $work/s.ppm ]] && python3 -c "from PIL import Image; Image.open('$work/s.ppm').save('$OUT/screen-$(printf %03d $t)s.png')" 2>/dev/null
  rm -f "$work/s.ppm"
done
kill "$qpid" 2>/dev/null || true; wait "$qpid" 2>/dev/null || true

log=$OUT/serial.log
{
  echo "btogsOS live boot test: $(basename "$ISO"), ${SECS}s, KVM $([[ -w /dev/kvm ]] && echo yes || echo no)"
  echo
  echo "== Milestones"
  for m in "Run /init" "filesystem.squashfs" "Reached target.*Basic System" "Startup finished" \
           "Started.*sddm\|Simple Desktop Display Manager" "Reached target.*Graphical\|graphical.target"; do
    if grep -aq "$m" "$log"; then echo "  ok      $m"; else echo "  MISSING $m"; fi
  done
  grep -aq "login: " "$log" && echo "  note    a text login prompt appeared on the serial console (normal; check screenshots for the desktop)"
  echo
  echo "== Failures"
  grep -a -E "FAILED|Failed to start|failed with result|Kernel panic|Unable to find a medium|\(initramfs\)|Emergency|Dependency failed|segfault|core dumped" "$log" \
    | sed 's/\x1b\[[0-9;]*m//g' | sort -u | head -80 || true
  echo
  echo "== In-system report (failed units, errors)"
  sed -n '/=== BTOGSOS-CI-REPORT BEGIN ===/,/=== BTOGSOS-CI-REPORT END ===/p' "$log" | sed 's/\x1b\[[0-9;]*m//g' || true
  echo
  echo "== Last 60 lines"
  sed 's/\x1b\[[0-9;]*m//g' "$log" | tail -n 60
} >"$OUT/summary.txt"
cat "$OUT/summary.txt"
