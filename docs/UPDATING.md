# The btogsOS APT repository and updates

btogsOS systems get two streams of updates:

1. **Debian** packages from deb.debian.org (security + point releases), as on any Debian 13.
2. **btogsos-\*** packages from your own signed repository, hosted for free on GitHub Pages.

## One-time setup

1. Build once: `./build.sh packages repo`. This creates the signing key in `keys/`
   and a reprepro repository in `repo/`.
2. **Back up `keys/`** (offline, e.g. an encrypted USB stick). It is the only copy of
   the private key. Never commit `keys/gnupg/`.
3. On GitHub create a public repository, e.g. `<you>/btogsos-repo`, then:
   ```bash
   git clone https://github.com/<you>/btogsos-repo ~/src/btogsos-repo
   ./scripts/publish-repo.sh ~/src/btogsos-repo
   git -C ~/src/btogsos-repo push
   ```
   In the repo's **Settings → Pages**: Source "Deploy from a branch", branch `main`, folder `/`.
4. Put the URL in `config/build.conf`:
   ```bash
   REPO_URL="https://<you>.github.io/btogsos-repo"
   ```
   From the next ISO on, installed systems have `/etc/apt/sources.list.d/btogsos.sources`
   and update btogsos-* packages with everything else.

   For a system installed *before* that, add the source by hand (the page at
   `REPO_URL` shows the commands), or `sudo apt install ./btogsos-*.deb` from `build/debs/`.

## Shipping an update

```bash
# edit what you need (e.g. palette.json, a preset, a package list)
./build.sh packages repo          # versions are timestamped: 0.1.8+YYYYMMDDHHMMSS
./scripts/publish-repo.sh ~/src/btogsos-repo && git -C ~/src/btogsos-repo push
```
On each btogsOS machine: Discover → Updates, or `sudo apt update && sudo apt full-upgrade`.

Bump `BTOS_VERSION` in `config/build.conf` for a release (new ISO, new os-release
version). Package-only fixes don't need a bump: the timestamp already orders them.

## Adding or removing a package for all machines

Edit `config/packages/*.list`, run `./build.sh check` (validates the names), then
`./build.sh packages repo` and publish. Because `btogsos-desktop` depends on the lists,
`apt full-upgrade` installs new entries. Removed entries stay installed (APT doesn't
remove them on its own); remove them by hand, or add a `Conflicts:` to btogsos-desktop
if they must go.

## Key expiry

The key is valid for 5 years. To extend it: `GNUPGHOME=keys/gnupg gpg --quick-set-expire <fingerprint> 5y`,
then `./build.sh packages repo` (the keyring package ships the refreshed public key) and publish.
