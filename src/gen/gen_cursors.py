#!/usr/bin/env python3
"""btogs cursor themes: "btogs Ember" (charcoal with orange), "btogs Frost" (white with cyan)
and "btogs Mono" (minimal: short rounded tail, no accent stripes).

Draws every cursor as vector shapes on a 32-unit grid, renders it at 24/32/48/64/96 px with a
soft shadow, and writes real Xcursor files (animated spinners included) plus the usual alias
names, so the themes work in KDE Plasma, Budgie/labwc, GNOME and any X11 or Wayland desktop.

usage: gen_cursors.py OUTDIR      → OUTDIR/btogs-ember/, OUTDIR/btogs-frost/ (+ .tar.gz of each)

Needs cairocffi and Pillow (only to regenerate; the finished themes are committed under
assets/cursors/).
"""
from __future__ import annotations

import io
import math
import os
import struct
import sys
import tarfile
from pathlib import Path

import cairocffi as cairo
from PIL import Image, ImageFilter

SIZES = (24, 32, 48, 64, 96)
FRAMES, FRAME_MS = 12, 55          # busy spinner animation

THEMES = {
    "btogs-ember": dict(
        name="btogs Ember", comment="btogsOS cursors: charcoal with an orange accent",
        body="#1E1F22", line="#F4F4F5", accent="#FF7A1A", danger="#FF5C5C", badge_fg="#FFFFFF",
        track="#3A3C42", shape="classic"),
    "btogs-ember-rounded": dict(
        name="btogs Ember Rounded", comment="btogsOS cursors: charcoal with an orange accent, slim arrow with a short centred tail",
        body="#1E1F22", line="#F4F4F5", accent="#FF7A1A", danger="#FF5C5C", badge_fg="#FFFFFF",
        track="#3A3C42", shape="stub", ow=1.5),
    "btogs-frost": dict(
        name="btogs Frost", comment="btogsOS cursors: white with a cyan accent, rounded",
        body="#F7F8FA", line="#1E1F22", accent="#2EC4D6", danger="#E5484D", badge_fg="#FFFFFF",
        track="#D5D8DE", shape="dart"),
    "btogs-mono": dict(
        name="btogs Mono", comment="btogsOS cursors: minimal, with a short rounded tail",
        body="#232428", line="#FFFFFF", accent="#5B5E66", danger="#E5484D", badge_fg="#FFFFFF",
        track="#4A4C52", spin="#FFFFFF", deco=None, shape="stub"),
}
for _t in THEMES.values():
    _t.setdefault("deco", _t["accent"])   # decorative stripes and dots (None = none)
    _t.setdefault("spin", _t["accent"])   # the busy spinner's moving arc


def rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ── path helpers (32-unit grid) ──
def poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def capsule(ctx, x1, y1, x2, y2, w):
    a = math.atan2(y2 - y1, x2 - x1)
    r = w / 2
    ctx.new_sub_path()
    ctx.arc(x2, y2, r, a - math.pi / 2, a + math.pi / 2)
    ctx.arc(x1, y1, r, a + math.pi / 2, a + 3 * math.pi / 2)
    ctx.close_path()


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def circle(ctx, x, y, r):
    ctx.new_sub_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.close_path()


def rot(pts, ang, cx=16, cy=16):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


class Pen:
    """Draws one cursor: shapes get an outline in the theme's line colour, then the fill."""

    def __init__(self, ctx, t):
        self.ctx, self.t = ctx, t
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)

    def shape(self, build, fill=None, line=None, ow=1.5, evenodd=False):
        c = self.ctx
        c.new_path(); build(c)
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD if evenodd else cairo.FILL_RULE_WINDING)
        c.set_source_rgb(*rgb(line or self.t["line"])); c.set_line_width(ow * 2); c.stroke_preserve()
        c.set_source_rgb(*rgb(fill or self.t["body"])); c.fill()
        c.set_fill_rule(cairo.FILL_RULE_WINDING)

    def fill(self, build, colour, alpha=1.0):
        if colour is None:
            return
        c = self.ctx
        c.new_path(); build(c)
        c.set_source_rgba(*rgb(colour), alpha); c.fill()

    def stroke(self, build, colour, w, alpha=1.0):
        if colour is None:
            return
        c = self.ctx
        c.new_path(); build(c)
        c.set_source_rgba(*rgb(colour), alpha); c.set_line_width(w); c.stroke()


