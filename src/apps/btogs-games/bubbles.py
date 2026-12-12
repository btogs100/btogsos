"""btogs Games: Bubbles, a bubble shooter.

Aim with the mouse (or ← →) and click (or Space) to fire. Join three or more of one colour to
pop them; anything left hanging falls too. Every few shots that pop nothing, a new row comes
down; if the bubbles reach the line, the game is over. Clear the board for a bonus.
Right-click or Tab swaps the current bubble with the next one.
"""
from __future__ import annotations

import math
import random

from PyQt6 import QtCore, QtGui, QtWidgets

from common import GRID, LINE, MUTED, Popups, best, overlay, save_best, side_panel

Qt = QtCore.Qt
COLS, ROWS = 11, 14            # grid size; bubbles reaching row ROWS-1 end the game
START_ROWS = 6
COLORS = ["#2EC4D6", "#FFC24B", "#B07CFF", "#5BD68A", "#FF5C5C", "#FF7A1A"]
MISSES_PER_ROW = 6
SQ3 = math.sqrt(3)


class BubbleLogic:
    """Rules in grid units where a bubble's radius is 1 (testable without drawing)."""

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.W = 2 * COLS + 1                  # field width
        self.H = ROWS * SQ3 + 3                # field height (shooter sits at the bottom)
        self.shooter = (self.W / 2, self.H - 1.2)
        self.new_game()

    # ── board ──
    def new_game(self):
        self.shift = 0
        self.grid = [[None] * COLS for _ in range(ROWS)]
        self.ncolors = 4
        for r in range(START_ROWS):
            self.grid[r] = [self.rng.choice(COLORS[:self.ncolors]) for _ in range(COLS)]
        self.score, self.misses, self.level, self.over = 0, 0, 1, False
        self.current, self.next = self.pick(), self.pick()
        self.flying = None                      # [x, y, dx, dy, colour]
        self.falling = []                       # popped/dropped bubbles, for the animation

    def offset(self, row):
        return (row + self.shift) % 2

    def center(self, row, col):
        return 1 + 2 * col + self.offset(row), 1 + row * SQ3

    def neighbours(self, row, col):
        o = self.offset(row)
        cand = [(row, col - 1), (row, col + 1)]
        for dr in (-1, 1):
            cand += [(row + dr, col - 1 + o), (row + dr, col + o)]
        return [(r, c) for r, c in cand if 0 <= r < ROWS and 0 <= c < COLS and self.center(r, c)[0] <= self.W - 1 + 1e-6]

    def colours_left(self):
        return sorted({c for row in self.grid for c in row if c})

    def pick(self):
        left = self.colours_left() if hasattr(self, "grid") else []
        return self.rng.choice(left or COLORS[:self.ncolors])

    # ── shooting ──
    def fire(self, angle_deg):
        """Fire at angle_deg (90 = straight up)."""
        if self.flying or self.over:
            return False
        a = math.radians(min(170, max(10, angle_deg)))
        x, y = self.shooter
        self.flying = [x, y, math.cos(a), -math.sin(a), self.current]
        self.current, self.next = self.next, self.pick()
        return True

    def swap(self):
        if not self.flying and not self.over:
            self.current, self.next = self.next, self.current

    def step(self, dist=0.35):
        """Move the flying bubble a little. Returns the result of landing, or None."""
        if not self.flying:
            return None
        f = self.flying
        f[0] += f[2] * dist; f[1] += f[3] * dist
        if f[0] < 1:
            f[0] = 2 - f[0]; f[2] = abs(f[2])
        elif f[0] > self.W - 1:
            f[0] = 2 * (self.W - 1) - f[0]; f[2] = -abs(f[2])
        hit = f[1] <= 1
        if not hit:
            for r in range(ROWS):
                for c in range(COLS):
                    if self.grid[r][c]:
                        cx, cy = self.center(r, c)
                        if (cx - f[0]) ** 2 + (cy - f[1]) ** 2 < (2 * 0.88) ** 2:
                            hit = True; break
                if hit:
                    break
        return self.land() if hit else None

    def land(self):
        x, y, _, _, colour = self.flying
        self.flying = None
        # nearest free cell to where the bubble stopped
        best_cell, best_d = None, 1e9
        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] is None and self.center(r, c)[0] <= self.W - 1 + 1e-6:
                    cx, cy = self.center(r, c)
                    d = (cx - x) ** 2 + (cy - y) ** 2
                    if d < best_d and (r == 0 or any(self.grid[nr][nc] for nr, nc in self.neighbours(r, c))):
                        best_cell, best_d = (r, c), d
        if best_cell is None:
            self.over = True
            return {"popped": 0, "dropped": 0}
        r, c = best_cell
        self.grid[r][c] = colour
        group = self.cluster(r, c)
        popped = dropped = 0
        if len(group) >= 3:
            for gr, gc in group:
                self.falling.append((*self.center(gr, gc), self.grid[gr][gc]))
                self.grid[gr][gc] = None
            popped = len(group)
            for fr, fc in self.floating():
                self.falling.append((*self.center(fr, fc), self.grid[fr][fc]))
                self.grid[fr][fc] = None
                dropped += 1
            self.score += 10 * popped + 20 * dropped + (10 * (popped - 3) ** 2 if popped > 3 else 0)
        else:
            self.misses += 1
            if self.misses >= MISSES_PER_ROW:
                self.misses = 0
                self.add_row()
        if not self.colours_left():      # cleared the board
            self.score += 500 * self.level
            self.level += 1
            self.ncolors = min(len(COLORS), 4 + self.level // 2)
            for _ in range(START_ROWS):
                self.add_row()
        if any(self.grid[ROWS - 1][c] for c in range(COLS)):
            self.over = True
        # the next bubbles only use colours still on the board
        left = self.colours_left()
        if left:
            if self.current not in left:
                self.current = self.rng.choice(left)
            if self.next not in left:
                self.next = self.rng.choice(left)
        return {"popped": popped, "dropped": dropped}

    def add_row(self):
        self.shift ^= 1
        self.grid = [[self.rng.choice(COLORS[:self.ncolors]) for _ in range(COLS)]] + self.grid[:-1]
        for c in range(COLS):   # the last slot of an offset row is off the edge
            if self.center(0, c)[0] > self.W - 1 + 1e-6:
                self.grid[0][c] = None
        if any(self.grid[ROWS - 1][c] for c in range(COLS)):
            self.over = True

    def cluster(self, r, c):
        colour, seen, todo = self.grid[r][c], {(r, c)}, [(r, c)]
        while todo:
            cr, cc = todo.pop()
            for n in self.neighbours(cr, cc):
                if n not in seen and self.grid[n[0]][n[1]] == colour:
                    seen.add(n); todo.append(n)
        return seen

    def floating(self):
        anchored = {(0, c) for c in range(COLS) if self.grid[0][c]}
        todo = list(anchored)
        while todo:
            cr, cc = todo.pop()
            for n in self.neighbours(cr, cc):
                if n not in anchored and self.grid[n[0]][n[1]]:
                    anchored.add(n); todo.append(n)
        return [(r, c) for r in range(ROWS) for c in range(COLS) if self.grid[r][c] and (r, c) not in anchored]

    def aim_path(self, angle_deg, length=26.0):
        """Where a shot at angle_deg would go (bouncing off the walls), for the aim guide."""
        a = math.radians(min(170, max(10, angle_deg)))
        x, y = self.shooter; dx, dy = math.cos(a), -math.sin(a)
        pts, travelled = [(x, y)], 0.0
        while travelled < length:
            x += dx * .25; y += dy * .25; travelled += .25
            if x < 1:
                x = 2 - x; dx = abs(dx); pts.append((1, y))
            elif x > self.W - 1:
                x = 2 * (self.W - 1) - x; dx = -abs(dx); pts.append((self.W - 1, y))
            if y <= 1 or any(self.grid[r][c] and (self.center(r, c)[0] - x) ** 2 + (self.center(r, c)[1] - y) ** 2 < 3.1
                             for r in range(ROWS) for c in range(COLS)):
                break
        pts.append((x, y))
        return pts


def bubble(p: QtGui.QPainter, x, y, r, colour, alpha=255):
    c = QtGui.QColor(colour); c.setAlpha(alpha)
    g = QtGui.QRadialGradient(QtCore.QPointF(x - r * .35, y - r * .4), r * 1.3)
    g.setColorAt(0, c.lighter(150)); g.setColorAt(.55, c); g.setColorAt(1, c.darker(125))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QBrush(g))
    p.drawEllipse(QtCore.QPointF(x, y), r * .94, r * .94)
    p.setBrush(QtGui.QColor(255, 255, 255, int(110 * alpha / 255)))
    p.drawEllipse(QtCore.QPointF(x - r * .32, y - r * .36), r * .22, r * .16)


