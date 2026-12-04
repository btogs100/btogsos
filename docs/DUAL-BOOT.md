# Dual boot btogsOS with Ubuntu on the 32 GB eMMC

This is manual on purpose. Nothing in `build.sh` touches disks. Read it all once
before starting. **If anything looks different from what is described here (LVM,
encryption, extra partitions), stop and ask before changing partitions.**

Device names: the Chromebook 3110's internal storage is usually `/dev/mmcblk0`
(partitions `mmcblk0p1`, `mmcblk0p2`, …). Your USB stick will be `/dev/sdX`.
Always confirm with `lsblk` before running any command that takes a device.

---

## 0. What you need

- The btogsOS ISO written to a USB stick (≥ 4 GB) — see `./build.sh verify`.
- An external drive with **≥ 32 GB free** for the full backup (step 1).
- Charger plugged in. Don't do this on battery.
- Intel ME must be enabled in MrChromebox firmware settings (audio DSP needs it).

## 1. Backup first (do not skip)

Boot the **btogsOS live USB** (at power-on press Esc → Boot Manager → USB). Don't
back up a running Ubuntu: a live system guarantees a consistent image.

```bash
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT        # identify eMMC and backup drive
# Mount your external drive (example: /dev/sda1)
sudo mkdir -p /mnt/backup && sudo mount /dev/sda1 /mnt/backup

# Full image of the eMMC, compressed (reads only from mmcblk0):
sudo dd if=/dev/mmcblk0 bs=4M status=progress conv=sync,noerror | zstd -T0 -o /mnt/backup/mmcblk0-$(date +%F).img.zst
# Partition table on its own (tiny, very handy):
sudo sfdisk --dump /dev/mmcblk0 > /mnt/backup/mmcblk0-table-$(date +%F).sfdisk
sync
# Check that the image is readable:
zstd -t /mnt/backup/mmcblk0-*.img.zst && echo "backup OK"
```

Also copy your personal files (`/home/<you>`) separately. Restoring the full image
(only if everything goes wrong):
`zstd -dc mmcblk0-DATE.img.zst | sudo dd of=/dev/mmcblk0 bs=4M status=progress conv=fsync`.

## 2. Look at the current layout

Still on the live USB:

```bash
sudo fdisk -l /dev/mmcblk0
lsblk -f /dev/mmcblk0
sudo efibootmgr -v
```

A default Ubuntu install typically looks like:

| Partition | Size | Type | Mount in Ubuntu |
|---|---|---|---|
| mmcblk0p1 | ~1 GB | vfat (EFI System) | /boot/efi |
| mmcblk0p2 | ~28 GB | ext4 | / |

If p2 is `crypto_LUKS` or `LVM2_member`, **stop**: shrinking needs extra steps.

Check how much Ubuntu actually uses:

```bash
sudo mkdir -p /mnt/ubuntu && sudo mount -o ro /dev/mmcblk0p2 /mnt/ubuntu
df -h /mnt/ubuntu && sudo umount /mnt/ubuntu
```

## 3. Partition plan (29 GiB usable)

| Partition | Size | Filesystem | For |
|---|---|---|---|
| p1 (existing) | ~1 GB | vfat | shared EFI System Partition: **keep, do not format** |
| p2 (shrunk) | **14 GiB** | ext4 | Ubuntu (needs ≤ ~11 GiB used today) |
| p3 (new) | **rest, ~14 GiB** | ext4 | btogsOS `/` (installs to ~6–7 GB) |

No swap partitions: both systems can use zram or a swap file. Adjust the split if
Ubuntu uses more space, but give btogsOS ≥ 12 GiB.

## 4. Shrink Ubuntu (from the live USB, Ubuntu NOT running)

Graphical: open **KDE Partition Manager** on the live system (it's live-only), pick
`mmcblk0p2` → Resize/Move → new size 14 GiB, keep it at the **start**, Apply.

Command line (same result):

```bash
sudo e2fsck -f /dev/mmcblk0p2               # must finish without errors
sudo resize2fs /dev/mmcblk0p2 13G           # shrink the filesystem a bit BELOW the target
sudo parted /dev/mmcblk0 unit GiB print     # note p2's start
sudo parted /dev/mmcblk0 resizepart 2 <START+14>GiB   # end of p2; confirm the warning
sudo resize2fs /dev/mmcblk0p2               # grow the fs to fill exactly 14 GiB
sudo e2fsck -f /dev/mmcblk0p2
```

Then reboot into Ubuntu once to confirm it still works before installing btogsOS.

## 5. Install btogsOS

Boot the live USB. In **btogsOS Welcome** choose **Install btogsOS**: "Before you install"
should list *Ubuntu … on mmcblk0p2*. Press **Start the installer**. At **Partitions** choose
**Manual partitioning**:

1. Select the free space → **Create** → ext4, mount point `/`, label `btogsOS`.
2. Select the existing EFI partition (p1) → **Edit** → mount point `/boot/efi`,
   **Keep** (do *not* tick Format).
3. Don't touch p2 (Ubuntu).
4. Bootloader location: the EFI system partition.

The installer adds its own boot entry `btogsos` and leaves Ubuntu's entry and the
fallback loader alone (`installEFIFallback: false`).

## 6. First boot and GRUB

- btogsOS's GRUB shows **btogsOS** and **Ubuntu** (os-prober is enabled through
  `/etc/default/grub.d/btogsos.cfg`). If Ubuntu is missing: `sudo update-grub`.
- Choose which GRUB starts first:
  ```bash
  sudo efibootmgr                 # e.g. Boot0001* ubuntu, Boot0002* btogsos
  sudo efibootmgr -o 0002,0001    # btogsOS first
  ```
  MrChromebox firmware stores these entries. If your firmware ignores them, press
  Esc at power-on for the one-time Boot Manager.
- Ubuntu's own GRUB can list btogsOS too (`sudo update-grub` in Ubuntu).

On a Chromebook, check audio and keys:
`sudo /usr/lib/btogsos/chromebook-setup --status`.

## 7. Rollback (remove btogsOS, give the space back to Ubuntu)

1. Boot **Ubuntu**, then remove btogsOS's boot entry and files on the shared ESP:
   ```bash
   sudo efibootmgr                     # find the btogsos entry number, e.g. 0002
   sudo efibootmgr -b 0002 -B
   sudo rm -rf /boot/efi/EFI/btogsos
   sudo update-grub
   ```
2. Boot the **live USB**, delete `mmcblk0p3`, then grow Ubuntu:
   ```bash
   sudo parted /dev/mmcblk0 rm 3
   sudo parted /dev/mmcblk0 resizepart 2 100%
   sudo e2fsck -f /dev/mmcblk0p2 && sudo resize2fs /dev/mmcblk0p2
   ```
3. If anything is broken beyond that, restore the image from step 1.
