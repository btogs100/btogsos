"""btogs Games: shared colours, fonts and the best-score store."""
from __future__ import annotations

import json
import os
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

Qt = QtCore.Qt

BG, PANEL, CARD, GRID, LINE = "#1E1F22", "#2A2C30", "#303237", "#26282C", "#3A3C42"
TEXT, MUTED, ORANGE, CYAN = "#E2E3E5", "#9A9DA3", "#FF7A1A", "#2EC4D6"
PALETTE = ["#2EC4D6", "#FFC24B", "#B07CFF", "#5BD68A", "#FF5C5C", "#4C8DFF", "#FF7A1A"]

DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "btogs-games"
SCORES = DATA / "scores.json"
OLD_BLOCKS_BEST = DATA.parent / "btogs-blocks/best"   # from the old btogs Blocks app

STYLE = f"""
QWidget {{ background: {BG}; color: {TEXT}; font-size: 10.5pt; }}
#panel {{ background: {PANEL}; border-radius: 8px; }}
#panel QLabel {{ background: transparent; }}
#k {{ color: {MUTED}; font-size: 9pt; }}
#v {{ font-size: 16pt; font-weight: 600; }}
#title {{ color: {ORANGE}; font-size: 15pt; font-weight: 700; }}
#help {{ color: {MUTED}; font-size: 9pt; }}
QPushButton {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 5px; padding: 6px 14px; }}
QPushButton:hover {{ border-color: {CYAN}; }}
QPushButton:focus {{ border-color: {CYAN}; }}
QPushButton:disabled {{ color: {MUTED}; }}
QPushButton#primary {{ background: {ORANGE}; border-color: {ORANGE}; color: #1E1F22; font-weight: 600; }}
QPushButton#primary:hover {{ background: #FF8F3D; }}
QPushButton#danger {{ color: #FF8080; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QLineEdit {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 5px; padding: 6px 10px; }}
QLineEdit:focus {{ border-color: {CYAN}; }}
QProgressBar {{ background: {PANEL}; border: none; border-radius: 3px; max-height: 6px; }}
QProgressBar::chunk {{ background: {CYAN}; border-radius: 3px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {MUTED}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; height: 0; }}
QToolTip {{ background: {PANEL}; color: {TEXT}; border: 1px solid {LINE}; }}
"""


def load_scores() -> dict:
    try:
        s = json.loads(SCORES.read_text())
    except (OSError, ValueError):
        s = {}
    if "blocks" not in s:          # carry the best score over from btogs Blocks
        try:
            s["blocks"] = int(OLD_BLOCKS_BEST.read_text())
        except (OSError, ValueError):
            pass
    return s


def best(game: str) -> int:
    return int(load_scores().get(game, 0))


def save_best(game: str, score: int) -> int:
    s = load_scores()
    if score > int(s.get(game, 0)):
        s[game] = score
        try:
            DATA.mkdir(parents=True, exist_ok=True)
            SCORES.write_text(json.dumps(s))
        except OSError:
            pass
    return int(s.get(game, 0))


def side_panel(title: str, stats: list[str], help_text: str, extra: QtWidgets.QWidget | None = None):
    """The panel beside each game: title, a stats card (with an optional widget on top),
    and the controls. Returns (layout, {stat name: value label})."""
    side = QtWidgets.QVBoxLayout(); side.setSpacing(10)
    spacer = QtWidgets.QWidget(); spacer.setFixedSize(200, 0); side.addWidget(spacer)   # same width in every game
    t = QtWidgets.QLabel(title); t.setObjectName("title"); side.addWidget(t)
    panel = QtWidgets.QFrame(); panel.setObjectName("panel")
    pl = QtWidgets.QVBoxLayout(panel); pl.setContentsMargins(14, 12, 14, 12)
    if extra is not None:
        pl.addWidget(extra)
    vals = {}
    for name in stats:
        k = QtWidgets.QLabel(name.upper()); k.setObjectName("k")
        v = QtWidgets.QLabel("0"); v.setObjectName("v")
        pl.addWidget(k); pl.addWidget(v); vals[name] = v
    side.addWidget(panel)
    hl = QtWidgets.QLabel(help_text); hl.setObjectName("help"); hl.setWordWrap(True); side.addWidget(hl)
    side.addStretch(1)
    return side, vals


def overlay(p: QtGui.QPainter, rect: QtCore.QRect, title: str, sub: str):
    """Dim the board and write a message on it (pause, game over)."""
    p.fillRect(rect, QtGui.QColor(30, 31, 34, 205))
    p.setPen(QtGui.QColor(TEXT)); f = p.font(); f.setPointSize(18); f.setBold(True); p.setFont(f)
    p.drawText(rect.adjusted(0, 0, 0, -40), Qt.AlignmentFlag.AlignCenter, title)
    f.setPointSize(10); f.setBold(False); p.setFont(f); p.setPen(QtGui.QColor(MUTED))
    p.drawText(rect.adjusted(0, 30, 0, 0), Qt.AlignmentFlag.AlignCenter, sub)


def tile(p: QtGui.QPainter, r: QtCore.QRectF, color: str, alpha: int = 255, radius: float = 3):
    """A block with a soft highlight on top: used by Blocks and Fit."""
    c = QtGui.QColor(color); c.setAlpha(alpha)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(c)
    p.drawRoundedRect(r, radius, radius)
    p.setBrush(QtGui.QColor(255, 255, 255, int(40 * alpha / 255)))
    p.drawRoundedRect(QtCore.QRectF(r.x(), r.y(), r.width(), r.height() * 0.3), radius, radius)


class Popups:
    """Floating "+120" score texts and short banners ("Level 3") that rise and fade.
    Owners call add() and paint(); a shared timer repaints the owner while any are alive."""

    LIFE = 900   # ms

    def __init__(self, owner: QtWidgets.QWidget):
        self.owner, self.items = owner, []
        self.clock = QtCore.QElapsedTimer(); self.clock.start()
        self.timer = QtCore.QTimer(owner, interval=16, timeout=self._tick)

    def add(self, text: str, x: float, y: float, color: str = TEXT, size: int = 14):
        self.items.append((text, x, y, color, size, self.clock.elapsed()))
        if not self.timer.isActive():
            self.timer.start()

    def _tick(self):
        now = self.clock.elapsed()
        self.items = [i for i in self.items if now - i[5] < self.LIFE]
        if not self.items:
            self.timer.stop()
        self.owner.update()

    def paint(self, p: QtGui.QPainter):
        now = self.clock.elapsed()
        for text, x, y, color, size, t0 in self.items:
            k = min(1.0, (now - t0) / self.LIFE)
            c = QtGui.QColor(color); c.setAlphaF(max(0.0, 1 - k * k))
            f = p.font(); f.setPixelSize(int(size * (1 + .15 * (1 - k)))); f.setBold(True); p.setFont(f)
            r = QtCore.QRectF(x - 150, y - 30 - 34 * k, 300, 40)
            p.setPen(QtGui.QColor(0, 0, 0, int(120 * (1 - k)))); p.drawText(r.translated(1, 1), Qt.AlignmentFlag.AlignCenter, text)
            p.setPen(c); p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3
