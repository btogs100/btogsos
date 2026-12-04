"""Helpers shared by the build-time generators in src/gen/ (stdlib only)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# In a package build tree the layout is <pkg>/_src/gen, <pkg>/_assets; in the
# git tree it is src/gen and assets/. Support both.
ASSETS = next(p for p in (HERE.parent.parent / "_assets", HERE.parent.parent / "assets") if p.exists())


def palette() -> dict:
    with open(ASSETS / "palette.json", encoding="utf-8") as f:
        data = json.load(f)
    data.pop("_comment", None)
    return data


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_csv(h: str) -> str:
    return ",".join(str(c) for c in hex_to_rgb(h))


def mix(a: str, b: str, t: float) -> str:
    """Blend colour a toward b by t (0..1)."""
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ra, rb))


def luminance(h: str) -> float:
    def ch(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def render_png(svg: Path, png: Path, width: int, height: int | None = None) -> None:
    png.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["rsvg-convert", "-w", str(width)]
    if height:
        cmd += ["-h", str(height)]
    cmd += ["-o", str(png), str(svg)]
    try:
        subprocess.run(cmd, check=True)
    except FileNotFoundError:
        sys.exit("rsvg-convert not found: install librsvg2-bin (./build.sh deps)")


def out_dir(argv: list[str]) -> Path:
    if len(argv) < 2:
        sys.exit(f"usage: {Path(argv[0]).name} <output-root>")
    p = Path(argv[1]).resolve()
    p.mkdir(parents=True, exist_ok=True)
    return p


def log(msg: str) -> None:
    print(f"  [{Path(sys.argv[0]).stem}] {msg}", file=sys.stderr)


os.environ.setdefault("SOURCE_DATE_EPOCH", "1700000000")
