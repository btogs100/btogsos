#!/usr/bin/env python3
"""btogs Blocks: a falling-blocks puzzle in btogsOS colours.

  ← →  move      ↑ or X  rotate      Z  rotate the other way
  ↓    drop faster        Space  drop  P or Esc  pause      R  new game
Clear full rows to score; every 10 rows the level (and speed) goes up.
Your best score is kept in ~/.local/share/btogs-blocks/best.
"""
from __future__ import annotations

import os
import random
import sys
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

Qt = QtCore.Qt
W, H = 10, 20
BEST = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "btogs-blocks/best"

BG, PANEL, GRID, TEXT, MUTED = "#1E1F22", "#2A2C30", "#26282C", "#E2E3E5", "#9A9DA3"
SHAPES = {   # rotation 0 cells; colours from the btogsOS palette
    "I": ([(0, 1), (1, 1), (2, 1), (3, 1)], "#2EC4D6"),
    "O": ([(1, 0), (2, 0), (1, 1), (2, 1)], "#FFC24B"),
    "T": ([(1, 0), (0, 1), (1, 1), (2, 1)], "#B07CFF"),
    "S": ([(1, 0), (2, 0), (0, 1), (1, 1)], "#5BD68A"),
    "Z": ([(0, 0), (1, 0), (1, 1), (2, 1)], "#FF5C5C"),
    "J": ([(0, 0), (0, 1), (1, 1), (2, 1)], "#4C8DFF"),
    "L": ([(2, 0), (0, 1), (1, 1), (2, 1)], "#FF7A1A"),
}
LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}


def rotate(cells, kind, times):
    if kind == "O":
        return cells
    size = 4 if kind == "I" else 3
    for _ in range(times % 4):
        cells = [(size - 1 - y, x) for x, y in cells]
    return cells


class Piece:
    def __init__(self, kind):
        self.kind, self.rot, self.x, self.y = kind, 0, 3, -1 if kind == "I" else 0

    def cells(self, rot=None, x=None, y=None):
        r = self.rot if rot is None else rot
        px, py = (self.x if x is None else x), (self.y if y is None else y)
        return [(px + cx, py + cy) for cx, cy in rotate(SHAPES[self.kind][0], self.kind, r)]


