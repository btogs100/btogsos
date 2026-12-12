"""btogs Games: Fit, a block-placing puzzle.

Drag the three pieces onto the 8 × 8 grid. Filling a whole row or column clears it; clear
several at once, or on back-to-back moves, for bonus points. When none of the pieces left
fits anywhere, the game is over. New pieces arrive once all three are placed.
"""
from __future__ import annotations

import random

from PyQt6 import QtCore, QtGui, QtWidgets

from common import BG, GRID, LINE, PALETTE, PANEL, Popups, best, ease_out, overlay, save_best, side_panel, tile

Qt = QtCore.Qt
N = 8   # grid size

PIECES = [
    [(0, 0)],
    [(0, 0), (1, 0)], [(0, 0), (0, 1)],
    [(0, 0), (1, 0), (2, 0)], [(0, 0), (0, 1), (0, 2)],
    [(0, 0), (1, 0), (2, 0), (3, 0)], [(0, 0), (0, 1), (0, 2), (0, 3)],
    [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)], [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)],
    [(0, 0), (1, 0), (0, 1), (1, 1)],                                   # 2 × 2
    [(x, y) for x in range(3) for y in range(3)],                       # 3 × 3
    [(x, y) for x in range(3) for y in range(2)],                       # 3 × 2
    [(x, y) for x in range(2) for y in range(3)],                       # 2 × 3
    [(0, 0), (0, 1), (1, 1)], [(1, 0), (0, 1), (1, 1)],                 # small corners
    [(0, 0), (1, 0), (0, 1)], [(0, 0), (1, 0), (1, 1)],
    [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2)], [(2, 0), (2, 1), (0, 2), (1, 2), (2, 2)],  # big corners
    [(0, 0), (1, 0), (2, 0), (0, 1), (0, 2)], [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)],
    [(0, 0), (1, 0), (2, 0), (1, 1)], [(1, 0), (0, 1), (1, 1), (2, 1)],                  # T
    [(0, 0), (0, 1), (0, 2), (1, 1)], [(1, 0), (1, 1), (1, 2), (0, 1)],
    [(0, 0), (1, 0), (1, 1), (2, 1)], [(1, 0), (2, 0), (0, 1), (1, 1)],                  # S / Z
    [(0, 0), (0, 1), (1, 1), (1, 2)], [(1, 0), (1, 1), (0, 1), (0, 2)],
    [(0, 0), (0, 1), (0, 2), (1, 2)], [(1, 0), (1, 1), (1, 2), (0, 2)],                  # L / J
    [(0, 0), (1, 0), (2, 0), (0, 1)], [(0, 0), (1, 0), (2, 0), (2, 1)],
]


def piece_size(cells):
    return max(x for x, _ in cells) + 1, max(y for _, y in cells) + 1


class FitLogic:
    """The rules, separate from drawing (and testable on their own)."""

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.new_game()

    def new_game(self):
        self.grid = [[None] * N for _ in range(N)]
        self.score, self.combo, self.over = 0, 0, False
        self.deal()

    def deal(self):
        self.tray = [(self.rng.choice(PIECES), self.rng.choice(PALETTE)) for _ in range(3)]

    def fits(self, cells, gx, gy):
        return all(0 <= gx + x < N and 0 <= gy + y < N and self.grid[gy + y][gx + x] is None for x, y in cells)

    def fits_anywhere(self, cells):
        w, h = piece_size(cells)
        return any(self.fits(cells, gx, gy) for gy in range(N - h + 1) for gx in range(N - w + 1))

    def lines_if_placed(self, cells, gx, gy):
        filled = {(gx + x, gy + y) for x, y in cells}
        full = lambda pts: all(self.grid[y][x] is not None or (x, y) in filled for x, y in pts)
        rows = [y for y in range(N) if full([(x, y) for x in range(N)])]
        cols = [x for x in range(N) if full([(x, y) for y in range(N)])]
        return rows, cols

    def place(self, i, gx, gy):
        """Put tray piece i at (gx, gy). Returns the cleared rows and columns, or None."""
        piece = self.tray[i]
        if piece is None or self.over:
            return None
        cells, color = piece
        if not self.fits(cells, gx, gy):
            return None
        rows, cols = self.lines_if_placed(cells, gx, gy)
        for x, y in cells:
            self.grid[gy + y][gx + x] = color
        for y in rows:
            for x in range(N):
                self.grid[y][x] = None
        for x in cols:
            for y in range(N):
                self.grid[y][x] = None
        n = len(rows) + len(cols)
        self.score += len(cells)
        if n:
            self.combo += 1
            self.score += 10 * N * n * n // 2 + 10 * N * n * (self.combo - 1)   # more lines, longer combos: more points
        else:
            self.combo = 0
        self.tray[i] = None
        if all(t is None for t in self.tray):
            self.deal()
        if not any(t is not None and self.fits_anywhere(t[0]) for t in self.tray):
            self.over = True
        return rows, cols


