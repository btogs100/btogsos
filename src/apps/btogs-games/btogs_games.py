#!/usr/bin/env python3
"""btogs Games: Blocks, Fit and Bubbles, plus Discover for more free games.

  btogs-games            open on the games list
  btogs-games blocks     start straight in a game (also: fit, bubbles, discover)
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6 import QtCore, QtGui, QtWidgets  # noqa: E402

from blocks import BlocksGame  # noqa: E402
from bubbles import BubblesGame, bubble  # noqa: E402
from common import BG, CARD, CYAN, GRID, LINE, MUTED, ORANGE, PALETTE, PANEL, STYLE, TEXT, best, tile  # noqa: E402
from discover import DiscoverPage, game_icon, launch  # noqa: E402
from fit import FitGame  # noqa: E402
from merge import COLORS as MERGE_COLORS, MergeGame  # noqa: E402
from snake import SnakeGame  # noqa: E402
from sweep import NUM_COLORS, SweepGame  # noqa: E402

Qt = QtCore.Qt

GAMES = [
    ("blocks", "Blocks", "Stack falling pieces and clear full rows. Gets faster as you go.", BlocksGame),
    ("fit", "Fit", "Drag pieces onto the grid. Fill a row or column to clear it.", FitGame),
    ("bubbles", "Bubbles", "Aim, fire and pop groups of three or more.", BubblesGame),
    ("merge", "Merge", "Slide the tiles; same numbers merge. Can you make 2048?", MergeGame),
    ("sweep", "Sweep", "Find the mines using the numbers. Three board sizes.", SweepGame),
    ("snake", "Snake", "Eat, grow, speed up, and don't bite your tail.", SnakeGame),
]


def draw_art(p: QtGui.QPainter, gid: str, r: QtCore.QRectF):
    """Little pictures of each game for the cards."""
    p.save(); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    path = QtGui.QPainterPath(); path.addRoundedRect(r, 8, 8); p.setClipPath(path)
    p.fillRect(r, QtGui.QColor(GRID))
    rnd = random.Random(gid)
    if gid == "blocks":
        s = r.height() / 9
        cols = int(r.width() // s)
        ox = r.x() + (r.width() - cols * s) / 2
        heights = [rnd.randint(1, 4) for _ in range(cols)]
        for x in range(cols):
            for y in range(heights[x]):
                tile(p, QtCore.QRectF(ox + x * s + 1, r.bottom() - (y + 1) * s + 1, s - 2, s - 2), rnd.choice(PALETTE))
        for dx, dy in ((0, 0), (1, 0), (2, 0), (1, 1)):   # a T on its way down
            tile(p, QtCore.QRectF(ox + (cols // 2 - 1 + dx) * s + 1, r.y() + (1.5 + dy) * s + 1, s - 2, s - 2), "#B07CFF")
    elif gid == "fit":
        s = r.height() / 7.2
        ox, oy = r.center().x() - 3 * s, r.y() + .6 * s
        for y in range(6):
            for x in range(6):
                rr = QtCore.QRectF(ox + x * s + 1, oy + y * s + 1, s - 2, s - 2)
                if rnd.random() < .45 and y != 2:
                    tile(p, rr, rnd.choice(PALETTE))
                elif y == 2:
                    tile(p, rr, "#FFFFFF", 200)
                else:
                    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(BG)); p.drawRoundedRect(rr, 3, 3)
    elif gid == "merge":
        s = r.height() / 4.6
        ox, oy = r.center().x() - 2 * s, r.y() + .3 * s
        vals = [[2, 4, 8, 16], [0, 32, 64, 4], [128, 256, 2, 0], [512, 1024, 2048, 8]]
        for y in range(4):
            for x in range(4):
                rr = QtCore.QRectF(ox + x * s + 2, oy + y * s + 2, s - 4, s - 4)
                v = vals[y][x]
                p.setPen(Qt.PenStyle.NoPen)
                if not v:
                    p.setBrush(QtGui.QColor(BG)); p.drawRoundedRect(rr, 5, 5); continue
                bg, fg = MERGE_COLORS[v]
                p.setBrush(QtGui.QColor(bg)); p.drawRoundedRect(rr, 5, 5)
                f = p.font(); f.setPixelSize(int(s * (.42 if v < 100 else .32 if v < 1000 else .25))); f.setBold(True); p.setFont(f)
                p.setPen(QtGui.QColor(fg)); p.drawText(rr, Qt.AlignmentFlag.AlignCenter, str(v))
    elif gid == "sweep":
        s = r.height() / 7.4
        cols = int(r.width() // s) - 1
        ox, oy = r.center().x() - cols * s / 2, r.y() + .7 * s
        layout = ["..1F1....", "..111.121", "112.11F1F", "1F1.1222.", "111..1F1.", "......111"]
        for y, row in enumerate(layout):
            for x in range(cols):
                ch = row[x] if x < len(row) else "#"
                rr = QtCore.QRectF(ox + x * s + 1, oy + y * s + 1, s - 2, s - 2)
                p.setPen(Qt.PenStyle.NoPen)
                if ch in ".123":
                    p.setBrush(QtGui.QColor(BG)); p.drawRoundedRect(rr, 3, 3)
                    if ch != ".":
                        f = p.font(); f.setPixelSize(int(s * .6)); f.setBold(True); p.setFont(f)
                        p.setPen(QtGui.QColor(NUM_COLORS[int(ch)])); p.drawText(rr, Qt.AlignmentFlag.AlignCenter, ch)
                else:
                    p.setBrush(QtGui.QColor(PANEL)); p.drawRoundedRect(rr, 3, 3)
                    if ch == "F":
                        c, u = rr.center(), rr.width() / 10
                        p.setPen(QtGui.QPen(QtGui.QColor(TEXT), 1.4)); p.drawLine(QtCore.QPointF(c.x() - u, c.y() - 3 * u), QtCore.QPointF(c.x() - u, c.y() + 3 * u))
                        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(ORANGE))
                        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(c.x() - u, c.y() - 3 * u), QtCore.QPointF(c.x() + 2.6 * u, c.y() - 1.6 * u), QtCore.QPointF(c.x() - u, c.y() - .2 * u)]))
    elif gid == "snake":
        s = r.height() / 8
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(BG))
        for y in range(9):
            for x in range(int(r.width() / s) + 1):
                if (x + y) % 2 == 0:
                    p.drawRect(QtCore.QRectF(r.x() + x * s, r.y() + y * s, s, s))
        pts = [(2, 6), (5, 6), (5, 3), (9, 3), (9, 5)]
        path = QtGui.QPainterPath(QtCore.QPointF(r.x() + (pts[0][0] + .5) * s, r.y() + (pts[0][1] + .5) * s))
        for x, y in pts[1:]:
            path.lineTo(r.x() + (x + .5) * s, r.y() + (y + .5) * s)
        for w, col in ((s * .82, "#0F6E7A"), (s * .66, CYAN)):
            p.setPen(QtGui.QPen(QtGui.QColor(col), w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
        hx, hy = r.x() + 9.5 * s, r.y() + 5.5 * s
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(CYAN)); p.drawEllipse(QtCore.QPointF(hx, hy), s * .42, s * .42)
        for side in (-1, 1):
            p.setBrush(QtGui.QColor("#FFFFFF")); p.drawEllipse(QtCore.QPointF(hx + side * s * .16, hy + s * .14), s * .1, s * .1)
        p.setBrush(QtGui.QColor("#FF5C5C")); p.drawEllipse(QtCore.QPointF(hx, r.y() + 7.5 * s), s * .34, s * .34)
        p.setBrush(QtGui.QColor("#FFC24B")); p.drawEllipse(QtCore.QPointF(r.x() + 13.5 * s, r.y() + 2.5 * s), s * .36, s * .36)
    else:
        u = r.height() / 12
        for row in range(5):
            for c in range(int(r.width() / (2 * u)) + 1):
                x = r.x() + u + 2 * u * c + (u if row % 2 else 0)
                if rnd.random() < .85:
                    bubble(p, x, r.y() + u + row * u * math.sqrt(3), u, rnd.choice(PALETTE[:6]))
        sx, sy = r.center().x(), r.bottom() - u * 1.3
        pen = QtGui.QPen(QtGui.QColor(255, 255, 255, 110), max(1.5, u * .15), Qt.PenStyle.DotLine); p.setPen(pen)
        p.drawLine(QtCore.QPointF(sx, sy), QtCore.QPointF(sx + u * 2.5, sy - u * 4))
        bubble(p, sx, sy, u, "#FF7A1A")
    p.restore()


class ArtCard(QtWidgets.QFrame):
    clicked = QtCore.pyqtSignal(str)

    def __init__(self, gid, name, blurb):
        super().__init__()
        self.gid = gid
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setObjectName("acard")
        self.setStyleSheet(f"#acard {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 8px; }}"
                           f"#acard:hover, #acard:focus {{ border-color: {CYAN}; }}"
                           f"#acard QLabel {{ background: transparent; }}"
                           f"#acard #aname {{ font-size: 13pt; font-weight: 600; }}")
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(12, 12, 12, 12); lay.setSpacing(6)
        self.art = QtWidgets.QWidget(); self.art.setFixedHeight(170)
        self.art.paintEvent = lambda _e: self._paint_art()
        lay.addWidget(self.art, 1)
        n = QtWidgets.QLabel(name); n.setObjectName("aname"); lay.addWidget(n)
        b = QtWidgets.QLabel(blurb); b.setWordWrap(True); b.setObjectName("help"); lay.addWidget(b)
        row = QtWidgets.QHBoxLayout()
        self.best = QtWidgets.QLabel(""); self.best.setObjectName("help"); row.addWidget(self.best); row.addStretch(1)
        play = QtWidgets.QPushButton("Play"); play.setObjectName("primary"); play.clicked.connect(lambda: self.clicked.emit(gid))
        row.addWidget(play)
        lay.addLayout(row)
        self.update_best()

    def _paint_art(self):
        p = QtGui.QPainter(self.art)
        draw_art(p, self.gid, QtCore.QRectF(self.art.rect()))

    def update_best(self):
        b = best(self.gid)
        self.best.setText(f"Best: {b:,}" if b else "Not played yet")

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.gid)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit(self.gid)
        else:
            super().keyPressEvent(e)


class PlayPage(QtWidgets.QWidget):
    open_game = QtCore.pyqtSignal(str)
    open_discover = QtCore.pyqtSignal()

    def __init__(self, discover: DiscoverPage):
        super().__init__()
        self.discover = discover
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 20); lay.setSpacing(14)
        t = QtWidgets.QLabel("Play"); t.setObjectName("title"); lay.addWidget(t)
        grid = QtWidgets.QGridLayout(); grid.setSpacing(14)
        self.cards = []
        for i, (gid, name, blurb, _cls) in enumerate(GAMES):
            c = ArtCard(gid, name, blurb); c.clicked.connect(self.open_game)
            grid.addWidget(c, i // 3, i % 3); self.cards.append(c)
        for col in range(3):
            grid.setColumnStretch(col, 1)
        scroll = QtWidgets.QScrollArea(); scroll.setWidgetResizable(True)
        holder = QtWidgets.QWidget(); holder_lay = QtWidgets.QVBoxLayout(holder); holder_lay.setContentsMargins(0, 0, 6, 0)
        holder_lay.addLayout(grid)
        h = QtWidgets.QLabel("Your other games"); h.setStyleSheet(f"font-size: 12pt; font-weight: 600; color: {TEXT}; padding-top: 6px;")
        holder_lay.addWidget(h)
        self.mine = QtWidgets.QHBoxLayout(); self.mine.setSpacing(10)
        holder_lay.addLayout(self.mine)
        holder_lay.addStretch(1)
        scroll.setWidget(holder)
        lay.addWidget(scroll, 1)
        discover.installed_changed.connect(self.fill_mine)
        self.fill_mine()

    def fill_mine(self):
        while self.mine.count():
            w = self.mine.takeAt(0).widget()
            if w:
                w.deleteLater()
        games = self.discover.installed_games()
        for g in games:
            b = QtWidgets.QToolButton(); b.setText(g["name"]); b.setIcon(QtGui.QIcon(game_icon(g, 64)))
            b.setIconSize(QtCore.QSize(44, 44)); b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setFixedSize(108, 92); b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(f"QToolButton {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 8px; padding: 6px; }}"
                            f"QToolButton:hover {{ border-color: {CYAN}; }}")
            b.clicked.connect(lambda _=False, g=g: launch(g, self))
            self.mine.addWidget(b)
        more = QtWidgets.QPushButton("Find more games…" if games else "Find games like SuperTuxKart in Discover…")
        more.clicked.connect(self.open_discover)
        self.mine.addWidget(more, 0, Qt.AlignmentFlag.AlignVCenter)
        self.mine.addStretch(1)

    def refresh(self):
        for c in self.cards:
            c.update_best()


class GameHost(QtWidgets.QWidget):
    """A game with a bar on top to get back to the list."""
    back = QtCore.pyqtSignal()

    def __init__(self, game):
        super().__init__()
        self.game = game
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        bar = QtWidgets.QHBoxLayout(); bar.setContentsMargins(12, 10, 12, 0)
        b = QtWidgets.QPushButton("←  All games"); b.setFocusPolicy(Qt.FocusPolicy.NoFocus); b.clicked.connect(self.back)
        bar.addWidget(b); bar.addStretch(1)
        lay.addLayout(bar)
        lay.addWidget(game, 1)


class Window(QtWidgets.QWidget):
    def __init__(self, start: str | None = None):
        super().__init__()
        self.setWindowTitle("btogs Games")
        self.setWindowIcon(QtGui.QIcon.fromTheme("btogs-games", QtGui.QIcon.fromTheme("applications-games")))
        self.setStyleSheet(STYLE)
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        side = QtWidgets.QFrame(); side.setFixedWidth(190)
        side.setStyleSheet(f"QFrame {{ background: {PANEL}; }} QLabel {{ background: transparent; }}"
                           f"QPushButton {{ text-align: left; padding: 9px 14px; border: none; border-radius: 6px; background: transparent; font-size: 11pt; }}"
                           f"QPushButton:hover {{ background: {CARD}; }}"
                           f"QPushButton:checked {{ background: {CARD}; color: {ORANGE}; font-weight: 600; }}")
        sl = QtWidgets.QVBoxLayout(side); sl.setContentsMargins(12, 18, 12, 14); sl.setSpacing(4)
        brand = QtWidgets.QLabel("btogs <span style='color:%s'>Games</span>" % ORANGE)
        brand.setStyleSheet("font-size: 15pt; font-weight: 700; padding: 0 6px 12px 6px;")
        sl.addWidget(brand)
        self.nav = {}
        for key, label in (("play", "▶   Play"), ("discover", "✦   Discover")):
            b = QtWidgets.QPushButton(label); b.setCheckable(True); b.clicked.connect(lambda _=False, k=key: self.show_page(k))
            sl.addWidget(b); self.nav[key] = b
        sl.addSpacing(10)
        for gid, name, _b, _c in GAMES:
            b = QtWidgets.QPushButton("      " + name); b.setCheckable(True)
            b.setStyleSheet(f"QPushButton {{ color: {MUTED}; font-size: 10pt; padding: 6px 14px; }}"
                            f"QPushButton:checked {{ color: {ORANGE}; }}")
            b.clicked.connect(lambda _=False, g=gid: self.open_game(g)); sl.addWidget(b); self.nav[gid] = b
        sl.addStretch(1)
        lay.addWidget(side)

        self.stack = QtWidgets.QStackedWidget()
        lay.addWidget(self.stack, 1)
        self.discover = DiscoverPage()
        self.play = PlayPage(self.discover)
        self.play.open_game.connect(self.open_game)
        self.play.open_discover.connect(lambda: self.show_page("discover"))
        self.stack.addWidget(self.play); self.stack.addWidget(self.discover)
        self.hosts = {}
        self.current_game = None
        self.resize(980, 680)
        if start in dict((g[0], g) for g in GAMES):
            self.open_game(start)
        else:
            self.show_page("discover" if start == "discover" else "play")

    def check_nav(self, key):
        for k, b in self.nav.items():
            b.setChecked(k == key)

    def pause_game(self):
        if self.current_game:
            self.hosts[self.current_game].game.pause()
            self.current_game = None

    def show_page(self, key):
        self.pause_game()
        if key == "play":
            self.play.refresh()
        self.stack.setCurrentWidget(self.play if key == "play" else self.discover)
        self.check_nav(key)

    def open_game(self, gid):
        self.pause_game()
        if gid not in self.hosts:
            cls = next(g[3] for g in GAMES if g[0] == gid)
            host = GameHost(cls()); host.back.connect(lambda: self.show_page("play"))
            self.hosts[gid] = host; self.stack.addWidget(host)
        self.stack.setCurrentWidget(self.hosts[gid])
        self.current_game = gid
        self.check_nav(gid)
        self.hosts[gid].game.start()


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("btogs Games"); app.setDesktopFileName("btogs-games")
    start = sys.argv[1] if len(sys.argv) > 1 else None
    w = Window(start); w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
