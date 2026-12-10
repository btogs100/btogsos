#!/usr/bin/env python3
"""Make 'btogsos-papirus-dark' and 'btogsos-papirus-light': tiny icon themes that
inherit Papirus and only recolour folders.

Why not run papirus-folders (MIT)? papirus-folders works by rewriting symlinks
INSIDE /usr/share/icons/Papirus, which belongs to the papirus-icon-theme
package: every Papirus update silently undoes it, and dpkg --verify flags it.
We do the same thing the update-safe way: our own theme dirs whose
folder-*.svg symlinks point at Papirus's existing coloured variants
(folder-<colour>-*.svg), with Inherits=Papirus-Dark/Light for everything else.
Same pixels, no files of another package touched.

The colour is chosen automatically: we read each Papirus folder colour's main
fill and pick the one nearest the btogsOS accent, printing the comparison
(the `papirus-folders --list` question, answered with numbers).
Override with FOLDER_COLOR=<name> in config/build.conf.

usage: gen_icons.py <output-root> [colour|auto]
"""
from __future__ import annotations

import configparser
import os
import re
import sys
from collections import Counter
from pathlib import Path

from common import hex_to_rgb, log, out_dir, palette, write

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "btos"))
import statusicons  # noqa: E402

STATUS_DIR = "scalable/btogsos-status"
STATUS_SECTION = ["Size=16", "MinSize=8", "MaxSize=512", "Context=Status", "Type=Scalable"]

PAPIRUS = Path(os.environ.get("PAPIRUS_DIR", "/usr/share/icons/Papirus"))
AVOID = {"yaru", "deeporange"}  # yaru and deeporange (#E95420) are Ubuntu's orange: stay clear


def colours() -> list[str]:
    probe = PAPIRUS / "64x64/places"
    names = set()
    for f in probe.glob("folder-*-documents.svg"):
        c = f.name[len("folder-"):-len("-documents.svg")]
        if (probe / f"folder-{c}.svg").exists():
            names.add(c)
    return sorted(names)


def main_fill(svg: Path) -> str | None:
    txt = svg.read_text(encoding="utf-8", errors="replace")
    fills = re.findall(r'fill[:=]"?\s*(#[0-9a-fA-F]{6})', txt)
    fills = [f.upper() for f in fills if f.upper() not in ("#FFFFFF", "#000000")]
    return Counter(fills).most_common(1)[0][0] if fills else None


def distance(a: str, b: str) -> float:
    # "redmean" weighted RGB distance: cheap and perceptually decent.
    (r1, g1, b1), (r2, g2, b2) = hex_to_rgb(a), hex_to_rgb(b)
    rm = (r1 + r2) / 2
    return ((2 + rm / 256) * (r1 - r2) ** 2 + 4 * (g1 - g2) ** 2 + (2 + (255 - rm) / 256) * (b1 - b2) ** 2) ** 0.5


def choose(requested: str) -> str:
    avail = colours()
    if not avail:
        sys.exit(f"gen_icons: no Papirus folder colours found under {PAPIRUS} (install papirus-icon-theme)")
    accent = palette()["dark"]["accent"]
    rows = []
    for c in avail:
        fill = main_fill(PAPIRUS / f"64x64/places/folder-{c}.svg")
        if fill:
            rows.append((distance(fill, accent), c, fill))
    rows.sort()
    log(f"Papirus folder colours vs accent {accent} (nearest first):")
    for d, c, fill in rows[:8]:
        note = "  (skipped: Ubuntu identity)" if c in AVOID else ""
        log(f"   {c:12} {fill}  distance {d:6.1f}{note}")
    if requested and requested != "auto":
        if requested not in avail:
            sys.exit(f"gen_icons: FOLDER_COLOR={requested} not available; choose one of: {', '.join(avail)}")
        return requested
    best = next(r for r in rows if r[1] not in AVOID)
    if best[0] > 120:
        log(f"   NOTE: nearest colour '{best[1]}' is not a close match ({best[0]:.0f}). "
            "Folders will be slightly off-accent; a recoloured copy would need a licence-compatible fork.")
    return best[1]


