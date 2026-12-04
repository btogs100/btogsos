#!/usr/bin/env python3
"""Plasma Global Themes (look-and-feel): org.btogsos.desktop (dark) and
org.btogsos.desktop.light. Each sets colours, icons, Plasma theme, Aurorae
decoration, cursor and splash. The dark one also carries the default desktop
layout (the btogsOS dock, no top bar), which plasmashell runs once for every
new user.

Switch with System Settings → Global Theme, or `plasma-apply-lookandfeel -a <id>`.

usage: gen_lnf.py <output-root>
"""
from __future__ import annotations

import json
import shutil
import sys

from common import ASSETS, HERE, log, out_dir, palette, render_png, write

sys.path.insert(0, str(HERE.parent))
from btos.config import Settings  # noqa: E402
from btos.dock import panel  # noqa: E402

WALLPAPER = "file:///usr/share/wallpapers/btogsOS/"

VARIANTS = {
    "org.btogsos.desktop": dict(name="btogsOS Dark", mode="dark", colors="BtogsOSDark",
                                icons="btogsos-papirus-dark", aurorae="btogsos-dark"),
    "org.btogsos.desktop.light": dict(name="btogsOS Light", mode="light", colors="BtogsOSLight",
                                      icons="btogsos-papirus-light", aurorae="btogsos-light"),
}

SPLASH_QML = """import QtQuick

// btogsOS login splash. ksplashqml sets `stage` from 0 to 6 while Plasma starts.
Rectangle {
    id: root
    color: "%(base)s"
    property int stage

    onStageChanged: if (stage == 2) intro.start()

    Image {
        id: mark
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -24
        source: "images/logo.svg"
        sourceSize.width: 96
        sourceSize.height: 96
        opacity: 0
    }
    Rectangle {
        id: track
        anchors.top: mark.bottom
        anchors.topMargin: 28
        anchors.horizontalCenter: parent.horizontalCenter
        width: 160; height: 2; radius: 1
        color: "%(track)s"
        Rectangle {
            height: parent.height; radius: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "%(focus)s" }
                GradientStop { position: 1; color: "%(accent)s" }
            }
            width: parent.width * Math.min(1, root.stage / 6)
            Behavior on width { NumberAnimation { duration: 400; easing.type: Easing.OutCubic } }
        }
    }
    OpacityAnimator { id: intro; target: mark; from: 0; to: 1; duration: 600; easing.type: Easing.OutCubic }
}
"""


def defaults(v: dict) -> str:
    return f"""[kdeglobals][General]
ColorScheme={v['colors']}

[kdeglobals][Icons]
Theme={v['icons']}

[kdeglobals][KDE]
widgetStyle=Breeze

[plasmarc][Theme]
name=btogsos

[kcminputrc][Mouse]
cursorTheme=breeze_cursors

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__{v['aurorae']}

[ksplashrc][KSplash]
Engine=KSplashQML
Theme=org.btogsos.desktop
"""


def preview_svg(mode: str) -> str:
    p = palette()[mode]
    dark = mode == "dark"
    dock = "#2A2C30" if dark else "#FFFFFF"
    win = p["surface"] if dark else p["base"]
    icons = "".join(f'<rect x="{208 + i * 30}" y="196" width="22" height="22" rx="5" fill="{c}"/>'
                    for i, c in enumerate(["#5294E2", "#E5534B", "#3A3C41", "#4FB878", "#C58AE0"]))
    dots = "".join(f'<circle cx="{219 + i * 30}" cy="223" r="1.6" fill="{p["focus"] if i == 0 else p["accent"]}"/>'
                   for i in (0, 1, 3))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="480" height="270">
  <defs><radialGradient id="g" cx="400" cy="270" r="300" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{p['accent']}" stop-opacity="{0.4 if dark else 0.2}"/>
    <stop offset="1" stop-color="{p['accent']}" stop-opacity="0"/></radialGradient></defs>
  <rect width="480" height="270" fill="{p['base']}"/><rect width="480" height="270" fill="url(#g)"/>
  <rect x="90" y="36" width="300" height="140" rx="8" fill="{win}" stroke="{p['border']}"/>
  <rect x="90" y="36" width="300" height="22" rx="8" fill="{win}"/>
  <rect x="90" y="58" width="78" height="118" fill="{'#26282B' if dark else '#ECEAE7'}"/>
  <path d="M354 44 l6 6 m0 -6 l-6 6" stroke="{p['accent']}" stroke-width="1.6" stroke-linecap="round"/>
  <rect x="160" y="188" width="196" height="40" rx="8" fill="{dock}" fill-opacity="0.85" stroke="{p['border']}"/>
  <rect x="172" y="196" width="22" height="22" rx="5" fill="{p['accent']}"/>
  {icons}{dots}
</svg>
"""


def main() -> None:
    root = out_dir(sys.argv)
    layout = panel.build_script(Settings(), keep_launchers=False, wallpaper=WALLPAPER)
    for pid, v in VARIANTS.items():
        d = root / "usr/share/plasma/look-and-feel" / pid
        meta = {"KPackageStructure": "Plasma/LookAndFeel",
                "KPlugin": {"Authors": [{"Name": "btogsOS"}], "Category": "",
                            "Description": f"{v['name']}: trimmed, dark-first Plasma with the BtOS dock",
                            "Id": pid, "License": "GPL-3.0-or-later", "Name": v["name"], "Version": "1.0"},
                "X-Plasma-APIVersion": "2"}
        write(d / "metadata.json", json.dumps(meta, indent=2) + "\n")
        write(d / "contents/defaults", defaults(v))
        write(d / "contents/layouts/org.kde.plasma.desktop-layout.js", layout)
        svg = d / "contents/previews/preview.svg"
        write(svg, preview_svg(v["mode"]))
        render_png(svg, d / "contents/previews/preview.png", 480)
        render_png(svg, d / "contents/previews/fullscreenpreview.jpg.png", 1440)
        (d / "contents/previews/fullscreenpreview.jpg.png").rename(d / "contents/previews/fullscreenpreview.png")
        svg.unlink()
    # The splash lives in the dark package (both variants point at it).
    sp = root / "usr/share/plasma/look-and-feel/org.btogsos.desktop/contents/splash"
    p = palette()["dark"]
    write(sp / "Splash.qml", SPLASH_QML % {"base": p["base"], "accent": p["accent"], "focus": p["focus"],
                                           "track": "#3A3C41"})
    (sp / "images").mkdir(parents=True, exist_ok=True)
    shutil.copy(ASSETS / "logo/btos-mark.svg", sp / "images/logo.svg")
    log("look-and-feel packages written")


if __name__ == "__main__":
    main()
