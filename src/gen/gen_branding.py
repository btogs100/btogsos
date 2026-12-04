#!/usr/bin/env python3
"""Logos, wallpapers (dark + light) and the Plymouth boot splash.

usage: gen_branding.py <output-root>
"""
from __future__ import annotations

import json
import shutil
import sys

from common import ASSETS, HERE, log, out_dir, palette, render_png, write

# 1920x1080 covers external monitors, 1366x768 is the Chromebook 3110 panel. Plasma scales
# the closest size; bigger PNGs only cost space (the grain keeps them from compressing).
WALL_SIZES = [(2560, 1440), (1920, 1080), (1366, 768)]


def wallpaper_svg(variant: str) -> str:
    p = palette()[variant]
    dark = variant == "dark"
    base2 = "#151618" if dark else "#ECEAE6"
    glow, glow_op = (p["accent"], 0.42) if dark else (p["accent"], 0.20)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160" viewBox="0 0 3840 2160">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p['base']}"/><stop offset="1" stop-color="{base2}"/>
    </linearGradient>
    <radialGradient id="glow" cx="3020" cy="2050" r="1900" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{glow}" stop-opacity="{glow_op}"/>
      <stop offset="0.45" stop-color="{glow}" stop-opacity="{glow_op * 0.35:.3f}"/>
      <stop offset="1" stop-color="{glow}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glow2" cx="420" cy="160" r="1500" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{p['focus']}" stop-opacity="{0.16 if dark else 0.14}"/>
      <stop offset="1" stop-color="{p['focus']}" stop-opacity="0"/>
    </radialGradient>
    <filter id="grain" x="0" y="0" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7"/>
      <feColorMatrix values="0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0 0.5  0 0 0 0.05 0"/>
    </filter>
  </defs>
  <rect width="3840" height="2160" fill="url(#bg)"/>
  <rect width="3840" height="2160" fill="url(#glow2)"/>
  <rect width="3840" height="2160" fill="url(#glow)"/>
  <path d="M2640 2160 L3840 960 L3840 2160 Z" fill="{glow}" fill-opacity="{0.045 if dark else 0.05}"/>
  <path d="M2980 2160 L3840 1300" stroke="{glow}" stroke-opacity="{0.22 if dark else 0.25}" stroke-width="3"/>
  <path d="M3060 2160 L3840 1380" stroke="{p['focus']}" stroke-opacity="{0.20 if dark else 0.22}" stroke-width="2"/>
  <rect width="3840" height="2160" filter="url(#grain)"/>
</svg>
"""


def plymouth(root) -> None:
    d = root / "usr/share/plymouth/themes/btogsos"
    render_png(ASSETS / "logo/btos-mark.svg", d / "logo.png", 112)
    write(d / "btogsos.plymouth", """[Plymouth Theme]
