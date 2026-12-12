# Changelog

## 0.2.3 (Arch edition 0.5.2)

- **Three new btogs games.** Merge (slide-and-merge to 2048, with undo), Sweep (minesweeper
  with Easy, Medium and Hard boards and best times) and Snake (smooth movement, speeds up,
  golden food). The Play page now shows all six games in a grid.
- **More polish.** Score pop-ups in every game; "Double!", "Triple!" and level-up banners in
  Blocks; cleared cells shrink away in Fit with combo call-outs; "Avalanche!" in Bubbles.
- **btogs games in Discover.** Shadow & Flame, Vector Rift and CLI Sim are listed under
  "From btogs". They play in your browser and can be saved for offline play, no password.
- **Discover works on Arch.** archiso removes pacman's package lists from the installed
  system, so Discover found no games. It now keeps its own copy of the lists (no password
  needed), offers a "Load the game list" button, and falls back to a terminal for the
  password when no password window is available.

## 0.2.2 (Arch edition 0.5.1)

- **Extras for any Linux.** Every build now publishes btogsOS's apps and themes for people
  who don't run btogsOS (scripts/make-extras.sh): btogs Games and btogs Cleaner as .deb,
  Arch package and a per-user "any Linux" archive with install.sh; the four cursor themes;
  the btogsOS wallpapers; the KDE Plasma look (colours, Plasma styles, window borders,
  Konsole colours) taken from this build's btogsos-theme; and btogs Tray Icons.
  Archives are reproducible, so unchanged downloads don't grow the site's history.
- btogs Games and btogs Cleaner find their helpers next to themselves, and Discover
  recognises apt or pacman directly, so both work when installed outside btogsOS.

## 0.2.1

- Build: the package-name check skips packages btogsOS builds itself (the transitional
  btogs-blocks depends on btogs-games).

## 0.2.0 (Arch edition 0.5.0)

- **btogs Games replaces btogs Blocks.** One app with three games in btogsOS colours:
  - **Blocks**: the falling-blocks puzzle (your best score carries over from btogs Blocks).
  - **Fit**: drag pieces onto an 8 × 8 grid; fill rows and columns to clear them, with
    combo bonuses for back-to-back clears.
  - **Bubbles**: a bubble shooter with wall bounces, falling clusters and new rows.
  - **Discover**: free games from your own software sources (SuperTuxKart, SuperTux,
    Extreme Tux Racer, Luanti, Battle for Wesnoth, 0 A.D., Hedgewars, Neverball,
    Frozen Bubble, X-Moto, KPatience, KMines, KMahjongg, Pingus). It shows only what your
    repositories offer, with sizes from the package manager, and installs or removes them
    after one password prompt. The helper only accepts games from its own catalogue.
- Existing systems switch over on their next update (KDE: a transitional btogs-blocks
  package; Arch: btogs-games replaces btogs-blocks).
- Getting started has a "Play something" tile.
- Build: packages that build more than one .deb now publish all of them.

## 0.1.38 (Arch edition 0.4.26)

- **Hands drawn as vector outlines.** Each hand is now a single continuous outline of
  smooth curves instead of overlapping shapes, for clean edges at every size.

## 0.1.37 (Arch edition 0.4.25)

- **Hands: shorter fingers, rounder shapes.** Fingers about 20 % shorter with their tips on
  an arc, a rounder palm and fist, and a thumb that curves instead of running straight.

## 0.1.36 (Arch edition 0.4.24)

- **New hands, Capitaine style.** Slim upright index finger with small curled-finger bumps,
  thin separate fingers on the open hand, a long thumb sweeping out to the lower left, a
  compact palm and fist, and a thinner outline. Drawn from scratch; nothing else changed.

## 0.1.35 (Arch edition 0.4.23)

- **Hands: fuller fingers in front.** Fingers are wider and longer and flow straight into
  the palm, so they no longer look tucked behind it.

## 0.1.34 (Arch edition 0.4.22)

- **More natural hands.** Fingers now fan out from the palm at different angles and
  lengths and taper toward the tips, the knuckles of the fist and the pointing hand follow
  a curved row, and the thumb angles outward.

## 0.1.33 (Arch edition 0.4.21)

- **Better hands in all four cursor themes.** Each hand is now one connected shape: the
  fingers overlap the palm and each other instead of floating apart, with fine lines in the
  outline colour between them, a smoother palm that narrows slightly at the wrist, and a
  tucked thumb.