class FitBoard(QtWidgets.QWidget):
    changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(340, 470)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.logic = FitLogic()
        self.best = best("fit")
        self.drag = None          # (tray index, grab offset in cells)
        self.mouse = QtCore.QPointF()
        self.popups = Popups(self)
        self.flash_cells = {}                  # (x, y) → colour, shrinking away after a clear
        self.flash_clock = QtCore.QElapsedTimer()
        self.flash = QtCore.QTimer(self, interval=16, timeout=self._flash_tick)

    # geometry: the grid on top, the tray of three pieces below it
    def metrics(self):
        s = int(min(self.width() / (N + 0.6), self.height() / (N + 4.4)))
        gw = s * N
        ox, oy = (self.width() - gw) // 2, max(8, (self.height() - gw - s * 4) // 2)
        tray = QtCore.QRect(ox, oy + gw + s // 2, gw, int(s * 3.4))
        return s, ox, oy, tray

    def slot_rect(self, i):
        s, ox, oy, tray = self.metrics()
        w = tray.width() // 3
        return QtCore.QRect(tray.x() + i * w, tray.y(), w, tray.height())

    def tray_cell(self):
        return self.metrics()[0] * 0.55

    def drop_target(self):
        """Grid cell where the dragged piece would land, or None."""
        if self.drag is None:
            return None
        s, ox, oy, _ = self.metrics()
        i, (offx, offy) = self.drag
        cells = self.logic.tray[i][0]
        top_left = self.mouse - QtCore.QPointF(offx * s, offy * s) - QtCore.QPointF(0, s * 1.2)  # lift above the finger
        gx, gy = round((top_left.x() - ox) / s), round((top_left.y() - oy) / s)
        return (gx, gy) if self.logic.fits(cells, gx, gy) else None

    # ── input ──
    def mousePressEvent(self, e):
        if self.logic.over:
            return
        pos = e.position()
        for i in range(3):
            piece = self.logic.tray[i]
            if piece and self.slot_rect(i).contains(pos.toPoint()):
                cells = piece[0]; ts = self.tray_cell(); w, h = piece_size(cells)
                r = self.slot_rect(i)
                px, py = r.center().x() - w * ts / 2, r.center().y() - h * ts / 2
                offx = min(max((pos.x() - px) / ts, 0), w); offy = min(max((pos.y() - py) / ts, 0), h)
                self.drag, self.mouse = (i, (offx, offy)), pos
                self.setCursor(Qt.CursorShape.ClosedHandCursor); self.update()
                return

    def mouseMoveEvent(self, e):
        self.mouse = e.position()
        if self.drag is not None:
            self.update()
        else:
            over = any(self.logic.tray[i] and self.slot_rect(i).contains(e.position().toPoint()) for i in range(3))
            self.setCursor(Qt.CursorShape.OpenHandCursor if over and not self.logic.over else Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, e):
        if self.drag is None:
            return
        self.mouse = e.position()
        target = self.drop_target()
        i = self.drag[0]
        self.drag = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        if target is not None:
            before = [row[:] for row in self.logic.grid]
            score0 = self.logic.score
            cells = self.logic.tray[i][0]; colour = self.logic.tray[i][1]
            cleared = self.logic.place(i, *target)
            if cleared and (cleared[0] or cleared[1]):
                rows, cols = cleared
                pts = {(x, y) for y in rows for x in range(N)} | {(x, y) for x in cols for y in range(N)}
                for gx, gy in cells:
                    before[target[1] + gy][target[0] + gx] = colour
                self.flash_cells = {pt: before[pt[1]][pt[0]] or colour for pt in pts}
                self.flash_clock.start(); self.flash.start()
                s, ox, oy, _ = self.metrics()
                cx = ox + (target[0] + .5) * s; cy = oy + (target[1] + .5) * s
                self.popups.add(f"+{self.logic.score - score0}", cx, cy, "#FFFFFF", 20)
                n = len(rows) + len(cols)
                if self.logic.combo > 1:
                    self.popups.add(f"Combo ×{self.logic.combo}", ox + s * N / 2, oy + s * 1.2, "#FFC24B", 24)
                elif n > 1:
                    self.popups.add(f"{n} lines!", ox + s * N / 2, oy + s * 1.2, "#2EC4D6", 22)
            if self.logic.over:
                self.best = save_best("fit", self.logic.score)
            self.changed.emit()
        self.update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_R:
            self.logic.new_game(); self.drag = None; self.changed.emit(); self.update()
        else:
            super().keyPressEvent(e)

    def _flash_tick(self):
        if self.flash_clock.elapsed() > 320:
            self.flash.stop(); self.flash_cells = {}
        self.update()

    # ── drawing ──
    def paintEvent(self, _e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        s, ox, oy, tray = self.metrics()
        L = self.logic
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(GRID))
        p.drawRoundedRect(QtCore.QRectF(ox - 4, oy - 4, s * N + 8, s * N + 8), 8, 8)
        target = self.drop_target()
        clears = set()
        if target is not None:
            cells = L.tray[self.drag[0]][0]
            rows, cols = L.lines_if_placed(cells, *target)
            clears = {(x, y) for y in rows for x in range(N)} | {(x, y) for x in cols for y in range(N)}
        for y in range(N):
            for x in range(N):
                r = QtCore.QRectF(ox + x * s + 1.5, oy + y * s + 1.5, s - 3, s - 3)
                c = L.grid[y][x]
                if (x, y) in self.flash_cells:   # shrink and fade, starting from the brightest
                    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(BG)); p.drawRoundedRect(r, 3, 3)
                    k = ease_out(self.flash_clock.elapsed() / 320)
                    d = r.width() * k / 2
                    tile(p, r.adjusted(d, d, -d, -d), "#FFFFFF" if k < .25 else self.flash_cells[(x, y)], int(255 * (1 - k)))
                elif c:
                    tile(p, r, c, 140 if (x, y) in clears else 255)
                else:
                    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(BG)); p.drawRoundedRect(r, 3, 3)
        if target is not None:   # where it will land
            cells, color = L.tray[self.drag[0]]
            for x, y in cells:
                tile(p, QtCore.QRectF(ox + (target[0] + x) * s + 1.5, oy + (target[1] + y) * s + 1.5, s - 3, s - 3), color, 110)
        # the tray
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(PANEL)); p.drawRoundedRect(QtCore.QRectF(tray), 8, 8)
        ts = self.tray_cell()
        for i, piece in enumerate(L.tray):
            if piece is None or (self.drag and self.drag[0] == i):
                continue
            cells, color = piece
            w, h = piece_size(cells); r = self.slot_rect(i)
            px, py = r.center().x() - w * ts / 2, r.center().y() - h * ts / 2
            dim = 255 if L.fits_anywhere(cells) else 90      # pieces that fit nowhere are faded
            for x, y in cells:
                tile(p, QtCore.QRectF(px + x * ts + 1, py + y * ts + 1, ts - 2, ts - 2), color, dim, 2)
        if self.drag is not None:   # the piece under the pointer, full size
            i, (offx, offy) = self.drag
            cells, color = L.tray[i]
            tlx = self.mouse.x() - offx * s; tly = self.mouse.y() - offy * s - s * 1.2
            for x, y in cells:
                tile(p, QtCore.QRectF(tlx + x * s + 1.5, tly + y * s + 1.5, s - 3, s - 3), color, 235)
        self.popups.paint(p)
        if L.over:
            overlay(p, QtCore.QRect(ox - 4, oy - 4, s * N + 8, s * N + 8), "No room left", "R for a new game")
        p.setPen(QtGui.QPen(QtGui.QColor(LINE), 1)); p.setBrush(Qt.BrushStyle.NoBrush)


class FitGame(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.board = FitBoard()
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(18, 18, 18, 18); lay.setSpacing(16)
        lay.addWidget(self.board, 1)
        side, self.vals = side_panel(
            "Fit", ["Score", "Best", "Combo"],
            "Drag a piece onto the grid.\nFill a row or column to clear it.\nClear on back-to-back moves for a combo.\nR  new game")
        lay.addLayout(side)
        self.board.changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        L = self.board.logic
        self.vals["Score"].setText(f"{L.score:,}")
        self.vals["Best"].setText(f"{max(self.board.best, L.score):,}")
        self.vals["Combo"].setText(f"×{L.combo}" if L.combo > 1 else "–")

    def start(self):
        self.board.setFocus()

    def pause(self):
        pass   # nothing runs on a clock