# ── the arrow ──
def arrow_pts(shape):
    if shape == "classic":
        return [(5, 4), (5, 24.6), (10, 20), (13.3, 27.6), (17, 26.1), (13.8, 18.7), (20.3, 18.7)]
    if shape == "stub":   # only used for its bounding points; stub_arrow() draws the real shape
        return [(5, 4), (5, 21.4), (13.8, 28), (20, 17.5)]
    return [(5, 4), (5.4, 23.6), (10.6, 18.9), (20.6, 17.2)]   # dart


STUB = dict(half=21.5, edge=17.8, base=15.4, tail=5.6, hw=1.3, bow=0.9)   # one smooth curve from each corner to the round tail end; both sides mirror images


def stub_arrow(c, k=1.0, mirror=False):
    """Slim arrow with a short, narrow, round-ended tail on the arrow's axis (the line that
    halves the tip's angle). Each side runs from its corner to the round end of the tail in
    one smooth curve (swelling out near the corner, sweeping in near the tail), and the two
    sides are exact mirror images. Built in axis coordinates (u along the axis, v across)."""
    P = STUB
    half = math.radians(P["half"])                  # half the tip angle
    a = (math.sin(half), math.cos(half))            # axis direction, pointing down-right
    b = (a[1], -a[0])                               # across the axis, toward the wing
    def f(u, v):
        x, y = 5 + u * a[0] + v * b[0], 4 + u * a[1] + v * b[1]
        x, y = 5 + (x - 5) * k, 4 + (y - 4) * k
        return (32 - x, y) if mirror else (x, y)
    def curve(p1, p2, p3):
        c.curve_to(*f(*p1), *f(*p2), *f(*p3))
    m = lambda q: (q[0], -q[1])                     # mirror across the axis
    eL = (math.cos(half), -math.sin(half))
    C = (P["edge"] * eL[0], P["edge"] * eL[1])      # left corner; the wing is its mirror
    hw, u0, u1, bow = P["hw"], P["base"], P["base"] + P["tail"], P["bow"]
    T = (u0, -hw)
    d = (T[0] - C[0], T[1] - C[1]); Ld = math.hypot(*d)
    nrm = (-d[1] / Ld, d[0] / Ld)
    if nrm[0] < 0:                                  # outward, away from the tip
        nrm = (-nrm[0], -nrm[1])
    B1 = (C[0] + d[0] / 3 + nrm[0] * bow, C[1] + d[1] / 3 + nrm[1] * bow)
    B2 = (T[0] - d[0] / 3 + nrm[0] * bow, T[1] - d[1] / 3 + nrm[1] * bow)
    E = (u1 - hw, -hw)                              # start of the round tail end
    c.move_to(*f(0, 0))
    c.line_to(*f(*C))                               # left edge
    curve(B1, B2, E)                                # corner → tail end in one curve
    steps = 16                                      # round tail end
    for s_ in range(1, steps):
        ang = -math.pi / 2 + math.pi * s_ / steps
        c.line_to(*f(u1 - hw + hw * math.cos(ang), hw * math.sin(ang)))
    c.line_to(*f(*m(E)))
    curve(m(B2), m(B1), m(C))                       # tail end → wing, the mirror image
    c.close_path()                                  # right edge back to the tip


def draw_arrow(p, small=False):
    t = p.t
    pts = arrow_pts(t["shape"])
    if small:   # shrink toward the tip, to leave room for a badge
        pts = [(5 + (x - 5) * .86, 4 + (y - 4) * .86) for x, y in pts]
    ow = t.get("ow", {"classic": 1.5, "dart": 1.9, "stub": 1.35}[t["shape"]])
    def build(c):
        if t["shape"] == "stub":
            stub_arrow(c, .86 if small else 1)
        else:
            poly(c, pts)
    p.shape(build, ow=ow)
    # accent: a slim stripe along the arrow's left edge
    a = [(7.3, 9.2), (7.3, 15.4 if small else 17.2)] if t["shape"] == "stub" else [(6.6, 7.6), (6.6, 15.5 if small else 17)]
    p.stroke(lambda c: (c.move_to(*a[0]), c.line_to(*a[1])), t["deco"], 1.5)


