"""btogs Games: Merge, a sliding number puzzle.

Slide every tile with the arrow keys (or WASD, or a mouse swipe). Two tiles with the same
number merge into one with double the value. Make a 2048 tile, then keep going as long as
there's a move. U undoes your last move (once).
"""
from __future__ import annotations

import random

from PyQt6 import QtCore, QtGui, QtWidgets

from common import GRID, Popups, best, ease_out, overlay, save_best, side_panel

Qt = QtCore.Qt
N = 4
SLIDE_MS, POP_MS = 110, 160

COLORS = {   # value → (tile, text)
    2: ("#3A3C42", "#E2E3E5"), 4: ("#45474E", "#E2E3E5"), 8: ("#2EC4D6", "#1E1F22"), 16: ("#21A6B8", "#1E1F22"),
    32: ("#4C8DFF", "#FFFFFF"), 64: ("#3B6FE0", "#FFFFFF"), 128: ("#B07CFF", "#1E1F22"), 256: ("#9560F0", "#FFFFFF"),
    512: ("#5BD68A", "#1E1F22"), 1024: ("#FFC24B", "#1E1F22"), 2048: ("#FF7A1A", "#1E1F22"),
}
BIG = ("#FF5C5C", "#FFFFFF")


class MergeLogic:
    """Rules without drawing. Tiles have ids so the board can animate them."""

    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.new_game()

    def new_game(self):
        self.next_id = 0
        self.tiles = {}          # id → [value, row, col]
        self.score, self.over, self.won, self.undo = 0, False, False, None
        self.spawn(); self.spawn()

    def grid(self):
        g = [[None] * N for _ in range(N)]
        for tid, (_v, r, c) in self.tiles.items():
            g[r][c] = tid
        return g

    def spawn(self):
        g = self.grid()
        empty = [(r, c) for r in range(N) for c in range(N) if g[r][c] is None]
        if not empty:
            return None
        r, c = self.rng.choice(empty)
        self.tiles[self.next_id] = [4 if self.rng.random() < .1 else 2, r, c]
        self.next_id += 1
        return self.next_id - 1

    def can_move(self):
        g = self.grid()
        for r in range(N):
            for c in range(N):
                if g[r][c] is None:
                    return True
                v = self.tiles[g[r][c]][0]
                for dr, dc in ((0, 1), (1, 0)):
                    rr, cc = r + dr, c + dc
                    if rr < N and cc < N and g[rr][cc] is not None and self.tiles[g[rr][cc]][0] == v:
                        return True
        return False

    def move(self, d: str):
        """d in 'left right up down'. Returns (moves, merges, new_id, gained) or None if nothing moved.
        moves: {id: (from_r, from_c, to_r, to_c)}; merges: [(kept_id, eaten_id, new_value)]."""
        if self.over:
            return None
        before = ({k: list(v) for k, v in self.tiles.items()}, self.score, self.next_id, self.won)
        g = self.grid()
        lines = []
        for i in range(N):
            if d == "left":
                lines.append([(i, c) for c in range(N)])
            elif d == "right":
                lines.append([(i, c) for c in reversed(range(N))])
            elif d == "up":
                lines.append([(r, i) for r in range(N)])
            else:
                lines.append([(r, i) for r in reversed(range(N))])
        moves, merges, gained = {}, [], 0
        for line in lines:
            ids = [g[r][c] for r, c in line if g[r][c] is not None]
            out, k = [], 0
            while k < len(ids):
                if k + 1 < len(ids) and self.tiles[ids[k]][0] == self.tiles[ids[k + 1]][0]:
                    out.append((ids[k], ids[k + 1])); k += 2
                else:
                    out.append((ids[k], None)); k += 1
            for slot, (a, b) in enumerate(out):
                tr, tc = line[slot]
                for tid in (a, b):
                    if tid is None:
                        continue
                    _v, fr, fc = self.tiles[tid]
                    if (fr, fc) != (tr, tc):
                        moves[tid] = (fr, fc, tr, tc)
                    self.tiles[tid][1:] = [tr, tc]
                if b is not None:
                    nv = self.tiles[a][0] * 2
                    merges.append((a, b, nv)); gained += nv
        if not moves and not merges:
            return None
        for a, b, nv in merges:
            self.tiles[a][0] = nv
            del self.tiles[b]
            if nv == 2048:
                self.won = True
        self.score += gained
        new_id = self.spawn()
        self.undo = before
        if not self.can_move():
            self.over = True
        return moves, merges, new_id, gained

    def take_back(self):
        if self.undo is None:
            return False
        tiles, self.score, self.next_id, self.won = self.undo
        self.tiles = tiles
        self.undo, self.over = None, False
        return True


