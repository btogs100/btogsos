#!/usr/bin/env python3
"""Generate the btogsOS Aurorae window decorations (dark + light).

Flat titlebar, 8 px top corners, 1 px border, soft symmetric shadow, and flat
glyph buttons with the close button in the accent colour. Aurorae is KWin's
SVG decoration engine (part of kwin on Debian 13; 'kwin-style-aurorae' on
Plasma >= 6.4.90). Selected with kwinrc:
  [org.kde.kdecoration2] library=org.kde.kwin.aurorae  theme=__aurorae__svg__btogsos-dark

Limitation: only the TOP corners are rounded. The client window paints its
own square bottom edge; rounding it needs a third-party KWin effect.

usage: gen_aurorae.py <output-root>
"""
from __future__ import annotations

import math
import sys

from common import log, out_dir, palette, rgb_csv, write

P = 12          # shadow padding
R = 8           # corner radius (top)
TH = 30         # title area height (TitleEdgeTop + TitleHeight + TitleEdgeBottom)
L = P + R       # left/right piece width
T = P + TH      # top piece height
BM = P + 1      # bottom piece height
E = 4           # edge/center piece length
SHADOW = 0.32
BTN = 28


class Canvas:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.x = 0
        self.defs: list[str] = []
        self.n = 0

    def place(self, w: float) -> float:
        x = self.x
        self.x += w + 6
        return x

    def gid(self) -> str:
        self.n += 1
        return f"g{self.n}"

    def svg(self, h: float) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.x:.0f}" height="{h:.0f}">'
                f'<defs>{"".join(self.defs)}</defs>{"".join(self.parts)}</svg>\n')


def stops() -> str:
    return (f'<stop offset="0" stop-color="#000000" stop-opacity="{SHADOW}"/>'
            '<stop offset="1" stop-color="#000000" stop-opacity="0"/>')


def lin(c: Canvas, x1, y1, x2, y2) -> str:
    g = c.gid()
    c.defs.append(f'<linearGradient id="{g}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
                  f"{stops()}</linearGradient>")
    return f"url(#{g})"


def rad(c: Canvas, cx, cy, r, inner: float = 0.0) -> str:
    g = c.gid()
    c.defs.append(f'<radialGradient id="{g}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{r}">'
                  f'<stop offset="{inner:.4f}" stop-color="#000000" stop-opacity="{SHADOW}"/>'
                  f'<stop offset="1" stop-color="#000000" stop-opacity="0"/></radialGradient>')
    return f"url(#{g})"


def rect(x, y, w, h, fill, extra="") -> str:
    return f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{fill}" {extra}/>' if w > 0 and h > 0 else ""


def element(c: Canvas, eid: str, w: float, h: float, body_fn) -> None:
    x = c.place(w)
    c.parts.append(f'<g id="{eid}">{rect(x, 0, w, h, "#000000", "fill-opacity=\'0\'")}{body_fn(x, 0)}</g>')


