#!/usr/bin/env bash
# Boot the Arch ISO's live system in QEMU, record start-up (serial log + a screenshot
# every 30 s) and summarise. Used by .github/workflows/build-arch.yml.
#   arch/ci-live-test.sh ISO OUTDIR [SECONDS]
set -Eeuo pipefail
ISO=${1:?ISO}; OUT=${2:?OUTDIR}; SECS=${3:-300}
mkdir -p "$OUT"; work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
label=$(xorriso -indev "$ISO" -pvd_info 2>/dev/null | sed -n 's/^Volume Id *: *//p' | head -n1)
xorriso -osirrox on -indev "$ISO" -extract /arch/boot/x86_64/vmlinuz-linux "$work/vmlinuz" \
  -extract /arch/boot/x86_64/initramfs-linux.img "$work/initrd" >/dev/null 2>&1
append="archisobasedir=arch archisolabel=$label console=tty0 console=ttyS0,115200 systemd.show_status=1 btogsos.ci"
accel=(); [[ -w /dev/kvm ]] && accel=(-enable-kvm -cpu host)
echo "Booting (label $label, KVM: $([[ -w /dev/kvm ]] && echo yes || echo no)) for ${SECS}s"
qemu-system-x86_64 "${accel[@]}" -m 4096 -smp 2 -vga virtio -display none \
  -kernel "$work/vmlinuz" -initrd "$work/initrd" -append "$append" \
  -drive "file=$ISO,media=cdrom,readonly=on" -netdev user,id=n0 -device virtio-net-pci,netdev=n0 \
  -serial "file:$OUT/serial.log" -monitor "unix:$work/mon,server,nowait" 2>/dev/null &
q=$!
t=0
while ((t < SECS)) && kill -0 $q 2>/dev/null; do
  sleep 30; t=$((t + 30))
  python3 - "$work/mon" "$work/s.ppm" <<'PY' || true
import socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); s.send(f"screendump {sys.argv[2]}\n".encode()); time.sleep(1.5)
PY
  [[ -f $work/s.ppm ]] && python3 -c "from PIL import Image; Image.open('$work/s.ppm').save('$OUT/screen-$(printf %03d $t)s.png')" 2>/dev/null
  rm -f "$work/s.ppm"
done
kill $q 2>/dev/null || true; wait $q 2>/dev/null || true
log=$OUT/serial.log
{
  echo "btogsOS Arch live boot test: $(basename "$ISO"), ${SECS}s"
  echo; echo "== Milestones"
  for m in "Run /init" "airootfs" "Reached target.*Basic System" "btogsOS live session setup" \
           "Simple Desktop Display Manager" "Reached target.*Graphical" "Startup finished"; do
    grep -aq "$m" "$log" && echo "  ok      $m" || echo "  MISSING $m"
  done
  echo; echo "== Failures"
  sed 's/\x1b\[[0-9;]*m//g' "$log" | grep -a -E "FAILED|Failed to start|failed with result|Kernel panic|emergency|Dependency failed|segfault|core dumped" | sort -u | head -60 || true
  echo; echo "== In-system report (failed units, errors)"
  sed -n '/=== BTOGSOS-CI-REPORT BEGIN ===/,/=== BTOGSOS-CI-REPORT END ===/p' "$log" | sed 's/\x1b\[[0-9;]*m//g' || true
  echo; echo "== Last 50 lines"
  sed 's/\x1b\[[0-9;]*m//g' "$log" | tail -n 50
} >"$OUT/summary.txt"
cat "$OUT/summary.txt"