## 0.1.32 (Arch edition 0.4.20)

- **Four btogs cursor themes.** btogs Ember (classic arrow) and btogs Frost (rounded dart)
  are back to their own arrows; btogs Mono keeps the slim arrow with the short centred tail;
  new **btogs Ember Rounded** pairs Ember's colours with that slim arrow. All four ship with
  both editions.
- **Smaller, neater hands** in every theme: about 20 % smaller, slimmer fingers with clean
  gaps between them, a smaller palm and a tucked-in thumb, without the old crease lines.

## 0.1.31 (Arch edition 0.4.19)

- **One arrow for all three btogs cursor themes.** btogs Ember and btogs Frost now use the
  same arrow as btogs Mono (slim head, short centred tail, matching curves either side),
  each keeping its own colours and accent stripe. All three ship with both editions.

## 0.1.30 (Arch edition 0.4.18)

- **btogs Mono: both sides like the wing side.** Each side now runs from its corner to the
  round tail end in one smooth curve (swelling out near the corner, sweeping in near the
  tail); the left side is an exact mirror of the right.

## 0.1.29 (Arch edition 0.4.17)

- **btogs Mono: matching sweeps into the tail.** Both bottom edges run straight from the
  corners and sweep into the small centred tail through the same smooth inward curve; the
  two sides are exact mirror images.

## 0.1.28 (Arch edition 0.4.16)

- **btogs Mono: both sides convex.** Fixed the arrow's left bottom edge, which still cut in
  while the right one curved out: both now curve outward and meet the small centred tail
  the same way, as exact mirror images.

## 0.1.27 (Arch edition 0.4.15)

- **btogs Mono: convex bottom.** The arrowhead's bottom edges, either side of the small
  centred tail, now curve outward instead of cutting in.

## 0.1.26 (Arch edition 0.4.14)

- **btogs Mono: tail exactly centred.** The small tail now runs along the line from the
  tip through the midpoint between the arrow's two corners, with equal notches either side.

## 0.1.25 (Arch edition 0.4.13)

- **btogs Mono: slimmer arrow, small tail.** A slim arrowhead with a short, narrow,
  round-ended tail under the middle of the head, in the spirit of the Capitaine cursors.

## 0.1.24 (Arch edition 0.4.12)