Name=btogsOS
Description=btogsOS boot splash
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/btogsos
ScriptFile=/usr/share/plymouth/themes/btogsos/btogsos.script
""")
    shutil.copy(HERE / "plymouth.script", d / "btogsos.script")
    pd = palette()["dark"]
    bars = {
        "bar": (160, f'<defs><linearGradient id="g"><stop offset="0" stop-color="{pd["focus"]}"/>'
                     f'<stop offset="1" stop-color="{pd["accent"]}"/></linearGradient></defs>'
                     '<rect width="160" height="4" fill="url(#g)"/>'),
        "track": (4, '<rect width="4" height="4" fill="#4D4F55"/>'),
    }
    for name, (w, body) in bars.items():
        svg = d / f"{name}.svg"
        write(svg, f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="4">{body}</svg>')
        render_png(svg, d / f"{name}.png", w, 4)
        svg.unlink()


# ── GRUB boot menu theme ────────────────────────────────────────────────────
# A calm, centred firmware-style menu: logo and name on top, one rounded panel
# with the entries, the selected entry in orange with a cyan edge, a cyan
# countdown bar and key hints at the bottom. Positions use GRUB's "50%-N"
# expressions so it stays centred at 1366x768 (Chromebook) and at 1080p/4K.
GRUB_FONT_TTF = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
GRUB_FONT_BOLD_TTF = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
# Latin-1, punctuation and arrows only: keeps the .pf2 files small.
GRUB_FONT_RANGES = "0x20-0x7E,0xA0-0x17F,0x2013-0x2026,0x2190-0x2193,0x21B5-0x21B5"
GRUB_FONTS = [  # (ttf, size, name grub-mkfont gives it: "<family> <style> <size>")
    (GRUB_FONT_TTF, 14, "DejaVu Sans Regular 14"),
    (GRUB_FONT_TTF, 16, "DejaVu Sans Regular 16"),
    (GRUB_FONT_TTF, 18, "DejaVu Sans Regular 18"),
    (GRUB_FONT_BOLD_TTF, 18, "DejaVu Sans Bold 18"),
    (GRUB_FONT_BOLD_TTF, 30, "DejaVu Sans Bold 30"),
]
ITEM_H = 38      # boot entry height (selection pixmaps are drawn at this height)
PANEL_R = 14     # panel corner radius / slice size


def _slices(d, prefix: str, svg_body: str, size: int, cut: int) -> None:
    """Cut a size x size SVG into GRUB's 9-slice pixmaps <prefix>_{nw,n,...,c}.png."""
    spans = {"w": (0, cut), "c": (cut, size - 2 * cut), "e": (size - cut, cut)}
    rows = {"n": (0, cut), "": (cut, size - 2 * cut), "s": (size - cut, cut)}
    for rk, (y, h) in rows.items():
        for ck, (x, w) in spans.items():
            name = (rk + (ck if ck != "c" else "")) if rk else ck
            svg = d / f"{prefix}_{name}.svg"
            write(svg, f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                       f'viewBox="{x} {y} {w} {h}">{svg_body}</svg>')
            render_png(svg, d / f"{prefix}_{name}.png", w, h)
            svg.unlink()