class Board(QtWidgets.QWidget):
    changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(W * 24, H * 24)
        self.timer = QtCore.QTimer(self, timeout=self.tick)
        self.flash = QtCore.QTimer(self, singleShot=True, timeout=self.finish_clear)
        try:
            self.best = int(BEST.read_text())
        except (OSError, ValueError):
            self.best = 0
        self.new_game()

    # ── game state ──
    def new_game(self):
        self.grid = [[None] * W for _ in range(H)]
        self.bag, self.score, self.lines, self.level = [], 0, 0, 1
        self.over, self.paused, self.clearing = False, False, []
        self.next = self.draw_kind()
        self.spawn()
        self.timer.start(self.speed())
        self.changed.emit(); self.update()

    def draw_kind(self):
        if not self.bag:
            self.bag = list(SHAPES); random.shuffle(self.bag)
        return self.bag.pop()

    def speed(self):
        return max(70, int(800 * (0.85 ** (self.level - 1))))

    def spawn(self):
        self.piece, self.next = Piece(self.next), self.draw_kind()
        if not self.fits(self.piece.cells()):
            self.end_game()

    def end_game(self):
        self.over = True
        self.timer.stop()
        if self.score > self.best:
            self.best = self.score
            try:
                BEST.parent.mkdir(parents=True, exist_ok=True); BEST.write_text(str(self.best))
            except OSError:
                pass

    def fits(self, cells):
        return all(0 <= x < W and y < H and (y < 0 or self.grid[y][x] is None) for x, y in cells)

    def move(self, dx, dy):
        cells = self.piece.cells(x=self.piece.x + dx, y=self.piece.y + dy)
        if self.fits(cells):
            self.piece.x += dx; self.piece.y += dy; self.update()
            return True
        return False

    def turn(self, d):
        rot = (self.piece.rot + d) % 4
        for kick in (0, -1, 1, -2, 2):   # simple wall kicks
            if self.fits(self.piece.cells(rot=rot, x=self.piece.x + kick)):
                self.piece.rot, self.piece.x = rot, self.piece.x + kick
                self.update(); return

    def lock(self):
        for x, y in self.piece.cells():
            if y < 0:   # stacked above the top: game over
                self.end_game(); self.changed.emit(); self.update(); return
            self.grid[y][x] = SHAPES[self.piece.kind][1]
        full = [y for y in range(H) if all(self.grid[y])]
        if full:
            self.clearing = full; self.timer.stop(); self.flash.start(160); self.update()
        else:
            self.spawn()
        self.changed.emit()

    def finish_clear(self):
        n = len(self.clearing)
        self.grid = [row for y, row in enumerate(self.grid) if y not in self.clearing]
        self.grid = [[None] * W for _ in range(n)] + self.grid
        self.clearing = []
        self.score += LINE_SCORES[n] * self.level
        self.lines += n
        self.level = 1 + self.lines // 10
        self.spawn()
        if not self.over:
            self.timer.start(self.speed())
        self.changed.emit(); self.update()

    def tick(self):
        if not self.move(0, 1):
            self.lock()

    def ghost_y(self):
        y = self.piece.y
        while self.fits(self.piece.cells(y=y + 1)):
            y += 1
        return y

    # ── input ──
    def keyPressEvent(self, e):
        k = e.key()
        if k == Qt.Key.Key_R:
            self.new_game(); return
        if self.over or self.clearing:
            return
        if k in (Qt.Key.Key_P, Qt.Key.Key_Escape):
            self.paused = not self.paused
            self.timer.stop() if self.paused else self.timer.start(self.speed())
            self.changed.emit(); self.update(); return
        if self.paused:
            return
        if k == Qt.Key.Key_Left:
            self.move(-1, 0)
        elif k == Qt.Key.Key_Right:
            self.move(1, 0)
        elif k == Qt.Key.Key_Down:
            if self.move(0, 1):
                self.score += 1; self.changed.emit()
        elif k in (Qt.Key.Key_Up, Qt.Key.Key_X):
            self.turn(1)
        elif k == Qt.Key.Key_Z:
            self.turn(-1)
        elif k == Qt.Key.Key_Space:
            drop = self.ghost_y() - self.piece.y
            self.piece.y += drop; self.score += 2 * drop
            self.lock()
        else:
            super().keyPressEvent(e)

    def focusOutEvent(self, e):
        if not self.paused and not self.over:
            self.paused = True; self.timer.stop(); self.changed.emit(); self.update()
        super().focusOutEvent(e)

    # ── drawing ──
    def cell_size(self):
        return min(self.width() // W, self.height() // H)

    def paintEvent(self, _e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        s = self.cell_size(); ox = (self.width() - s * W) // 2; oy = (self.height() - s * H) // 2
        p.fillRect(ox, oy, s * W, s * H, QtGui.QColor(GRID))
        p.setPen(QtGui.QPen(QtGui.QColor(BG), 1))
        for x in range(1, W):
            p.drawLine(ox + x * s, oy, ox + x * s, oy + s * H)
        for y in range(1, H):
            p.drawLine(ox, oy + y * s, ox + s * W, oy + y * s)

        def block(x, y, color, alpha=255, outline=False):
            if y < 0:
                return
            r = QtCore.QRectF(ox + x * s + 1.5, oy + y * s + 1.5, s - 3, s - 3)
            c = QtGui.QColor(color); c.setAlpha(alpha)
            if outline:
                p.setPen(QtGui.QPen(c, 2)); p.setBrush(Qt.BrushStyle.NoBrush)
            else:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(c)
            p.drawRoundedRect(r, 3, 3)
            if not outline:
                p.setBrush(QtGui.QColor(255, 255, 255, 40)); p.drawRoundedRect(QtCore.QRectF(r.x(), r.y(), r.width(), r.height() * 0.3), 3, 3)

        for y, row in enumerate(self.grid):
            for x, c in enumerate(row):
                if c:
                    block(x, y, "#FFFFFF" if y in self.clearing else c)
        if not self.over and not self.clearing:
            color = SHAPES[self.piece.kind][1]
            gy = self.ghost_y()
            for x, y in self.piece.cells(y=gy):
                block(x, y, color, 120, outline=True)
            for x, y in self.piece.cells():
                block(x, y, color)
        if self.paused or self.over:
            p.fillRect(ox, oy, s * W, s * H, QtGui.QColor(30, 31, 34, 200))
            p.setPen(QtGui.QColor(TEXT)); f = p.font(); f.setPointSize(18); f.setBold(True); p.setFont(f)
            msg = "Game over" if self.over else "Paused"
            p.drawText(QtCore.QRect(ox, oy, s * W, s * H - 40), Qt.AlignmentFlag.AlignCenter, msg)
            f.setPointSize(10); f.setBold(False); p.setFont(f); p.setPen(QtGui.QColor(MUTED))
            p.drawText(QtCore.QRect(ox, oy + 30, s * W, s * H), Qt.AlignmentFlag.AlignCenter,
                       "R for a new game" if self.over else "P to carry on")


class NextView(QtWidgets.QWidget):
    def __init__(self, board):
        super().__init__(); self.board = board; self.setFixedSize(110, 80)

    def paintEvent(self, _e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        cells, color = SHAPES[self.board.next]
        s = 20; xs = [c[0] for c in cells]; ys = [c[1] for c in cells]
        ox = (self.width() - (max(xs) - min(xs) + 1) * s) / 2 - min(xs) * s
        oy = (self.height() - (max(ys) - min(ys) + 1) * s) / 2 - min(ys) * s
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(color))
        for x, y in cells:
            p.drawRoundedRect(QtCore.QRectF(ox + x * s + 1, oy + y * s + 1, s - 2, s - 2), 3, 3)


class Window(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("btogs Blocks")
        self.setWindowIcon(QtGui.QIcon.fromTheme("btogs-blocks", QtGui.QIcon.fromTheme("applications-games")))
        self.setStyleSheet(f"QWidget {{ background: {BG}; color: {TEXT}; font-size: 10.5pt; }}"
                           f"#panel {{ background: {PANEL}; border-radius: 8px; }} #panel QLabel {{ background: transparent; }}"
                           f"#k {{ color: {MUTED}; font-size: 9pt; }} #v {{ font-size: 16pt; font-weight: 600; }}"
                           f"#title {{ color: #FF7A1A; font-size: 15pt; font-weight: 700; }}"
                           f"#help {{ color: {MUTED}; font-size: 9pt; }}")
        self.board = Board()
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(18, 18, 18, 18); lay.setSpacing(16)
        lay.addWidget(self.board, 1)
        side = QtWidgets.QVBoxLayout(); side.setSpacing(10)
        t = QtWidgets.QLabel("btogs Blocks"); t.setObjectName("title"); side.addWidget(t)
        panel = QtWidgets.QFrame(); panel.setObjectName("panel"); pl = QtWidgets.QVBoxLayout(panel)
        pl.setContentsMargins(14, 12, 14, 12)
        k = QtWidgets.QLabel("NEXT"); k.setObjectName("k"); pl.addWidget(k)
        self.next = NextView(self.board); pl.addWidget(self.next)
        self.vals = {}
        for name in ("Score", "Best", "Level", "Rows"):
            k = QtWidgets.QLabel(name.upper()); k.setObjectName("k")
            v = QtWidgets.QLabel("0"); v.setObjectName("v")
            pl.addWidget(k); pl.addWidget(v); self.vals[name] = v
        side.addWidget(panel)
        hl = QtWidgets.QLabel("← →  move\n↑ / X  rotate · Z  back\n↓  faster · Space  drop\nP  pause · R  new game")
        hl.setObjectName("help"); side.addWidget(hl)
        side.addStretch(1)
        lay.addLayout(side)
        self.board.changed.connect(self.refresh)
        self.refresh()
        self.resize(460, 600)
        self.board.setFocus()

    def refresh(self):
        b = self.board
        for name, val in (("Score", b.score), ("Best", max(b.best, b.score)), ("Level", b.level), ("Rows", b.lines)):
            self.vals[name].setText(f"{val:,}")
        self.next.update()


def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("btogs Blocks"); app.setDesktopFileName("btogs-blocks")
    w = Window(); w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
