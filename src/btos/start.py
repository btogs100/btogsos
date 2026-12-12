"""btogsOS Getting started — opens on your first login after installing.

Six shortcuts to the things people look for first (Wi-Fi, apps, updates,
making it yours, keyboard shortcuts, the terminal), plus btogs Papers.
Everything opens the normal KDE/btogsOS tool, so you learn where things live.

  btos-start              open the window
  btos-start --autostart  open it only on the first login (or every login if
                          "Show at every login" is ticked); never on the live USB
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

Qt = QtCore.Qt
STATE = Path.home() / ".config/btogsos"
DONE = STATE / "start-seen"
EVERY = STATE / "start-every-login"
WORDMARK = Path("/usr/share/btogsos/logo/btos-wordmark-dark.png")
PAPERS = "https://btogs100.github.io/btogs-Papers/"

C = dict(base="#1E1F22", surface="#2A2C30", surface2="#323439", border="#3A3C41", text="#C9CBCF",
         strong="#E2E3E5", muted="#9A9DA3", accent="#FF7A1A", focus="#2EC4D6")

QSS = f"""
QWidget#root {{ background: {C['base']}; }}
QWidget {{ color: {C['text']}; font-size: 10.5pt; }}
#title {{ color: {C['strong']}; font-size: 20pt; font-weight: 600; }}
#subtitle, #small {{ color: {C['muted']}; }}
#small {{ font-size: 9.5pt; }}
#tile {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: 8px; }}
#tile:hover {{ border-color: {C['focus']}; background: #303338; }}
#tile[focused="true"] {{ border: 2px solid {C['focus']}; }}
#tileTitle {{ color: {C['strong']}; font-size: 11.5pt; font-weight: 600; }}
QPushButton {{ background: transparent; border: 1px solid {C['border']}; border-radius: 5px;
              padding: 6px 16px; color: {C['strong']}; }}
QPushButton:hover, QPushButton:focus {{ border-color: {C['focus']}; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {C['border']}; border-radius: 4px;
                        background: {C['surface2']}; }}
