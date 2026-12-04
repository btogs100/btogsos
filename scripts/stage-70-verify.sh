# shellcheck shell=bash
# Stage: verify — read-only inspection of the finished ISO.

stage_verify() {
  stage "Verify the ISO"
  local iso="$BTOS_OUT/${BTOS_ID}-${BTOS_VERSION}-${ARCH}.iso"
  [[ -f $iso ]] || die "No ISO at ${iso#"$BTOS_ROOT"/}." "Run: ./build.sh iso"
  need_cmd xorriso

  (cd "$BTOS_OUT" && sha256sum -c "$(basename "$iso").sha256" >/dev/null) \
    && ok "SHA-256 matches" || die "SHA-256 mismatch: the ISO changed after it was built."

  local size_mb; size_mb=$(($(stat -c %s "$iso") / 1048576))
  ((size_mb < 4096)) && ok "Size ${size_mb} MB (fits a 4 GB stick)" || warn "ISO is ${size_mb} MB"

  local listing; listing=$(xorriso -indev "$iso" -find / -type f 2>/dev/null)
  local need
  # bootx64.efi is Microsoft-signed shim, grubx64.efi the Debian-signed GRUB (Secure Boot).
  # (kernel and initrd may carry the version in their names, e.g. /live/vmlinuz-6.12.x-amd64)
  for need in /live/filesystem.squashfs /live/vmlinuz /live/initrd.img /EFI/boot/bootx64.efi /EFI/boot/grubx64.efi \
              /boot/grub/grub.cfg /isolinux/isolinux.cfg; do
    grep -q "^'\?${need}[^/']*'\?$" <<<"$listing" && ok "contains $need" || warn "missing $need"
  done

  sb_check_iso "$iso" || true

  # Peek inside the squashfs without mounting anything.
  local tmp="$BTOS_BUILD/verify"; safe_rm "$tmp"; mkdir -p "$tmp"
  xorriso -osirrox on -indev "$iso" -extract /live/filesystem.squashfs "$tmp/fs.squashfs" >/dev/null 2>&1 \
    || { warn "Could not extract the squashfs for inspection."; return 0; }
  if command -v unsquashfs >/dev/null; then
    log "/etc/os-release inside the image:"
    unsquashfs -cat "$tmp/fs.squashfs" etc/os-release 2>/dev/null | sed 's/^/    /' >&2 || true
    local files; files=$(unsquashfs -l "$tmp/fs.squashfs" 2>/dev/null)
    for need in usr/bin/btos-settings usr/bin/btosctl usr/share/plasma/look-and-feel/org.btogsos.desktop \
                usr/share/color-schemes/BtogsOSDark.colors usr/share/aurorae/themes/btogsos-dark \
                etc/calamares/settings.conf usr/share/plymouth/themes/btogsos usr/bin/btos-welcome \
                usr/share/plasma/plasmoids/org.kde.plasma.kickerdash \
                usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/draganddrop \
                usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/kquickcontrolsaddons \
                usr/lib/shim/shimx64.efi.signed; do
      grep -q "/$need\$" <<<"$files" && ok "image has /$need" || warn "image lacks /$need"
    done
    local pkgs; pkgs=$(unsquashfs -cat "$tmp/fs.squashfs" var/lib/dpkg/status 2>/dev/null | awk '/^Package: / {print $2}')
    # akonadi: must not be there. nvidia: the driver must not be there (firmware for the
    # open nouveau driver, firmware-nvidia-graphics, is wanted). baloo: its libraries come
    # in as dependencies of Dolphin/Plasma; indexing itself is off (/etc/xdg/baloofilerc).
    local hits
    hits=$(grep -iE '^[a-z0-9.+-]*akonadi' <<<"$pkgs" | head -3 | tr '\n' ' ' || true)
    [[ -z $hits ]] && ok "no akonadi packages" || warn "image contains akonadi packages: $hits"
    hits=$(grep -iE '^[a-z0-9.+-]*nvidia' <<<"$pkgs" | grep -v '^firmware-nvidia-graphics$' | head -3 | tr '\n' ' ' || true)
    [[ -z $hits ]] && ok "no NVIDIA driver packages" || warn "image contains NVIDIA driver packages: $hits"
    if unsquashfs -cat "$tmp/fs.squashfs" etc/xdg/baloofilerc 2>/dev/null | grep -q 'Indexing-Enabled=false'; then
      ok "file indexing (baloo) is switched off"
    else
      warn "file indexing (baloo) is not switched off in /etc/xdg/baloofilerc"
    fi
  fi
  safe_rm "$tmp"

  cat >&2 <<EOF

${C_OR}Next: test before touching the Chromebook${C_RST}
  0. Automatic: ./build.sh boottest   (needs qemu-system-x86 + ovmf; boots the ISO as DVD and
     as USB stick, with BIOS and with UEFI + Secure Boot, and checks the menu appears)
  1. VirtualBox: New VM → Type Linux, Version Debian (64-bit), 4096 MB RAM, 2+ CPUs, 25 GB disk.
     Attach the ISO to the VM's optical drive (Settings → Storage → the empty CD → choose the ISO).
     Works with "Enable EFI" off (BIOS menu) and on (GRUB menu). With EFI on, Secure Boot can be on.
     Settings → Display → Graphics Controller: VMSVGA, Video Memory 128 MB.
  2. Write to a USB stick from Linux:  lsblk   (find the stick, e.g. /dev/sdX — NOT your disk)
     sudo dd if="$iso" of=/dev/sdX bs=4M status=progress conv=fsync
     On Windows use Rufus (DD mode) or balenaEtcher.
  3. Live-boot the Chromebook from USB first. Do not install until docs/DUAL-BOOT.md step 1 (backup) is done.
  Secure Boot can stay on: the stick boots through Debian's Microsoft-signed shim.
EOF
}

stage_clean() {
  stage "Clean"
  if [[ -d $BTOS_BUILD/live ]]; then
    (cd "$BTOS_BUILD/live" && as_root lb clean --purge >/dev/null 2>&1) || true
  fi
  local keep_logs="$BTOS_BUILD/logs"
  find "$BTOS_BUILD" -mindepth 1 -maxdepth 1 ! -path "$keep_logs" -print0 | while IFS= read -r -d '' p; do safe_rm "$p"; done
  ok "build/ cleaned (logs kept; out/, repo/ and keys/ untouched)"
}
