"""btogs Games: Sweep, find the mines.

Click to uncover a square; the number says how many of its 8 neighbours hide a mine.
Right-click (or Ctrl+click) to flag a mine. Click a number whose flags are all placed to
uncover the rest of its neighbours at once. Your first click is always safe.
Easy 9×9 with 10 mines, Medium 16×16 with 40, Hard 30×16 with 99. Best times are kept.
"""
from __future__ import annotations

import json
import random

from PyQt6 import QtCore, QtGui, QtWidgets

from common import BG, CYAN, DATA, GRID, ORANGE, PANEL, SCORES, Popups, best, ease_out, load_scores, overlay, side_panel

Qt = QtCore.Qt
SIZES = {"Easy": (9, 9, 10), "Medium": (16, 16, 40), "Hard": (30, 16, 99)}
NUM_COLORS = {1: "#4C8DFF", 2: "#5BD68A", 3: "#FF5C5C", 4: "#B07CFF", 5: "#FF7A1A", 6: "#2EC4D6", 7: "#E2E3E5", 8: "#9A9DA3"}


class SweepLogic:
    def __init__(self, w=9, h=9, mines=10, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.new_game(w, h, mines)

    def new_game(self, w=None, h=None, mines=None):
        if w:
            self.w, self.h, self.mines = w, h, mines
        self.mine = [[False] * self.w for _ in range(self.h)]
        self.open = [[False] * self.w for _ in range(self.h)]
        self.flag = [[False] * self.w for _ in range(self.h)]
        self.placed, self.over, self.won, self.boom = False, False, False, None

    def nbrs(self, x, y):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dx or dy) and 0 <= x + dx < self.w and 0 <= y + dy < self.h:
                    yield x + dx, y + dy

    def count(self, x, y):
        return sum(self.mine[ny][nx] for nx, ny in self.nbrs(x, y))

    def place(self, sx, sy):
        """Lay the mines, keeping the first click and its neighbours clear (so it opens an area)."""
        safe = {(sx, sy), *self.nbrs(sx, sy)}
        cells = [(x, y) for y in range(self.h) for x in range(self.w) if (x, y) not in safe]
        if len(cells) < self.mines:                      # tiny boards: only the clicked square is safe
            cells = [(x, y) for y in range(self.h) for x in range(self.w) if (x, y) != (sx, sy)]
        for x, y in self.rng.sample(cells, self.mines):
            self.mine[y][x] = True
        self.placed = True

    def reveal(self, x, y):
        """Uncover (x, y). Returns the list of squares opened, in flood order."""
        if self.over or self.flag[y][x] or self.open[y][x]:
            return []
        if not self.placed:
            self.place(x, y)
        if self.mine[y][x]:
            self.open[y][x] = True; self.over = True; self.boom = (x, y)
            return [(x, y)]
        opened, todo = [], [(x, y)]
        while todo:
            cx, cy = todo.pop(0)
            if self.open[cy][cx] or self.flag[cy][cx]:
                continue
            self.open[cy][cx] = True; opened.append((cx, cy))
            if self.count(cx, cy) == 0:
                todo += [n for n in self.nbrs(cx, cy) if not self.open[n[1]][n[0]]]
        self.check_win()
        return opened

    def chord(self, x, y):
        """On an open number with that many flags around it, open the other neighbours."""
        if not self.open[y][x] or self.over:
            return []
        n = self.count(x, y)
        if n == 0 or sum(self.flag[ny][nx] for nx, ny in self.nbrs(x, y)) != n:
            return []
        out = []
        for nx, ny in self.nbrs(x, y):
            out += self.reveal(nx, ny)
        return out

    def toggle_flag(self, x, y):
        if not self.open[y][x] and not self.over:
            self.flag[y][x] = not self.flag[y][x]

    def flags(self):
        return sum(map(sum, self.flag))

    def check_win(self):
        if all(self.open[y][x] or self.mine[y][x] for y in range(self.h) for x in range(self.w)):
            self.over = self.won = True
            for y in range(self.h):
                for x in range(self.w):
                    if self.mine[y][x]:
                        self.flag[y][x] = True


