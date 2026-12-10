#!/usr/bin/env python3
"""Write the btogsOS status icons (Wi-Fi, sound, battery, Bluetooth) as <name>.svg into a
folder. The drawings live in src/btos/statusicons.py.

usage: gen_status_icons.py <output-dir>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "btos"))
import statusicons  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(f"gen_status_icons: {statusicons.write_icons(Path(sys.argv[1]))} icons in {sys.argv[1]}")
