# Things to verify

What was checked while writing this, and what you should confirm on the real system.
Each item says how. Report anything that differs and I'll give you the fix.

## Already checked

- **Package names** exist in trixie: `keyd` (2.5.0), `firmware-intel-graphics`
  (non-free-firmware), `libkf6config-bin` (provides kwriteconfig6/kreadconfig6),
  `calamares` (3.3, Qt 6). On trixie, Aurorae is inside kwin; the separate
  `kwin-style-aurorae` only exists from Plasma 6.4.90, so it's not listed.
- **All other names** are checked by `./build.sh check` against the real archive
  before anything is built. It fails with the list of bad names.
- **Packaging**: all seven `.deb`s were test-built with dpkg-buildpackage + lintian.
- **Generated SVGs**: panel frames, task indicators, and Aurorae decorations were
  rendered and recomposed with a 9-slice simulator (corners line up, dot is centred,
  vertical dock puts the indicator on the side).
- **Layout scripts**: all four presets were executed against a mock of Plasma's
  scripting API (correct widgets, order, removal of old panels, pinned apps kept).
- **Contrast** (`/usr/share/doc/btogsos-theme/contrast-report.txt`): dark text 10.1:1,
  dark onAccent 6.3:1. Light: white on `#E0620A` is only 3.55:1, so light-theme
  selections use `#BF5309` (4.71:1, AA) and `#E0620A` stays for dots, focus and icons.
