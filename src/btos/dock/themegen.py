#!/usr/bin/env python3
"""btogsOS Plasma desktop-theme generator (standalone, stdlib only).

Why generate instead of drawing? In Plasma 6 the panel's corner shape and the
task-manager indicator (dot / line) are NOT settings: they come from the
desktop theme's SVGs (widgets/panel-background, widgets/tasks). So btogsOS
ships a generator. At build time it makes the four roundness presets
(btogsos-sharp, btogsos, btogsos-medium, btogsos-pill); at runtime the BtOS Dock
module calls it to make a per-user theme with your exact radius, opacity,
indicator style and padding.

All fills use Plasma's colour-scheme classes (ColorScheme-Background etc.),
so one theme follows both btogsOS Dark and Light automatically.

Plasma looks up frame pieces as "<prefix>-<slice>" (e.g. "south-focus-topleft"),
masks as "mask-<prefix>-<slice>" and content margins as
"<prefix>-hint-left-margin". When a Breeze theme is installed we copy its list
of prefixes (--mirror), so the generated theme answers every lookup Plasma
makes on this exact Plasma version.

Check what Plasma asks for on your system:
  zcat /usr/share/plasma/desktoptheme/default/widgets/tasks.svgz | grep -o 'id="[^"]*"' | sort -u
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
import shutil
from pathlib import Path

SLICES = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")
LOCS = ("", "north", "south", "east", "west")
TASK_STATES = ("normal", "focus", "hover", "minimized", "attention", "launcher",
               "normal-hover", "focus-hover", "minimized-hover", "attention-hover")
RADII = {"sharp": 0, "subtle": 8, "medium": 14, "pill": 999}

STYLE = ('<style type="text/css" id="current-color-scheme">'
         ".ColorScheme-Background{color:#2a2c30;}.ColorScheme-Text{color:#c9cbcf;}"
         ".ColorScheme-Highlight{color:#ff7a1a;}.ColorScheme-NeutralText{color:#e2a33a;}"
         ".ColorScheme-ButtonFocus{color:#2ec4d6;}"
         "</style>")


# ── tiny SVG canvas that packs elements without overlap ─────────────────────
class Canvas:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.x = self.y = self.row = 0.0
        self.width = 0.0

    def place(self, w: float, h: float) -> tuple[float, float]:
        if self.x + w > 1600:
            self.x, self.y, self.row = 0.0, self.y + self.row + 4, 0.0
        pos = (self.x, self.y)
        self.x += w + 4
        self.row = max(self.row, h)
        self.width = max(self.width, self.x)
        return pos

    def raw(self, eid: str, w: float, h: float) -> None:
        x, y = self.place(w, h)
        self.parts.append(f'<rect id="{eid}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
                          f'fill="#000000" fill-opacity="0"/>')

    def svg(self) -> str:
        h = self.y + self.row + 4
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width:.0f}" height="{h:.0f}">'
                f"<defs>{STYLE}</defs>{''.join(self.parts)}</svg>\n")


# ── geometry helpers: polygons in local piece coordinates ───────────────────
def arc(cx: float, cy: float, r: float, a0: float, a1: float, n: int = 10) -> list[tuple[float, float]]:
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]




class Piece:
    """One of the nine slices, drawn in 'south' orientation local coords."""

    def __init__(self, w: float, h: float) -> None:
        self.w, self.h = max(w, 1.0), max(h, 1.0)
        self.polys: list[tuple[list[tuple[float, float]], str, float]] = []

    def add(self, pts, cls: str, op: float) -> None:
        if op > 0 and pts:
            self.polys.append((pts, cls, op))

    def rect(self, x0, y0, x1, y1, cls, op) -> None:
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if x1 > x0 and y1 > y0:
            self.add([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], cls, op)


def orient(loc: str, w: float, h: float):
    """Map a south-oriented piece (w×h) to location `loc`: returns (W, H, mapper)."""
    if loc in ("", "south"):
        return w, h, lambda p: p
    if loc == "north":
        return w, h, lambda p: (p[0], h - p[1])
    if loc == "west":
        return h, w, lambda p: (h - p[1], p[0])
    if loc == "east":
        return h, w, lambda p: (p[1], p[0])
    raise ValueError(loc)


NAME_MAP = {
    "": {s: s for s in SLICES},
    "south": {s: s for s in SLICES},
    "north": {"topleft": "bottomleft", "top": "bottom", "topright": "bottomright", "left": "left",
              "center": "center", "right": "right", "bottomleft": "topleft", "bottom": "top",
              "bottomright": "topright"},
    "west": {"bottomleft": "topleft", "bottom": "left", "bottomright": "bottomleft", "left": "top",
             "center": "center", "right": "bottom", "topleft": "topright", "top": "right",
             "topright": "bottomright"},
    "east": {"bottomleft": "topright", "bottom": "right", "bottomright": "bottomright", "left": "top",
             "center": "center", "right": "bottom", "topleft": "topleft", "top": "left",
             "topright": "bottomleft"},
}


def emit(canvas: Canvas, eid: str, piece: Piece, loc: str) -> None:
    W, H, m = orient(loc, piece.w, piece.h)
    x, y = canvas.place(W, H)
    body = []
    for pts, cls, op in piece.polys:
        coords = " ".join(f"{x + px:.3f},{y + py:.3f}" for px, py in (m(p) for p in pts))
        body.append(f'<polygon points="{coords}" class="{cls}" fill="currentColor" fill-opacity="{op:.3f}"/>')
    canvas.parts.append(f'<g id="{eid}"><rect x="{x:.3f}" y="{y:.3f}" width="{W:.3f}" height="{H:.3f}" '
                        f'fill="#000000" fill-opacity="0"/>{"".join(body)}</g>')


def ename(prefix: str, name: str) -> str:
    return f"{prefix}-{name}" if prefix else name


# ── rounded frame (panel, dialogs, tooltips) ────────────────────────────────
def frame_pieces(r: float, fill_cls: str, fill_op: float, border_op: float, opaque_mask: bool = False):
    """Nine pieces of a rounded rectangle with a 1 px inner highlight border."""
    s = max(r, 2.0)
    e = 4.0
    fill_cls = "ColorScheme-Background" if not opaque_mask else "ColorScheme-Text"
    border = 0.0 if opaque_mask else border_op
    op = 1.0 if opaque_mask else fill_op

    def corner() -> Piece:  # top-left corner, mirrored later by name
        p = Piece(s, s)
        if r > 0:
            outer = [(s, 0), (r, 0)] + arc(r, r, r, 270, 180) + [(0, s), (s, s)]
            p.add(outer, fill_cls, op)
            if border:
                ring = [(s, 0), (r, 0)] + arc(r, r, r, 270, 180) + [(0, s), (1, s)] + \
                       arc(r, r, r - 1, 180, 270) + [(r, 1), (s, 1)]
                p.add(ring, "ColorScheme-Text", border)
        else:
            p.rect(0, 0, s, s, fill_cls, op)
            if border:
                p.add([(0, 0), (s, 0), (s, 1), (1, 1), (1, s), (0, s)], "ColorScheme-Text", border)
        return p

    def mirror(p: Piece, mx: bool, my: bool) -> Piece:
        q = Piece(p.w, p.h)
        for pts, cls, o in p.polys:
            q.add([((p.w - u) if mx else u, (p.h - v) if my else v) for u, v in pts], cls, o)
        return q

    tl = corner()
    top = Piece(e, s); top.rect(0, 0, e, s, fill_cls, op); top.rect(0, 0, e, 1, "ColorScheme-Text", border)
    left = Piece(s, e); left.rect(0, 0, s, e, fill_cls, op); left.rect(0, 0, 1, e, "ColorScheme-Text", border)
    center = Piece(e, e); center.rect(0, 0, e, e, fill_cls, op)
    return {
        "topleft": tl, "topright": mirror(tl, True, False),
        "bottomleft": mirror(tl, False, True), "bottomright": mirror(tl, True, True),
        "top": top, "bottom": mirror(top, False, True),
        "left": left, "right": mirror(left, True, False), "center": center,
    }


def emit_frame(c: Canvas, prefix: str, r: float, fill_op: float, border_op: float, margins: tuple | None) -> None:
    for name, piece in frame_pieces(r, "ColorScheme-Background", fill_op, border_op).items():
        emit(c, ename(prefix, name), piece, "")
    for name, piece in frame_pieces(r, "", 1, 0, opaque_mask=True).items():
        emit(c, ename("mask-" + prefix if prefix else "mask", name), piece, "")
    if margins:
        mt, mr, mb, ml = margins
        c.raw(ename(prefix, "hint-top-margin"), 1, mt)
        c.raw(ename(prefix, "hint-bottom-margin"), 1, mb)
        c.raw(ename(prefix, "hint-left-margin"), ml, 1)
        c.raw(ename(prefix, "hint-right-margin"), mr, 1)


def emit_shadow(c: Canvas, size: float = 12, strength: float = 0.28) -> None:
    """Soft drop shadow pieces ('shadow-*'), drawn by Plasma outside the frame.
    Gradients use userSpaceOnUse coordinates, which QtSvg renders reliably."""
    stops = (f'<stop offset="0" stop-color="#000000" stop-opacity="{strength}"/>'
             '<stop offset="1" stop-color="#000000" stop-opacity="0"/>')
    for name in ("topleft", "topright", "bottomleft", "bottomright"):
        x, y = c.place(size, size)
        cx = x + (0 if "right" in name else size)
        cy = y + (0 if "bottom" in name else size)
        gid = f"sh{len(c.parts)}"
        c.parts.append(
            f'<defs><radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{size}">'
            f'{stops}</radialGradient></defs>'
            f'<rect id="shadow-{name}" x="{x}" y="{y}" width="{size}" height="{size}" fill="url(#{gid})"/>')
    edges = {  # name: (w, h, gradient start->end in piece coords, fading away from the frame)
        "top": (4, size, (0, size), (0, 0)), "bottom": (4, size, (0, 0), (0, size)),
        "left": (size, 4, (size, 0), (0, 0)), "right": (size, 4, (0, 0), (size, 0)),
    }
    for name, (w, h, (x1, y1), (x2, y2)) in edges.items():
        x, y = c.place(w, h)
        gid = f"sh{len(c.parts)}"
        c.parts.append(
            f'<defs><linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x + x1}" y1="{y + y1}" '
            f'x2="{x + x2}" y2="{y + y2}">{stops}</linearGradient></defs>'
            f'<rect id="shadow-{name}" x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{gid})"/>')


# ── task-manager indicator tile ─────────────────────────────────────────────
def task_pieces(tile: float, style: str, color_cls: str, ind_op: float, bg_op: float,
                bg_cls: str = "ColorScheme-Text"):
    """South-oriented tile: optional rounded hover/focus background + indicator pill."""
    rb = 6.0                       # background corner radius
    t = 4.0 if style == "dot" else 3.0
    gap = 1.5
    if style == "dot":
        length = t
    elif style == "line":
        length = max(8.0, tile * 0.42)
    else:
        length = 0.0
    cap = t / 2
    cw = max(rb, (tile - length) / 2 + cap) if length else rb
    top_h = rb
    bot_h = max(rb, gap + t + 1)
    e = 2.0

    def bg_corner(w: float, h: float, at_bottom: bool) -> Piece:
        p = Piece(w, h)
        if bg_op > 0:
            if at_bottom:  # arc at bottom-left
                pts = [(0, 0), (w, 0), (w, h), (rb, h)] + arc(rb, h - rb, rb, 90, 180) + [(0, 0)]
            else:          # arc at top-left
                pts = [(0, rb)] + arc(rb, rb, rb, 180, 270) + [(w, 0), (w, h), (0, h)]
            p.add(pts, bg_cls, bg_op)
        return p

    tl = bg_corner(cw, top_h, False)
    bl = bg_corner(cw, bot_h, True)
    if length and ind_op > 0:   # left cap of the pill, centred at x = cw
        cy = bot_h - gap - cap
        bl.add(arc(cw, cy, cap, 90, 270), color_cls, ind_op)
    top = Piece(e, top_h); top.rect(0, 0, e, top_h, bg_cls, bg_op)
    left = Piece(cw, e); left.rect(0, 0, cw, e, bg_cls, bg_op)
    center = Piece(e, e); center.rect(0, 0, e, e, bg_cls, bg_op)
    bottom = Piece(e, bot_h); bottom.rect(0, 0, e, bot_h, bg_cls, bg_op)
    if length and ind_op > 0:
        bottom.rect(0, bot_h - gap - t, e, bot_h - gap, color_cls, ind_op)

    def mx(p: Piece) -> Piece:
        q = Piece(p.w, p.h)
        for pts, cls, o in p.polys:
            q.add([(p.w - u, v) for u, v in pts], cls, o)
        return q

    pieces = {"topleft": tl, "top": top, "topright": mx(tl), "left": left, "center": center,
              "right": mx(left), "bottomleft": bl, "bottom": bottom, "bottomright": mx(bl)}
    margins = {"top": 3.0, "bottom": gap + t + 2, "side": 3.0}
    return pieces, margins


def task_look(state: str, style: str, color: str) -> tuple[str, float, float, str]:
    """(indicator class, indicator opacity, background opacity, background class) for a task state.

    color: "duo"     orange for running apps, cyan (focus colour) for the active one (default)
           "accent"  orange for all
           "neutral" text grey for all"""
    hover = state.endswith("hover")
    base = state.replace("-hover", "")
    cls = {"duo": "ColorScheme-Highlight", "accent": "ColorScheme-Highlight"}.get(color, "ColorScheme-Text")
    if color == "duo" and base == "focus":
        cls = "ColorScheme-ButtonFocus"
    bg_cls = "ColorScheme-Text" if color == "neutral" else "ColorScheme-ButtonFocus"
    ind = {"normal": 1.0, "focus": 1.0, "minimized": 0.45, "attention": 1.0,
           "hover": 0.0, "launcher": 0.0}.get(base, 0.0)
    if base == "attention":
        cls = "ColorScheme-NeutralText"
    if style == "none":
        ind = 0.0
    if bg_cls == "ColorScheme-ButtonFocus":
        bg = 0.16 if hover else (0.10 if base == "focus" else 0.0)
    else:
        bg = 0.10 if hover else (0.07 if base == "focus" else 0.0)
    return cls, ind, bg, bg_cls


def emit_tasks(c: Canvas, prefixes: list[str], tile: float, style: str, color: str) -> None:
    for prefix in prefixes:
        loc, state = "", prefix
        for candidate in ("north", "south", "east", "west"):
            if prefix.startswith(candidate + "-"):
                loc, state = candidate, prefix[len(candidate) + 1:]
        cls, ind, bg, bg_cls = task_look(state, style, color)
        pieces, mg = task_pieces(tile, style, cls, ind, bg, bg_cls)
        names = NAME_MAP[loc]
        for local, piece in pieces.items():
            emit(c, ename(prefix, names[local]), piece, loc)
        # content margins (keep the icon clear of the indicator)
        side = {"": ("top", "bottom"), "south": ("top", "bottom"), "north": ("bottom", "top"),
                "west": ("right", "left"), "east": ("left", "right")}[loc]
        m = {"top": mg["side"], "bottom": mg["side"], "left": mg["side"], "right": mg["side"]}
        m[side[0]] = mg["top"]
        m[side[1]] = mg["bottom"]
        c.raw(ename(prefix, "hint-top-margin"), 1, m["top"])
        c.raw(ename(prefix, "hint-bottom-margin"), 1, m["bottom"])
        c.raw(ename(prefix, "hint-left-margin"), m["left"], 1)
        c.raw(ename(prefix, "hint-right-margin"), m["right"], 1)
    # Plasma may draw an un-prefixed frame for plain launchers: keep it empty.
    pieces, _ = task_pieces(tile, "none", "ColorScheme-Text", 0, 0)
    for local, piece in pieces.items():
        emit(c, local, piece, "")


# ── mirroring Breeze's element list ─────────────────────────────────────────
def breeze_prefixes(svgz: Path) -> list[str] | None:
    try:
        data = gzip.decompress(svgz.read_bytes()).decode("utf-8", "replace")
    except (OSError, EOFError):
        try:
            data = svgz.read_text(encoding="utf-8")
        except OSError:
            return None
    ids = set(re.findall(r'id="([^"]+)"', data))
    out = set()
    for i in ids:
        for s in SLICES:
            if i.endswith("-" + s) and not i.startswith(("mask-", "shadow-")):
                out.add(i[: -len(s) - 1])
    return sorted(out) or None


def find_breeze(name: str) -> Path | None:
    for base in ("/usr/share/plasma/desktoptheme/default", "/usr/share/plasma/desktoptheme/breeze"):
        for ext in (".svgz", ".svg"):
            p = Path(base) / f"{name}{ext}"
            if p.exists():
                return p
    return None


# ── theme assembly ──────────────────────────────────────────────────────────
def build(out: Path, theme_id: str, name: str, radius: str | float, opacity: float, thickness: int,
          padding: int, indicator: str, indicator_color: str, mirror: bool = True, desc: str = "",
          popup_opacity: float = 0.92) -> Path:
    r = float(RADII.get(str(radius), radius))
    if r >= 999:          # pill: half the panel thickness
        r = max(4.0, thickness / 2 - 1)
    tile = max(24.0, thickness - 2 * padding)

    if out.exists():
        shutil.rmtree(out)
    variants = {"": opacity, "translucent/": opacity, "opaque/": 1.0}
    panel_prefixes = list(LOCS)
    task_prefixes = [f"{loc}-{st}" if loc else st for loc in LOCS for st in TASK_STATES]
    if mirror:
        bp = find_breeze("widgets/panel-background")
        bt = find_breeze("widgets/tasks")
        if bp and (found := breeze_prefixes(bp)):
            panel_prefixes = sorted(set(found) | {""})
        if bt and (found := breeze_prefixes(bt)):
            task_prefixes = sorted(set(found))

    for vdir, op in variants.items():
        # panel / dock background
        c = Canvas()
        for pfx in panel_prefixes:
            emit_frame(c, pfx, r, op, 0.10, (padding, padding, padding, padding))
        emit_shadow(c, 10, 0.22)
        write(out / f"{vdir}widgets/panel-background.svg", c.svg())
        # popups (start menu, tray popups, calendar), applet backgrounds
        pop = 1.0 if vdir == "opaque/" else popup_opacity
        for path, rr, o, mg in (("dialogs/background", min(r, 12) if r else 0, pop, 10),
                                ("widgets/background", min(r, 12) if r else 0, pop, 10),
                                ("widgets/tooltip", min(r, 8), 0.97 if op < 1 else 1.0, 8)):
            c = Canvas()
            emit_frame(c, "", rr, o, 0.10, (mg, mg, mg, mg))
            emit_shadow(c, 14, 0.30)
            write(out / f"{vdir}{path}.svg", c.svg())

    c = Canvas()
    emit_tasks(c, task_prefixes, tile, indicator, indicator_color)
    write(out / "widgets/tasks.svg", c.svg())

    # btogsOS tray icons (Wi-Fi, sound, battery, Bluetooth). Plasma themes may carry icons/*.svg
    # whose elements override the icon theme for tray icons; ship ours so the default Breeze
    # theme's sheets never win over the icon theme's btogsOS drawings.
    try:
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        _sys.path.insert(0, "/usr/lib/btogsos/python/btos")
        import statusicons
        for prefix, text in statusicons.plasma_sheets().items():
            write(out / f"icons/{prefix}.svg", text)
    except ImportError:
        pass

    meta = {
        "KPackageStructure": "Plasma/Theme",
        "KPlugin": {
            "Authors": [{"Name": "btogsOS"}],
            "Category": "",
            "Description": desc or "btogsOS dock and popups (generated)",
            "EnabledByDefault": True,
            "Id": theme_id,
            "License": "GPL-3.0-or-later",
            "Name": name,
            "Version": "1.0",
        },
        "X-Plasma-API": "5.0",
        "X-BtOS-Generator": {"radius": r, "opacity": opacity, "thickness": thickness, "padding": padding,
                             "indicator": indicator, "indicatorColor": indicator_color},
    }
    write(out / "metadata.json", json.dumps(meta, indent=2) + "\n")
    write(out / "plasmarc", "[ContrastEffect]\nenabled=false\n\n[AdaptiveTransparency]\nenabled=true\n\n"
                            "[BlurBehindEffect]\nenabled=true\n")
    return out


def write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True, type=Path, help="theme directory to (re)create")
    ap.add_argument("--id", default="btogsos")
    ap.add_argument("--name", default="btogsOS")
    ap.add_argument("--radius", default="subtle", help="sharp|subtle|medium|pill or a number of px")
    ap.add_argument("--opacity", type=float, default=0.80)
    ap.add_argument("--thickness", type=int, default=52)
    ap.add_argument("--padding", type=int, default=6)
    ap.add_argument("--indicator", choices=("dot", "line", "none"), default="dot")
    ap.add_argument("--indicator-color", choices=("duo", "accent", "neutral"), default="duo")
    ap.add_argument("--no-mirror", action="store_true", help="don't read element names from Breeze")
    ap.add_argument("--popup-opacity", type=float, default=0.92)
    ap.add_argument("--description", default="")
    a = ap.parse_args()
    radius = a.radius if a.radius in RADII else float(a.radius)
    build(a.out, a.id, a.name, radius, a.opacity, a.thickness, a.padding, a.indicator, a.indicator_color,
          mirror=not a.no_mirror, desc=a.description, popup_opacity=a.popup_opacity)


if __name__ == "__main__":
    main()
