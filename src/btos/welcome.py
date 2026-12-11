"""btogsOS Welcome — the first thing you see when the live USB boots.

  Try btogsOS      → close this window and use the live session
  Install btogsOS  → "Before you install" checks (power, storage, internet,
                     other systems such as Ubuntu), then the Calamares installer

Runs only in the live session (btogsos-live is removed from installed systems
by the installer, and the window also checks for /run/live/medium).
"""
from __future__ import annotations

import argparse
import shutil
import socket
import subprocess
import sys
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

Qt = QtCore.Qt
SHARE = Path("/usr/share/btogsos")
WALLPAPER = Path("/usr/share/wallpapers/btogsOS/contents/images_dark/1920x1080.png")
WORDMARK = SHARE / "logo/btos-wordmark-dark.png"
GUIDE = Path("/usr/share/doc/btogsos-live/DUAL-BOOT.md")
MIN_GB = 12

C = dict(base="#1E1F22", surface="#2A2C30", surface2="#323439", border="#3A3C41", text="#C9CBCF",
         strong="#E2E3E5", muted="#9A9DA3", accent="#FF7A1A", accent_hover="#FF9447", on_accent="#1E1F22",
         focus="#2EC4D6", warn="#E2A33A")

KEYBOARDS = [("us", "English (US)"), ("gb", "English (UK)"), ("de", "Deutsch"), ("fr", "Français"),
             ("es", "Español"), ("latam", "Español (Latinoamérica)"), ("it", "Italiano"), ("pt", "Português"),
             ("br", "Português (Brasil)"), ("nl", "Nederlands"), ("be", "Belgique"), ("ch", "Schweiz"),
             ("se", "Svenska"), ("no", "Norsk"), ("dk", "Dansk"), ("fi", "Suomi"), ("pl", "Polski"),
             ("cz", "Čeština"), ("tr", "Türkçe"), ("ru", "Русский"), ("ua", "Українська"), ("jp", "日本語"),
             ("kr", "한국어"), ("ca", "Canada (Français)")]

QSS = f"""
QWidget {{ color: {C['text']}; font-size: 11pt; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border: 1px solid {C['border']}; border-radius: 4px; background: {C['surface2']}; }}
QCheckBox::indicator:checked {{ background: {C['accent']}; border-color: {C['accent']}; }}
QCheckBox:focus {{ color: {C['focus']}; }}
#card {{ background: rgba(42,44,48,236); border: 1px solid rgba(255,255,255,22); border-radius: 12px; }}
#title {{ color: {C['strong']}; font-size: 22pt; font-weight: 600; }}
#subtitle {{ color: {C['muted']}; }}
#small {{ color: {C['muted']}; font-size: 9.5pt; }}
QLabel#heading {{ color: {C['strong']}; font-size: 13pt; font-weight: 600; }}
#choice {{ background: {C['surface2']}; border: 1px solid {C['border']}; border-radius: 10px; }}
#choice:hover {{ border-color: {C['focus']}; background: #34383D; }}
#choice[focused="true"] {{ border: 2px solid {C['focus']}; }}
#choiceTitle {{ color: {C['strong']}; font-size: 14pt; font-weight: 600; }}
#check {{ background: {C['surface2']}; border-radius: 8px; }}
#note {{ background: rgba(255,122,26,26); border: 1px solid rgba(255,122,26,110); border-radius: 8px; }}
QPushButton {{ background: transparent; border: 1px solid {C['border']}; border-radius: 6px; padding: 8px 18px; color: {C['strong']}; }}
QPushButton:hover {{ border-color: {C['focus']}; }}
QPushButton:focus {{ border: 2px solid {C['focus']}; }}
QPushButton#primary {{ background: {C['accent']}; color: {C['on_accent']}; border: 0; font-weight: 600; }}
QPushButton#primary:hover {{ background: {C['accent_hover']}; }}
QPushButton#primary:focus {{ border: 2px solid {C['focus']}; }}
QPushButton#primary:disabled {{ background: {C['border']}; color: {C['muted']}; }}
QComboBox {{ background: {C['surface2']}; border: 1px solid {C['border']}; border-radius: 6px; padding: 5px 10px; min-width: 200px; }}
QComboBox:focus, QComboBox:hover {{ border-color: {C['focus']}; }}
QComboBox QAbstractItemView {{ background: {C['surface']}; selection-background-color: {C['accent']}; selection-color: {C['on_accent']}; }}
"""


def is_live() -> bool:
    try:
        cmdline = Path("/proc/cmdline").read_text()
    except OSError:
        cmdline = ""
    return Path("/run/live/medium").exists() or "boot=live" in cmdline