def draw_mirror_arrow(p):
    t = p.t
    pts = [(32 - x, y) for x, y in arrow_pts(t["shape"])]
    def build(c):
        if t["shape"] == "stub":   # build the normal arrow under a mirroring transform
            c.save(); c.translate(32, 0); c.scale(-1, 1); stub_arrow(c); c.restore()
        else:
            poly(c, pts)
    p.shape(build, ow=t.get("ow", {"classic": 1.5, "dart": 1.9, "stub": 1.35}[t["shape"]]))
    x = 24.7 if t["shape"] == "stub" else 25.4
    p.stroke(lambda c: (c.move_to(x, 9.2 if t["shape"] == "stub" else 7.6), c.line_to(x, 17.2 if t["shape"] == "stub" else 17)), t["deco"], 1.5)


# ── badges (bottom right) ──
BX, BY, BR = 22.5, 22.5, 6.2


def badge(p, colour, symbol):
    t = p.t
    p.shape(lambda c: circle(c, BX, BY, BR), fill=colour, line=t["line"] if t["shape"] != "dart" else "#FFFFFF", ow=1.2)
    fg = t["badge_fg"]
    if symbol == "plus":
        p.stroke(lambda c: (c.move_to(BX - 3, BY), c.line_to(BX + 3, BY), c.move_to(BX, BY - 3), c.line_to(BX, BY + 3)), fg, 1.7)
    elif symbol == "link":
        p.stroke(lambda c: (c.move_to(BX - 2.6, BY + 2.6), c.line_to(BX + 2.4, BY - 2.4)), fg, 1.6)
        p.stroke(lambda c: (c.move_to(BX - 0.6, BY - 2.6), c.line_to(BX + 2.6, BY - 2.6), c.line_to(BX + 2.6, BY + 0.6)), fg, 1.6)
    elif symbol == "menu":
        p.stroke(lambda c: [(c.move_to(BX - 3, BY + d), c.line_to(BX + 3, BY + d)) for d in (-2.3, 0, 2.3)], fg, 1.3)
    elif symbol == "no":
        p.stroke(lambda c: circle(c, BX, BY, 3.4), fg, 1.5)
        p.stroke(lambda c: (c.move_to(BX - 2.3, BY + 2.3), c.line_to(BX + 2.3, BY - 2.3)), fg, 1.5)
    elif symbol == "help":
        c = p.ctx
        c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(9.2)
        xb, yb, w, h, _, _ = c.text_extents("?")
        c.move_to(BX - w / 2 - xb, BY - h / 2 - yb)
        c.set_source_rgb(*rgb(fg)); c.show_text("?")


# ── spinner ──
def spinner(p, cx, cy, r, frame, track_w):
    t = p.t
    p.shape(lambda c: circle(c, cx, cy, r + track_w / 2 + .3), fill=t["body"], ow=1.3)
    p.stroke(lambda c: circle(c, cx, cy, r), t["track"], track_w)
    a0 = 2 * math.pi * frame / FRAMES - math.pi / 2
    p.stroke(lambda c: (c.new_sub_path(), c.arc(cx, cy, r, a0, a0 + math.radians(115))), t["spin"], track_w)


# ── double and single arrows ──
DOUBLE = [(-11, 0), (-5, -5.4), (-5, -1.6), (5, -1.6), (5, -5.4), (11, 0), (5, 5.4), (5, 1.6), (-5, 1.6), (-5, 5.4)]
SINGLE = [(-8.5, -1.6), (1.5, -1.6), (1.5, -5.4), (7.5, 0), (1.5, 5.4), (1.5, 1.6), (-8.5, 1.6)]


def double_arrow(p, ang):
    p.shape(lambda c: poly(c, rot(DOUBLE, ang)), ow=1.4)


def edge_arrow(p, ang):
    def build(c):
        poly(c, rot(SINGLE, ang))
        (x1, y1), (x2, y2) = rot([(10.4, -6.2), (10.4, 6.2)], ang)
        capsule(c, x1, y1, x2, y2, 2.4)
    p.shape(build, ow=1.4)
    (x1, y1), (x2, y2) = rot([(10.4, -4.6), (10.4, 4.6)], ang)
    p.stroke(lambda c: (c.move_to(x1, y1), c.line_to(x2, y2)), p.t["deco"], 1.1)