def decoration(variant: str) -> str:
    p = palette()[variant]
    dark = variant == "dark"
    title = {"active": p["surface"] if dark else p["base"],
             "inactive": "#26282B" if dark else "#EFEDEA"}
    border = {"active": p["border"], "inactive": "#333539" if dark else "#E3E0DC"}
    c = Canvas()

    for state in ("active", "inactive"):
        pre = "decoration" if state == "active" else "decoration-inactive"
        tc, bc = title[state], border[state]

        def topleft(x, y, mirror=False):
            # all coordinates in piece space, mirrored for topright
            def X(u): return x + (L - u if mirror else u)
            s = []
            # shadow: rounded corner quadrant, then straight runs
            s.append(rect(min(X(0), X(P + R)), y, P + R, P + R, rad(c, X(P + R), y + P + R, R + P, R / (R + P))))
            s.append(rect(min(X(0), X(P)), y + P + R, P, T - P - R, lin(c, X(P), 0, X(0), 0)))
            # window: title fill with a rounded corner, 1 px border on top of it
            pts = [(X(L), y + T), (X(P), y + T), (X(P), y + P + R)]
            pts += [(X(P + R - R * math.cos(math.radians(a))), y + P + R - R * math.sin(math.radians(a)))
                    for a in range(0, 91, 6)]
            pts += [(X(L), y + P)]
            s.append(f'<polygon points="{" ".join(f"{a:.3f},{b:.3f}" for a, b in pts)}" fill="{tc}"/>')
            # 1 px border as a filled ring (a stroke would grow the element's bounding box)
            def ring_pt(rr, a):
                return (X(P + R - rr * math.cos(math.radians(a))), y + P + R - rr * math.sin(math.radians(a)))
            ring = [(X(P), y + T)] + [ring_pt(R, a) for a in range(0, 91, 6)] + [(X(L), y + P), (X(L), y + P + 1)]
            ring += [ring_pt(R - 1, a) for a in range(90, -1, -6)] + [(X(P + 1), y + T)]
            s.append(f'<polygon points="{" ".join(f"{a:.3f},{b:.3f}" for a, b in ring)}" fill="{bc}"/>')
            return "".join(s)

        element(c, f"{pre}-topleft", L, T, lambda x, y: topleft(x, y))
        element(c, f"{pre}-topright", L, T, lambda x, y: topleft(x, y, mirror=True))
        element(c, f"{pre}-top", E, T, lambda x, y: rect(x, y, E, P, lin(c, 0, y + P, 0, y)) +
                rect(x, y + P, E, T - P, tc) + rect(x, y + P, E, 1, bc))
        element(c, f"{pre}-left", L, E, lambda x, y: rect(x, y, P, E, lin(c, x + P, 0, x, 0)) +
                rect(x + P, y, L - P, E, tc) + rect(x + P, y, 1, E, bc))
        element(c, f"{pre}-right", L, E, lambda x, y: rect(x + R, y, P, E, lin(c, x + R, 0, x + L, 0)) +
                rect(x, y, R, E, tc) + rect(x + R - 1, y, 1, E, bc))
        element(c, f"{pre}-center", E, E, lambda x, y: rect(x, y, E, E, tc))
        element(c, f"{pre}-bottom", E, BM, lambda x, y: rect(x, y + 1, E, P, lin(c, 0, y + 1, 0, y + BM)) +
                rect(x, y, E, 1, bc))

        def bottomcorner(x, y, mirror=False):
            def X(u): return x + (L - u if mirror else u)
            s = [rect(min(X(0), X(P)), y + 1, P, P, rad(c, X(P), y + 1, P)),
                 rect(min(X(0), X(P)), y, P, 1, lin(c, X(P), 0, X(0), 0)),
                 rect(min(X(P), X(L)), y + 1, R, P, lin(c, 0, y + 1, 0, y + BM)),
                 rect(min(X(P), X(L)), y, R, 1, bc)]
            return "".join(s)

        element(c, f"{pre}-bottomleft", L, BM, lambda x, y: bottomcorner(x, y))
        element(c, f"{pre}-bottomright", L, BM, lambda x, y: bottomcorner(x, y, mirror=True))

        # maximized: flat bar, no shadow, no corners
        mpre = "decoration-maximized" if state == "active" else "decoration-maximized-inactive"
        for name, w, h in (("topleft", 1, TH), ("top", E, TH), ("topright", 1, TH), ("left", 1, E),
                           ("center", E, E), ("right", 1, E), ("bottomleft", 1, 1), ("bottom", E, 1),
                           ("bottomright", 1, 1)):
            element(c, f"{mpre}-{name}", w, h, lambda x, y, w=w, h=h: rect(x, y, w, h, tc))
    return c.svg(max(T, BM, TH) + 2)


GLYPHS = {
    "close": lambda col, w: (f'<path d="M-4.5,-4.5 L4.5,4.5 M4.5,-4.5 L-4.5,4.5" stroke="{col}" stroke-width="{w}" '
                             'stroke-linecap="round" fill="none"/>'),
    "minimize": lambda col, w: f'<path d="M-5,0.5 L5,0.5" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>',
    "maximize": lambda col, w: (f'<rect x="-4.5" y="-4.5" width="9" height="9" rx="1.5" stroke="{col}" '
                                f'stroke-width="{w}" fill="none"/>'),
    "restore": lambda col, w: (f'<rect x="-5" y="-2.5" width="7.5" height="7.5" rx="1.5" stroke="{col}" stroke-width="{w}" fill="none"/>'
                               f'<path d="M-2,-2.5 L-2,-5 L5,-5 L5,2 L2.5,2" stroke="{col}" stroke-width="{w}" fill="none" '
                               'stroke-linejoin="round"/>'),
    "alldesktops": lambda col, w: f'<circle r="3.2" fill="none" stroke="{col}" stroke-width="{w}"/><circle r="1" fill="{col}"/>',
    "keepabove": lambda col, w: (f'<path d="M-4.5,2.5 L0,-2 L4.5,2.5" stroke="{col}" stroke-width="{w}" fill="none" '
                                 'stroke-linecap="round" stroke-linejoin="round"/>'),
    "keepbelow": lambda col, w: (f'<path d="M-4.5,-2.5 L0,2 L4.5,-2.5" stroke="{col}" stroke-width="{w}" fill="none" '
                                 'stroke-linecap="round" stroke-linejoin="round"/>'),
    "shade": lambda col, w: f'<path d="M-5,-3 L5,-3" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>',
}