- **btogs Mono: tail centred.** The short, rounded tail now sits exactly on the arrow's
  axis (the line that halves the tip's angle), with both halves mirror images. Its sides
  bow outward and it joins the head through small, soft curves.

## 0.1.23 (Arch edition 0.4.11)

- **btogs Mono, reshaped.** The arrow is now a rounded version of the classic tailed arrow:
  a short, rounded tail whose sides bow outward into the body instead of cutting in, a
  softly rounded tip and wing, and no accent stripes.

## 0.1.22 (Arch edition 0.4.10)

- **btogs Mono cursor theme:** a third, minimal set: dark with a thin white edge and a
  short, rounded tail, without accent stripes. Included in both editions and downloadable.

## 0.1.21 (Arch edition 0.4.9)

- **btogs cursor themes.** Two new cursor sets, *btogs Ember* (charcoal, orange accent,
  classic arrow) and *btogs Frost* (white, cyan accent, rounded arrow): 37 cursors under
  118 names, 24–96 px, animated busy spinner. Included in both editions (pick one in the
  cursor settings) and downloadable from the website for any Linux desktop.

## 0.1.20 (Arch edition 0.4.8)

- New automated test: btogs Papers running Aurora with a thunderstorm on a 2-core / 4 GB
  machine, measuring CPU use, frame rate and memory, then the full stability run with the
  wallpaper on.

## 0.1.19 (Arch edition 0.4.7)

- **Installed systems no longer show "Install btogsOS" on the desktop (KDE edition).** The
  installer copied the live session's desktop icon into the new home folder before the
  clean-up step removed it.
- Both editions verified on a Chromebook-sized machine (2 cores, 4 GB RAM, 32 GB disk,
  UEFI): install, boot from the disk alone, reach the desktop; plus a stability run (apps,
  memory pressure, 20-minute soak) with no crashes.

## 0.1.18 (Arch edition 0.4.6)

- **Login screen can't get stuck behind the boot splash (KDE edition).** If the splash
  screen doesn't quit, the system now carries on to the login screen after about 20
  seconds, instead of waiting forever.
- Install test: checks the installed system's own boot all the way to the login screen.

## 0.1.17 (Arch edition 0.4.5)

- **Installer fix (Arch edition):** the installer now ships its own mount settings, so
  /proc, /sys and /dev are always available inside the new system (the boot image step
  failed with "/proc must be mounted!" without them). File systems are mounted with
  noatime, like the KDE edition, for fewer eMMC writes.
- Install test now follows the installed system's own boot on the serial console.

## 0.1.16 (Arch edition 0.4.4)

- **Installer fix (KDE edition): "Failed to find unsquashfs".** The installer couldn't
  copy the system to the disk because squashfs-tools was missing from the ISO (Calamares
  only recommends it, and the KDE edition is built without recommended packages). This made
  every install fail right after "Install now". Both editions now carry it explicitly.
- **Arch edition: no idle suspend when plugged in.** It used to go to sleep after 15
  minutes without input even on AC power; on battery it still suspends when idle.
- Stability test results: the KDE edition ran apps three times over, over 4 GB of memory
  pressure and a 20-minute soak on 2 cores / 4 GB with no crashes and the desktop intact.

## 0.1.15 (Arch edition 0.4.3)

- **Stability test.** Every build now boots each edition on a 2-core / 4 GB machine, opens
  the everyday apps three times over, pushes memory past 4 GB, idles for 20 minutes, and
  reports crashes, programs killed for lack of memory, failed services, and whether the
  desktop survived.
- Install test fixes: the KDE edition's test installer couldn't find its interface files, and
  the Arch edition's test helper wasn't executable, so neither had really installed yet.

## 0.1.14 (Arch edition 0.4.2)

- **New tray icons.** Custom btogsOS icons for Wi-Fi (signal, secured, off), wired network,
  sound (low/medium/high, muted, over 100 %), battery (every 10 %, charging, low battery in
  red) and Bluetooth (on, connected, off), in both editions. They follow the light/dark
  colour scheme. The Arch edition uses the new "btogsOS Dark" icon theme (Papirus Dark with
  these icons); the KDE edition adds them to its btogsOS Papirus themes.
- Install test fix: the test script stopped before starting the virtual machine.

## 0.1.13

- **Installer fixes and a real install test.** Every build now installs btogsOS on a
  Chromebook-sized virtual machine (2 CPU cores, 4 GB RAM, 32 GB disk, UEFI firmware),
  then boots the installed disk on its own, for both editions.
- The installer now also writes the standard fallback boot file (EFI/BOOT/BOOTX64.EFI), so
  firmware that forgets or ignores boot entries (MrChromebox on some Chromebooks, some
  laptops) still starts btogsOS after installing.

## 0.1.12

- **Updates without reinstalling.** btogsOS's own packages now come from a signed btogsOS
  repository (https://btogs100.github.io/btogsos/apt), so new versions arrive in Discover or
  `sudo apt full-upgrade` with Debian's updates. Your files, apps and settings stay. Systems
  installed from 0.1.11 or older turn it on once with
  `curl -fsSL https://btogs100.github.io/btogsos/apt/enable-updates.sh | sudo sh`.
  Every build now also tests upgrading from the previous release.
- **Optional btogs apps in the installer.** A new "Extra apps" page with tick boxes:
  **btogs Papers** (live wallpapers), **btogs Cleaner** (new: frees disk space and shows
  what's using it) and **btogs Blocks** (new: a falling-blocks puzzle). Untick to leave out.
- **Fixed:** the live system's "desktop didn't start" report (0.1.9) and the safe-graphics
  session switch were never installed; both work now.
- **Fixed:** the btogsOS key package was left off the ISO.
- **Fixed:** no realtime priority for audio (rtkit missing), which could make sound crackle
  when the computer was busy.
- Crisper text (light hinting, subpixel smoothing) in KDE and GTK apps.
- Getting started links to btogs Cleaner when it's installed.

## 0.1.11

- **Getting started.** On your first login after installing, a window shows the things most
  people do first: Wi-Fi, getting apps, updates, making it yours (BtOS Settings), the keyboard
  shortcuts worth knowing, and a short terminal guide (apt, sudo). Each opens the normal KDE
  tool, so you learn where things live. It's in the start menu as "Getting started"; tick
  "Show at every login" to keep it.
- **Friendlier terminal.** Type a command that isn't installed and it tells you which package
  has it (command-not-found).
- Live wallpapers: a link to btogs Papers in Getting started.

## 0.1.10

- **Snappier on low-end PCs.** Animations run in half the time (still smooth).
- **Blur is now automatic.** It stays on for PCs with 4+ CPU threads and 6+ GB of RAM,
  and is off on Chromebook-class machines, where it costs the most. Panels and the start
  menu turn solid instead. Change it in btogsOS Settings → Appearance → Effects.
- **No more total freezes when memory runs out.** earlyoom closes the biggest browser
  tab process first, and never the desktop itself.
- **Smoother under heavy disk use.** eMMC, SD cards and USB disks use the BFQ scheduler,
  changed data is written back in smaller batches, and file-name caches are kept longer.
- The system log is capped at 64 MB, and the boot menu waits 3 s instead of 5.

## 0.1.9

- **Faster start on slow machines.** The live system is now compressed with zstd instead
  of xz. zstd unpacks several times faster, which matters most on Celeron-class CPUs and
  USB sticks: start-up, the first launch of every app and the installer's copy step all
  read from it. The ISO is about 10% bigger.
- **No more frozen loading screen.** If the desktop isn't up 3 minutes after start, the
  live system closes the splash and shows a report on screen: failed services, what is
  still starting, the slowest steps, errors, CPU and graphics (`btogsos-boot-check`).
  It's kept in `/run/btogsos-boot-report.txt` too.
- In the live session a stuck start-up step gives up after 30 s instead of 90 s.
- **Releases include the source.** Each release now has `btogsos-source.zip` (the exact
  source of that ISO) next to `btogsos-amd64.iso`; the website links both.

## 0.1.8

- **Boots on more than Intel machines.** The image only had Intel firmware (it was cut
  for the Chromebook). AMD graphics can't start without their firmware, which looks like
  a hang or black screen right after the loading splash, and most non-Intel Wi-Fi had no
  firmware either. Added firmware for AMD and NVIDIA (nouveau) graphics, Realtek,
  MediaTek, Atheros, Broadcom and Marvell Wi-Fi/network, Intel and Cirrus audio, plus
  AMD CPU microcode. This makes the image a few hundred MB bigger.
- **Graphics drivers named explicitly.** The image is built without "Recommends", and
  parts of Mesa (OpenGL/EGL, Vulkan, video decoding) and the X11 input/display drivers
  only come in that way. They're now listed in `config/packages/system.list`.
- **The btogsOS boot menu shows on every stick.** live-build's own menus (the Debian one)
  were still on the ISO next to ours, and some setups (Rufus' "ISO mode", which copies
  files instead of the image, and some firmware) ended up in them. They're removed now,
  and every place a menu can be read from points at ours (`grub.cfg`,
  `x86_64-efi/grub.cfg`, `loopback.cfg` for Ventoy/GRUB loopback, ISOLINUX).
  Tested with a Rufus-ISO-mode-style FAT32 stick under UEFI + Secure Boot.
- New boot entry **"show boot messages"**: no splash, every start-up step on screen. If
  btogsOS doesn't start on a machine, this shows where and why.
- **Safe graphics now works.** It turns graphics drivers off, which Plasma's Wayland
  session can't run without; the live session now switches to Plasma (X11) for it
  (`btogsos-live-graphics.service`; `btogsos.x11` on the kernel line does the same).
- Boot menu rows a bit tighter so all entries fit on small screens.
- **Fixes found by the first real builds on GitHub:**
  - The image build stopped with a dpkg error: btogsos-branding set the boot splash
    before plymouth was set up, so plymouth's setup stopped at a "keep or replace
    plymouthd.conf?" question. Branding now depends on plymouth, and package installs in
    the image never stop at such questions.
  - The GRUB theme added in 0.1.5 was generated but never put in the package, so the
    ISO's boot setup failed and installed systems had no themed menu.
  - Two strict-mode errors in the new boot setup and boot test scripts.
  - When live-build failed, the build stopped before printing the actual error.
  - The login manager (sddm) is now enabled explicitly in the image instead of relying on
    Debian's package setup choosing it.
  - The live session dimmed the screen after 5 minutes and could then lock it (the live
    user has no password you know). Dimming, screen-off, sleep and locking are off in the
    live session; installed systems keep the normal behaviour.
  - `verify` no longer warns about baloo's libraries (indexing is switched off) or about
    nouveau's firmware.
- **Builds and tests on GitHub.** `.github/workflows/build.yml` builds the ISO on every
  push, runs the four boot-menu tests, then boots the live system in a VM for 7 minutes
  with every start-up message recorded (`scripts/ci-live-test.sh`: serial log,
  screenshots every 30 s, a summary of failed services). The ISO and the test results are
  downloadable from the run's page. Each CI build makes its own throwaway signing key.

## 0.1.7

- **The ISO now starts everywhere: VirtualBox, other VMs, USB sticks, BIOS and UEFI.**
  Earlier versions left the ISO's boot setup to live-build, and the result could be
  missing the BIOS boot record or the signed UEFI files. VirtualBox VMs start in BIOS
  mode unless "Enable EFI" is ticked, so they found nothing to boot. `build.sh` now writes
  the boot setup itself after `lb build` (`scripts/isoboot.sh`):
  - BIOS: an ISOLINUX menu in the btogsOS colours (live / safe graphics / copy to RAM).
  - UEFI: Debian's Microsoft-signed shim → Debian-signed GRUB → the themed GRUB menu.
  - The same hybrid layout as Debian's own ISOs (El Torito BIOS + UEFI, MBR + GPT), so
    it works burned/attached as a DVD and written to a USB stick with dd/Rufus/Etcher.
  - The build checks all of this and stops if something is missing or unsigned.
  Tested in QEMU four ways (BIOS and UEFI with Secure Boot on, each as DVD and as USB):
  all reach the btogsOS menu and start the kernel.
- `./build.sh boottest` runs those four boots on your machine and saves screenshots in
  `out/boot-test/`. `./build.sh bootfix` redoes only the boot setup of the last ISO.
  (They replace 0.1.6's `sbtest`/`sbfix`.)
- **Installer: BIOS machines.** The image only had GRUB's UEFI files, so installing on a
  BIOS machine (including a VirtualBox VM with EFI off) failed at the bootloader step.
  `grub-pc-bin` is now included.
- **Installer: Secure Boot on the installed system.** A new step after the bootloader
  (`shellprocess@secureboot`) makes sure `EFI/btogsos` has the signed shim, GRUB and MOK
  manager plus a `grub.cfg` pointing at `/boot/grub`, and that the "btogsOS" boot entry
  points at shim. Before, it depended on how `grub-install` was run.
- ISO volume label is now `BTOS_LIVE` (dots aren't valid in ISO 9660 labels).
- `./build.sh verify` accepts versioned kernel names (`/live/vmlinuz-6.12…`) and checks
  both boot menus; its VM instructions now include VirtualBox.
- Small code clean-ups (unused imports).
- No separate `./build.sh deps` needed any more: every step (`check`, `packages`, `repo`,
  `iso`, `verify`, `bootfix`) installs whichever build tools are missing before it starts,
  and `boottest` installs QEMU and OVMF itself. A full `./build.sh` already did this.

## 0.1.6

- **Secure Boot fixed for real.** The build no longer trusts live-build to set up the
  ISO's EFI boot image. After `lb build` it puts Debian's Microsoft-signed shim
  (`bootx64.efi`), the MOK manager and the Debian-signed GRUB (`grubx64.efi`) into the EFI
  image itself, rewrites the ISO with the same boot setup, and stops the build if the
  result isn't signed correctly. Tested here by booting under OVMF with Secure Boot on:
  an ISO with an unsigned loader is refused ("Access Denied"), the repaired one boots.
- `./build.sh sbtest` boots your ISO in QEMU with Secure Boot ON and saves
  `out/secureboot-test.png`. `./build.sh sbfix` repairs an ISO you already built
  (needs the `build/live` folder from that build). `./build.sh verify` checks the signatures.
- **The boot menu theme now actually shows on the USB stick.** 0.1.5 hooked it into
  `theme.cfg`, which live-build only reads in submenus. The theme is now copied straight
  into the ISO and loaded from `config.cfg`, which the main menu reads first.
- With Secure Boot on, signed GRUB refuses to load extra fonts, so the menu falls back
  to GRUB's built-in font. The name and tagline are now part of the header image so the
  menu still looks right that way (`docs/img/grub-menu-secureboot.png`).
- New build tools: `mtools`, `dosfstools`, `sbsigntool` (run `./build.sh deps` once).

## 0.1.5

- **New boot menu look.** GRUB now has a btogsOS theme on the USB stick and on installed
  systems: logo and name on top, the entries in one rounded panel, the selected entry in
  orange with a cyan edge, a cyan countdown bar and key hints at the bottom. It's generated
  from the palette like everything else (`src/gen/gen_branding.py`, fonts made with
  `grub-mkfont`, so `grub-common` is now a build dependency). Screenshot: `docs/img/grub-menu.png`.
- The installer now sets the graphical GRUB terminal (it was the plain text console).
  For the old text menu: `GRUB_TERMINAL_OUTPUT=console` in `/etc/default/grub`, then `sudo update-grub`.

## 0.1.4

- **Start menus fixed.** The Classic list and Fullscreen grid menus (and so the macOS- and
  Ubuntu-style presets) couldn't load, because btogsOS installs without "recommended" packages
  and three pieces were missing: `plasma-widgets-addons` (it contains the fullscreen grid
  menu) and the QML modules `org.kde.draganddrop` and `org.kde.kquickcontrolsaddons`.
- **The dock never breaks on a missing widget again.** A missing widget falls back to the
  default start menu, a crashing one is skipped, and if the layout still fails a plain default
  dock is restored. BtOS Settings says which package is missing. A failing dock theme no
  longer blocks the layout.
- **Secure Boot.** The USB stick and installed systems now boot through Debian's signed shim
  and GRUB, so firmware with Secure Boot on no longer says "the selected boot image did not
  authenticate". `./build.sh verify` checks the signed boot files are on the ISO.
- **NVIDIA with Secure Boot on:** the driver is signed and its key queued for enrollment
  (blue "MOK management" screen once, password `btogsos12`) instead of asking you to turn Secure Boot off.
- `btosctl doctor` checks the start-menu QML modules; `./build.sh verify` checks the menus' files are in the image.

## 0.1.3

- **Opt-in NVIDIA driver.** The ISO still contains no NVIDIA drivers. When an NVIDIA card is found:
  - btogsOS Welcome → *Before you install* offers "Install the NVIDIA driver for <your card>"; if ticked,
    the installed system downloads and installs it on first start (shown on the boot splash), then restarts once.
  - **BtOS Settings → Drivers** (and `btosctl drivers status|install|remove`) installs or removes it any time,
    and opens at login while an NVIDIA card runs without its driver (can be turned off).
  - Turing and newer (GTX 16xx, RTX 20xx–50xx, incl. RTX 5060 Ti) get NVIDIA's open-module driver from
    NVIDIA's Debian 13 repository; GTX 9xx/10xx get Debian 13's own 550 driver; older cards keep the open-source driver.
- BtOS Settings: explanatory notes use the full page width.

## 0.1.2

Fixes from a full review:
- **Live USB login:** add `user-setup`; without it live-config can't create the live user, so autologin and the welcome wizard never appeared.
- **ISO stage:** retitling the boot menu no longer aborts the build when a live-build template has no "Live system" text.
- **Container build:** always runs the container as real root (`sudo podman`), because rootless podman can't create the device files debootstrap needs. Run the script as your normal user; files are handed back to you even if you used sudo. No longer needs an interactive terminal.
- **Preflight:** stops early with a clear message on FAT/exFAT/NTFS drives and on `noexec`/`nodev` mounts (typical for USB sticks), and warns about unusual characters in the path.
- **Welcome wizard:** detects USB-C chargers (Chromebooks) and battery state; hides only once the installer is really running; shows an error instead of vanishing when the installer can't start.
- **GRUB in the image:** debconf answers stop grub's package scripts from touching UEFI boot entries during the image build; the build log is checked for grub errors.
- **Dock, "all screens":** extra docks are only kept if Plasma really moved them to the other screen.
- **`./build.sh check`** also validates the packages named in btogsos-* `Depends`/`Recommends`.
- **Package versions** are timestamped to the second, so two rebuilds in one minute no longer break the repo step.
- **`./build.sh verify`** checks installed packages (no more false "nvidia" alarm from the kernel's nvidiafb module).
- No stray `/.keep` file in the image.

## 0.1.1

- Cyan secondary accent: focus, hover, links, active app in the dock, logo.
- Live USB: autologin and the btogsOS Welcome wizard (Try / Install), new `btogsos-live` package.

## 0.1.0

- First complete build system: packages, theme, dock, settings, Chromebook support, live-build, Calamares, APT repo, docs.