class SweepBoard(QtWidgets.QWidget):
    changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(380, 380); self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.size_name = "Easy"
        self.logic = SweepLogic(*SIZES["Easy"])
        self.popups = Popups(self)
        self.clock = QtCore.QElapsedTimer(); self.seconds = 0; self.carry = 0
        self.tick = QtCore.QTimer(self, interval=250, timeout=self._second)
        self.opened_at = {}                 # (x, y) → time it opened, for the ripple
        self.anim = QtCore.QTimer(self, interval=16, timeout=self._anim)
        self.t0 = QtCore.QElapsedTimer(); self.t0.start()
        self.hover = None
        self.paused = False

    def set_size(self, name):
        self.size_name = name
        self.restart()

    def restart(self):
        self.logic.new_game(*SIZES[self.size_name])
        self.seconds = 0; self.tick.stop(); self.opened_at = {}; self.paused = False
        self.changed.emit(); self.update()

    def _second(self):
        if not self.paused:
            self.seconds = self.clock.elapsed() // 1000 + self.carry
            self.changed.emit()

    def _anim(self):
        if self.t0.elapsed() - max(self.opened_at.values(), default=0) > 400:
            self.anim.stop()
        self.update()

    def metrics(self):
        L = self.logic
        s = int(min((self.width() - 8) / L.w, (self.height() - 8) / L.h))
        return s, (self.width() - s * L.w) // 2, (self.height() - s * L.h) // 2

    def cell_at(self, pos):
        s, ox, oy = self.metrics()
        x, y = int((pos.x() - ox) // s), int((pos.y() - oy) // s)
        return (x, y) if 0 <= x < self.logic.w and 0 <= y < self.logic.h else None

    def mouseMoveEvent(self, e):
        c = self.cell_at(e.position())
        if c != self.hover:
            self.hover = c; self.update()

    def leaveEvent(self, _e):
        self.hover = None; self.update()

    def mousePressEvent(self, e):
        L = self.logic
        c = self.cell_at(e.position())
        if c is None or L.over:
            return
        if self.paused:
            self.resume()
        x, y = c
        right = e.button() == Qt.MouseButton.RightButton or bool(e.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if right:
            L.toggle_flag(x, y)
        elif L.open[y][x]:
            self.opened(L.chord(x, y))
        else:
            if not L.placed:
                self.carry = 0; self.clock.start(); self.tick.start()
            self.opened(L.reveal(x, y))
        self.changed.emit(); self.update()

    def opened(self, cells):
        now = self.t0.elapsed()
        if cells:
            ox, oy = cells[0]
            for x, y in cells:   # a ripple outwards from where you clicked
                self.opened_at[(x, y)] = now + 12 * max(abs(x - ox), abs(y - oy))
            self.anim.start()
        L = self.logic
        if L.over:
            self.tick.stop()
            s, bx, by = self.metrics()
            if L.won:
                secs = max(1, self.clock.elapsed() // 1000 + self.carry)
                self.seconds = secs
                key = f"sweep-{self.size_name.lower()}"
                prev = best(key)
                if not prev or secs < prev:   # lower is better: stored as the time itself
                    sc = load_scores(); sc[key] = secs
                    try:
                        DATA.mkdir(parents=True, exist_ok=True); SCORES.write_text(json.dumps(sc))
                    except OSError:
                        pass
                    self.popups.add("New best time!", bx + s * L.w / 2, by + s * L.h / 2 - 30, ORANGE, 26)
            else:
                self.opened_at = {}

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_R:
            self.restart()
        elif e.key() in (Qt.Key.Key_P, Qt.Key.Key_Escape):
            self.pause() if not self.paused else self.resume()
        else:
            super().keyPressEvent(e)

    def pause(self):
        if self.logic.placed and not self.logic.over and not self.paused:
            self.carry = self.seconds; self.paused = True; self.update()

    def resume(self):
        if self.paused:
            self.paused = False; self.clock.restart(); self.update()

    def paintEvent(self, _e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        L = self.logic
        s, ox, oy = self.metrics()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(GRID))
        p.drawRoundedRect(QtCore.QRectF(ox - 4, oy - 4, s * L.w + 8, s * L.h + 8), 8, 8)
        if self.paused:
            overlay(p, QtCore.QRect(ox, oy, s * L.w, s * L.h), "Paused", "Click or P to carry on")
            return
        now = self.t0.elapsed()
        f = p.font(); f.setPixelSize(int(s * .58)); f.setBold(True); p.setFont(f)
        for y in range(L.h):
            for x in range(L.w):
                r = QtCore.QRectF(ox + x * s + 1, oy + y * s + 1, s - 2, s - 2)
                if L.open[y][x]:
                    k = ease_out((now - self.opened_at.get((x, y), -1000)) / 180)
                    if k <= 0:   # not yet reached by the ripple: still covered
                        self._cover(p, r, x, y)
                        continue
                    p.setPen(Qt.PenStyle.NoPen)
                    if L.mine[y][x]:
                        p.setBrush(QtGui.QColor("#5A2A2A" if (x, y) == L.boom else BG)); p.drawRoundedRect(r, 3, 3)
                        self._mine(p, r)
                        continue
                    p.setBrush(QtGui.QColor(BG)); p.drawRoundedRect(r, 3, 3)
                    n = L.count(x, y)
                    if n:
                        c = QtGui.QColor(NUM_COLORS[n]); c.setAlphaF(k); p.setPen(c)
                        p.drawText(r, Qt.AlignmentFlag.AlignCenter, str(n))
                else:
                    self._cover(p, r, x, y)
                    if L.over and not L.won and L.mine[y][x] and not L.flag[y][x]:
                        self._mine(p, r)
                    elif L.over and not L.won and L.flag[y][x] and not L.mine[y][x]:   # wrong flag
                        p.setPen(QtGui.QPen(QtGui.QColor("#FF5C5C"), 2))
                        p.drawLine(r.topLeft() + QtCore.QPointF(5, 5), r.bottomRight() - QtCore.QPointF(5, 5))
        self.popups.paint(p)
        if L.over:
            rect = QtCore.QRect(ox, oy, s * L.w, s * L.h)
            if L.won:
                overlay(p, rect, f"Cleared in {self.seconds} s", "R to play again")
            else:
                p.fillRect(rect, QtGui.QColor(30, 31, 34, 80))
                f2 = p.font(); f2.setPixelSize(22); p.setFont(f2); p.setPen(QtGui.QColor("#FFFFFF"))
                p.drawText(rect.adjusted(0, 0, 0, -rect.height() + 40), Qt.AlignmentFlag.AlignCenter, "Boom! R to try again")

    def _cover(self, p, r, x, y):
        L = self.logic
        hov = self.hover == (x, y) and not L.over
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor("#3E4148" if hov else PANEL))
        p.drawRoundedRect(r, 3, 3)
        p.setBrush(QtGui.QColor(255, 255, 255, 18)); p.drawRoundedRect(QtCore.QRectF(r.x(), r.y(), r.width(), r.height() * .4), 3, 3)
        if L.flag[y][x]:
            cx, cy, u = r.center().x(), r.center().y(), r.width() / 10
            p.setPen(QtGui.QPen(QtGui.QColor("#E2E3E5"), max(1.2, u * .6)))
            p.drawLine(QtCore.QPointF(cx - u, cy - 3 * u), QtCore.QPointF(cx - u, cy + 3 * u))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(ORANGE))
            p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(cx - u, cy - 3 * u), QtCore.QPointF(cx + 2.6 * u, cy - 1.6 * u),
                                           QtCore.QPointF(cx - u, cy - .2 * u)]))

    def _mine(self, p, r):
        c, u = r.center(), r.width() / 10
        p.setPen(QtGui.QPen(QtGui.QColor("#E2E3E5"), max(1.2, u * .5)))
        for dx, dy in ((1, 0), (0, 1), (.7, .7), (.7, -.7)):
            p.drawLine(c - QtCore.QPointF(dx * 3.2 * u, dy * 3.2 * u), c + QtCore.QPointF(dx * 3.2 * u, dy * 3.2 * u))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor("#1E1F22")); p.drawEllipse(c, 2.3 * u, 2.3 * u)
        p.setBrush(QtGui.QColor(255, 255, 255, 140)); p.drawEllipse(c - QtCore.QPointF(.8 * u, .8 * u), .7 * u, .7 * u)


