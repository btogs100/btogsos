# shellcheck shell=bash
# The ISO's boot setup, done by btogsOS itself instead of left to live-build.
#
# live-build builds the system (squashfs, kernel, initrd). We then write both boot menus
# and rewrite the ISO with the standard hybrid layout Debian's own ISOs use, so it starts:
#   - from a CD/DVD or an ISO file in a VM (VirtualBox, QEMU, GNOME Boxes, VMware, Hyper-V)
#   - from a USB stick written with dd / Rufus (DD mode) / Etcher
#   - with BIOS (ISOLINUX menu) and with UEFI (GRUB menu), Secure Boot on or off.
#
#   iso_setup_boot ISO CHROOT THEMEDIR   rewrite ISO in place
#   sb_check_iso ISO                     check the boot files and signatures inside an ISO
#   boot_test ISO OUTDIR                 boot it in QEMU four ways, save screenshots
#
# Host tools: xorriso, mtools, dosfstools, isolinux, syslinux-common (+ sbsigntool for the
# check, qemu-system-x86 + ovmf for the test).

ISOLINUX_BIN_DIR=/usr/lib/ISOLINUX
SYSLINUX_MOD_DIR=/usr/lib/syslinux/modules/bios

_iso_find() {  # ISO DIR PATTERN -> first matching ISO path (regular files only)
  xorriso -indev "$1" -find "$2" -type f -name "$3" 2>/dev/null \
    | sed -n "s/^'\(.*\)'$/\1/p" | sort | head -n1
}

_boot_append() {
  echo "boot=live components quiet splash username=${LIVE_USER} hostname=${LIVE_HOSTNAME} locales=${LIVE_LOCALE} keyboard-layouts=${LIVE_KEYBOARD} timezone=${LIVE_TIMEZONE}"
}

