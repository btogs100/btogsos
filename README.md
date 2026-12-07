# btogsOS

**A Debian system, cut to fit.** btogsOS (BtOS) is a personal distribution built on
Debian 13 "trixie", the way Ubuntu is built on Debian: its own package selection,
meta-packages, settings, APT repository, branding and installer, on top of an
unmodified Debian archive.

- Trimmed KDE Plasma 6.3 (Wayland, X11 fallback). No Baloo, no Akonadi/PIM, no extra apps.
- **No top bar.** One dock, with the tray and clock at its end.
- Dark by default, light variant included. Two accents, used sparingly: **orange** `#FF7A1A`
  for the brand and selections, **cyan** `#2EC4D6` for interaction (focus rings, hover,
  links, the active app's dot in the dock). The cyan keeps it clearly apart from Ubuntu.
- **Live USB welcome wizard**: boots straight in (no sign-in), then *Try btogsOS* (just use
  the live session) or *Install btogsOS* (pre-install checks, then the guided installer).
- **BtOS Settings**: dock, start menu, presets (btogsOS / Windows / macOS / Ubuntu-style),
  window buttons left/right, effects on/off, opt-in Flathub.
- Papirus icons with orange folders, flat window buttons with an orange close button.
- Target: Dell Chromebook 3110 (Jasper Lake, 4 GB, 32 GB eMMC) on MrChromebox UEFI.

| Dark (default) | Light |
|---|---|
| ![btogsOS dark](docs/img/preview-dark.png) | ![btogsOS light](docs/img/preview-light.png) |

| Live USB: welcome | Live USB: before you install |
|---|---|
| ![welcome](docs/img/welcome.png) | ![before install](docs/img/welcome-install.png) |

*Desktop previews are composited from the generated theme files (wallpaper, Aurorae decoration,
dock theme, Papirus-orange folders); the welcome screens are the real app rendered offscreen.
None are screenshots of a running btogsOS.*

> **Status.** Everything here is written and the `.deb` packages were test-built,
> but no ISO has been built or booted yet. Run the commands below; when something
> fails, paste the error (the last ~40 lines of `build/logs/latest.log`).

---

## Quick start

You need a **Debian 13** environment with ~25 GB free disk and internet access.

| Your PC runs… | Do this |
|---|---|
| **Debian 13** | `./build.sh` |
| **Another Linux** (Ubuntu, Fedora, Arch…) | `./scripts/container-build.sh` (needs podman or docker; run it as your normal user, it uses sudo itself) |
| **Windows 11** | Use **WSL2 + Debian 13** (below), then `./build.sh` inside it |

Keep the project in your **home folder** (not on a USB stick or a Windows/FAT drive):
those can't hold Linux permissions, and the build stops with a clear message if you try.

```bash
unzip btogsos.zip && cd btogsos
./build.sh            # deps → check → packages → repo → iso → verify (30–90 min)
```

The ISO lands in `out/btogsos-0.1.9-amd64.iso` with a `.sha256` next to it.

### Windows (WSL2)

```powershell
# PowerShell (admin), once:
wsl --install -d Debian
```
```bash
# inside Debian:
cat /etc/os-release | grep VERSION_CODENAME   # must say trixie
# If it says bookworm, upgrade first:
#   sudo sed -i 's/bookworm/trixie/g' /etc/apt/sources.list /etc/apt/sources.list.d/* 2>/dev/null
#   sudo apt update && sudo apt full-upgrade -y
cp -r /mnt/c/Users/<you>/Downloads/btogsos ~/btogsos   # NOT on /mnt/c: live-build needs a Linux filesystem
cd ~/btogsos && ./build.sh
```
The ISO is then at `\\wsl$\Debian\home\<you>\btogsos\out\`.

### One stage at a time

```bash
./build.sh preflight   # read-only host checks
./build.sh deps        # apt install the build tools (the other steps do this too if needed)
./build.sh check       # every package name exists in trixie? + installed-size estimate
./build.sh packages    # build/debs/btogsos-*.deb
./build.sh repo        # signed APT repo in repo/
./build.sh iso         # out/btogsos-<version>-amd64.iso
./build.sh verify      # inspect the ISO, print VM/USB test commands
./build.sh boottest    # boot the ISO 4 ways in QEMU (BIOS/UEFI+Secure Boot × DVD/USB)
./build.sh bootfix     # redo just the boot setup of the last ISO
./build.sh clean       # remove build/ (keeps out/, repo/, keys/)
```

### Safety

`build.sh` never partitions, formats, flashes, or touches firmware. It writes only
inside this folder (`build/`, `out/`, `repo/`, `keys/`) and installs build tools with
apt. Deletions go through `safe_rm`, which refuses any path outside `build/`.
Installing next to Ubuntu is a **manual** process with a backup first:
[docs/DUAL-BOOT.md](docs/DUAL-BOOT.md).

---

## Directory layout

```
btogsos/
├── build.sh                    single entry point
├── config/
│   ├── build.conf              name, version, mirrors, repo URL, UCM source …
│   └── packages/               THE package selection (one name per line)
│       ├── desktop.list        trimmed Plasma 6
│       ├── apps.list           system apps, Firefox ESR, Discover, codecs
│       ├── system.list         firmware, audio, network, boot, zram
│       └── live.list           ISO-only: live-boot, Calamares
├── assets/                     palette.json (all colours), logo, launcher icons
├── src/
│   ├── btos/                   python: BtOS Settings (PyQt6) + btosctl
│   │   └── dock/               panel layout script, theme generator, apply
│   └── gen/                    build-time generators (colours, Aurorae, icons,
│                               Plasma themes, look-and-feel, wallpapers, splash)
├── packages/                   Debian packaging, one folder per package
│   ├── btogsos-desktop/        meta-package (Depends generated from the lists)
│   ├── btogsos-settings/       /etc/xdg defaults, BtOS Settings, btosctl, Firefox, zram
│   ├── btogsos-theme/          colours, Plasma themes, Aurorae, icons, Global Themes
│   ├── btogsos-dock/           dock engine, presets, Divider widget
│   ├── btogsos-branding/       os-release, logo, wallpapers, Plymouth, SDDM, GRUB
│   ├── btogsos-chromebook/     audio UCM overlay, keyd map (Google hardware only)
│   ├── btogsos-live/           live USB only: autologin, welcome wizard, Calamares config
│   └── btogsos-archive-keyring/ repo signing key
├── live-build/                 ISO config (live-build)
├── scripts/                    build stages, container build, repo publishing
├── docs/                       dual boot, config map, verification, updating
├── build/   (generated)        logs/, debs/, live/, apt/ …
├── out/     (generated)        the ISO
├── repo/    (generated)        the APT repository (publish to GitHub Pages)
└── keys/    (generated)        repo signing key — BACK IT UP, never commit gnupg/
```

## The packages

| Package | What it does |
|---|---|
| `btogsos-desktop` | Meta-package: pulls in everything in `config/packages/{desktop,apps,system}.list` |
| `btogsos-settings` | System defaults in `/etc/xdg` (overridable per user), **BtOS Settings** app, `btosctl`, Firefox ESR policy + start page, quiet Discover notifier, zram |
| `btogsos-theme` | btogsOS Dark/Light colours, 4 Plasma themes (corner presets), Aurorae decorations, Papirus-orange icon themes, Global Themes with the default dock layout and splash |
| `btogsos-dock` | Dock layout engine (Plasma scripting), per-user theme generator, presets, Divider widget |
| `btogsos-branding` | `/usr/lib/os-release` (diverted, `ID=btogsos`, `ID_LIKE=debian`), logo, wallpapers, Plymouth, SDDM, GRUB name |
| `btogsos-chromebook` | SOF/UCM audio overlay + keyd keyboard map, active only on Google hardware |
| `btogsos-archive-keyring` | Public key for the btogsOS APT repo |
| `btogsos-live` | **Live USB only.** Autologin, the btogsOS Welcome wizard (Try / Install), the Calamares config and branding. The installer removes it from the installed system |

## The live USB

1. Boot the stick: the boot menu says *btogsOS 0.1.9 (live)*, the splash shows the logo.
2. No sign-in: SDDM logs the live user straight into Plasma, and the screen locker is off.
3. **btogsOS Welcome** opens full screen: pick a keyboard layout, then
   - **Try btogsOS**: the window closes and you're in the normal live desktop. Nothing is
     written to the computer. "Install btogsOS" stays on the desktop for later.
   - **Install btogsOS**: *Before you install* checks power, storage (≥ 12 GB) and internet,
     and lists other systems it finds (e.g. *Ubuntu 24.04 on mmcblk0p2*) with dual-boot advice
     and the guide. *Start the installer* opens the branded Calamares wizard: language,
     location, keyboard, partitions, user, summary, install, finish. If you close the
     installer, the welcome window comes back.

## NVIDIA graphics (optional)

The ISO contains no NVIDIA drivers (the target Chromebooks have Intel graphics). On a PC with
an NVIDIA card you can add the driver when you install, or later:

- **While installing:** btogsOS Welcome → *Install btogsOS* shows "Install the NVIDIA driver for
  <your card>". Leave it ticked; on the first start the driver is downloaded (about 500 MB,
  5–10 minutes, shown on the boot splash) and the computer restarts once. Use Ethernet if you can:
  Wi-Fi passwords from the live session may not be available before login.
- **Later:** BtOS Settings → **Drivers** → *Install NVIDIA driver*, or `btosctl drivers install`.

Which driver:
- **Turing and newer** (GTX 16xx, RTX 20xx–50xx): NVIDIA's own Debian 13 repository with the open kernel
  modules. RTX 50 cards only work with these; Debian 13's packaged driver (550) is too old for them.
- **GTX 9xx/10xx:** Debian 13's own driver.
- **Older cards:** stay on the open-source driver.

**Secure Boot can stay on.** The driver is built on your machine and signed with a key made
for it. On the next restart a blue **MOK management** screen appears once: choose *Enroll MOK*
→ *Continue* → *Yes*, type the password `btogsos12`, then *Reboot*. If installing fails, the
details are in `/var/log/btogsos-nvidia.log`, and `btosctl drivers remove` undoes everything.

## After installing

- **BtOS Settings** (in the start menu, or `btos-settings`): Presets, Dock, Tray & Clock,
  Start Menu, Appearance, Software.
- **btosctl** for the terminal: `btosctl preset macos`, `btosctl set Dock.roundness pill`,
  `btosctl doctor`. Full list: `btosctl --help`.
- Chromebook: `sudo /usr/lib/btogsos/chromebook-setup --status`.

## Secure Boot

The USB stick and the installed system boot with Secure Boot **on or off**. They start
through Debian's Microsoft-signed `shim`, which loads Debian's signed GRUB and signed
kernel, the same chain Debian's own images use. You don't need to change firmware settings.

Since 0.1.7 the ISO's boot setup is written by `build.sh` itself (`scripts/isoboot.sh`),
not left to live-build: a BIOS menu (ISOLINUX), a UEFI menu (GRUB via signed shim), and
the same hybrid layout as Debian's ISOs, so it starts as a DVD/ISO in a VM and from a USB
stick, BIOS or UEFI. The build checks the signatures and stops if anything is off.
(0.1.0–0.1.6 left this to live-build; their ISOs could be missing the BIOS boot or the
signed files, which is why VirtualBox didn't find them and Secure Boot refused them.)

## Testing without the Chromebook

Automatic check (needs `sudo apt install qemu-system-x86 ovmf`):

```bash
./build.sh boottest    # screenshots in out/boot-test/; fails if a menu doesn't appear
```

**VirtualBox** (7.x):
1. New VM: Type *Linux*, Version *Debian (64-bit)*, 4096 MB RAM, 2+ CPUs, 25 GB disk.
   VirtualBox says it can't detect the OS from the ISO: that's expected (it only knows
   official distributions); set Type and Version by hand. Leave *Unattended install* off.
2. Settings → Storage → click the optical drive → *Choose a disk file* → the ISO.
3. Settings → Display → Graphics Controller *VMSVGA*, Video Memory 128 MB.
4. Start. "Enable EFI" off gives the BIOS menu, on gives the GRUB menu; with EFI on,
   Secure Boot may be on too.

**QEMU** by hand:

```bash
qemu-system-x86_64 -enable-kvm -m 4096 -smp 2 -bios /usr/share/ovmf/OVMF.fd \
  -cdrom out/btogsos-0.1.9-amd64.iso -vga virtio -display gtk
```

## Things to verify on first build

Every package name, plasmoid ID, and config key used here was either checked
against Debian 13 / Plasma 6 sources or is flagged. The full list with commands
is in **[docs/VERIFY.md](docs/VERIFY.md)**. `./build.sh check` verifies all package
names automatically, and `btosctl doctor` probes Plasma at runtime.

## More

- [docs/DUAL-BOOT.md](docs/DUAL-BOOT.md): backup, shrinking Ubuntu, partition plan, GRUB, rollback
- [docs/DOCK-CONFIG-MAP.md](docs/DOCK-CONFIG-MAP.md): how every BtOS setting maps to Plasma
- [docs/PACKAGES.md](docs/PACKAGES.md): what's in and out, size and RAM estimates
- [docs/UPDATING.md](docs/UPDATING.md): publishing the APT repo, shipping updates
- [docs/VERIFY.md](docs/VERIFY.md): open questions and how to check each one
- [CREDITS.md](CREDITS.md): third-party work and licences