def bar_arrows(p, ang):
    def build(c):
        (x1, y1), (x2, y2) = rot([(0, -8.5), (0, 8.5)], ang)
        capsule(c, x1, y1, x2, y2, 2.8)
        poly(c, rot([(-12, 0), (-6.5, -5), (-6.5, -1.4), (-3, -1.4), (-3, 1.4), (-6.5, 1.4), (-6.5, 5)], ang))
        poly(c, rot([(12, 0), (6.5, -5), (6.5, -1.4), (3, -1.4), (3, 1.4), (6.5, 1.4), (6.5, 5)], ang))
    p.shape(build, ow=1.4)
    (x1, y1), (x2, y2) = rot([(0, -6.8), (0, 6.8)], ang)
    p.stroke(lambda c: (c.move_to(x1, y1), c.line_to(x2, y2)), p.t["deco"], 1.2)


ARM = [(1.7, -1.7), (7.2, -1.7), (7.2, -4.8), (12.6, 0), (7.2, 4.8), (7.2, 1.7)]


def four_way(p, dot=False):
    pts = [pt for k in range(4) for pt in rot(ARM, k * math.pi / 2)]   # one outline, four heads
    p.shape(lambda c: poly(c, pts), ow=1.4)
    p.fill(lambda c: circle(c, 16, 16, 2.4 if dot else 1.7), p.t["deco"])


# ── hands: one connected shape (fingers overlap the palm and each other), with short
# separation lines in the outline colour marking the fingers ──
def palm_path(c, x0, y0, x1, y1, r_top=2.6, r_bot=4.2, taper=0.9):
    """Palm: rounded top corners, fuller rounded bottom, slightly narrower at the wrist."""
    c.new_sub_path()
    c.move_to(x0 + r_top, y0)
    c.line_to(x1 - r_top, y0)
    c.curve_to(x1, y0, x1, y0, x1, y0 + r_top)
    c.line_to(x1, y1 - r_bot)
    c.curve_to(x1, y1 - r_bot * .35, x1 - taper - r_bot * .45, y1, x1 - taper - r_bot, y1)
    c.line_to(x0 + taper + r_bot, y1)
    c.curve_to(x0 + taper + r_bot * .45, y1, x0, y1 - r_bot * .35, x0, y1 - r_bot)
    c.line_to(x0, y0 + r_top)
    c.curve_to(x0, y0, x0, y0, x0 + r_top, y0)
    c.close_path()


def creases(p, segs, w=0.6):
    p.stroke(lambda c: [(c.move_to(*a), c.line_to(*b)) for a, b in segs], p.t["line"], w)


def taper(c, x1, y1, x2, y2, w1, w2):
    """A finger: from (x1, y1) (base, width w1) to (x2, y2) (tip, width w2), round ends."""
    a = math.atan2(y2 - y1, x2 - x1)
    c.new_sub_path()
    c.arc(x2, y2, w2 / 2, a - math.pi / 2, a + math.pi / 2)
    c.arc(x1, y1, w1 / 2, a + math.pi / 2, a + 3 * math.pi / 2)
    c.close_path()


def fan(px, py, ang, r0, r1):
    """Points at radius r0 and r1 from the pivot (px, py), at ang degrees from straight up."""
    t = math.radians(ang)
    return (px + r0 * math.sin(t), py - r0 * math.cos(t)), (px + r1 * math.sin(t), py - r1 * math.cos(t))


# fingers fan out from a pivot low in the palm: (angle°, length) for index, middle, ring, little
FINGERS = ((-16, 19.6), (-5.2, 21.4), (5.2, 20.6), (15.5, 17.8))
PIVOT, R0 = (16.4, 27.4), 10.2


def bent(c, pts, w1, w2, n=14):
    """A curved finger/thumb: round-ended stroke along a quadratic curve through pts[0] →
    pts[1] (control) → pts[2], tapering from width w1 to w2 (built from overlapping discs)."""
    (x0, y0), (cx, cy), (x1, y1) = pts
    for k in range(n + 1):
        t = k / n
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1
        circle(c, x, y, (w1 + (w2 - w1) * t) / 2)


# Each hand is a single continuous outline of Bézier curves (no stacked primitives).
def _path(c, d):
    """Tiny path language: ("M", x, y), ("L", x, y), ("C", x1, y1, x2, y2, x, y), ("Z",)."""
    c.new_sub_path()
    for op, *v in d:
        {"M": c.move_to, "L": c.line_to, "C": c.curve_to, "Z": lambda: c.close_path()}[op](*v)