_grub_menu() {  # THEME TITLE KERNEL INITRD APPEND EXTRA -> grub.cfg on stdout
  local theme=$1 title=$2 kernel=$3 initrd=$4 append=$5 extra=$6 f
  local debug=${append/ quiet splash/}
  echo "# btogsOS live boot menu (written by build.sh)"
  echo "set default=0"
  echo "set timeout=10"
  echo "set timeout_style=menu"
  echo "insmod all_video"
  echo "insmod gfxterm"
  echo "insmod png"
  echo "set gfxmode=auto"
  echo "terminal_output gfxterm"
  for f in "$theme"/*.pf2; do echo "loadfont /boot/grub/btogsos-theme/$(basename "$f")"; done
  echo "set theme=/boot/grub/btogsos-theme/theme.txt"
  echo "export theme"
  local label params
  while IFS='|' read -r label params; do
    echo ""
    echo "menuentry \"${title} (${label})\" --class btogsos {"
    echo "  linux $kernel ${params}${extra}"
    echo "  initrd $initrd"
    echo "}"
  done <<ENTRIES
live|$append
live, safe graphics|$append nomodeset
live, show boot messages|$debug systemd.show_status=1
live, copy to RAM|$append toram
ENTRIES
  echo ""
  echo "if [ \"\$grub_platform\" = \"efi\" ]; then"
  echo "  menuentry \"UEFI Firmware Settings\" { fwsetup }"
  echo "fi"
}

iso_setup_boot() {
  local iso=$1 chroot=$2 theme=$3 tmp
  local shim=$chroot/usr/lib/shim/shimx64.efi.signed
  local grub=$chroot/usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed
  local mm
  mm=$(compgen -G "$chroot/usr/lib/shim/mmx64.efi.signed" || compgen -G "$chroot/usr/lib/shim/mmx64.efi" || true)
  [[ -f $shim && -f $grub ]] \
    || die "Signed shim/GRUB missing in the image ($shim, $grub)." \
           "shim-signed and grub-efi-amd64-signed are in config/packages/system.list; check build/logs/lb-build.log."
  [[ -f $ISOLINUX_BIN_DIR/isolinux.bin && -f $ISOLINUX_BIN_DIR/isohdpfx.bin && -f $SYSLINUX_MOD_DIR/vesamenu.c32 ]] \
    || die "ISOLINUX files missing on the build machine." "Run: ./build.sh deps"
  [[ -f $theme/theme.txt ]] || die "GRUB theme not found at $theme."

  local kernel initrd
  kernel=$(_iso_find "$iso" /live 'vmlinuz*')
  initrd=$(_iso_find "$iso" /live 'initrd.img*')
  [[ -n $kernel && -n $initrd ]] || die "No kernel/initrd under /live in the ISO; live-build's output is incomplete."
  log "Boot setup: kernel $kernel, initrd $initrd"

  tmp=$(mktemp -d -p "${BTOS_BUILD:-/tmp}")
  local append title
  append=$(_boot_append)
  title="${BTOS_NAME} ${BTOS_VERSION}"

  # ── UEFI: GRUB menu ──────────────────────────────────────────────────────
  # The signed "CD" GRUB (gcdx64) finds the medium by /.disk/info and reads
  # /boot/grub/grub.cfg from it. With Secure Boot on it can't load the .pf2 fonts and
  # uses its built-in one; the theme is made to look right either way.
  mkdir -p "$tmp/grub"
  _grub_menu "$theme" "$title" "$kernel" "$initrd" "$append" "" >"$tmp/grub/grub.cfg"
  # loopback.cfg: used when a boot manager (GRUB, Ventoy, …) starts the ISO file itself.
  _grub_menu "$theme" "$title" "$kernel" "$initrd" "$append" " findiso=\${iso_path}" >"$tmp/grub/loopback.cfg"

  # FAT image the firmware starts from (El Torito EFI image and the USB's EFI partition).
  mkdir -p "$tmp/efi/EFI/boot"
  cp "$shim" "$tmp/efi/EFI/boot/bootx64.efi"
  cp "$grub" "$tmp/efi/EFI/boot/grubx64.efi"
  [[ -n $mm ]] && cp "$mm" "$tmp/efi/EFI/boot/mmx64.efi"
  local kb=$(( $(du -sk "$tmp/efi" | cut -f1) + 1024 ))
  dd if=/dev/zero of="$tmp/efi.img" bs=1k count="$kb" status=none
  mkfs.vfat -n BTOS_EFI "$tmp/efi.img" >/dev/null
  mcopy -s -i "$tmp/efi.img" "$tmp/efi/EFI" ::/

  # ── BIOS: ISOLINUX menu ──────────────────────────────────────────────────
  mkdir -p "$tmp/isolinux"
  cp "$ISOLINUX_BIN_DIR/isolinux.bin" "$tmp/isolinux/"
  for f in ldlinux.c32 libcom32.c32 libutil.c32 vesamenu.c32; do cp "$SYSLINUX_MOD_DIR/$f" "$tmp/isolinux/"; done
  cp "$theme/isolinux-splash.png" "$tmp/isolinux/splash.png"
  cat >"$tmp/isolinux/isolinux.cfg" <<EOF
# btogsOS live boot menu, BIOS (written by build.sh)
UI vesamenu.c32
PROMPT 0
TIMEOUT 100
DEFAULT live
MENU TITLE
MENU BACKGROUND splash.png
MENU RESOLUTION 640 480
MENU WIDTH 80
MENU MARGIN 18
MENU ROWS 5
MENU VSHIFT 12
MENU TABMSGROW 19
MENU TIMEOUTROW 18
MENU HELPMSGROW 21
MENU TABMSG Tab: edit options
MENU COLOR screen       37;40 #00000000 #00000000 none
MENU COLOR border       30;40 #00000000 #00000000 none
MENU COLOR title        1;37  #ffe2e3e5 #00000000 none
MENU COLOR unsel        37;40 #ffc9cbcf #00000000 none
MENU COLOR sel          7;37  #ff1e1f22 #ffff7a1a none
MENU COLOR hotkey       37;40 #ffc9cbcf #00000000 none
MENU COLOR hotsel       7;37  #ff1e1f22 #ffff7a1a none
MENU COLOR timeout_msg  37;40 #ff9a9da3 #00000000 none
MENU COLOR timeout      1;37  #ff2ec4d6 #00000000 none
MENU COLOR tabmsg       37;40 #ff6b6e74 #00000000 none
MENU COLOR cmdmark      1;36  #ff2ec4d6 #00000000 none
MENU COLOR cmdline      37;40 #ffe2e3e5 #00000000 none

LABEL live
  MENU LABEL ${title} (live)
  LINUX $kernel
  INITRD $initrd
  APPEND $append

LABEL safe
  MENU LABEL ${title} (live, safe graphics)
  LINUX $kernel
  INITRD $initrd
  APPEND $append nomodeset

LABEL debug
  MENU LABEL ${title} (live, show boot messages)
  LINUX $kernel
  INITRD $initrd
  APPEND ${append/ quiet splash/} systemd.show_status=1

LABEL toram
  MENU LABEL ${title} (live, copy to RAM)
  LINUX $kernel
  INITRD $initrd
  APPEND $append toram
EOF

  # gcdx64 looks for /.disk/info to find the medium; live-build writes one, make sure.
  mkdir -p "$tmp/disk"
  echo "${title} amd64 live $(date -u +%Y%m%d)" >"$tmp/disk/info"

  # ── Rewrite the ISO with fresh boot records ─────────────────────────────
  local args=(
    -map "$tmp/grub/grub.cfg" /boot/grub/grub.cfg
    -map "$tmp/grub/grub.cfg" /boot/grub/x86_64-efi/grub.cfg
    -map "$tmp/grub/loopback.cfg" /boot/grub/loopback.cfg
    -map "$theme" /boot/grub/btogsos-theme
    -map "$tmp/efi.img" /boot/grub/efi.img
    -map "$tmp/efi/EFI" /EFI
    -map "$tmp/isolinux" /isolinux
    -map "$tmp/disk/info" /.disk/info
    -boot_image any discard
    -boot_image isolinux system_area="$ISOLINUX_BIN_DIR/isohdpfx.bin"
    -boot_image isolinux bin_path=/isolinux/isolinux.bin
    -boot_image isolinux cat_path=/isolinux/boot.cat
    -boot_image isolinux load_size=2048
    -boot_image any boot_info_table=on
    -boot_image any next
    -boot_image any efi_path=/boot/grub/efi.img
    -boot_image isolinux partition_entry=gpt_basdat
  )
  # Remove live-build's own menus, theme and EFI tree, so no firmware, USB writer (Rufus
  # ISO mode copies files instead of the image) or boot manager can end up in them.
  # Without this, some machines showed live-build's Debian menu instead of ours.
  local old rm=()
  while IFS= read -r old; do
    [[ -n $old ]] && rm+=("$old")
  done < <(
    xorriso -indev "$iso" -find /boot/grub -type f -name '*.cfg' 2>/dev/null
    xorriso -indev "$iso" -find /boot/grub -maxdepth 1 -name 'splash.*' 2>/dev/null
    xorriso -indev "$iso" -find /boot/grub -maxdepth 1 -name 'live-theme' 2>/dev/null
    xorriso -indev "$iso" -find / -maxdepth 1 -name 'isolinux' 2>/dev/null
    xorriso -indev "$iso" -find / -maxdepth 1 -name 'syslinux' 2>/dev/null
    xorriso -indev "$iso" -find / -maxdepth 1 -name '[Ee][Ff][Ii]' 2>/dev/null
  )
  local clean=()
  for old in "${rm[@]}"; do
    old=${old#\'}; old=${old%\'}
    [[ $old == /* ]] && clean+=("$old")
  done
  ((${#clean[@]})) && args=(-rm_r "${clean[@]}" -- "${args[@]}")
  xorriso -indev "$iso" -outdev "$tmp/new.iso" "${args[@]}" -commit >"$tmp/xorriso.log" 2>&1 \
    || { tail -n 25 "$tmp/xorriso.log" >&2; rm -rf "$tmp"; die "Could not write the ISO's boot setup."; }
  mv -f "$tmp/new.iso" "$iso"
  rm -rf "$tmp"
  ok "Boot setup: BIOS (ISOLINUX) + UEFI (signed shim → GRUB), CD and USB"
}

sb_check_iso() {
  local iso=$1 tmp rc=0 f
  tmp=$(mktemp -d -p "${BTOS_BUILD:-/tmp}")
  local report
  report=$(xorriso -indev "$iso" -report_el_torito plain 2>/dev/null)
  grep -q 'BIOS.*y\|El Torito boot img :   1  BIOS' <<<"$report" \
    && ok "Boot: BIOS boot image present" || { warn "Boot: no BIOS boot image in the ISO"; rc=1; }
  grep -q 'UEFI' <<<"$report" \
    && ok "Boot: UEFI boot image present" || { warn "Boot: no UEFI boot image in the ISO"; rc=1; }
  xorriso -indev "$iso" -report_system_area plain 2>/dev/null | grep -q 'GPT\|MBR partition table' \
    && ok "Boot: partition table for USB sticks present" || { warn "Boot: no MBR/GPT (won't start from a USB stick)"; rc=1; }

  if xorriso -osirrox on -indev "$iso" -extract /boot/grub/efi.img "$tmp/efi.img" >/dev/null 2>&1; then
    for f in bootx64.efi grubx64.efi; do
      mcopy -n -i "$tmp/efi.img" "::EFI/boot/$f" "$tmp/$f" 2>/dev/null \
        || { warn "Secure Boot: EFI/boot/$f missing from the EFI image"; rc=1; }
    done
    if [[ -f $tmp/bootx64.efi ]]; then
      if command -v sbverify >/dev/null; then
        sbverify --list "$tmp/bootx64.efi" 2>/dev/null | grep -q "Microsoft" \
          && ok "Secure Boot: bootx64.efi is shim, signed by Microsoft" \
          || { warn "Secure Boot: bootx64.efi is NOT Microsoft-signed"; rc=1; }
      elif grep -qa "Microsoft Corporation UEFI CA" "$tmp/bootx64.efi"; then
        ok "Secure Boot: bootx64.efi carries a Microsoft signature"
      else
        warn "Secure Boot: bootx64.efi has no Microsoft signature"; rc=1
      fi
    fi
    if [[ -f $tmp/grubx64.efi ]] && command -v sbverify >/dev/null; then
      sbverify --list "$tmp/grubx64.efi" 2>/dev/null | grep -q "signature 1" \
        && ok "Secure Boot: grubx64.efi is signed" \
        || { warn "Secure Boot: grubx64.efi is not signed"; rc=1; }
    fi
  else
    warn "Boot: /boot/grub/efi.img missing"; rc=1
  fi
  rm -rf "$tmp"
  return $rc
}

_qemu_shot() {  # NAME OUT.png TIMEOUT qemu-args...   -> 0 if the btogsOS menu appeared
  # Screenshots every 2 s until the menu's orange selection bar shows up (BIOS and UEFI
  # menus both have it), so it works on fast (KVM) and slow (no KVM) machines alike.
  local name=$1 out=$2 secs=$3; shift 3
  local mon; mon=$(mktemp -u -p "${BTOS_BUILD:-/tmp}" mon.XXXX)
  qemu-system-x86_64 "$@" -m 2048 -display none -vga std -monitor "unix:$mon,server,nowait" 2>/dev/null &
  local pid=$! rc=0
  python3 - "$mon" "$out" "$secs" <<'PY' || rc=1
import os, socket, sys, time
mon, out, limit = sys.argv[1], sys.argv[2], float(sys.argv[3])
ppm = out + ".ppm"
def shot():
    s = socket.socket(socket.AF_UNIX); s.connect(mon)
    s.send(f"screendump {ppm}\n".encode()); time.sleep(1); s.close()
    with open(ppm, "rb") as f: data = f.read()
    # binary PPM: "P6\n<w> <h>\n255\n" then RGB
    parts = data.split(b"\n", 3)
    w, h = map(int, parts[1].split()); px = parts[3]
    return w, h, px
def orange(px):
    n = 0
    for i in range(0, len(px) - 2, 3 * 7):
        r, g, b = px[i], px[i + 1], px[i + 2]
        if r > 200 and 90 < g < 150 and b < 70: n += 1
    return n
t0 = time.time(); found = False; last = None
while time.time() - t0 < limit:
    time.sleep(2)
    try: last = shot()
    except (OSError, ValueError, IndexError): continue
    if orange(last[2]) > 150: found = True; break
if last:
    try:
        from PIL import Image
        Image.frombytes("RGB", (last[0], last[1]), last[2]).save(out)
    except ImportError:
        os.replace(ppm, out[:-4] + ".ppm")
if os.path.exists(ppm): os.remove(ppm)
sys.exit(0 if found else 1)
PY
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
  rm -f "$mon"
  if ((rc == 0)); then ok "  $name: menu appeared  (${out#"$BTOS_ROOT"/})"
  else warn "  $name: no btogsOS menu within ${secs}s  (last screen: ${out#"$BTOS_ROOT"/})"; fi
  return $rc
}

boot_test() {
  local iso=$1 outdir=$2 code vars tmp
  [[ -f $iso ]] || die "No ISO at $iso." "Run: ./build.sh"
  need_cmd qemu-system-x86_64 "sudo apt install qemu-system-x86 ovmf"
  code=$(compgen -G /usr/share/OVMF/OVMF_CODE_4M.secboot.fd || compgen -G /usr/share/OVMF/OVMF_CODE_4M.ms.fd || true)
  vars=$(compgen -G /usr/share/OVMF/OVMF_VARS_4M.ms.fd || true)
  [[ -n $code && -n $vars ]] || die "OVMF Secure Boot firmware not found." "sudo apt install ovmf"
  mkdir -p "$outdir"
  tmp=$(mktemp -d -p "${BTOS_BUILD:-/tmp}")
  local accel=()
  [[ -w /dev/kvm ]] && accel=(-enable-kvm -cpu host)
  # shellcheck disable=SC2054  # commas belong to QEMU's option syntax
  local uefi=(-machine q35,smm=on -global driver=cfi.pflash01,property=secure,value=on
              -drive "if=pflash,format=raw,unit=0,file=$code,readonly=on")
  local fails=0
  log "Booting the ISO four ways (1–6 minutes)…"
  _qemu_shot "BIOS, as a DVD"            "$outdir/boot-bios-dvd.png" 90 "${accel[@]}" -cdrom "$iso" || fails=$((fails + 1))
  _qemu_shot "BIOS, as a USB stick"      "$outdir/boot-bios-usb.png" 90 "${accel[@]}" \
    -drive "if=none,id=stick,format=raw,file=$iso,readonly=on" -device qemu-xhci -device usb-storage,drive=stick || fails=$((fails + 1))
  cp "$vars" "$tmp/v1.fd"
  _qemu_shot "UEFI + Secure Boot, DVD"   "$outdir/boot-uefi-sb-dvd.png" 150 "${accel[@]}" "${uefi[@]}" \
    -drive "if=pflash,format=raw,unit=1,file=$tmp/v1.fd" -cdrom "$iso" || fails=$((fails + 1))
  cp "$vars" "$tmp/v2.fd"
  _qemu_shot "UEFI + Secure Boot, USB"   "$outdir/boot-uefi-sb-usb.png" 150 "${accel[@]}" "${uefi[@]}" \
    -drive "if=pflash,format=raw,unit=1,file=$tmp/v2.fd" \
    -drive "if=none,id=stick,format=raw,file=$iso,readonly=on" -device qemu-xhci -device usb-storage,drive=stick || fails=$((fails + 1))
  rm -rf "$tmp"
  ((fails == 0)) || die "$fails of 4 boot tests failed; screenshots in ${outdir#"$BTOS_ROOT"/}."
  ok "All four boot tests passed (BIOS and UEFI with Secure Boot, as DVD and as USB stick)."
}
