#!/bin/sh
# Runs on the live system after Calamares' bootloader step (shellprocess@secureboot).
# Makes sure an installed UEFI system starts through Debian's Microsoft-signed shim, so it
# boots with Secure Boot on: EFI/btogsos/{shimx64,grubx64,mmx64}.efi + a grub.cfg stub,
# and a boot entry "btogsOS" that points at shim. Harmless if grub-install already did it.
# BIOS installs: nothing to do.
set -u
ROOT=${1:?usage: $0 TARGET_ROOT}
log() { echo "btogsos-secureboot: $*"; }

[ -d /sys/firmware/efi ] || { log "BIOS system, nothing to do"; exit 0; }
ESP=$ROOT/boot/efi
DIR=$ESP/EFI/btogsos
SHIM=$ROOT/usr/lib/shim/shimx64.efi.signed
GRUB=$ROOT/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed
[ -f "$SHIM" ] && [ -f "$GRUB" ] || { log "signed shim/GRUB not in the target, skipping"; exit 0; }
mountpoint -q "$ESP" || { log "$ESP is not mounted, skipping"; exit 0; }

mkdir -p "$DIR"
cp -f "$SHIM" "$DIR/shimx64.efi"
cp -f "$GRUB" "$DIR/grubx64.efi"
for mm in "$ROOT/usr/lib/shim/mmx64.efi.signed" "$ROOT/usr/lib/shim/mmx64.efi"; do
  [ -f "$mm" ] && { cp -f "$mm" "$DIR/mmx64.efi"; break; }
done

# The signed GRUB reads grub.cfg from its own folder; point it at /boot/grub.
BOOT_UUID=$(findmnt -no UUID --target "$ROOT/boot")
if [ -n "$BOOT_UUID" ]; then
  BOOT_PREFIX=/boot/grub
  # separate /boot partition: grub.cfg is at /grub on that filesystem
  [ "$(findmnt -no TARGET --target "$ROOT/boot")" = "$ROOT/boot" ] && BOOT_PREFIX=/grub
  cat >"$DIR/grub.cfg" <<CFG
search.fs_uuid $BOOT_UUID root
set prefix=(\$root)'$BOOT_PREFIX'
configfile \$prefix/grub.cfg
CFG
else
  log "could not find the UUID of /boot; leaving grub.cfg as grub-install wrote it"
fi

# Boot entry → shim. Remove older btogsOS entries first (grub-install may have made one
# that points at grubx64.efi, which Secure Boot would refuse).
ESP_DEV=$(findmnt -no SOURCE "$ESP")
DISK=/dev/$(lsblk -no PKNAME "$ESP_DEV" | head -n1)
PART=$(cat "/sys/class/block/$(basename "$ESP_DEV")/partition" 2>/dev/null)
if [ -n "$PART" ] && [ -b "$DISK" ] && command -v efibootmgr >/dev/null; then
  efibootmgr | sed -n 's/^Boot\([0-9A-Fa-f]\{4\}\)\*\{0,1\} \(btogsos\|btogsOS\)\b.*/\1/p' | while read -r n; do
    efibootmgr -q -b "$n" -B || true
  done
  efibootmgr -q -c -d "$DISK" -p "$PART" -L "btogsOS" -l '\EFI\btogsos\shimx64.efi' \
    && log "boot entry btogsOS → shim on $DISK partition $PART" \
    || log "efibootmgr failed; the firmware may still find the system via grub-install's entry"
else
  log "could not work out the EFI partition ($ESP_DEV); boot entry left as is"
fi
exit 0
