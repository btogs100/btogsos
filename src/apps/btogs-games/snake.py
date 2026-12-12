"""btogs Games: Snake.

Steer with the arrow keys or WASD. Eat to grow; every few bites the snake speeds up. Don't
hit the walls or yourself. Golden food is worth more but doesn't stay long.
"""
from __future__ import annotations

import math
import random
from collections import deque

from PyQt6 import QtCore, QtGui, QtWidgets

from common import BG, CYAN, GRID, ORANGE, Popups, best, ease_out, overlay, save_best, side_panel

Qt = QtCore.Qt
W, H = 20, 16
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}


class SnakeLogic:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.new_game()

    def new_game(self):
        cx, cy = W // 2, H // 2
        self.body = deque([(cx - 2, cy), (cx - 1, cy), (cx, cy)])   # tail … head
        self.dir, self.queue = "right", deque()
        self.score, self.eaten, self.over = 0, 0, False
        self.golden, self.golden_left = None, 0
        self.food = self.free_cell()

    def free_cell(self):
        taken = set(self.body) | ({self.golden} if getattr(self, "golden", None) else set())
        free = [(x, y) for y in range(H) for x in range(W) if (x, y) not in taken and (x, y) != getattr(self, "food", None)]
        return self.rng.choice(free) if free else None

    def turn(self, d):
        last = self.queue[-1] if self.queue else self.dir
        if d != last and d != OPPOSITE[last] and len(self.queue) < 3:   # buffer quick turns, no reversing
            self.queue.append(d)

    def interval(self):
        return max(55, 135 - 6 * (self.eaten // 4))

    def step(self):
        """Advance one square. Returns 'ate', 'gold', 'dead' or None."""
        if self.over:
            return None
        if self.queue:
            self.dir = self.queue.popleft()
        dx, dy = DIRS[self.dir]
        hx, hy = self.body[-1]
        nh = (hx + dx, hy + dy)
        tail = self.body[0]
        grows = nh == self.food or nh == self.golden
        if not (0 <= nh[0] < W and 0 <= nh[1] < H) or (nh in self.body and not (nh == tail and not grows)):
            self.over = True
            return "dead"
        self.body.append(nh)
        result = None
        if nh == self.food:
            self.eaten += 1; self.score += 10
            self.food = self.free_cell(); result = "ate"
            if self.golden is None and self.eaten % 5 == 0:
                self.golden, self.golden_left = self.free_cell(), 40
        elif nh == self.golden:
            self.score += 50; self.golden = None; result = "gold"
        else:
            self.body.popleft()
        if self.golden is not None:
            self.golden_left -= 1
            if self.golden_left <= 0:
                self.golden = None
        if self.food is None:      # filled the board
            self.over = True
        return result


class SnakeBoard(QtWidgets.QWidget):
    changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(420, 340)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.logic = SnakeLogic()
        self.best = best("snake")
        self.popups = Popups(self)
        self.started, self.paused = False, False
        self.step_timer = QtCore.QTimer(self, timeout=self.advance)
        self.frame = QtCore.QTimer(self, interval=16, timeout=self.update)
        self.since = QtCore.QElapsedTimer(); self.since.start()
        self.prev = list(self.logic.body)
        self.frame.start()

    def metrics(self):
        s = int(min((self.width() - 8) / W, (self.height() - 8) / H))
        return s, (self.width() - s * W) // 2, (self.height() - s * H) // 2

    def advance(self):
        L = self.logic
        self.prev = list(L.body)
        res = L.step()
        self.since.restart()
        s, ox, oy = self.metrics()
        hx, hy = L.body[-1]
        if res in ("ate", "gold"):
            self.popups.add("+50" if res == "gold" else "+10", ox + hx * s + s / 2, oy + hy * s, "#FFC24B" if res == "gold" else "#FFFFFF", 16)
            self.step_timer.setInterval(L.interval())
        if res == "dead" or L.over:
            self.step_timer.stop()
            self.best = save_best("snake", L.score)
        self.changed.emit()

    def keyPressEvent(self, e):
        k = e.key(); L = self.logic
        keys = {Qt.Key.Key_Up: "up", Qt.Key.Key_W: "up", Qt.Key.Key_Down: "down", Qt.Key.Key_S: "down",
                Qt.Key.Key_Left: "left", Qt.Key.Key_A: "left", Qt.Key.Key_Right: "right", Qt.Key.Key_D: "right"}
        if k == Qt.Key.Key_R:
            L.new_game(); self.prev = list(L.body); self.started = self.paused = False
            self.step_timer.stop(); self.changed.emit(); return
        if L.over:
            return
        if k in (Qt.Key.Key_P, Qt.Key.Key_Escape, Qt.Key.Key_Space) and self.started:
            self.paused = not self.paused
            self.step_timer.stop() if self.paused else self.step_timer.start(L.interval())
            return
        if k in keys:
            L.turn(keys[k])
            if not self.started or self.paused:
                self.started, self.paused = True, False
                self.step_timer.start(L.interval())
        else:
            super().keyPressEvent(e)

    def pause(self):
        if self.started and not self.logic.over:
            self.paused = True; self.step_timer.stop()

    def paintEvent(self, _e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        L = self.logic
        s, ox, oy = self.metrics()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(GRID))
        p.drawRoundedRect(QtCore.QRectF(ox - 4, oy - 4, s * W + 8, s * H + 8), 8, 8)
        p.setBrush(QtGui.QColor(BG))
        for y in range(H):              # a soft checkerboard
            for x in range(W):
                if (x + y) % 2 == 0:
                    p.drawRect(QtCore.QRectF(ox + x * s, oy + y * s, s, s))
        t = min(1.0, self.since.elapsed() / max(1, self.step_timer.interval())) if self.started and not self.paused and not L.over else 1.0
        # food (pulsing) and golden food (shrinking as it runs out)
        pulse = 1 + .08 * math.sin(self.since.elapsed() / 120)
        if L.food:
            fx, fy = L.food
            self._dot(p, ox + (fx + .5) * s, oy + (fy + .5) * s, s * .34 * pulse, "#FF5C5C")
        if L.golden:
            gx, gy = L.golden
            self._dot(p, ox + (gx + .5) * s, oy + (gy + .5) * s, s * .38 * max(.45, L.golden_left / 40), "#FFC24B")
        # the snake: each segment glides from where it was to where it is
        body = list(L.body)
        prev = self.prev if len(self.prev) else body
        n = len(body)
        pts = []
        for i, (x, y) in enumerate(body):
            j = i - (n - len(prev))
            px, py = prev[j] if 0 <= j < len(prev) else (x, y)
            k = ease_out(t) if (px, py) != (x, y) else 1
            pts.append(QtCore.QPointF(ox + (px + (x - px) * k + .5) * s, oy + (py + (y - py) * k + .5) * s))
        if pts:
            path = QtGui.QPainterPath(pts[0])
            for q in pts[1:]:
                path.lineTo(q)
            for width, color in ((s * .82, "#0F6E7A"), (s * .66, CYAN)):
                pen = QtGui.QPen(QtGui.QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
                p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
            head = pts[-1]
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(ORANGE if L.over else CYAN))
            p.drawEllipse(head, s * .42, s * .42)
            dx, dy = DIRS[L.dir]
            for side in (-1, 1):   # eyes
                ex, ey = head.x() + dx * s * .14 - dy * side * s * .16, head.y() + dy * s * .14 + dx * side * s * .16
                p.setBrush(QtGui.QColor("#FFFFFF")); p.drawEllipse(QtCore.QPointF(ex, ey), s * .1, s * .1)
                p.setBrush(QtGui.QColor("#1E1F22")); p.drawEllipse(QtCore.QPointF(ex + dx * s * .03, ey + dy * s * .03), s * .05, s * .05)
        self.popups.paint(p)
        rect = QtCore.QRect(ox, oy, s * W, s * H)
        if L.over:
            overlay(p, rect, "Game over" if L.food else "You filled the board!", f"{L.score:,} points · R to play again")
        elif not self.started:
            overlay(p, rect, "Snake", "Press an arrow key to start")
        elif self.paused:
            overlay(p, rect, "Paused", "An arrow key or P to carry on")

    def _dot(self, p, x, y, r, color):
        g = QtGui.QRadialGradient(QtCore.QPointF(x - r * .3, y - r * .3), r * 1.4)
        c = QtGui.QColor(color); g.setColorAt(0, c.lighter(140)); g.setColorAt(1, c.darker(120))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QBrush(g)); p.drawEllipse(QtCore.QPointF(x, y), r, r)


class SnakeGame(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.board = SnakeBoard()
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(18, 18, 18, 18); lay.setSpacing(16)
        lay.addWidget(self.board, 1)
        side, self.vals = side_panel(
            "Snake", ["Score", "Best", "Length"],
            "← → ↑ ↓ or WASD to steer.\nGolden food: +50, but it fades.\nIt speeds up as you grow.\nP / Space  pause · R  new game")
        lay.addLayout(side)
        self.board.changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        L = self.board.logic
        self.vals["Score"].setText(f"{L.score:,}")
        self.vals["Best"].setText(f"{max(self.board.best, L.score):,}")
        self.vals["Length"].setText(str(len(L.body)))

    def start(self):
        self.board.setFocus()

    def pause(self):
        self.board.pause()