QCheckBox::indicator:checked {{ background: {C['accent']}; border-color: {C['accent']}; }}
QTextBrowser {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: 8px; padding: 8px; }}
"""

SHORTCUTS = """
<h3>Keyboard shortcuts</h3>
<p>Meta is the Search key on a Chromebook and the Windows key elsewhere.</p>
<table cellpadding="4">
<tr><td><b>Meta</b></td><td>start menu (type to search apps, files, settings)</td></tr>
<tr><td><b>Meta + E</b></td><td>files (Dolphin)</td></tr>
<tr><td><b>Ctrl + Alt + T</b></td><td>terminal (Konsole)</td></tr>
<tr><td><b>Alt + Tab</b></td><td>switch windows</td></tr>
<tr><td><b>Meta + ← / →</b></td><td>snap a window to half the screen</td></tr>
<tr><td><b>Meta + ↑</b></td><td>maximise</td></tr>
<tr><td><b>Meta + D</b></td><td>show the desktop</td></tr>
<tr><td><b>Meta + W</b></td><td>overview of all windows and desktops</td></tr>
<tr><td><b>Meta + V</b></td><td>clipboard history</td></tr>
<tr><td><b>Meta + .</b></td><td>emoji</td></tr>
<tr><td><b>Print</b></td><td>screenshot (Spectacle)</td></tr>
<tr><td><b>Meta + L</b></td><td>lock the screen</td></tr>
</table>
<p>Change any of them in System Settings → Keyboard → Shortcuts.</p>
"""

TERMINAL = """
<h3>The terminal</h3>
<p>You never <i>need</i> it on btogsOS, but it's the fastest way to do a lot of things.
Open it with <b>Ctrl + Alt + T</b>. Commands that change the system start with <b>sudo</b>
and ask for your password.</p>
<table cellpadding="4">
<tr><td><code>sudo apt update && sudo apt upgrade</code></td><td>update everything</td></tr>
<tr><td><code>apt search <i>word</i></code></td><td>find software</td></tr>
<tr><td><code>sudo apt install <i>name</i></code></td><td>install it</td></tr>
<tr><td><code>sudo apt remove <i>name</i></code></td><td>remove it</td></tr>
<tr><td><code>btosctl --help</code></td><td>change btogsOS settings from the terminal</td></tr>
<tr><td><code>man <i>command</i></code></td><td>the manual for any command (q to quit)</td></tr>
</table>
<p>Type a command that isn't installed and the terminal tells you which package has it.
Press <b>Tab</b> to complete names, <b>↑</b> for earlier commands.</p>
"""


def launch(*cmd: str) -> None:
    QtCore.QProcess.startDetached(cmd[0], list(cmd[1:]))


class Tile(QtWidgets.QFrame):
    clicked = QtCore.pyqtSignal()

    def __init__(self, icon: str, title: str, text: str) -> None:
        super().__init__()
        self.setObjectName("tile")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(title)
        self.setMinimumHeight(92)
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(16, 14, 16, 14); lay.setSpacing(14)
        ic = QtWidgets.QLabel()
        ic.setPixmap(QtGui.QIcon.fromTheme(icon, QtGui.QIcon.fromTheme("applications-other")).pixmap(36, 36))
        ic.setAlignment(Qt.AlignmentFlag.AlignTop)
        lay.addWidget(ic)
        col = QtWidgets.QVBoxLayout(); col.setSpacing(3)
        t = QtWidgets.QLabel(title); t.setObjectName("tileTitle")
        d = QtWidgets.QLabel(text); d.setObjectName("small"); d.setWordWrap(True)
        col.addWidget(t); col.addWidget(d); col.addStretch(1)
        lay.addLayout(col, 1)

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    def keyPressEvent(self, e) -> None:
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def focusInEvent(self, e) -> None:
        self.setProperty("focused", "true"); self.style().polish(self); super().focusInEvent(e)

    def focusOutEvent(self, e) -> None:
        self.setProperty("focused", "false"); self.style().polish(self); super().focusOutEvent(e)


class Start(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("root")
        self.setWindowTitle("Getting started with btogsOS")
        self.setWindowIcon(QtGui.QIcon.fromTheme("btogsos-logo"))
        self.resize(840, 680)
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(32, 26, 32, 22); lay.setSpacing(12)

        if WORDMARK.exists():
            logo = QtWidgets.QLabel()
            logo.setPixmap(QtGui.QPixmap(str(WORDMARK)).scaledToHeight(44, Qt.TransformationMode.SmoothTransformation))
            lay.addWidget(logo)
        t = QtWidgets.QLabel("Getting started"); t.setObjectName("title"); lay.addWidget(t)
        s = QtWidgets.QLabel("btogsOS is installed. Here are the things most people do first. "
                             "Each one opens the normal tool, so you'll know where to find it next time.")
        s.setObjectName("subtitle"); s.setWordWrap(True); lay.addWidget(s)

        self.stack = QtWidgets.QStackedWidget(); lay.addWidget(self.stack, 1)
        grid_page = QtWidgets.QWidget(); grid = QtWidgets.QGridLayout(grid_page)
        grid.setContentsMargins(0, 6, 0, 0); grid.setSpacing(12)
        tiles = [
            ("network-wireless", "Connect to Wi-Fi", "Pick a network and sign in. The Wi-Fi icon in the dock does this too.",
             lambda: launch("systemsettings", "kcm_networkmanagement")),
            ("plasmadiscover", "Get apps", "Browse and install apps in Discover: browsers, games, office, creative tools.",
             lambda: launch("plasma-discover")),
            ("system-software-update", "Update", "See and install updates. Discover also tells you when new ones arrive.",
             lambda: launch("plasma-discover", "--mode", "update")),
            ("btogsos-logo", "Make it yours", "Dock style, start menu, dark or light, window buttons: BtOS Settings.",
             lambda: launch("btos-settings")),
            ("preferences-desktop-keyboard-shortcuts", "Keyboard shortcuts", "The handful worth knowing: menu, files, terminal, snapping.",
             lambda: self.show_text(SHORTCUTS)),
            ("utilities-terminal", "The terminal", "apt, sudo and friends: the Linux way, if you want it.",
             lambda: self.show_text(TERMINAL)),
        ]
        if shutil.which("btogs-cleaner"):
            tiles.append(("btogs-cleaner", "Free up space", "Clear caches, the Trash and old package files with btogs Cleaner.",
                          lambda: launch("btogs-cleaner")))
        if shutil.which("btogs-games") or shutil.which("/usr/games/btogs-games"):
            tiles.append(("btogs-games", "Play something", "Blocks, Fit and Bubbles, or find SuperTuxKart and more in Discover.",
                          lambda: launch(shutil.which("btogs-games") or "/usr/games/btogs-games")))
        for i, (icon, title, text, act) in enumerate(tiles):
            tile = Tile(icon, title, text); tile.clicked.connect(act)
            grid.addWidget(tile, i // 2, i % 2)
        papers = Tile("preferences-desktop-wallpaper", "Live wallpapers: btogs Papers",
                      "Real-weather skies, aurora, rain on glass and clock faces, made for btogsOS and light on a Chromebook.")
        papers.clicked.connect(lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl(PAPERS)))
        n = len(tiles)
        if n % 2:   # fill the empty slot next to the last tile
            grid.addWidget(papers, n // 2, 1)
        else:
            grid.addWidget(papers, n // 2, 0, 1, 2)
        grid.setRowStretch(n // 2 + 1, 1)
        self.stack.addWidget(grid_page)

        text_page = QtWidgets.QWidget(); tl = QtWidgets.QVBoxLayout(text_page); tl.setContentsMargins(0, 6, 0, 0)
        self.text = QtWidgets.QTextBrowser(); self.text.setOpenExternalLinks(True)
        tl.addWidget(self.text, 1)
        back = QtWidgets.QPushButton("← Back"); back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        tl.addWidget(back, 0, Qt.AlignmentFlag.AlignLeft)
        self.stack.addWidget(text_page)

        foot = QtWidgets.QHBoxLayout()
        self.every = QtWidgets.QCheckBox("Show at every login")
        self.every.setChecked(EVERY.exists())
        self.every.toggled.connect(self.set_every)
        foot.addWidget(self.every); foot.addStretch(1)
        hint = QtWidgets.QLabel("Open this again any time: “Getting started” in the start menu.")
        hint.setObjectName("small"); foot.addWidget(hint); foot.addSpacing(12)
        close = QtWidgets.QPushButton("Close"); close.clicked.connect(self.close)
        foot.addWidget(close)
        lay.addLayout(foot)

    def show_text(self, html: str) -> None:
        self.text.setHtml(html); self.stack.setCurrentIndex(1)

    @staticmethod
    def set_every(on: bool) -> None:
        STATE.mkdir(parents=True, exist_ok=True)
        if on:
            EVERY.touch()
        else:
            EVERY.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="btogsOS Getting started")
    ap.add_argument("--autostart", action="store_true", help="only on the first login (or every login if chosen)")
    a = ap.parse_args()
    if a.autostart:
        if Path("/run/live/medium").exists() or (DONE.exists() and not EVERY.exists()):
            return
    STATE.mkdir(parents=True, exist_ok=True)
    DONE.touch()
    app = QtWidgets.QApplication(sys.argv)
    app.setDesktopFileName("org.btogsos.start")
    app.setStyleSheet(QSS)
    w = Start(); w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
