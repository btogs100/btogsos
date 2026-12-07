# btogsOS Arch edition (preview)

A second btogsOS built on **Arch Linux** with the **Hyprland** tiling desktop and the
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

| Keys | |
|---|---|
| Super + Space | apps (Super is the Search key on a Chromebook) |
| Super + Enter | terminal (foot) |
| Super + E / B | files (Thunar) / Firefox |
| Super + Q | close window |
| Super + F / V | full screen / float |
| Super + 1…9 | workspaces (Shift moves the window) |
| Super + arrows | move focus (Shift moves the window) |
| Super + L | lock |
| Super + Shift + S | screenshot of an area |
| Super + Esc | power menu |
| Super + / | every shortcut |

Settings live in `~/.config/hypr/hyprland.lua` (Hyprland 0.55+ uses Lua). Blur is off to
keep a Celeron snappy; set `blur.enabled = true` there if you want it.

## Building

On Arch: `sudo ./arch/build.sh`. On anything else with podman or docker:
`./arch/container-build.sh`. Output: `out-arch/btogsos-arch-x86_64.iso`.

The build starts from archiso's `releng` profile, removes what's in
`profile/packages.remove`, adds `profile/packages.x86_64`, and lays `profile/airootfs` on top.
Calamares isn't in Arch's own repos, so `aur/aur-build.py` builds it (and its AUR
dependencies) from the AUR into a local repo first.

## Status

- Boots to the Hyprland desktop in CI (screenshots on the `ci-results-arch` branch).
- The install itself (Calamares writing to a disk) is not exercised by CI yet. Try it in a
  VM before trusting it with a real disk.