def build(root: Path, colour: str) -> None:
    idx = configparser.ConfigParser(interpolation=None, strict=False)
    idx.optionxform = str
    idx.read(PAPIRUS / "index.theme", encoding="utf-8")
    dirs = [d for d in idx["Icon Theme"]["Directories"].split(",") if d and d in idx
            and idx[d].get("Context", "") == "Places"]
    pat = re.compile(rf"^(folder|user)-{re.escape(colour)}(-.*)?\.svg$")
    alias = re.compile(r"^(folder|user)-([a-z]+)(-.*)?\.svg$")
    known = set(colours())
    linked = 0
    for variant, inherits in (("dark", "Papirus-Dark,breeze-dark,hicolor"), ("light", "Papirus-Light,breeze,hicolor")):
        name = f"btogsos-papirus-{variant}"
        base = root / "usr/share/icons" / name
        used = []
        for d in dirs:
            src = PAPIRUS / d
            if not src.is_dir():
                continue
            targets: dict[str, str] = {}
            for f in sorted(src.iterdir()):
                # 1) folder-<colour>-X.svg  →  folder-X.svg
                m = pat.match(f.name)
                if m:
                    targets[f"{m.group(1)}{m.group(2) or ''}.svg"] = f.name
                # 2) Papirus aliases (e.g. folder-publicshare.svg → folder-blue-public.svg):
                #    follow them to the same variant in our colour, like papirus-folders does.
                elif f.is_symlink():
                    a = alias.match(os.path.basename(os.path.realpath(f)))   # follow alias chains
                    if a and a.group(2) in known:
                        cand = f"{a.group(1)}-{colour}{a.group(3) or ''}.svg"
                        if (src / cand).exists():
                            targets.setdefault(f.name, cand)
            for name_, target in targets.items():
                f = src / target
                link = base / d / name_
                link.parent.mkdir(parents=True, exist_ok=True)
                if link.is_symlink() or link.exists():
                    link.unlink()
                # relative link (Debian policy), resolved against the installed location
                link.symlink_to(os.path.relpath(f"/usr/share/icons/Papirus/{d}/{f.name}", f"/usr/share/icons/{name}/{d}"))
                linked += 1
            if (base / d).exists():
                used.append(d)
        # btogsOS tray icons: Wi-Fi, sound, battery, Bluetooth (they win over Papirus's,
        # because a theme's own directories are searched before the themes it inherits)
        nstatus = statusicons.write_icons(base / STATUS_DIR)
        if variant == "light":
            for f in (base / STATUS_DIR).glob("*.svg"):
                f.write_text(f.read_text(encoding="utf-8").replace("color:#e2e3e5", "color:#232428"), encoding="utf-8")
        lines = ["[Icon Theme]", f"Name=btogsOS Papirus {variant.title()}",
                 f"Comment=Papirus with {colour} folders (btogsOS)", f"Inherits={inherits}",
                 "Hidden=false", f"Directories={','.join([STATUS_DIR] + used)}", ""]
        lines += [f"[{STATUS_DIR}]"] + STATUS_SECTION + [""]
        for d in used:
            lines.append(f"[{d}]")
            lines += [f"{k}={v}" for k, v in idx[d].items()]
            lines.append("")
        write(base / "index.theme", "\n".join(lines))
    log(f"icon themes with '{colour}' folders: {linked} links, {nstatus} status icons each")
    write(root / "usr/share/doc/btogsos-theme/folder-colour.txt", f"{colour}\n")


def main() -> None:
    root = out_dir(sys.argv)
    requested = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("FOLDER_COLOR", "auto")
    build(root, choose(requested))


if __name__ == "__main__":
    main()