HAND_POINT = [
    ("M", 13.6, 25.4), ("C", 11.9, 25.4, 10.8, 24.3, 10.8, 22.7),
    ("C", 9.6, 21.7, 8.0, 20.0, 6.9, 18.6), ("C", 6.1, 17.6, 7.0, 16.5, 8.0, 17.3),   # thumb
    ("C", 9.2, 18.2, 10.4, 19.3, 11.0, 19.8),
    ("L", 11.2, 7.6), ("C", 11.2, 6.0, 13.5, 6.0, 13.5, 7.6),                          # index finger
    ("L", 13.5, 14.4), ("C", 13.5, 12.9, 15.7, 12.9, 15.7, 14.4),                      # curled fingers
    ("C", 15.7, 13.3, 17.9, 13.4, 17.9, 14.8), ("C", 17.9, 13.9, 20.1, 14.1, 20.1, 15.6),
    ("L", 20.2, 21.8), ("C", 20.2, 24.2, 19.0, 25.4, 17.2, 25.4), ("Z",),
]
HAND_OPEN = [
    ("M", 13.4, 25.6), ("C", 11.8, 25.6, 10.9, 24.4, 10.8, 22.9),
    ("C", 9.6, 21.9, 8.0, 20.2, 6.9, 18.9), ("C", 6.1, 17.9, 7.0, 16.8, 8.0, 17.5),   # thumb
    ("C", 9.2, 18.4, 10.3, 19.4, 11.0, 19.9),
    ("L", 11.2, 11.2), ("C", 11.2, 9.7, 13.3, 9.6, 13.3, 11.1),                        # index
    ("L", 13.5, 15.0), ("C", 13.5, 15.6, 13.9, 15.6, 13.95, 15.0),
    ("L", 14.0, 9.6), ("C", 14.0, 8.0, 16.1, 8.0, 16.1, 9.6),                          # middle
    ("L", 16.1, 15.0), ("C", 16.1, 15.6, 16.5, 15.6, 16.55, 15.0),
    ("L", 16.7, 10.1), ("C", 16.8, 8.6, 18.9, 8.7, 18.8, 10.2),                        # ring
    ("L", 18.6, 15.2), ("C", 18.6, 15.8, 19.0, 15.8, 19.05, 15.3),
    ("L", 19.4, 12.2), ("C", 19.6, 10.8, 21.6, 11.0, 21.4, 12.4),                      # little
    ("L", 21.5, 21.9), ("C", 21.5, 24.3, 20.3, 25.6, 18.4, 25.6), ("Z",),
]
HAND_CLOSED = [
    ("M", 13.6, 24.6), ("C", 11.9, 24.6, 10.8, 23.4, 10.8, 21.8),
    ("C", 9.9, 21.0, 8.9, 19.8, 8.6, 18.6), ("C", 8.3, 17.3, 9.7, 16.9, 10.3, 17.8),  # thumb, curled
    ("C", 10.6, 18.2, 10.8, 18.6, 11.0, 18.7),
    ("L", 11.0, 14.4), ("C", 11.0, 12.6, 13.6, 12.4, 13.7, 14.0),                      # knuckles
    ("C", 13.8, 12.2, 16.4, 12.0, 16.4, 13.8), ("C", 16.5, 12.2, 19.1, 12.4, 19.1, 14.0),
    ("C", 19.2, 12.8, 21.6, 13.0, 21.6, 14.8),
    ("L", 21.6, 21.2), ("C", 21.6, 23.4, 20.4, 24.6, 18.4, 24.6), ("Z",),
]


def hand_point(p):
    p.shape(lambda c: _path(c, HAND_POINT), ow=1.05)
    creases(p, [((15.7, 14.4), (15.7, 15.9)), ((17.9, 14.8), (17.9, 16.2))], w=.55)
    p.stroke(lambda c: (c.move_to(13.8, 22.2), c.line_to(18.6, 22.2)), p.t["deco"], 1.1)


def hand_open(p):
    p.shape(lambda c: _path(c, HAND_OPEN), ow=1.05)
    p.stroke(lambda c: (c.move_to(13.6, 22.6), c.line_to(19.0, 22.6)), p.t["deco"], 1.1)


def hand_closed(p):
    p.shape(lambda c: _path(c, HAND_CLOSED), ow=1.05)
    creases(p, [((13.7, 14.0), (13.7, 15.6)), ((16.4, 13.8), (16.4, 15.6)), ((19.1, 14.0), (19.1, 15.6))], w=.55)
    p.stroke(lambda c: (c.move_to(13.6, 21.6), c.line_to(19.0, 21.6)), p.t["deco"], 1.1)