def button(variant: str, kind: str) -> str:
    p = palette()[variant]
    dark = variant == "dark"
    glyph = GLYPHS[kind]
    is_close = kind == "close"
    neutral = p["textStrong"] if dark else p["text"]
    states = {
        "active":            ("", p["accent"] if is_close else neutral, 1.6),
        "inactive":          ("", p["secondary"], 1.4),
        "deactivated":       ("", p["disabled"], 1.4),
        # close: solid orange; the others: cyan tint + cyan glyph
        "hover":             (p["accent"] if is_close else p["focus"] + "33",
                              p["onAccent"] if is_close else p["focus"], 1.7),
        "pressed":           (p["accentPressed"] if is_close else p["focus"] + "55",
                              p["onAccent"] if is_close else p["focus"], 1.7),
        "hover-inactive":    (p["accent"] if is_close else p["focus"] + "33",
                              p["onAccent"] if is_close else p["focus"], 1.6),
        "pressed-inactive":  (p["accentPressed"] if is_close else p["focus"] + "55",
                              p["onAccent"] if is_close else p["focus"], 1.6),
    }
    parts, x = [], 0
    for state, (bg, fg, w) in states.items():
        cx, cy = x + BTN / 2, BTN / 2
        circle = ""
        if bg:
            col, op = (bg[:7], int(bg[7:], 16) / 255) if len(bg) == 9 else (bg, 1.0)
            circle = f'<circle cx="{cx}" cy="{cy}" r="10" fill="{col}" fill-opacity="{op:.3f}"/>'
        parts.append(f'<g id="{state}-center"><rect x="{x}" y="0" width="{BTN}" height="{BTN}" fill="#000000" '
                     f'fill-opacity="0"/>{circle}<g transform="translate({cx},{cy})">{glyph(fg, w)}</g></g>')
        x += BTN + 4
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{x}" height="{BTN}">{"".join(parts)}</svg>\n'


def rc(variant: str) -> str:
    p = palette()[variant]
    return f"""[General]
ActiveTextColor={rgb_csv(p["textStrong"])}
InactiveTextColor={rgb_csv(p["secondary"])}
TitleAlignment=Center
TitleVerticalAlignment=Center
Animation=120
Shadow=true
DecorationPosition=0

[Layout]
BorderLeft=1
BorderRight=1
BorderBottom=1
TitleEdgeTop=1
TitleEdgeBottom=1
TitleEdgeLeft=6
TitleEdgeRight=6
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=1
TitleEdgeLeftMaximized=4
TitleEdgeRightMaximized=4
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight={TH - 2}
ButtonWidth={BTN}
ButtonHeight={BTN}
ButtonSpacing=2
ButtonMarginTop=0
ButtonMarginTopMaximized=0
ExplicitButtonSpacer=8
PaddingTop={P}
PaddingBottom={P}
PaddingLeft={P}
PaddingRight={P}
"""


def main() -> None:
    root = out_dir(sys.argv)
    for variant in ("dark", "light"):
        tid = f"btogsos-{variant}"
        d = root / "usr/share/aurorae/themes" / tid
        write(d / "decoration.svg", decoration(variant))
        for kind in GLYPHS:
            write(d / f"{kind}.svg", button(variant, kind))
        write(d / f"{tid}rc", rc(variant))
        write(d / "metadata.desktop", f"""[Desktop Entry]
Name=btogsOS {variant.title()}
Comment=Flat btogsOS window decoration (close button in the accent colour)
X-KDE-PluginInfo-Author=btogsOS
X-KDE-PluginInfo-Name={tid}
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-License=GPL-3.0-or-later
X-KDE-PluginInfo-Category=
""")
    log(f"Aurorae themes written to {root}")


if __name__ == "__main__":
    main()
