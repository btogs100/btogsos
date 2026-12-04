# Package selection, size and RAM

The selection lives in `config/packages/*.list`; everything is installed with
`--no-install-recommends`, so these lists are complete on purpose. `btogsos-desktop`'s
dependencies are generated from them, and `./build.sh check` validates every name.

## In

- **Plasma 6.3** core: plasma-desktop, plasma-workspace, kwin-wayland (+ kwin-x11 for the
  X11 session), SDDM, Breeze base, xdg-desktop-portal-kde, polkit agent, KScreen,
  PowerDevil + power-profiles-daemon, plasma-nm, plasma-pa, Bluedevil.
- **Apps**: Dolphin, Konsole, Kate, System Settings, System Monitor, Spectacle, Ark,
  Gwenview, Okular, Info Center, KCalc, Firefox ESR, Discover (PackageKit/APT only).
- **Codecs** (no player): GStreamer good/bad/ugly/libav, libavcodec61.
- **Hardware**: Intel graphics/Wi-Fi/SOF firmware, intel-media-va-driver, microcode,
  PipeWire + WirePlumber, NetworkManager, BlueZ, GRUB EFI, Plymouth.
- **Low-RAM**: systemd-zram-generator (half of RAM as zstd swap), swappiness 150.

Start menus need three extras beyond the core: `plasma-widgets-addons` (it contains the
Application Dashboard, i.e. the fullscreen grid menu), plus the QML modules
`qml6-module-org-kde-draganddrop` and `qml6-module-org-kde-kquickcontrolsaddons`,
which the Classic list / Fullscreen grid menus import. Debian only *recommends* some of these,
and btogsOS installs without recommends, so they're listed explicitly. Secure Boot adds
`shim-signed`, `grub-efi-amd64-signed` and `mokutil` (a few MB).

## Live USB only

`btogsos-live` (welcome wizard, autologin, Calamares and its config), `calamares`,
live-boot/live-config, Partition Manager, zstd. The installer removes them, so none of
this ends up on the installed system.

## Out (on purpose)

Baloo (indexing), Akonadi and all of KDE PIM, KDE Connect, Plasma Welcome, KHelpCenter,
KWallet Manager, Partition Manager (live session only), print and scan tools, office
suites, mail and calendar, games, media players, Flatpak/fwupd Discover backends
(Flathub is opt-in), NVIDIA drivers (opt-in download after install, see README), every firmware package not needed by Intel
hardware (`--firmware-chroot false`).

## Estimates (to be confirmed by the build)

| | Estimate | How to measure |
|---|---|---|
| Installed size | **~4.5–5.5 GB** of packages, **~5.5–6.5 GB** on disk after install | `./build.sh check` prints the exact sum of Installed-Size from a real dependency resolution and the 12 biggest packages (`build/size-by-package.txt`); `df -h /` after install |
| ISO size | ~2.0–2.6 GB (xz) | `./build.sh verify` |
| Idle RAM (Wayland, after login) | **~800 MB–1.1 GB** used | `free -m` two minutes after login; `systemd-cgtop` / Plasma System Monitor to see who uses it |

Biggest expected items: kernel + modules (~450 MB), Papirus icons (~250–350 MB, many
small files), Firefox ESR (~250 MB), Qt 6 + KF6 + Plasma (~1.5 GB together), GStreamer
plugins + FFmpeg libraries (~250 MB), Noto fonts (~100 MB).

If the real number is over target, the usual trims are: drop `gstreamer1.0-plugins-ugly`
and `-bad` (keep `-good` + `-libav`), drop `kwin-x11` (no X11 fallback), or drop
`fonts-noto-color-emoji`.