class MergeBoard(QtWidgets.QWidget):
    changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(360, 360)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.logic = MergeLogic()
        self.best = best("merge")
        self.popups = Popups(self)
        self.anim = QtCore.QElapsedTimer()
        self.moves, self.merged, self.fresh = {}, set(), set()
        self.ticker = QtCore.QTimer(self, interval=16, timeout=self._tick)
        self.fresh = set(self.logic.tiles)   # the first two tiles pop in
        self.anim.start(); self.ticker.start()
        self.press = None
        self.celebrated = False

    def metrics(self):
        s = min(self.width(), self.height()) - 16
        gap = s * .03
        cell = (s - gap * (N + 1)) / N
        ox, oy = (self.width() - s) / 2, (self.height() - s) / 2
        return s, gap, cell, ox, oy

    def cell_rect(self, r, c, scale=1.0):
        s, gap, cell, ox, oy = self.metrics()
        x, y = ox + gap + c * (cell + gap), oy + gap + r * (cell + gap)
        d = cell * (1 - scale) / 2
        return QtCore.QRectF(x + d, y + d, cell * scale, cell * scale)

    def _tick(self):
        if self.anim.elapsed() > SLIDE_MS + POP_MS + 20:
            self.ticker.stop(); self.moves, self.merged, self.fresh, self.eaten = {}, set(), set(), {}
        self.update()

    def do(self, d):
        L = self.logic
        res = L.move(d)
        if not res:
            return
        moves, merges, new_id, gained = res
        self.moves, self.merged = moves, {a for a, _b, _v in merges}
        self.eaten = {b: (moves.get(b), nv // 2) for _a, b, nv in merges}   # slide into their partner, then vanish
        self.fresh = {new_id} if new_id is not None else set()
        self.anim.restart(); self.ticker.start()
        if gained:
            r = self.cell_rect(*L.tiles[merges[0][0]][1:])
            self.popups.add(f"+{gained}", r.center().x(), r.top(), "#FFC24B", 18)
        if L.won and not self.celebrated:
            self.celebrated = True
            s, _g, _c, ox, oy = self.metrics()
            self.popups.add("2048!", ox + s / 2, oy + s / 2, "#FF7A1A", 40)
        if L.over:
            self.best = save_best("merge", L.score)
        self.changed.emit()

    def keyPressEvent(self, e):
        k = e.key()
        keys = {Qt.Key.Key_Left: "left", Qt.Key.Key_A: "left", Qt.Key.Key_Right: "right", Qt.Key.Key_D: "right",
                Qt.Key.Key_Up: "up", Qt.Key.Key_W: "up", Qt.Key.Key_Down: "down", Qt.Key.Key_S: "down"}
        if k in keys:
            self.do(keys[k])
        elif k == Qt.Key.Key_R:
            self.logic.new_game(); self.celebrated = False
            self.fresh = set(self.logic.tiles); self.moves = {}; self.anim.restart(); self.ticker.start()
            self.changed.emit()
        elif k == Qt.Key.Key_U:
            if self.logic.take_back():
                self.moves, self.fresh = {}, set(); self.changed.emit(); self.update()
        else:
            super().keyPressEvent(e)

    # mouse swipe
    def mousePressEvent(self, e):
        self.press = e.position()

    def mouseReleaseEvent(self, e):
        if self.press is None:
            return
        d = e.position() - self.press; self.press = None
        if max(abs(d.x()), abs(d.y())) < 24:
            return
        self.do(("right" if d.x() > 0 else "left") if abs(d.x()) > abs(d.y()) else ("down" if d.y() > 0 else "up"))

    def paintEvent(self, _e):
        p = QtGui.QPainter(self); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        L = self.logic
        s, gap, cell, ox, oy = self.metrics()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QtGui.QColor(GRID))
        p.drawRoundedRect(QtCore.QRectF(ox, oy, s, s), 10, 10)
        for r in range(N):
            for c in range(N):
                p.setBrush(QtGui.QColor("#1E1F22")); p.drawRoundedRect(self.cell_rect(r, c), 7, 7)
        t = self.anim.elapsed()
        slide = ease_out(t / SLIDE_MS)
        pop = min(1.0, max(0.0, (t - SLIDE_MS) / POP_MS))

        def draw(value, rect, alpha=255):
            bg, fg = COLORS.get(value, BIG)
            c = QtGui.QColor(bg); c.setAlpha(alpha)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawRoundedRect(rect, 7, 7)
            p.setBrush(QtGui.QColor(255, 255, 255, int(28 * alpha / 255)))
            p.drawRoundedRect(QtCore.QRectF(rect.x(), rect.y(), rect.width(), rect.height() * .45), 7, 7)
            f = p.font(); digits = len(str(value))
            f.setPixelSize(int(rect.height() * (.46 if digits <= 2 else .38 if digits == 3 else .30 if digits == 4 else .24)))
            f.setBold(True); p.setFont(f)
            tc = QtGui.QColor(fg); tc.setAlpha(alpha); p.setPen(tc)
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(value))

        def lerp_rect(m):
            fr, fc, tr, tc = m
            a, b = self.cell_rect(fr, fc), self.cell_rect(tr, tc)
            return QtCore.QRectF(a.x() + (b.x() - a.x()) * slide, a.y() + (b.y() - a.y()) * slide, a.width(), a.height())

        # tiles eaten by a merge slide in underneath, then vanish
        if t < SLIDE_MS:
            for m, v in getattr(self, "eaten", {}).values():
                if m:
                    draw(v, lerp_rect(m))
        for tid, (v, r, c) in L.tiles.items():
            if tid in self.fresh:
                if t < SLIDE_MS:
                    continue
                draw(v, self.cell_rect(r, c, .3 + .7 * ease_out(pop)))
            elif tid in self.moves and t < SLIDE_MS:
                shown = v // 2 if tid in self.merged else v
                draw(shown, lerp_rect(self.moves[tid]))
            elif tid in self.merged and t < SLIDE_MS + POP_MS:
                bump = 1 + .12 * (1 - abs(2 * pop - 1)) if t >= SLIDE_MS else 1
                draw(v if t >= SLIDE_MS else v // 2, self.cell_rect(r, c, bump))
            else:
                draw(v, self.cell_rect(r, c))
        self.popups.paint(p)
        if L.over:
            overlay(p, QtCore.QRect(int(ox), int(oy), int(s), int(s)), "No moves left",
                    "U to take back your last move · R for a new game")


class MergeGame(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.board = MergeBoard()
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(18, 18, 18, 18); lay.setSpacing(16)
        lay.addWidget(self.board, 1)
        side, self.vals = side_panel(
            "Merge", ["Score", "Best", "Biggest tile"],
            "← → ↑ ↓ or WASD, or swipe with the mouse.\nSame numbers merge.\nU  undo last move · R  new game")
        lay.addLayout(side)
        self.board.changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        L = self.board.logic
        self.vals["Score"].setText(f"{L.score:,}")
        self.vals["Best"].setText(f"{max(self.board.best, L.score):,}")
        self.vals["Biggest tile"].setText(f"{max((v for v, _r, _c in L.tiles.values()), default=0):,}")

    def start(self):
        self.board.setFocus()

    def pause(self):
        if self.board.logic.score:
            self.board.best = save_best("merge", self.board.logic.score)