# ── the rest ──
def ibeam(p, vertical=False):
    def build(c):
        if not vertical:
            capsule(c, 16, 7.5, 16, 24.5, 2.2); capsule(c, 12.4, 6.6, 19.6, 6.6, 2.2); capsule(c, 12.4, 25.4, 19.6, 25.4, 2.2)
        else:
            capsule(c, 7.5, 16, 24.5, 16, 2.2); capsule(c, 6.6, 12.4, 6.6, 19.6, 2.2); capsule(c, 25.4, 12.4, 25.4, 19.6, 2.2)
    p.shape(build, ow=1.2)
    if vertical:
        p.stroke(lambda c: (c.move_to(12.5, 16), c.line_to(19.5, 16)), p.t["deco"], 1)
    else:
        p.stroke(lambda c: (c.move_to(16, 12.5), c.line_to(16, 19.5)), p.t["deco"], 1)


def crosshair(p):
    def build(c):
        for a, b in (((16, 4), (16, 12)), ((16, 20), (16, 28)), ((4, 16), (12, 16)), ((20, 16), (28, 16))):
            capsule(c, *a, *b, 2.2)
    p.shape(build, ow=1.2)
    p.fill(lambda c: circle(c, 16, 16, 1.6), p.t["deco"])


def cell(p):
    def build(c):
        rrect(c, 12.6, 5, 6.8, 22, 1.6); rrect(c, 5, 12.6, 22, 6.8, 1.6)
    p.shape(build, ow=1.3)
    p.fill(lambda c: rrect(c, 14.6, 14.6, 2.8, 2.8, .6), p.t["deco"])


def x_cursor(p):
    def build(c):
        capsule(c, 8, 8, 24, 24, 4.2); capsule(c, 24, 8, 8, 24, 4.2)
    p.shape(build, ow=1.3)


def not_allowed(p):
    t = p.t
    slash = rot([(-8, -1.8), (8, -1.8), (8, 1.8), (-8, 1.8)], -math.pi / 4)
    # outline around ring + slash, then the red ring and slash on top
    p.stroke(lambda c: (circle(c, 16, 16, 9.4)), t["line"], 5.6)
    p.stroke(lambda c: poly(c, slash), t["line"], 2.4)
    p.stroke(lambda c: (circle(c, 16, 16, 9.4)), t["danger"], 3.2)
    p.fill(lambda c: poly(c, slash), t["danger"])


def magnifier(p, sign):
    t = p.t
    def build(c):
        circle(c, 13, 13, 9); capsule(c, 19.2, 19.2, 26.4, 26.4, 4)
    p.shape(build, ow=1.3)
    p.stroke(lambda c: circle(c, 13, 13, 6.6), t["deco"], 1.6)
    p.stroke(lambda c: (c.move_to(9.8, 13), c.line_to(16.2, 13)), t["line"], 1.8)
    if sign == "+":
        p.stroke(lambda c: (c.move_to(13, 9.8), c.line_to(13, 16.2)), t["line"], 1.8)


def pencil(p):
    t = p.t
    p.shape(lambda c: poly(c, [(4.5, 27.5), (6.6, 20.4), (21.4, 5.6), (26.4, 10.6), (11.6, 25.4)]), ow=1.3)
    p.fill(lambda c: poly(c, [(19.2, 7.8), (21.4, 5.6), (26.4, 10.6), (24.2, 12.8)]), t["deco"])
    p.fill(lambda c: poly(c, [(4.5, 27.5), (5.6, 23.8), (8.2, 26.4)]), t["line"])


