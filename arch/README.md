# btogsOS Arch edition (preview)

A second btogsOS built on **Arch Linux** with the **Budgie** desktop (10.10, on Wayland with the labwc window manager) and the
**Calamares** graphical installer. It sits alongside the Debian edition (KDE Plasma) and
shares its look: charcoal `#1E1F22`, orange `#FF7A1A` for the brand, cyan `#2EC4D6` for focus.

Download: <https://github.com/btogs100/btogsos/releases/tag/arch-latest>
(rebuilt and boot-tested in a VM on every change to `arch/`).

## Using it

1. Write `btogsos-arch-x86_64.iso` to a USB stick (dd, Rufus in DD mode, balenaEtcher).
2. **Turn Secure Boot off.** Arch has no signed bootloader, so this edition only starts with
   Secure Boot disabled. MrChromebox UEFI on a Chromebook has it off already.
3. Boot the stick. It logs straight into the live desktop and asks *Try* or *Install*.
   The installer is also on the dock (download icon) and in the app launcher.

Budgie is a normal desktop: windows you drag and resize, one floating dock at the bottom
with the app menu, your pinned apps, Wi-Fi, sound and the clock.

| Keys | |
|---|---|
| Super (tap) | app menu (Super is the Search key on a Chromebook) |
| Super + A | Raven: calendar, sound, media, notifications |
| Super + T or Ctrl + Alt + T | terminal (Ptyxis) |
| Super + E | files (Nemo) |
| Super + B | Firefox |
| Super + D | show the desktop |
| Super + L | lock |
| Ctrl + Print | screenshot of an area |
| Super + Shift + P | power menu |

Everything (shortcuts, panel, theme) is changeable in Budgie Desktop Settings and
Budgie Control Center. btogsOS's defaults live in
`/usr/share/glib-2.0/schemas/90_btogsos.gschema.override` and `/etc/budgie-desktop/panel.ini`.

## Easy, and still Arch

- **Getting started** opens on the first login after installing: Wi-Fi, apps, updates,
  Budgie settings, keyboard shortcuts and a pacman/yay cheat sheet.
- **Get apps** with GNOME Software and Flathub; **Update btogsOS** updates pacman, AUR (yay)
  and Flatpak apps in one terminal window.
- **yay** is preinstalled for the AUR. pacman has colour, a progress bar and 5 parallel downloads.
- The terminal tells you which package has a missing command (pkgfile), with tab completion
  and a cyan/orange prompt.
- Super+E files, Super+T terminal, Super+B browser, as well as Budgie's own shortcuts.

## Tuned for low-end PCs

- The same corners as the KDE edition: 5 px controls, 8 px windows, popups and dock
  (`~/.config/gtk-3.0/gtk.css`, `~/.config/gtk-4.0/gtk.css`; delete them for the stock look).
- earlyoom stops a runaway browser tab before memory runs out, compressed swap in RAM
  (zram), BFQ on eMMC/SD/USB disks, smaller write-back batches, a 64 MB log cap.

## Building

On Arch: `sudo ./arch/build.sh`. On anything else with podman or docker:
`./arch/container-build.sh`. Output: `out-arch/btogsos-arch-x86_64.iso`.

The build starts from archiso's `releng` profile, removes what's in
`profile/packages.remove`, adds `profile/packages.x86_64`, and lays `profile/airootfs` on top.
Calamares isn't in Arch's own repos, so `aur/aur-build.py` builds it (and its AUR
dependencies) from the AUR into a local repo first.

## Status

- Boots to the Budgie desktop in CI (screenshots on the `ci-results-arch` branch).
- The install itself (Calamares writing to a disk) is not exercised by CI yet. Try it in a
  VM before trusting it with a real disk.