def grub_theme(root) -> None:
    import subprocess
    p = palette()["dark"]
    d = root / "usr/share/grub/themes/btogsos"
    d.mkdir(parents=True, exist_ok=True)

    # background: the dark wallpaper, slightly dimmer so the text reads well
    svg = d / "bg.svg"
    write(svg, wallpaper_svg("dark").replace("</svg>",
          '<rect width="3840" height="2160" fill="#000" fill-opacity="0.18"/></svg>'))
    render_png(svg, d / "background.png", 1920, 1080)
    svg.unlink()
    mark = (ASSETS / "logo/btos-mark.svg").read_text()
    inner = mark[mark.index(">", mark.index("<svg")) + 1: mark.rindex("</svg>")]
    vb = mark.split('viewBox="', 1)[1].split('"', 1)[0].split()
    hdr = d / "header.svg"
    write(hdr, f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="196" viewBox="0 0 480 196">
  <svg x="196" y="0" width="88" height="88" viewBox="{' '.join(vb)}">{inner}</svg>
  <text x="240" y="136" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" font-size="32" fill="{p['textStrong']}">btogsOS</text>
  <text x="240" y="176" text-anchor="middle" font-family="DejaVu Sans" font-size="17" fill="{p['secondary']}">A Debian system, cut to fit.</text>
</svg>''')
    render_png(hdr, d / "header.png", 480, 196)
    hdr.unlink()

    # 640x480 background for the BIOS (ISOLINUX) menu of the ISO: same look, smaller.
    wp = wallpaper_svg("dark")
    wp_inner = wp[wp.index(">", wp.index("<svg")) + 1: wp.rindex("</svg>")]
    sp = d / "isolinux.svg"
    write(sp, f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="480" viewBox="0 0 640 480">
  <svg width="640" height="480" viewBox="0 0 3840 2160" preserveAspectRatio="xMidYMid slice">{wp_inner}</svg>
  <rect width="640" height="480" fill="#000" fill-opacity="0.18"/>
  <svg x="288" y="34" width="64" height="64" viewBox="{' '.join(vb)}">{inner}</svg>
  <text x="320" y="130" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" font-size="24" fill="{p['textStrong']}">btogsOS</text>
  <text x="320" y="154" text-anchor="middle" font-family="DejaVu Sans" font-size="13" fill="{p['secondary']}">A Debian system, cut to fit.</text>
</svg>''')
    render_png(sp, d / "isolinux-splash.png", 640, 480)
    sp.unlink()

    # menu panel (9-slice, rounded, translucent surface with a hairline border)
    size = PANEL_R * 2 + 4
    _slices(d, "menu",
            f'<rect x=".5" y=".5" width="{size - 1}" height="{size - 1}" rx="{PANEL_R}" '
            f'fill="{p["surface"]}" fill-opacity="0.88" stroke="{p["border"]}"/>', size, PANEL_R)

    # selected entry: orange, rounded, with a cyan edge on the left
    sel = (f'<defs><clipPath id="r"><rect width="40" height="{ITEM_H}" rx="8"/></clipPath></defs>'
           f'<g clip-path="url(#r)"><rect width="40" height="{ITEM_H}" fill="{p["accent"]}"/>'
           f'<rect width="5" height="{ITEM_H}" fill="{p["focus"]}"/></g>')
    for name, (x, w) in {"w": (0, 12), "c": (12, 16), "e": (28, 12)}.items():
        s = d / f"select_{name}.svg"
        write(s, f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{ITEM_H}" '
                 f'viewBox="{x} 0 {w} {ITEM_H}">{sel}</svg>')
        render_png(s, d / f"select_{name}.png", w, ITEM_H)
        s.unlink()

    # scrollbar (only shows with many entries, e.g. several kernels + Ubuntu + Windows)
    for name, col in (("scroll_frame", p["border"]), ("scroll_thumb", p["focus"])):
        _slices(d, name, f'<rect width="8" height="8" rx="3" fill="{col}"/>', 8, 3)

    # countdown bar: GRUB makes a progress bar at least one text line tall, so the frame
    # has 8 px transparent top/bottom slices and the visible track is the 4 px middle.
    for name, col, edge in (("progress_frame", p["border"], True), ("progress_hl", p["focus"], False)):
        parts = {"c": (1, 4, col)}
        if edge:
            parts.update({"n": (1, 8, None), "s": (1, 8, None)})
        for part, (w, h, c) in parts.items():
            svg = d / f"{name}_{part}.svg"
            fill = f'<rect width="{w}" height="{h}" fill="{c}"/>' if c else ""
            write(svg, f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">{fill}</svg>')
            render_png(svg, d / f"{name}_{part}.png", w, h)
            svg.unlink()

    # fonts (grub-mkfont is in grub-common)
    for ttf, sz, name in GRUB_FONTS:
        out = d / f"{name.lower().replace(' ', '-')}.pf2"
        try:
            subprocess.run(["grub-mkfont", "-s", str(sz), "-r", GRUB_FONT_RANGES,
                            "-o", str(out), ttf], check=True)
        except FileNotFoundError:
            sys.exit("grub-mkfont not found: install grub-common (./build.sh deps)")

    write(d / "theme.txt", f"""# btogsOS GRUB theme (generated by gen_branding.py; edit the generator, not this file)
title-text: ""
desktop-image: "background.png"
desktop-image-scale-method: "crop"
desktop-color: "{p['base']}"
terminal-font: "DejaVu Sans Regular 16"
terminal-box: "menu_*.png"
terminal-left: "50%-440"
terminal-top: "18%"
terminal-width: "880"
terminal-height: "64%"

+ image {{
  left = 50%-240
  top = 12%
  file = "header.png"
}}

+ boot_menu {{
  left = 50%-330
  top = 12%+196
  width = 660
  height = 40%
  menu_pixmap_style = "menu_*.png"
  item_font = "DejaVu Sans Regular 18"
  item_color = "{p['text']}"
  selected_item_font = "DejaVu Sans Bold 18"
  selected_item_color = "{p['onAccent']}"
  selected_item_pixmap_style = "select_*.png"
  item_height = {ITEM_H}
  item_padding = 18
  item_spacing = 4
  icon_width = 0
  icon_height = 0
  item_icon_space = 0
  scrollbar = true
  scrollbar_width = 6
  scrollbar_frame = "scroll_frame_*.png"
  scrollbar_thumb = "scroll_thumb_*.png"
}}

+ progress_bar {{
  id = "__timeout__"
  left = 50%-330
  top = 12%+196+40%+10
  width = 660
  height = 20
  show_text = false
  font = "DejaVu Sans Regular 14"
  bar_style = "progress_frame_*.png"
  highlight_style = "progress_hl_*.png"
}}
+ label {{
  id = "__timeout__"
  left = 0
  top = 12%+196+40%+36
  width = 100%
  align = "center"
  text = "Starting the selected entry in %d seconds"
  font = "DejaVu Sans Regular 14"
  color = "{p['secondary']}"
}}
+ label {{
  left = 0
  top = 100%-36
  width = 100%
  align = "center"
  text = "Up/Down  choose     Enter  start     E  edit entry     C  command line"
  font = "DejaVu Sans Regular 14"
  color = "{p['disabled']}"
}}
""")


def main() -> None:
    root = out_dir(sys.argv)
    share = root / "usr/share"
    # logos
    for f in ("btos-mark.svg", "btos-wordmark-dark.svg", "btos-wordmark-light.svg"):
        (share / "btogsos/logo").mkdir(parents=True, exist_ok=True)
        shutil.copy(ASSETS / "logo" / f, share / "btogsos/logo" / f)
    for size in (64, 128, 256):
        render_png(ASSETS / "logo/btos-mark.svg", share / f"btogsos/logo/btos-mark-{size}.png", size)
    render_png(ASSETS / "logo/btos-wordmark-dark.svg", share / "btogsos/logo/btos-wordmark-dark.png", 720)
    render_png(ASSETS / "logo/btos-wordmark-light.svg", share / "btogsos/logo/btos-wordmark-light.png", 720)
    # icons (hicolor, scalable + a few PNG sizes for picky consumers)
    icons = {"btogsos-logo": ASSETS / "logo/btos-mark.svg",
             "btogsos-launcher": ASSETS / "icons/btogsos-launcher.svg",
             "btogsos-app-grid": ASSETS / "icons/btogsos-app-grid.svg"}
    for name, src in icons.items():
        dst = share / "icons/hicolor/scalable/apps" / f"{name}.svg"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)
        for s in (16, 22, 24, 32, 48, 64, 128):
            render_png(src, share / f"icons/hicolor/{s}x{s}/apps/{name}.png", s)
    # wallpapers (Plasma package: images/ for light, images_dark/ for dark)
    wp = share / "wallpapers/btogsOS"
    for variant, sub in (("light", "images"), ("dark", "images_dark")):
        svg = wp / f"contents/{variant}.svg"
        write(svg, wallpaper_svg(variant))
        for w, h in WALL_SIZES:
            render_png(svg, wp / f"contents/{sub}/{w}x{h}.png", w, h)
        svg.unlink()
    shutil.copy(wp / "contents/images_dark/1366x768.png", wp / "contents/screenshot.png")
    write(wp / "metadata.json", json.dumps({"KPlugin": {
        "Authors": [{"Name": "btogsOS"}], "Id": "btogsOS", "License": "GPL-3.0-or-later", "Name": "btogsOS"}}, indent=2) + "\n")
    plymouth(root)
    grub_theme(root)
    log("logos, icons, wallpapers, plymouth and GRUB themes written")


if __name__ == "__main__":
    main()
