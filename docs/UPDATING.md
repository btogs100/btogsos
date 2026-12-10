# Updating btogsOS

Installed btogsOS systems update in place: no reinstall, and your files, apps and settings stay.

## Debian edition (KDE)

Two streams of updates arrive together:

1. **Debian** packages from deb.debian.org (security fixes and point releases).
2. **btogsOS** packages (`btogsos-*`: theme, dock, BtOS Settings, Getting started, defaults,
   the version number) from the signed btogsOS repository at
   <https://btogs100.github.io/btogsos/apt>, published automatically by every build.

Update with **Discover → Updates**, or:

```bash
sudo apt update && sudo apt full-upgrade
```

An update goes straight to the newest btogsOS, however old the system is. Defaults that
you changed yourself stay yours (KDE keeps your settings in `~/.config`; btogsOS's defaults
live in `/etc/xdg`). If you edited a system file in `/etc` that an update also changes,
apt asks which version to keep.

### Systems installed from 0.1.11 or older

They don't know about the btogsOS repository yet. Run this once:

```bash
curl -fsSL https://btogs100.github.io/btogsos/apt/enable-updates.sh | sudo sh
sudo apt full-upgrade
```

From 0.1.12 on, the ISO ships the key package (`btogsos-archive-keyring`), which turns the
btogsOS repository on by itself as soon as it is online (`btogsos-repo-enable`, at boot and
daily). To turn btogsOS updates off: `sudo systemctl mask btogsos-repo-enable.timer` and delete
`/etc/apt/sources.list.d/btogsos.sources`.

## Arch edition (Budgie)

Arch is rolling: **Update btogsOS** in the app menu (or `sudo pacman -Syu`) updates Arch
itself, the btogsOS packages (`btogsos-arch`, `btogsos-keyring`) from the signed btogsOS
pacman repository at <https://btogs100.github.io/btogsos/arch>, AUR packages (yay) and
Flatpak apps. Systems installed from Arch 0.4.0 on turn the btogsOS repository on by
themselves once it is online. Installs of 0.3.1 and older weren't packaged: reinstall once.

btogsOS files in your home folder (`~/.config/gtk-3.0/gtk.css`, `gtk-4.0/gtk.css`,
`budgie-desktop/labwc/themerc-override`) are refreshed at login **only if you haven't edited
them**. Edited ones are left alone.

## For the maintainer: the signing key

Both repositories are signed with one key. Its public half is committed
(`config/keys/btogsos-archive-keyring.asc`), so every ISO trusts it. The private half is the
GitHub Actions secret **`BTOGSOS_SIGNING_KEY`** (Settings → Secrets and variables → Actions).
Without the secret, builds still work and simply don't publish updates. **Keep an offline
backup of the private key**: losing it means every installed system has to trust a new key.

Local builds use the private key from `$BTOGSOS_SIGNING_KEY` or `keys/gnupg/`.

### Shipping an update

Push to `main`. CI builds the packages (versions are timestamped, e.g. `0.1.12+20261210…`,
so newer always wins), the ISO, runs the boot tests and an **upgrade test** (the previous
release's packages upgraded to the new ones in a clean Debian system), then publishes the
release and the repository. Bump `BTOS_VERSION` in `config/build.conf` (and `arch/VERSION`) for
a new version number.

### Adding or removing a package for all machines

Edit `config/packages/*.list` (Debian) or `arch/profile/packages.x86_64` (Arch). The
`btogsos-desktop` / `btogsos-arch` meta-packages depend on those lists, so an update installs
new entries. Removed entries stay installed (package managers don't remove things on their
own); remove them by hand, or add a `Conflicts:` / `conflicts=()` if they must go.

### Key expiry

The key is valid until December 2031. To extend it:
`gpg --quick-set-expire <fingerprint> 5y`, commit the new public key to
`config/keys/btogsos-archive-keyring.asc`, update the secret, and push.