class BubbleBoard(QtWidgets.QWidget):
    changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(360, 500)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.logic = BubbleLogic()
        self.best = best("bubbles")
        self.angle = 90.0
        self.paused = False
        self.timer = QtCore.QTimer(self, interval=16, timeout=self.tick)
        self.timer.start()
        self.anim = []   # falling bubbles: [x, y, vy, colour, alpha]
        self.popups = Popups(self)

    def metrics(self):
        L = self.logic
        u = min(self.width() / L.W, self.height() / L.H)
        return u, (self.width() - L.W * u) / 2, (self.height() - L.H * u) / 2

    def tick(self):
        L = self.logic
        if self.paused:
            return
        moved = False
        if L.flying:
            for _ in range(4):
                fx, fy = L.flying[0], L.flying[1]
                score0, level0 = L.score, L.level
                res = L.step()
                if res is not None:
                    u, ox, oy = self.metrics()
                    if L.score > score0:
                        self.popups.add(f"+{L.score - score0}", ox + fx * u, oy + fy * u, "#FFFFFF", 18)
                    if res.get("dropped", 0) >= 3:
                        self.popups.add("Avalanche!", ox + L.W * u / 2, oy + L.H * u * .45, "#FFC24B", 24)
                    if L.level > level0:
                        self.popups.add("Board cleared!", ox + L.W * u / 2, oy + L.H * u * .4, "#2EC4D6", 28)
                    if L.over:
                        self.best = save_best("bubbles", L.score)
                    self.changed.emit()
                    break
            moved = True
        if L.falling:
            self.anim += [[x, y, -0.15, c, 255] for x, y, c in L.falling]
            L.falling = []
        if self.anim:
            for a in self.anim:
                a[2] += 0.045; a[1] += a[2]; a[4] = max(0, a[4] - 6)
            self.anim = [a for a in self.anim if a[4] > 0 and a[1] < L.H + 2]
            moved = True
        if moved:
            self.update()

    def aim_at(self, pos):
        u, ox, oy = self.metrics()
        sx, sy = self.logic.shooter
        dx, dy = (pos.x() - ox) / u - sx, sy - (pos.y() - oy) / u
        if dy > 0.2:
            self.angle = min(170, max(10, math.degrees(math.atan2(dy, dx))))
            self.update()

    def mouseMoveEvent(self, e):
        if not self.paused:
            self.aim_at(e.position())

    def mousePressEvent(self, e):
        if self.paused or self.logic.over:
            return
        if e.button() == Qt.MouseButton.RightButton:
            self.logic.swap(); self.changed.emit(); self.update(); return
        self.aim_at(e.position())
        if self.logic.fire(self.angle):
            self.changed.emit()

    def keyPressEvent(self, e):
        k, L = e.key(), self.logic
        if k == Qt.Key.Key_R:
            L.new_game(); self.anim = []; self.paused = False; self.changed.emit(); self.update(); return
        if k in (Qt.Key.Key_P, Qt.Key.Key_Escape) and not L.over:
            self.paused = not self.paused; self.update(); return
        if self.paused or L.over:
            return
        if k == Qt.Key.Key_Left:
            self.angle = min(170, self.angle + 3); self.update()
        elif k == Qt.Key.Key_Right:
            self.angle = max(10, self.angle - 3); self.update()
        elif k in (Qt.Key.Key_Space, Qt.Key.Key_Up):
            if L.fire(self.angle):
                self.changed.emit()
        elif k == Qt.Key.Key_Tab:
            L.swap(); self.changed.emit(); self.update()
        else:
            super().keyPressEvent(e)

    def focusNextPrevChild(self, _next):   # keep Tab for swapping
        return False

    def paintEvent(self, _e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        L = self.logic
        u, ox, oy = self.metrics()
        X = lambda x: ox + x * u
        Y = lambda y: oy + y * u
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(GRID))
        p.drawRoundedRect(QtCore.QRectF(ox, oy, L.W * u, L.H * u), 8, 8)
        # the line bubbles must not reach
        ly = Y(1 + (ROWS - 1) * SQ3 - 1)
        p.setPen(QtGui.QPen(QtGui.QColor(LINE), 1.5, Qt.PenStyle.DashLine))
        p.drawLine(QtCore.QPointF(X(0.4), ly), QtCore.QPointF(X(L.W - .4), ly))
        for r in range(ROWS):
            for c in range(COLS):
                if L.grid[r][c]:
                    cx, cy = L.center(r, c)
                    bubble(p, X(cx), Y(cy), u, L.grid[r][c])
        for x, y, _, colour, alpha in self.anim:
            bubble(p, X(x), Y(y), u, colour, alpha)
        if not L.over and not L.flying and not self.paused:   # aim guide
            pts = L.aim_path(self.angle)
            pen = QtGui.QPen(QtGui.QColor(255, 255, 255, 90), max(1.5, u * .14), Qt.PenStyle.DotLine)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
            p.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(X(x), Y(y)) for x, y in pts]))
        if L.flying:
            bubble(p, X(L.flying[0]), Y(L.flying[1]), u, L.flying[4])
        sx, sy = L.shooter
        bubble(p, X(sx), Y(sy), u, L.current)
        bubble(p, X(sx - 3.2), Y(sy + .25), u * .7, L.next)       # next, smaller, to the left
        p.setPen(QtGui.QColor(MUTED)); f = p.font(); f.setPointSize(8); p.setFont(f)
        p.drawText(QtCore.QRectF(X(sx - 4.4), Y(sy - 2.0), u * 2.4, u), Qt.AlignmentFlag.AlignCenter, "next")
        self.popups.paint(p)
        rect = QtCore.QRect(int(ox), int(oy), int(L.W * u), int(L.H * u))
        if L.over:
            overlay(p, rect, "Game over", "R for a new game")
        elif self.paused:
            overlay(p, rect, "Paused", "P to carry on")

    def focusOutEvent(self, e):
        if not self.logic.over:
            self.paused = True; self.update()
        super().focusOutEvent(e)


class BubblesGame(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.board = BubbleBoard()
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(18, 18, 18, 18); lay.setSpacing(16)
        lay.addWidget(self.board, 1)
        side, self.vals = side_panel(
            "Bubbles", ["Score", "Best", "Level", "New row in"],
            "Aim with the mouse, click to fire.\n← →  aim · Space  fire\nRight-click / Tab  swap\nP  pause · R  new game")
        lay.addLayout(side)
        self.board.changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        L = self.board.logic
        self.vals["Score"].setText(f"{L.score:,}")
        self.vals["Best"].setText(f"{max(self.board.best, L.score):,}")
        self.vals["Level"].setText(str(L.level))
        n = MISSES_PER_ROW - L.misses
        self.vals["New row in"].setText(f"{n} shot{'s' if n != 1 else ''}")

    def start(self):
        self.board.setFocus()
        if self.board.paused and not self.board.logic.over:
            self.board.paused = False; self.board.update()

    def pause(self):
        if not self.board.logic.over:
            self.board.paused = True; self.board.update()