class SweepGame(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.board = SweepBoard()
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(18, 18, 18, 18); lay.setSpacing(16)
        lay.addWidget(self.board, 1)
        sizes = QtWidgets.QWidget(); sizes.setStyleSheet("background: transparent;")
        sl = QtWidgets.QHBoxLayout(sizes); sl.setContentsMargins(0, 0, 0, 6); sl.setSpacing(4)
        self.size_btns = {}
        for name in SIZES:
            b = QtWidgets.QPushButton(name); b.setCheckable(True); b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet("QPushButton { padding: 4px 8px; font-size: 9pt; }"
                            f"QPushButton:checked {{ background: {CYAN}; color: #1E1F22; border-color: {CYAN}; font-weight: 600; }}")
            b.clicked.connect(lambda _=False, n=name: self.pick(n)); sl.addWidget(b); self.size_btns[name] = b
        side, self.vals = side_panel(
            "Sweep", ["Mines left", "Time", "Best time"],
            "Click to uncover · right-click to flag.\nClick a finished number to open around it.\nYour first click is always safe.\nR  new game · P  pause", extra=sizes)
        lay.addLayout(side)
        self.board.changed.connect(self.refresh)
        self.pick("Easy")

    def pick(self, name):
        for k, b in self.size_btns.items():
            b.setChecked(k == name)
        self.board.set_size(name); self.board.setFocus()

    def refresh(self):
        b = self.board; L = b.logic
        self.vals["Mines left"].setText(str(L.mines - L.flags()))
        self.vals["Time"].setText(f"{b.seconds} s")
        bt = best(f"sweep-{b.size_name.lower()}")
        self.vals["Best time"].setText(f"{bt} s" if bt else "–")

    def start(self):
        self.board.setFocus()

    def pause(self):
        self.board.pause()