# ── the catalogue: name → (draw(pen, frame), hotspot, animated) ──
def catalogue():
    q = math.pi / 4
    C = {
        "default": (lambda p, f: draw_arrow(p), (5, 4), False),
        "right_ptr": (lambda p, f: draw_mirror_arrow(p), (27, 4), False),
        "pointer": (lambda p, f: hand_point(p), (12.35, 6.2), False),
        "grab": (lambda p, f: hand_open(p), (16, 15), False),
        "grabbing": (lambda p, f: hand_closed(p), (16, 15), False),
        "text": (lambda p, f: ibeam(p), (16, 16), False),
        "vertical-text": (lambda p, f: ibeam(p, True), (16, 16), False),
        "crosshair": (lambda p, f: crosshair(p), (16, 16), False),
        "cell": (lambda p, f: cell(p), (16, 16), False),
        "move": (lambda p, f: four_way(p), (16, 16), False),
        "all-scroll": (lambda p, f: four_way(p, True), (16, 16), False),
        "ns-resize": (lambda p, f: double_arrow(p, math.pi / 2), (16, 16), False),
        "ew-resize": (lambda p, f: double_arrow(p, 0), (16, 16), False),
        "nesw-resize": (lambda p, f: double_arrow(p, -q), (16, 16), False),
        "nwse-resize": (lambda p, f: double_arrow(p, q), (16, 16), False),
        "col-resize": (lambda p, f: bar_arrows(p, 0), (16, 16), False),
        "row-resize": (lambda p, f: bar_arrows(p, math.pi / 2), (16, 16), False),
        "n-resize": (lambda p, f: edge_arrow(p, -math.pi / 2), (16, 16), False),
        "s-resize": (lambda p, f: edge_arrow(p, math.pi / 2), (16, 16), False),
        "e-resize": (lambda p, f: edge_arrow(p, 0), (16, 16), False),
        "w-resize": (lambda p, f: edge_arrow(p, math.pi), (16, 16), False),
        "ne-resize": (lambda p, f: edge_arrow(p, -q), (16, 16), False),
        "nw-resize": (lambda p, f: edge_arrow(p, -3 * q), (16, 16), False),
        "se-resize": (lambda p, f: edge_arrow(p, q), (16, 16), False),
        "sw-resize": (lambda p, f: edge_arrow(p, 3 * q), (16, 16), False),
        "not-allowed": (lambda p, f: not_allowed(p), (16, 16), False),
        "no-drop": (lambda p, f: (draw_arrow(p, True), badge(p, p.t["danger"], "no")), (5, 4), False),
        "copy": (lambda p, f: (draw_arrow(p, True), badge(p, p.t["accent"], "plus")), (5, 4), False),
        "alias": (lambda p, f: (draw_arrow(p, True), badge(p, p.t["accent"], "link")), (5, 4), False),
        "context-menu": (lambda p, f: (draw_arrow(p, True), badge(p, p.t["accent"], "menu")), (5, 4), False),
        "help": (lambda p, f: (draw_arrow(p, True), badge(p, p.t["accent"], "help")), (5, 4), False),
        "progress": (lambda p, f: (draw_arrow(p, True), spinner(p, BX, BY, 4.4, f, 2.2)), (5, 4), True),
        "wait": (lambda p, f: spinner(p, 16, 16, 8.6, f, 3.2), (16, 16), True),
        "zoom-in": (lambda p, f: magnifier(p, "+"), (13, 13), False),
        "zoom-out": (lambda p, f: magnifier(p, "-"), (13, 13), False),
        "pencil": (lambda p, f: pencil(p), (4.5, 27.5), False),
        "X_cursor": (lambda p, f: x_cursor(p), (16, 16), False),
    }
    return C


# other names toolkits ask for → the cursor that answers them
ALIASES = {
    "default": ["left_ptr", "arrow", "top_left_arrow", "dnd-move", "dnd-none", "draft", "center_ptr"],
    "right_ptr": ["draft_large", "draft_small"],
    "pointer": ["hand1", "hand2", "pointing_hand", "hand"],
    "grab": ["openhand", "fleur_open"],
    "grabbing": ["closedhand", "dnd-no-drop-closed", "dragging"],
    "text": ["xterm", "ibeam"],
    "crosshair": ["cross", "tcross", "cross_reverse", "diamond_cross", "target", "color-picker"],
    "cell": ["plus"],
    "move": ["fleur", "size_all", "dnd-move-4way"],
    "all-scroll": [],
    "ns-resize": ["sb_v_double_arrow", "v_double_arrow", "size_ver", "n-s-resize", "split_v", "double_arrow"],
    "ew-resize": ["sb_h_double_arrow", "h_double_arrow", "size_hor", "e-w-resize", "split_h"],
    "nesw-resize": ["fd_double_arrow", "size_bdiag"],
    "nwse-resize": ["bd_double_arrow", "size_fdiag"],
    "col-resize": [],
    "row-resize": [],
    "n-resize": ["top_side", "up-arrow", "sb_up_arrow"],
    "s-resize": ["bottom_side", "down-arrow", "sb_down_arrow"],
    "e-resize": ["right_side", "right-arrow", "sb_right_arrow"],
    "w-resize": ["left_side", "left-arrow", "sb_left_arrow"],
    "ne-resize": ["top_right_corner", "ur_angle"],
    "nw-resize": ["top_left_corner", "ul_angle"],
    "se-resize": ["bottom_right_corner", "lr_angle"],
    "sw-resize": ["bottom_left_corner", "ll_angle"],
    "not-allowed": ["crossed_circle", "forbidden", "circle", "dnd-no-drop"],
    "no-drop": [],
    "copy": ["dnd-copy"],
    "alias": ["link", "dnd-link"],
    "context-menu": ["dnd-ask"],
    "help": ["question_arrow", "whats_this", "left_ptr_help"],
    "progress": ["left_ptr_watch", "half-busy"],
    "wait": ["watch"],
    "zoom-in": [],
    "zoom-out": [],
    "pencil": ["draft"],
    "X_cursor": ["pirate", "kill"],
}


