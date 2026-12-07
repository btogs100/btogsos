# btogsOS website

Plain static site: no build step. Open `index.html` locally to preview.

## Codeberg Pages
1. Create a repo named `pages` on Codeberg.
2. Push these files to its default branch (index.html at the root).
3. Visit https://YOURNAME.codeberg.page/

(Or push to a `pages` branch of any repo → https://YOURNAME.codeberg.page/REPO/ — all paths are relative except 404.html.)

## GitHub Pages
Published from the `gh-pages` branch of the btogsos repository:
https://btogs100.github.io/btogsos/ (repository Settings → Pages → Source: gh-pages, / (root)).
`.nojekyll` stops GitHub from running Jekyll on it.

## Render
1. Push these files to a GitHub/GitLab repo.
2. Render → New → Static Site (or Blueprint, which reads `render.yaml`).
3. Build command: empty. Publish directory: `.`

## Downloads
The ISO and source buttons link to GitHub Releases of btogs100/btogsos
(`releases/latest/download/btogsos-amd64.iso` and `.../btogsos-source.zip`). Each tested
build publishes both there automatically, so the site never needs a new upload.
The version, size and date next to the button are read from GitHub when the page opens.