def run(cmd: list[str], timeout: int = 10) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


# ── live-session tweaks ────────────────────────────────────────────────────
def live_session_setup() -> None:
    """No lock screen in the live session (the live user has no password you know)."""
    if not shutil.which("kwriteconfig6"):
        return
    for key in ("Autolock", "LockOnResume"):
        run(["kwriteconfig6", "--file", "kscreenlockerrc", "--group", "Daemon", "--key", key, "--type", "bool", "false"])
    run(["dbus-send", "--session", "--type=method_call", "--dest=org.freedesktop.ScreenSaver",
         "/ScreenSaver", "org.kde.screensaver.configure"])


def set_keyboard(layout: str) -> None:
    run(["kwriteconfig6", "--file", "kxkbrc", "--group", "Layout", "--key", "Use", "--type", "bool", "true"])
    run(["kwriteconfig6", "--file", "kxkbrc", "--group", "Layout", "--key", "LayoutList", layout])
    run(["dbus-send", "--session", "--type=signal", "/Layouts", "org.kde.keyboard.reloadConfig"])


# ── checks for "Before you install" ────────────────────────────────────────
def _read(p: Path) -> str:
    try:
        return p.read_text().strip()
    except OSError:
        return ""


def check_power() -> tuple[str, str]:
    """Chargers show up as type Mains (barrel plug) or USB/USB_C/USB_PD (Chromebooks
    charge over USB-C); batteries report Charging/Discharging/Full/Not charging."""
    supplies = list(Path("/sys/class/power_supply").glob("*"))
    chargers = [s for s in supplies if _read(s / "type") in ("Mains", "USB", "USB_C", "USB_PD", "USB_PD_DRP")]
    batteries = [s for s in supplies if _read(s / "type") == "Battery"]
    if any(_read(s / "online") == "1" for s in chargers):
        return "ok", "Plugged into power"
    if batteries:
        if any(_read(b / "status") in ("Charging", "Full", "Not charging") for b in batteries):
            return "ok", "Plugged into power"
        cap = _read(batteries[0] / "capacity")
        return "warn", f"On battery{f' ({cap} %)' if cap else ''}: plug in the charger before installing"
    return "ok", "Mains power (no battery)"


def check_storage() -> tuple[str, str]:
    best = 0
    for line in run(["lsblk", "-b", "-d", "-n", "-o", "NAME,SIZE,RM,TYPE"]).splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[2] == "0" and parts[3] == "disk" and not parts[0].startswith(("loop", "zram", "sr")):
            best = max(best, int(parts[1]))
    gb = best / 1e9
    if gb >= MIN_GB:
        return "ok", f"{gb:.0f} GB internal storage (btogsOS needs {MIN_GB} GB)"
    return "bad", f"Internal storage too small or not found ({gb:.0f} GB; need {MIN_GB} GB)"


def check_internet() -> tuple[str, str]:
    try:
        with socket.create_connection(("deb.debian.org", 80), timeout=3):
            return "ok", "Connected to the internet"
    except OSError:
        return "info", "No internet (optional: you can install offline and update later)"


def other_systems() -> list[str]:
    out = run(["sudo", "-n", "os-prober"], timeout=60)
    found = []
    for line in out.splitlines():
        bits = line.split(":")
        if len(bits) >= 2:
            found.append(f"{bits[1]} on {Path(bits[0]).name}")
    return found


NVIDIA_FLAG = Path("/tmp/btogsos-installer/nvidia")   # read by the installer (shellprocess@nvidia)


def nvidia_card() -> str:
    """Name of an NVIDIA card a current driver supports, or ''."""
    try:
        sys.path.insert(0, "/usr/lib/btogsos/python")
        from btos import drivers
        gpus = [g for g in drivers.nvidia_gpus() if g.flavour != "unsupported"]
        return gpus[0].label if gpus else ""
    except Exception:
        return ""


class CheckWorker(QtCore.QThread):
    done = QtCore.pyqtSignal(list, list, str)

    def run(self) -> None:
        self.done.emit([check_power(), check_storage(), check_internet()], other_systems(), nvidia_card())


