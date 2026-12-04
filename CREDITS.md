# Credits and licences

btogsOS's own code, configuration, and artwork (logo, launcher icons, wallpapers,
generated themes) are **GPL-3.0-or-later** (see LICENSE). btogsOS builds on:

| Project | Used for | Licence |
|---|---|---|
| [Debian](https://www.debian.org) 13 "trixie" | the whole base system, live-build, debhelper | various DFSG-free |
| [KDE Plasma 6](https://kde.org/plasma-desktop/), KDE Frameworks, KDE apps | desktop, apps; Breeze is the base widget style and fallback theme | GPL/LGPL |
| [Papirus icon theme](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) | all icons; btogsOS's icon themes only link to Papirus's own coloured folder icons | GPL-3.0 |
| [papirus-folders](https://github.com/PapirusDevelopmentTeam/papirus-folders) | the idea of recolouring folders by relinking (re-implemented update-safely in `src/gen/gen_icons.py`; not shipped) | MIT |
| [Calamares](https://calamares.io) | installer | GPL-3.0 |
| [WeirdTreeThing/alsa-ucm-conf-cros](https://github.com/WeirdTreeThing/alsa-ucm-conf-cros) | ChromeOS UCM audio profiles (vendored into btogsos-chromebook) | BSD-3-Clause |
| [WeirdTreeThing/chromebook-linux-audio](https://github.com/WeirdTreeThing/chromebook-linux-audio) | approach for SOF Chromebooks, two WirePlumber rules | BSD-3-Clause |
| [keyd](https://github.com/rvaiya/keyd) | Chromebook keyboard remapping | MIT |
| [MrChromebox](https://mrchromebox.tech) | UEFI firmware that makes this possible | — |
| [DejaVu fonts](https://dejavu-fonts.github.io) | wordmark rendering at build time | Bitstream Vera licence |

No Microsoft, Apple, or Canonical logos, icons, wallpapers, or colour assets are used.
The Windows/macOS/Ubuntu-style presets copy layout and behaviour only. Papirus's
`yaru` and `deeporange` folder colours (Ubuntu's orange) are excluded from automatic
selection. No third-party Plasma theme was used as a starting point: the dock theme
and window decoration are generated from scratch by btogsOS's own scripts.
