#!/usr/bin/env python3
"""btogsOS status icons: Wi-Fi, wired, sound, battery and Bluetooth, for the panel/tray.

One drawing per state, written under every name the trays ask for:
  KDE Plasma  network-wireless-{0..100}[-locked], network-wireless-disconnected, network-wired-*,
              audio-volume-*-symbolic, battery-{000..100}[-charging], network-bluetooth-*
  Budgie/GTK  nm-signal-*[-secure], nm-no-connection, nm-device-wired, audio-volume-*-symbolic,
              battery-level-N[-charging]-symbolic, bluetooth-active/disabled-symbolic
(names taken from plasma-nm, plasma-pa, powerdevil/BatteryIcon.qml, bluedevil, Budgie's
status applet and network-manager-applet).

Fill-only shapes, so both recolouring systems work: KDE's <style id="current-color-scheme">
(ColorScheme-Text / NeutralText / NegativeText) and GTK's symbolic loader (which repaints every
fill in the text colour except elements with class warning/error). Dim parts use opacity.

Used by src/gen/gen_status_icons.py (icon themes) and dock/themegen.py (Plasma themes'
icons/*.svg, which Plasma may prefer over the icon theme for tray icons).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

DIM = 0.3
TEXT = 'fill="currentColor" class="ColorScheme-Text"'
WARN = 'fill="currentColor" class="ColorScheme-NeutralText warning"'
ERR = 'fill="currentColor" class="ColorScheme-NegativeText error"'
STYLE = ('<style id="current-color-scheme" type="text/css">'
         '.ColorScheme-Text{color:#e2e3e5}.ColorScheme-NeutralText{color:#ffb347}'
         '.ColorScheme-NegativeText{color:#ff5c5c}</style>')


def svg(*parts: str) -> str:
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
            f'<defs>{STYLE}</defs>' + "".join(parts) + "</svg>\n")


def f(n: float) -> str:
    return f"{n:.2f}".rstrip("0").rstrip(".")


# ── primitives (all filled) ──
def sector(cx, cy, r0, r1, a0, a1, cap=True):
    """Annular sector between radii r0..r1 and angles a0..a1 (degrees, 0 = up, clockwise),
    with round ends when cap. r0 = 0 gives a pie wedge."""
    def pt(r, a):
        t = math.radians(a)
        return cx + r * math.sin(t), cy - r * math.cos(t)
    large = 1 if abs(a1 - a0) > 180 else 0
    x1, y1 = pt(r1, a0); x2, y2 = pt(r1, a1)
    d = f"M{f(x1)} {f(y1)}A{f(r1)} {f(r1)} 0 {large} 1 {f(x2)} {f(y2)}"
    if r0 > 0:
        x3, y3 = pt(r0, a1); x4, y4 = pt(r0, a0)
        if cap:
            rc = (r1 - r0) / 2
            d += f"A{f(rc)} {f(rc)} 0 0 1 {f(x3)} {f(y3)}"
        else:
            d += f"L{f(x3)} {f(y3)}"
        d += f"A{f(r0)} {f(r0)} 0 {large} 0 {f(x4)} {f(y4)}"
        if cap:
            d += f"A{f(rc)} {f(rc)} 0 0 1 {f(x1)} {f(y1)}"
    else:
        d += f"L{f(cx)} {f(cy)}"
    return d + "Z"


def rrect(x, y, w, h, r):
    """Rounded rectangle as a path (so it can share a path with evenodd holes)."""
    r = min(r, w / 2, h / 2)
    return (f"M{f(x + r)} {f(y)}H{f(x + w - r)}A{f(r)} {f(r)} 0 0 1 {f(x + w)} {f(y + r)}"
            f"V{f(y + h - r)}A{f(r)} {f(r)} 0 0 1 {f(x + w - r)} {f(y + h)}H{f(x + r)}"
            f"A{f(r)} {f(r)} 0 0 1 {f(x)} {f(y + h - r)}V{f(y + r)}A{f(r)} {f(r)} 0 0 1 {f(x + r)} {f(y)}Z")


def capsule(x1, y1, x2, y2, w):
    """A stroke from (x1,y1) to (x2,y2), width w, round ends, as a filled path."""
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy); nx, ny = -dy / L * w / 2, dx / L * w / 2
    r = w / 2
    return (f"M{f(x1 + nx)} {f(y1 + ny)}L{f(x2 + nx)} {f(y2 + ny)}A{f(r)} {f(r)} 0 0 0 {f(x2 - nx)} {f(y2 - ny)}"
            f"L{f(x1 - nx)} {f(y1 - ny)}A{f(r)} {f(r)} 0 0 0 {f(x1 + nx)} {f(y1 + ny)}Z")


def path(d, paint=TEXT, opacity=1.0, evenodd=False):
    o = f' opacity="{opacity}"' if opacity < 1 else ""
    r = ' fill-rule="evenodd"' if evenodd else ""
    return f'<path d="{d}" {paint}{o}{r}/>'


def cross(cx, cy, s=2.2, w=1.5, paint=TEXT):
    return path(capsule(cx - s, cy - s, cx + s, cy + s, w) + capsule(cx - s, cy + s, cx + s, cy - s, w), paint)


# ── Wi-Fi: a fan of a wedge and three arcs ──
WX, WY, WA = 8, 13.6, 44


def wifi(level: int, lock=False, off=False) -> str:
    """level 0..4 = how many of [wedge, arc1, arc2, arc3] are lit."""
    cx = WX - (1.4 if lock else 0)
    bands = [(0, 2.7), (3.9, 5.6), (6.8, 8.5), (9.7, 11.3)]
    parts = []
    for i, (r0, r1) in enumerate(bands):
        lit = i < level and not off
        parts.append(path(sector(cx, WY, r0, r1, -WA, WA), opacity=1 if lit else DIM))
    if lock:   # small padlock, bottom right
        parts.append(path(rrect(10.6, 11.2, 5, 4.3, 1.1) + sector(13.1, 11.4, 1.0, 2.1, -90, 90, cap=False)))
    if off:
        parts.append(cross(13, 12.6, 1.9, 1.5))
    return svg(*parts)


def wired(on=True) -> str:
    ring = rrect(1.5, 1.5, 13, 13, 3.2) + rrect(3, 3, 10, 10, 2)
    port = "M5 6.4H6.6V5H9.4V6.4H11V11.4H5Z"
    parts = [path(ring, opacity=1 if on else DIM, evenodd=True), path(port, opacity=1 if on else DIM)]
    if not on:
        parts.append(cross(12.6, 12.6, 1.9, 1.5))
    return svg(*parts)


# ── sound: speaker and up to three waves ──
def speaker() -> str:
    return path(rrect(1, 5.6, 3.2, 4.8, 1) + "M4.6 5.6L8.2 2.6Q9 2 9 3V13Q9 14 8.2 13.4L4.6 10.4Z")


def volume(waves: int, muted=False, warn: str | None = None) -> str:
    parts = [speaker()]
    if muted:
        parts.append(cross(13, 8, 2.1, 1.5))
    else:
        for i, (r0, r1) in enumerate([(2.2, 3.5), (4.4, 5.7), (6.6, 7.6)]):
            paint = TEXT if warn is None else (WARN if warn == "warning" else ERR)
            parts.append(path(sector(8.6, 8, r0, r1, 50, 130), paint if i < waves else TEXT,
                              opacity=1 if i < waves else DIM))
    return svg(*parts)


# ── battery: horizontal, fill grows with charge; a bolt is cut out when charging ──
def bolt(cx, cy):
    return (f"M{f(cx + 0.6)} {f(cy - 3.4)}L{f(cx - 2.2)} {f(cy + 0.5)}H{f(cx - 0.1)}"
            f"L{f(cx - 0.7)} {f(cy + 3.4)}L{f(cx + 2.2)} {f(cy - 0.5)}H{f(cx + 0.1)}Z")


def battery(pct: int | None, charging=False) -> str:
    shell = rrect(0.5, 3.8, 13.2, 8.4, 2.4) + rrect(1.9, 5.2, 10.4, 5.6, 1.2)
    parts = [path(shell, evenodd=True), path(rrect(14.2, 6.3, 1.5, 3.4, 0.7))]
    if pct is None:   # no battery / unknown
        parts.append(cross(7.1, 8, 1.7, 1.4))
        return svg(*parts)
    w = 9.0 * max(pct, 6) / 100
    fill_d = rrect(2.6, 5.9, w, 4.2, 0.8)
    paint = ERR if pct <= 20 and not charging else TEXT
    if charging:   # the bolt is a hole where it overlaps the fill and solid elsewhere (evenodd)
        parts.append(path(fill_d + bolt(7.1, 8), paint, evenodd=True))
    else:
        parts.append(path(fill_d, paint))
    return svg(*parts)


# ── Bluetooth: the rune ──
def bluetooth(state: str) -> str:
    """state: on | off | connected"""
    w = 1.55
    rune = (capsule(8, 1.8, 8, 14.2, w) + capsule(8, 1.8, 11.4, 5.1, w) + capsule(11.4, 5.1, 4.6, 11.0, w)
            + capsule(4.6, 5.0, 11.4, 10.9, w) + capsule(11.4, 10.9, 8, 14.2, w))
    parts = [path(rune, opacity=DIM if state == "off" else 1)]
    if state == "connected":
        parts.append(f'<circle cx="2.3" cy="8" r="1.25" {TEXT}/><circle cx="13.7" cy="8" r="1.25" {TEXT}/>')
    if state == "off":
        parts.append(cross(12.8, 12.8, 1.8, 1.4))
    return svg(*parts)


def icons() -> dict[str, str]:
    out: dict[str, str] = {}

    def put(svgtext, *names, both=True):
        for n in names:
            out[n] = svgtext
            if both and not n.endswith("-symbolic"):
                out[n + "-symbolic"] = svgtext

    # Wi-Fi (Plasma: 0/20/40/60/80/100; nm-applet: 00/25/50/75/100)
    for pct, lvl in ((0, 0), (20, 1), (40, 2), (60, 3), (80, 4), (100, 4)):
        put(wifi(lvl), f"network-wireless-{pct}", f"network-wireless-connected-{pct:02d}" if pct else "network-wireless-connected-00")
        put(wifi(lvl, lock=True), f"network-wireless-{pct}-locked")
    for q, lvl in (("00", 1), ("25", 2), ("50", 3), ("75", 4), ("100", 4)):
        put(wifi(lvl), f"nm-signal-{q}")
        put(wifi(lvl, lock=True), f"nm-signal-{q}-secure")
    for sig, lvl in (("none", 0), ("weak", 1), ("ok", 2), ("good", 3), ("excellent", 4)):
        put(wifi(lvl), f"network-wireless-signal-{sig}")
    put(wifi(0, off=True), "network-wireless-disconnected", "network-wireless-offline", "network-wireless-off",
        "nm-no-connection", "network-unavailable", "network-offline")
    put(wifi(4), "network-wireless", "network-wireless-on", "nm-device-wireless")
    put(wired(True), "network-wired", "network-wired-activated", "nm-device-wired")
    put(wired(False), "network-wired-disconnected", "network-wired-offline")

    # sound
    put(volume(0, muted=True), "audio-volume-muted")
    put(volume(1), "audio-volume-low")
    put(volume(2), "audio-volume-medium")
    put(volume(3), "audio-volume-high")
    put(volume(3, warn="warning"), "audio-volume-high-warning")
    put(volume(3, warn="error"), "audio-volume-high-danger")

    # battery (Plasma: battery-000..100 [-charging]; Budgie: battery-level-N[-charging]-symbolic)
    for pct in range(0, 101, 10):
        put(battery(pct), f"battery-{pct:03d}", f"battery-level-{pct}")
        put(battery(pct, charging=True), f"battery-{pct:03d}-charging", f"battery-level-{pct}-charging")
    put(battery(100, charging=True), "battery-full-charged", "battery-full-charging")
    put(battery(100), "battery-full")
    put(battery(60), "battery-good")
    put(battery(30), "battery-low")
    put(battery(10), "battery-caution")
    put(battery(0), "battery-empty")
    for n, p in (("good", 60), ("low", 30), ("caution", 10), ("empty", 0), ("full", 100)):
        put(battery(p, charging=True), f"battery-{n}-charging")
    put(battery(None), "battery-missing")

    # Bluetooth (Plasma: network-bluetooth[-activated|-inactive]; Budgie: bluetooth-active/disabled)
    put(bluetooth("on"), "network-bluetooth", "bluetooth-active", "bluetooth")
    put(bluetooth("connected"), "network-bluetooth-activated", "bluetooth-paired")
    put(bluetooth("off"), "network-bluetooth-inactive", "bluetooth-disabled")
    return out


def write_icons(dest: Path) -> int:
    """Write every icon as <dest>/<name>.svg."""
    dest.mkdir(parents=True, exist_ok=True)
    ic = icons()
    for name, text in ic.items():
        (dest / f"{name}.svg").write_text(text, encoding="utf-8")
    return len(ic)


def plasma_sheets() -> dict[str, str]:
    """Plasma theme icon sheets: icons/<prefix>.svg holding one 16×16 group per icon name
    (Plasma looks up "network-wireless-60" as element "network-wireless-60" in icons/network.svg)."""
    groups: dict[str, list[str]] = {}
    for i, (name, text) in enumerate(sorted(icons().items())):
        inner = text.split("</defs>", 1)[1].rsplit("</svg>", 1)[0]
        prefix = name.split("-", 1)[0]
        n = len(groups.setdefault(prefix, []))
        x, y = (n % 16) * 20, (n // 16) * 20
        groups[prefix].append(f'<g id="{name}" transform="translate({x} {y})">'
                              f'<rect width="16" height="16" fill="#000" fill-opacity="0"/>{inner}</g>')
    out = {}
    for prefix, gs in groups.items():
        rows = (len(gs) + 15) // 16
        out[prefix] = (f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="{rows * 20}">'
                       f'<defs>{STYLE}</defs>' + "".join(gs) + "</svg>\n")
    return out


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: statusicons.py <output-dir>")
    print(f"statusicons: {write_icons(Path(sys.argv[1]))} icons in {sys.argv[1]}")


if __name__ == "__main__":
    main()