def render(t, draw, size, frame) -> Image.Image:
    s = size / 32
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    ctx = cairo.Context(surf)
    ctx.scale(s, s)
    draw(Pen(ctx, t), frame)
    surf.flush()
    im = Image.frombuffer("RGBA", (size, size), bytes(surf.get_data()), "raw", "BGRa", 0, 1)
    # soft drop shadow under the cursor
    a = im.getchannel("A")
    off = max(1, round(size * .035))
    shadow = Image.new("L", (size, size), 0)
    shadow.paste(a.point(lambda v: int(v * .42)), (0, off))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(.6, size * .035)))
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    base.putalpha(shadow)
    return Image.alpha_composite(base, im)


def xcursor(images) -> bytes:
    """images: list of (nominal size, PIL RGBA image, xhot, yhot, delay ms)."""
    ntoc = len(images)
    header = struct.pack("<4sIII", b"Xcur", 16, 0x10000, ntoc)
    pos = 16 + ntoc * 12
    toc, chunks = b"", b""
    for nominal, im, xh, yh, delay in images:
        w, h = im.size
        r, g, b, a = im.convert("RGBa").split()          # premultiplied
        px = Image.merge("RGBA", (b, g, r, a)).tobytes()   # ARGB as little-endian 32-bit words
        chunk = struct.pack("<IIIIIIIII", 36, 0xFFFD0002, nominal, 1, w, h, xh, yh, delay) + bytes(px)
        toc += struct.pack("<III", 0xFFFD0002, nominal, pos)
        pos += len(chunk)
        chunks += chunk
    return header + toc + chunks


def build_theme(key: str, out: Path) -> Path:
    t = THEMES[key]
    d = out / key
    cur = d / "cursors"
    cur.mkdir(parents=True, exist_ok=True)
    previews = {}
    for name, (draw, (hx, hy), animated) in catalogue().items():
        imgs = []
        for size in SIZES:
            s = size / 32
            for f in (range(FRAMES) if animated else [0]):
                im = render(t, draw, size, f)
                imgs.append((size, im, min(size - 1, round(hx * s)), min(size - 1, round(hy * s)), FRAME_MS if animated else 0))
                if size == 64 and f == 0:
                    previews[name] = im
        (cur / name).write_bytes(xcursor(imgs))
        for alias in ALIASES.get(name, []):
            link = cur / alias
            if not link.exists():
                os.symlink(name, link)
    (d / "index.theme").write_text(
        f"[Icon Theme]\nName={t['name']}\nComment={t['comment']}\nInherits=breeze_cursors,Adwaita\n", encoding="utf-8")
    (d / "cursor.theme").write_text(f"[Icon Theme]\nName={t['name']}\nInherits={key}\n", encoding="utf-8")
    # preview sheet
    names = list(previews)
    cols = 10
    rows = (len(names) + cols - 1) // cols
    bg = (0x2B, 0x2D, 0x31) if key == "btogs-frost" else (0xEC, 0xEE, 0xF1)
    sheet = Image.new("RGB", (cols * 80 + 16, rows * 80 + 16), bg)
    for i, n in enumerate(names):
        sheet.paste(previews[n], (16 + (i % cols) * 80, 16 + (i // cols) * 80), previews[n])
    sheet.save(d / "preview.png")
    return d


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1])
    for key in THEMES:
        d = build_theme(key, out)
        with tarfile.open(out / f"{key}.tar.gz", "w:gz") as tar:
            tar.add(d, arcname=key)
        n = len(list((d / "cursors").iterdir()))
        print(f"{key}: {n} cursor names → {d}, {out / (key + '.tar.gz')}")


if __name__ == "__main__":
    main()