- **Folder colour**: Papirus `orange` (#DD772F) is the closest to `#FF7A1A` (distance 66).
  `deeporange` is `#E95420` (Ubuntu's orange) and `yaru` is Ubuntu's own, so both
  are excluded. Override with `FOLDER_COLOR` in config/build.conf.

- **Cyan** (`#2EC4D6` dark / `#0A7380` light) passes AA everywhere it carries text:
  links 8.95:1 (dark) and 5.01–5.56:1 (light). It reaches the dock through
  `ColorScheme-ButtonFocus`, one of the colour classes KDE documents for Plasma SVGs.
- **Welcome wizard** was rendered offscreen with PyQt6 (both pages, focus handling, checks).
- **NVIDIA option** was tested with simulated cards (RTX 5060 Ti → open modules, GTX 1060 → Debian
  driver, GT 710 → unsupported, none → hidden): the checkbox and its hand-off flag, and the helper's
  offline, too-old, and successful first-boot paths (with stand-in apt/dkms). The real download and
  module build can only be tested on your PC.

## To verify on the built system

Run these in the live session or after installing.

| # | What | How to check |
|---|---|---|
| 1 | Plasma scripting supports `floating`, `lengthMode`, `screen` | `btosctl doctor` → "panel scripting: floating=true lengthMode=true …" |
| 2 | Kickoff/Kicker config keys (`favoritesDisplay`, `applicationsDisplay`, `systemFavorites`, `favorites`, `icon`) | `grep -o 'name="[^"]*"' /usr/share/plasma/plasmoids/org.kde.plasma.kickoff/contents/config/main.xml` (same for `org.kde.plasma.kicker`) |
| 3 | Task Manager keys `launchers`, `groupingStrategy`, `iconSpacing`, `showOnlyCurrentScreen` | `grep -o 'name="[^"]*"' /usr/share/plasma/plasmoids/org.kde.plasma.taskmanager/contents/config/main.xml` |
| 4 | Digital Clock keys `use24hFormat` (0/1/2), `showDate` in group Appearance | `grep -B2 -A6 use24hFormat /usr/share/plasma/plasmoids/org.kde.plasma.digitalclock/contents/config/main.xml` |
| 5 | System tray `hiddenItems` on the inner containment | Set "Tray items" in BtOS Settings; check `grep hiddenItems ~/.config/plasma-org.kde.plasma.desktop-appletsrc` |
| 6 | `panelOpacity` key in plasmashellrc | Change opacity in the stock panel editor, then `grep -A3 PlasmaViews ~/.config/plasmashellrc` |
| 7 | Task indicator element names match Plasma 6.3 | `zcat /usr/share/plasma/desktoptheme/default/widgets/tasks.svgz \| grep -o 'id="[^"]*"' \| sort -u \| head -50`; the per-user theme mirrors these automatically |
| 8 | Aurorae theme loads and buttons are on the right | System Settings → Window Decorations shows "btogsOS Dark"; `kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme` |
| 9 | KWin blur keys | `kreadconfig6 --file kwinrc --group Effect-blur --key BlurStrength` after changing blur in System Settings |
| 10 | Firefox ESR reads `/etc/firefox/policies/policies.json` | Open `about:policies` in Firefox: should list Homepage etc. If empty, also copy it to `/usr/lib/firefox-esr/distribution/policies.json` |
| 11 | Info Center logo key (`kcm-about-distrorc` LogoPath/Website) | Info Center → About this System shows the BtOS logo |
| 12 | Wallpaper dark/light variants (`images_dark/`) | Switch dark/light mode: the wallpaper should switch too |
| 13 | Calamares finds its modules with `modules-search: [ local ]` | live-build log shows the module dir; Calamares starts and lists all steps. If not, add `/usr/lib/x86_64-linux-gnu/calamares/modules` to `modules-search` |
| 14 | Calamares keys in partition/bootloader/mount confs | Run `sudo calamares -d` in the live session; warnings about unknown keys show in the terminal |
| 15 | live-build accepts `--chroot-squashfs-compression-type` and `--bootloaders "grub-efi,syslinux"` | `lb config --help` (`./build.sh iso` stops with lb-config.log if not) |
| 16 | Installer launcher works on Wayland via `sudo --preserve-env=…` | Click "Install btogsOS" on the live desktop |
| 17 | `ALSA_CONFIG_UCM2` overrides the UCM path for PipeWire | On the Chromebook: `systemctl --user show-environment \| grep UCM`, then `wpctl status` shows speakers/headphones |
| 18 | Chromebook top row sends F-keys or action keys; key names | `sudo keyd monitor`, press each top-row key, compare with `TOPROW=` in `/etc/default/btogsos-chromebook` |
| 19 | keyd names `zoom`, `scale`, `sysrq`, `M-w` | `journalctl -u keyd -b` shows no "invalid" lines after `sudo systemctl restart keyd` |
| 20 | Discover runs with only the PackageKit backend | Discover → Settings shows only "Debian" sources, no Flatpak/Firmware |
| 21 | Idle RAM | after login, wait 2 min: `free -m` (target well under 1.2 GB used) |
| 22 | Installed size | `df -h /` after install (target 6–8 GB) |
| 23 | Active app dot is cyan, others orange | Open two apps; the focused one's dot is cyan. If both are orange, Plasma didn't fill `ColorScheme-ButtonFocus`: set Dock → Indicator colour → "Orange only" and tell me |
| 24 | Live session: no sign-in, welcome opens | Boot the USB: Plasma starts without a login screen, btogsOS Welcome appears full screen |
| 25 | Welcome's keyboard switch (kxkbrc + `org.kde.keyboard.reloadConfig` signal) | Pick another layout, type in the desktop search; if it didn't change, use System Settings → Keyboard and tell me |
| 26 | Live screen lock is off (`kscreenlockerrc [Daemon] Autolock/LockOnResume`) | Leave the live session idle 10 min: no lock screen |
| 27 | os-prober finds Ubuntu (via passwordless `sudo -n` of the live user) | *Install btogsOS* → the Ubuntu line appears in "Before you install" |
| 28 | NVIDIA checkbox reaches the installed system (Calamares `shellprocess@nvidia`, `${ROOT}` substitution) | After installing with the box ticked: `ls /var/lib/btogsos/nvidia-pending` on the new system *before* first boot, or `journalctl -b -u btogsos-nvidia-firstboot` after |
| 29 | NVIDIA's Debian 13 repo still provides `nvidia-driver` + `nvidia-kernel-open-dkms` and the DKMS module builds for trixie's kernel | `sudo btosctl drivers install` (or the Drivers page); then `btosctl drivers status` → "Loaded: NVRM version …" after restarting. If the module doesn't build, send me `/var/log/btogsos-nvidia.log` |
| 31 | Start menus: all three styles load | BtOS Settings → Start Menu → try Compact, Fullscreen grid and Classic list, then the four presets; `btosctl doctor` shows both QML modules ✔ and `org.kde.plasma.kickerdash: package found` |
| 32 | USB stick boots with Secure Boot on | Leave Secure Boot enabled and boot the stick. `mokutil --sb-state` in the live session says "SecureBoot enabled" |
| 33 | Installed system boots with Secure Boot on | After installing: `ls /boot/efi/EFI/btogsos` shows `shimx64.efi grubx64.efi grub.cfg`; `efibootmgr -v` shows the btogsos entry pointing at `shimx64.efi` |
| 30 | Plasma Wayland on the NVIDIA driver | After restart: `cat /sys/module/nvidia_drm/parameters/modeset` → `Y`; desktop smooth with blur |

## Known limitations (by design or by Plasma)

- **Window corners**: Aurorae rounds only the top corners; the bottom edge belongs to
  the app window. Fully round windows need a third-party KWin effect (not in Debian).
- **Dock magnification**: not available in stock Plasma 6.
- **Floating gap**: fixed by Plasma.
- **Start menu icon size / grid columns / hiding search**: not exposed by Plasma 6.3.
- **Frosted file-manager window** from the previews: Breeze (the Qt app style) draws
  app windows opaque. The dock, popups, menus, and Konsole are translucent with blur.
  Translucent app windows would need a Kvantum theme (heavier on the iGPU), so
  that's left as a later option.
- **Shadows** of Plasma popups: simple soft shadows; tune `emit_shadow` in
  `src/btos/dock/themegen.py` if they look off.
