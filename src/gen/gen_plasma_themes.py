#!/usr/bin/env python3
"""Build the four system Plasma themes (roundness presets) with themegen.

  btogsos-sharp (0 px) · btogsos (8 px, default) · btogsos-medium (14 px) · btogsos-pill

usage: gen_plasma_themes.py <output-root>
"""
from __future__ import annotations

import sys
from pathlib import Path

from common import log, out_dir

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "btos" / "dock"))
import themegen  # noqa: E402

PRESETS = {
    "btogsos-sharp": ("sharp", "btogsOS Sharp"),
    "btogsos": ("subtle", "btogsOS"),
    "btogsos-medium": ("medium", "btogsOS Medium"),
    "btogsos-pill": ("pill", "btogsOS Pill"),
}


def main() -> None:
    root = out_dir(sys.argv)
    for tid, (radius, name) in PRESETS.items():
        themegen.build(root / "usr/share/plasma/desktoptheme" / tid, tid, name, radius,
                       opacity=0.80, thickness=52, padding=6, indicator="dot", indicator_color="duo",
                       mirror=False, desc=f"btogsOS dock and popups — {radius} corners")
    log(f"{len(PRESETS)} Plasma themes written")


if __name__ == "__main__":
    main()