# ── widgets ────────────────────────────────────────────────────────────────
class ChoiceCard(QtWidgets.QFrame):
    clicked = QtCore.pyqtSignal()

    def __init__(self, icon: str, fallback: str, title: str, text: str) -> None:
        super().__init__()
        self.setObjectName("choice")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(300, 190)
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 22)
        ic = QtWidgets.QLabel()
        qi = QtGui.QIcon.fromTheme(icon, QtGui.QIcon.fromTheme(fallback))
        ic.setPixmap(qi.pixmap(48, 48))
        t = QtWidgets.QLabel(title); t.setObjectName("choiceTitle")
        d = QtWidgets.QLabel(text); d.setWordWrap(True); d.setObjectName("subtitle")
        for w in (ic, t, d):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            lay.addWidget(w)
        lay.addStretch(1)
        self.setAccessibleName(title)

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, e) -> None:
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def _focus(self, on: bool) -> None:
        self.setProperty("focused", "true" if on else "false")
        self.style().unpolish(self); self.style().polish(self)

    def focusInEvent(self, e) -> None:
        self._focus(True); super().focusInEvent(e)

    def focusOutEvent(self, e) -> None:
        self._focus(False); super().focusOutEvent(e)


class Welcome(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Welcome to btogsOS")
        self.bg = QtGui.QPixmap(str(WALLPAPER)) if WALLPAPER.exists() else QtGui.QPixmap()
        self.installer: QtCore.QProcess | None = None
        self.worker: CheckWorker | None = None

        outer = QtWidgets.QVBoxLayout(self)
        outer.addStretch(1)
        row = QtWidgets.QHBoxLayout(); row.addStretch(1)
        self.card = QtWidgets.QFrame(); self.card.setObjectName("card")
        self.card.setMinimumWidth(780); self.card.setMaximumWidth(900)
        shadow = QtWidgets.QGraphicsDropShadowEffect(blurRadius=48, xOffset=0, yOffset=12, color=QtGui.QColor(0, 0, 0, 150))
        self.card.setGraphicsEffect(shadow)
        row.addWidget(self.card); row.addStretch(1)
        outer.addLayout(row); outer.addStretch(1)

        lay = QtWidgets.QVBoxLayout(self.card); lay.setContentsMargins(44, 36, 44, 32); lay.setSpacing(14)
        self.stack = QtWidgets.QStackedWidget()
        lay.addWidget(self.stack)
        self.stack.addWidget(self.page_welcome())
        self.stack.addWidget(self.page_prepare())
        self.stack.addWidget(self.page_running())

    # ── pages ──
    def header(self, lay: QtWidgets.QVBoxLayout, title: str, sub: str) -> None:
        if WORDMARK.exists():
            logo = QtWidgets.QLabel()
            logo.setPixmap(QtGui.QPixmap(str(WORDMARK)).scaledToHeight(64, Qt.TransformationMode.SmoothTransformation))
            lay.addWidget(logo)
        t = QtWidgets.QLabel(title); t.setObjectName("title"); lay.addWidget(t)
        s = QtWidgets.QLabel(sub); s.setObjectName("subtitle"); s.setWordWrap(True); lay.addWidget(s)

    def page_welcome(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget(); lay = QtWidgets.QVBoxLayout(w); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(14)
        self.header(lay, "Welcome", "A Debian system, cut to fit. Try it straight from this USB stick, or install it.")
        kb = QtWidgets.QHBoxLayout()
        kb.addWidget(QtWidgets.QLabel("Keyboard layout"))
        self.kb = QtWidgets.QComboBox()
        for code, name in KEYBOARDS:
            self.kb.addItem(name, code)
        self.kb.currentIndexChanged.connect(lambda _i: set_keyboard(self.kb.currentData()))
        kb.addWidget(self.kb); kb.addStretch(1)
        lay.addSpacing(6); lay.addLayout(kb); lay.addSpacing(6)
        cards = QtWidgets.QHBoxLayout(); cards.setSpacing(16)
        self.try_card = ChoiceCard("media-removable", "drive-removable-media", "Try btogsOS",
                                   "Use btogsOS from the USB stick. Nothing on this computer changes, "
                                   "and nothing you do is kept after shutdown.")
        self.install_card = ChoiceCard("system-software-install", "system-installer", "Install btogsOS",
                                       "Put btogsOS on this computer, on its own or next to another system "
                                       "like Ubuntu. A guided installer takes you through it.")
        self.try_card.clicked.connect(self.try_live)
        self.install_card.clicked.connect(self.go_prepare)
        cards.addWidget(self.try_card); cards.addWidget(self.install_card)
        lay.addLayout(cards)
        hint = QtWidgets.QLabel("You can install later at any time with “Install btogsOS” on the desktop.")
        hint.setObjectName("small"); lay.addWidget(hint)
        return w

    def page_prepare(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget(); lay = QtWidgets.QVBoxLayout(w); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(12)
        h = QtWidgets.QLabel("Before you install"); h.setObjectName("title"); lay.addWidget(h)
        s = QtWidgets.QLabel("btogsOS checks this computer. Nothing is changed until you confirm the summary in the installer.")
        s.setObjectName("subtitle"); s.setWordWrap(True); lay.addWidget(s)
        self.checks = QtWidgets.QVBoxLayout(); self.checks.setSpacing(8)
        lay.addLayout(self.checks)
        self.note = QtWidgets.QFrame(); self.note.setObjectName("note")
        nl = QtWidgets.QVBoxLayout(self.note); nl.setContentsMargins(16, 12, 16, 12)
        self.note_text = QtWidgets.QLabel(); self.note_text.setWordWrap(True); self.note_text.setTextFormat(Qt.TextFormat.RichText)
        nl.addWidget(self.note_text)
        guide = QtWidgets.QPushButton("Read the dual-boot guide")
        guide.clicked.connect(self.show_guide)
        nl.addWidget(guide, 0, Qt.AlignmentFlag.AlignLeft)
        self.note.hide()
        lay.addWidget(self.note)
        self.nvidia = QtWidgets.QCheckBox()
        self.nvidia.setChecked(True)
        self.nvidia.hide()
        lay.addWidget(self.nvidia)
        self.nvidia_hint = QtWidgets.QLabel(
            "Downloaded from NVIDIA on the first start after installing (about 500 MB, needs internet; "
            "Ethernet is most reliable). The computer restarts once when it's done. With Secure Boot on, "
            "a blue “MOK management” screen then asks once to enroll the driver's key: Enroll MOK → "
            "Continue → Yes → password btogsos12. You can also do this later in BtOS Settings → Drivers.")
        self.nvidia_hint.setObjectName("small"); self.nvidia_hint.setWordWrap(True); self.nvidia_hint.hide()
        lay.addWidget(self.nvidia_hint)
        lay.addStretch(1)
        btns = QtWidgets.QHBoxLayout()
        back = QtWidgets.QPushButton("Back"); back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        self.start = QtWidgets.QPushButton("Start the installer"); self.start.setObjectName("primary")
        self.start.clicked.connect(self.start_installer)
        btns.addWidget(back); btns.addStretch(1); btns.addWidget(self.start)
        lay.addLayout(btns)
        return w

    def page_running(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget(); lay = QtWidgets.QVBoxLayout(w); lay.setContentsMargins(0, 0, 0, 0)
        t = QtWidgets.QLabel("The installer is open"); t.setObjectName("title"); lay.addWidget(t)
        s = QtWidgets.QLabel("Follow the steps in the installer window. This window comes back if you close it.")
        s.setObjectName("subtitle"); s.setWordWrap(True); lay.addWidget(s)
        return w

    # ── actions ──
    def try_live(self) -> None:
        QtWidgets.QApplication.quit()

    def go_prepare(self) -> None:
        while self.checks.count():
            item = self.checks.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.add_check("…", "Checking this computer…")
        self.note.hide()
        self.start.setEnabled(False)
        self.stack.setCurrentIndex(1)
        self.worker = CheckWorker()
        self.worker.done.connect(self.show_checks)
        self.worker.start()

    def add_check(self, state: str, text: str) -> None:
        mark = {"ok": ("✓", C["focus"]), "warn": ("!", C["warn"]), "bad": ("✕", "#E5534B"),
                "info": ("i", C["muted"])}.get(state, ("…", C["muted"]))
        row = QtWidgets.QFrame(); row.setObjectName("check")
        h = QtWidgets.QHBoxLayout(row); h.setContentsMargins(14, 10, 14, 10)
        m = QtWidgets.QLabel(mark[0]); m.setFixedWidth(22)
        m.setStyleSheet(f"color: {mark[1]}; font-weight: 700; font-size: 13pt;")
        h.addWidget(m); h.addWidget(QtWidgets.QLabel(text), 1)
        self.checks.addWidget(row)

    def show_checks(self, results: list, systems: list, nvidia: str = "") -> None:
        while self.checks.count():
            item = self.checks.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for state, text in results:
            self.add_check(state, text)
        if systems:
            self.add_check("info", "Found: " + ", ".join(systems))
            self.note_text.setText(
                "<b>Keeping your other system?</b> Back up first, then in the installer choose "
                "<b>Manual partitioning</b>: keep the existing EFI partition (mount it at /boot/efi, do not format) "
                "and install btogsOS into free space. The dual-boot guide explains how to make room.")
            self.note.show()
        else:
            self.add_check("ok", "No other operating system found")
        if nvidia:
            self.nvidia.setText(f"Install the NVIDIA driver for {nvidia} (recommended)")
            self.nvidia.show(); self.nvidia_hint.show()
        else:
            self.nvidia.setChecked(False); self.nvidia.hide(); self.nvidia_hint.hide()
        self.start.setEnabled(not any(s == "bad" for s, _ in results))
        self.start.setFocus()

    def show_guide(self) -> None:
        dlg = QtWidgets.QDialog(self); dlg.setWindowTitle("Dual boot guide"); dlg.resize(820, 640)
        v = QtWidgets.QVBoxLayout(dlg)
        tb = QtWidgets.QTextBrowser(); tb.setOpenExternalLinks(True)
        tb.setMarkdown(GUIDE.read_text(encoding="utf-8") if GUIDE.exists() else "The guide is not installed.")
        v.addWidget(tb)
        close = QtWidgets.QPushButton("Close"); close.clicked.connect(dlg.accept); v.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        dlg.exec()

    def start_installer(self) -> None:
        keep = "WAYLAND_DISPLAY,XDG_RUNTIME_DIR,DISPLAY,XAUTHORITY,QT_QPA_PLATFORM,XDG_SESSION_TYPE"
        self.installer = QtCore.QProcess(self)
        self.installer.setProcessChannelMode(QtCore.QProcess.ProcessChannelMode.MergedChannels)
        self.installer.started.connect(lambda: QtCore.QTimer.singleShot(1200, self.hide_if_running))
        self.installer.finished.connect(self.installer_closed)
        self.installer.errorOccurred.connect(self.installer_failed)
        self.start.setEnabled(False)
        self.stack.setCurrentIndex(2)
        try:
            if not self.nvidia.isHidden() and self.nvidia.isChecked():   # offered + ticked
                NVIDIA_FLAG.parent.mkdir(parents=True, exist_ok=True)
                NVIDIA_FLAG.write_text("1\n")
            else:
                NVIDIA_FLAG.unlink(missing_ok=True)
        except OSError:
            pass
        # -n: never wait for a password prompt nobody can see
        self.installer.start("sudo", ["-n", f"--preserve-env={keep}", "calamares"])

    def hide_if_running(self) -> None:
        if self.installer and self.installer.state() == QtCore.QProcess.ProcessState.Running:
            self.hide()

    def installer_failed(self, err) -> None:
        if err == QtCore.QProcess.ProcessError.FailedToStart:
            self.installer_closed(1, None)

    def installer_closed(self, code=0, _status=None) -> None:
        output = ""
        if self.installer:
            output = bytes(self.installer.readAll()).decode(errors="replace").strip()
            self.installer.deleteLater()
        self.installer = None
        self.start.setEnabled(True)
        self.stack.setCurrentIndex(0)
        self.showFullScreen()
        self.raise_(); self.activateWindow()
        if code not in (0, None) and output:
            QtWidgets.QMessageBox.warning(
                self, "The installer stopped",
                "The installer closed with an error:\n\n" + output[-800:] +
                "\n\nYou can also start it from the “Install btogsOS” icon on the desktop.")

    # ── painting: wallpaper behind the card ──
    def paintEvent(self, _e) -> None:
        p = QtGui.QPainter(self)
        if not self.bg.isNull():
            scaled = self.bg.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                    Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap((self.width() - scaled.width()) // 2, (self.height() - scaled.height()) // 2, scaled)
        else:
            p.fillRect(self.rect(), QtGui.QColor(C["base"]))
        p.fillRect(self.rect(), QtGui.QColor(0, 0, 0, 70))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="btos-welcome")
    ap.add_argument("--force", action="store_true", help="run outside the live session (testing)")
    ap.add_argument("--windowed", action="store_true", help="don't go fullscreen (testing)")
    a, rest = ap.parse_known_args(argv)
    if not a.force and not is_live():
        sys.exit(0)
    try:   # the automated install test drives the installer itself; stay out of its way
        if {"btogsos.ci-install", "btogsos.ci-stress"} & set(open("/proc/cmdline", encoding="utf-8").read().split()):
            sys.exit(0)
    except OSError:
        pass
    QtWidgets.QApplication.setDesktopFileName("org.btogsos.welcome")
    app = QtWidgets.QApplication([sys.argv[0], *rest])
    app.setApplicationName("btogsOS Welcome")
    app.setStyleSheet(QSS)
    if is_live():
        live_session_setup()
    w = Welcome()
    if a.windowed:
        w.resize(1280, 800); w.show()
    else:
        w.showFullScreen()
    w.install_card.setFocus()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
