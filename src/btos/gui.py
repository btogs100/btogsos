"""BtOS Settings — one window for Presets, Dock, Tray & Clock, Start Menu,
Appearance and Software. PyQt6, styled by Plasma itself (Breeze + btogsOS colours).

Why a small app instead of a System Settings KCM? A KCM is a compiled C++
plugin tied to the exact KF6/Plasma ABI; every Plasma point release can break
it, and it needs a C++ toolchain in our build. This app only uses documented,
stable interfaces (Plasma desktop scripting over D-Bus, kwriteconfig6,
plasma-apply-*), so it survives Plasma updates. It is still listed under
System Settings' categories via its .desktop file.
"""
from __future__ import annotations

import argparse
import copy
import subprocess
import sys
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

from . import VERSION, core, drivers, kde, software
from .config import DEFAULTS, PRESETS, Settings, validate

Qt = QtCore.Qt
LOGO = "/usr/share/btogsos/logo/btos-mark.svg"

POWER_BUTTONS = [("lock-screen", "Lock"), ("logout", "Log out"), ("switch-user", "Switch user"),
                 ("suspend", "Sleep"), ("hibernate", "Hibernate"), ("reboot", "Restart"), ("shutdown", "Shut down")]
TRAY_ITEMS = [("org.kde.plasma.networkmanagement", "Network"), ("org.kde.plasma.volume", "Volume"),
              ("org.kde.plasma.battery", "Battery"), ("org.kde.plasma.bluetooth", "Bluetooth"),
              ("org.kde.plasma.notifications", "Notifications"), ("org.kde.plasma.clipboard", "Clipboard"),
              ("org.kde.plasma.devicenotifier", "Disks & devices"), ("org.kde.plasma.keyboardlayout", "Keyboard layout"),
              ("org.kde.plasma.brightness", "Brightness & colour"), ("org.kde.plasma.mediacontroller", "Media player")]


class ApplyThread(QtCore.QThread):
    done = QtCore.pyqtSignal(object)

    def __init__(self, settings: Settings, parts: list[str]) -> None:
        super().__init__()
        self.s, self.parts = copy.deepcopy(settings), parts

    def run(self) -> None:
        try:
            self.done.emit(core.apply(self.s, self.parts))
        except Exception as e:  # never let a worker crash the window
            self.done.emit(kde.Report(errors=[str(e)]))


class Page(QtWidgets.QScrollArea):
    """A scrollable form page with helpers that bind controls to settings."""

    def __init__(self, win: "Window", title: str, subtitle: str) -> None:
        super().__init__()
        self.win = win
        self.setWidgetResizable(True)
        self.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        body = QtWidgets.QWidget()
        self.v = QtWidgets.QVBoxLayout(body)
        self.v.setContentsMargins(28, 22, 28, 22)
        self.v.setSpacing(14)
        h = QtWidgets.QLabel(title)
        f = h.font(); f.setPointSizeF(f.pointSizeF() * 1.6); f.setWeight(QtGui.QFont.Weight.DemiBold); h.setFont(f)
        self.v.addWidget(h)
        sub = QtWidgets.QLabel(subtitle); sub.setWordWrap(True); sub.setEnabled(False)
        self.v.addWidget(sub)
        self.setWidget(body)
        self.form: QtWidgets.QFormLayout | None = None
        self.binders: list = []

    def section(self, title: str) -> QtWidgets.QFormLayout:
        box = QtWidgets.QGroupBox(title)
        self.form = QtWidgets.QFormLayout(box)
        self.form.setFieldGrowthPolicy(QtWidgets.QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.v.addWidget(box)
        return self.form

    def end(self) -> None:
        self.v.addStretch(1)

    def note(self, text: str) -> None:
        lab = QtWidgets.QLabel(text); lab.setWordWrap(True); lab.setEnabled(False)
        lab.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Minimum)
        self.form.addRow(lab)          # full width; wrapped labels in a form field column get clipped

    # ── bound controls ──
    def combo(self, label, sec, key, options, tip=""):
        w = QtWidgets.QComboBox()
        for value, text in options:
            w.addItem(text, value)
        w.setToolTip(tip)
        w.currentIndexChanged.connect(lambda _i: self.win.change(sec, key, w.currentData()))
        self.binders.append(lambda: w.setCurrentIndex(max(0, w.findData(self.win.s.get(sec, key)))))
        self.form.addRow(label, w)
        return w

    def check(self, label, sec, key, text="", tip=""):
        w = QtWidgets.QCheckBox(text)
        w.setToolTip(tip)
        w.toggled.connect(lambda on: self.win.change(sec, key, "true" if on else "false"))
        self.binders.append(lambda: w.setChecked(self.win.s.bool(sec, key)))
        self.form.addRow(label, w)
        return w

    def slider(self, label, sec, key, lo, hi, *, scale=1.0, suffix=" px", step=1):
        row = QtWidgets.QWidget(); h = QtWidgets.QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0)
        s = QtWidgets.QSlider(Qt.Orientation.Horizontal); s.setRange(lo, hi); s.setSingleStep(step); s.setPageStep(step * 4)
        val = QtWidgets.QLabel(); val.setMinimumWidth(56); val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        h.addWidget(s, 1); h.addWidget(val)

        def show(v):
            val.setText(f"{v * scale:g}{suffix}" if scale == 1.0 else f"{round(v * scale * 100)}%")
        s.valueChanged.connect(lambda v: (show(v), self.win.change(sec, key, f"{v * scale:g}" if scale != 1.0 else str(v))))
        self.binders.append(lambda: (s.setValue(round(self.win.s.float(sec, key) / scale)), show(s.value())))
        self.form.addRow(label, row)
        return s

    def checklist(self, label, sec, key, items, columns=2):
        box = QtWidgets.QWidget(); g = QtWidgets.QGridLayout(box); g.setContentsMargins(0, 0, 0, 0)
        boxes = {}
        for i, (value, text) in enumerate(items):
            cb = QtWidgets.QCheckBox(text); boxes[value] = cb
            g.addWidget(cb, i // columns, i % columns)

        def changed():
            self.win.change(sec, key, ",".join(v for v, cb in boxes.items() if cb.isChecked()))
        for cb in boxes.values():
            cb.toggled.connect(changed)

        def load():
            cur = set(self.win.s.list(sec, key))
            for v, cb in boxes.items():
                cb.blockSignals(True); cb.setChecked(v in cur); cb.blockSignals(False)
        self.binders.append(load)
        self.form.addRow(label, box)
        return boxes

    def unsupported(self, label, why):
        lab = QtWidgets.QLabel(f"<i>{why}</i>"); lab.setWordWrap(True); lab.setEnabled(False)
        self.form.addRow(label, lab)

    def load(self) -> None:
        for b in self.binders:
            b()


def preset_page(win: "Window") -> Page:
    p = Page(win, "Presets", "One click sets the dock, start menu and tray/clock together. Presets copy layout "
                             "and behaviour only — your pinned apps, colours and theme mode stay as they are.")
    grid = QtWidgets.QGridLayout(); grid.setSpacing(12)
    for i, (name, meta) in enumerate(PRESETS.items()):
        card = QtWidgets.QFrame(); card.setFrameShape(QtWidgets.QFrame.Shape.StyledPanel)
        lay = QtWidgets.QVBoxLayout(card); lay.setContentsMargins(16, 14, 16, 14)
        t = QtWidgets.QLabel(f"<b>{meta['label']}</b>"); lay.addWidget(t)
        d = QtWidgets.QLabel(meta["summary"]); d.setWordWrap(True); d.setEnabled(False); lay.addWidget(d)
        lay.addStretch(1)
        b = QtWidgets.QPushButton("Apply" if name != "btogsos" else "Apply (default)")
        b.clicked.connect(lambda _c, n=name: win.apply_preset(n))
        lay.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(card, i // 2, i % 2)
    holder = QtWidgets.QWidget(); holder.setLayout(grid); p.v.addWidget(holder)
    reset = QtWidgets.QPushButton(QtGui.QIcon.fromTheme("edit-undo"), "Reset to btogsOS default")
    reset.clicked.connect(lambda: win.apply_preset("btogsos"))
    p.v.addWidget(reset, 0, Qt.AlignmentFlag.AlignLeft)
    p.end()
    return p


def dock_page(win: "Window") -> Page:
    p = Page(win, "BtOS Dock", "The dock is a Plasma floating panel with the Icons-only Task Manager. "
                               "Changes apply live when you press Apply.")
    p.section("Placement")
    p.combo("Position:", "Dock", "position", [("bottom", "Bottom"), ("top", "Top"), ("left", "Left"), ("right", "Right")])
    p.combo("Alignment:", "Dock", "alignment", [("start", "Start"), ("center", "Centre"), ("end", "End")])
    p.check("", "Dock", "floating", "Floating (detached from the screen edge)")
    p.unsupported("Gap from edge:", "Fixed by Plasma 6.3 for floating panels; not adjustable.")
    length = p.combo("Length:", "Dock", "length", [("fit", "Fit content"), ("fill", "Fill the edge"),
                                                   ("custom", "Custom width")])
    width = p.slider("Custom width:", "Dock", "custom_length", 300, 2400, step=10)
    sync_width = lambda *_: width.setEnabled(length.currentData() == "custom")  # noqa: E731
    length.currentIndexChanged.connect(sync_width)
    p.binders.append(sync_width)
    p.combo("Show on:", "Dock", "screens", [("primary", "Primary screen only"), ("all", "All screens")])
    p.section("Size")
    p.slider("Thickness:", "Dock", "thickness", 32, 96)
    p.slider("Icon size:", "Dock", "icon_size", 20, 88)
    p.combo("Icon spacing:", "Dock", "icon_spacing", [("0", "Tight"), ("1", "Normal"), ("2", "Wide"), ("3", "Extra wide")])
    p.section("Look")
    p.combo("Corners:", "Dock", "roundness", [("sharp", "Sharp (0 px)"), ("subtle", "Subtle (8 px) — default"),
                                               ("medium", "Medium (14 px)"), ("pill", "Pill (full)")])
    p.slider("Opacity:", "Dock", "opacity", 30, 100, scale=0.01)
    p.combo("Opacity mode:", "Dock", "opacity_mode", [("adaptive", "Adaptive (opaque when a window is maximised)"),
                                                      ("translucent", "Always translucent"), ("opaque", "Always opaque")],
            tip="Stored per panel in plasmashellrc; takes effect at next login.")
    p.note("Blur strength and the “effects off” switch are under Appearance → Effects.")
    p.section("Running apps")
    p.combo("Indicator:", "Dock", "indicator", [("dot", "Dot"), ("line", "Underline"), ("none", "None")])
    p.combo("Indicator colour:", "Dock", "indicator_color", [("duo", "Orange, cyan for the active app (default)"),
                                                             ("accent", "Orange only"), ("neutral", "Neutral (text grey)")])
    p.check("", "Dock", "task_labels", "Show window titles (Task Manager with labels)")
    p.check("", "Dock", "grouping", "Group windows of the same app")
    p.unsupported("Magnification:", "Not available in stock Plasma 6 (needs a third-party task manager). "
                                    "Left off on purpose for the weak iGPU.")
    p.section("Behaviour")
    p.combo("Visibility:", "Dock", "hiding", [("none", "Always visible"), ("autohide", "Auto-hide"),
                                              ("dodgewindows", "Dodge windows"), ("windowsgobelow", "Windows go below")])
    p.end()
    return p


def tray_page(win: "Window") -> Page:
    p = Page(win, "Tray & Clock", "btogsOS has no top bar, so the system tray and clock live in the dock by default.")
    p.section("Placement")
    p.combo("Tray and clock:", "Dock", "tray", [("dock", "At the end of the dock"),
                                                ("floating", "Small floating widget (top-right)"), ("hidden", "Hidden")])
    p.check("", "Dock", "divider", "Thin divider before the tray")
    p.section("Clock")
    p.combo("Format:", "Dock", "clock_format", [("locale", "Follow region settings"), ("24h", "24-hour"), ("12h", "12-hour")])
    p.check("", "Dock", "clock_date", "Show the date")
    p.section("Tray items")
    p.note("Unticked items go into the tray's overflow popup.")
    boxes = p.checklist("Show:", "Dock", "tray_hidden", TRAY_ITEMS)
    # tray_hidden stores HIDDEN ids; invert the checklist semantics.
    for value, cb in boxes.items():
        cb.toggled.disconnect()
        cb.toggled.connect(lambda _on, b=boxes: win.change("Dock", "tray_hidden",
                                                           ",".join(v for v, c in b.items() if not c.isChecked())))
    p.binders[-1] = lambda b=boxes: [(c.blockSignals(True), c.setChecked(v not in win.s.list("Dock", "tray_hidden")),
                                      c.blockSignals(False)) for v, c in b.items()]
    p.end()
    return p


def menu_page(win: "Window") -> Page:
    p = Page(win, "Start Menu", "Uses Plasma's own launchers: Application Launcher (compact), "
                                "Application Dashboard (fullscreen grid) and Application Menu (classic list).")
    p.section("Style")
    p.combo("Style:", "StartMenu", "style", [("compact", "Compact (Windows-like)"), ("grid", "Fullscreen grid (macOS-like)"),
                                             ("list", "Classic list")])
    p.note("Switching style replaces the launcher widget live; pinned apps are kept.")
    p.section("Launcher button")
    p.check("", "Dock", "launcher", "Show the launcher button")
    p.combo("Icon:", "Dock", "launcher_icon", [("btogsos-launcher", "btogsOS"), ("btogsos-app-grid", "App grid"),
                                               ("start-here-kde", "KDE"), ("start-here", "Generic")])
    p.combo("Position:", "Dock", "launcher_position", [("start", "First in the dock"),
                                                       ("center", "Centred with the apps (full-width dock)"),
                                                       ("end", "Last in the dock")])
    p.section("Contents")
    p.combo("Pinned apps view:", "StartMenu", "favorites_view", [("grid", "Grid"), ("list", "List")])
    p.combo("All apps view:", "StartMenu", "apps_view", [("list", "List"), ("grid", "Grid")])
    p.checklist("Power buttons:", "StartMenu", "power_buttons", POWER_BUTTONS)
    p.check("", "StartMenu", "translucent", "Translucent blurred background")
    p.section("Not adjustable in Plasma 6.3")
    p.unsupported("Icon size / grid columns:", "Set by Plasma from the screen size.")
    p.unsupported("Hide search:", "Search is always available; just start typing.")
    p.note("Pinned apps: right-click any app in the menu → “Add to Favourites”.")
    p.end()
    return p


def appearance_page(win: "Window") -> Page:
    p = Page(win, "Appearance", "Colours, window buttons and effects.")
    p.section("Mode")
    p.combo("Theme:", "Appearance", "mode", [("dark", "Dark (default)"), ("light", "Light")])
    p.section("Window buttons")
    p.combo("Buttons:", "Appearance", "window_buttons", [("right", "Right: minimise, maximise, close"),
                                                         ("left", "Left: close, minimise, maximise")])
    b = QtWidgets.QPushButton("Open Window Decorations settings…")
    b.clicked.connect(lambda: subprocess.Popen(["systemsettings", "kcm_kwindecoration"]))
    p.form.addRow("", b)
    p.section("Effects")
    p.combo("Effects:", "Appearance", "effects", [("auto", "Automatic — on for faster PCs, off for Chromebooks"),
                                                  ("on", "On — blur and translucency"),
                                                  ("off", "Off — best for weak graphics")])
    p.slider("Blur strength:", "Appearance", "blur_strength", 1, 15, suffix="")
    p.end()
    return p


def software_page(win: "Window") -> Page:
    p = Page(win, "Software", "Discover installs software from Debian (APT). Flathub is optional.")
    p.section("Discover")
    p.check("", "Software", "update_notifier", "Show update notifications in the tray")
    open_btn = QtWidgets.QPushButton(QtGui.QIcon.fromTheme("plasmadiscover"), "Open Discover")
    open_btn.clicked.connect(lambda: subprocess.Popen(["plasma-discover"]))
    p.form.addRow("", open_btn)
    p.section("Flathub (opt-in)")
    state = QtWidgets.QLabel()
    toggle = QtWidgets.QPushButton()

    def refresh():
        on = software.flathub_installed() and win.s.bool("Software", "flathub")
        state.setText("Enabled" if on else "Off — Discover shows Debian packages only")
        toggle.setText("Disable Flathub" if on else "Enable Flathub…")
        toggle.setProperty("enable", not on)

    def flip():
        enable = bool(toggle.property("enable"))
        toggle.setEnabled(False)
        try:
            software.set_flathub(enable)
            win.s.set("Software", "flathub", enable); win.saved.set("Software", "flathub", enable); win.s.save()
        except kde.KdeError as e:
            QtWidgets.QMessageBox.warning(win, "Flathub", str(e))
        toggle.setEnabled(True); refresh()
    toggle.clicked.connect(flip)
    p.form.addRow("Status:", state); p.form.addRow("", toggle)
    p.note("Enabling installs flatpak and Discover's Flatpak backend, then adds Flathub. Asks for your password.")
    p.binders.append(refresh)
    p.end()
    return p


def drivers_page(win: "Window") -> Page:
    p = Page(win, "Drivers", "btogsOS ships open-source graphics drivers. Intel and AMD graphics need nothing "
                             "else. NVIDIA cards run much better with NVIDIA's driver, downloaded only if you ask.")
    p.section("Graphics")
    # Full-width rows: wrapped labels inside a form row get clipped by Qt's height calculation.
    state = QtWidgets.QLabel(); state.setWordWrap(True)
    state.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Minimum)
    p.form.addRow(state)
    cards = QtWidgets.QLabel(); cards.setEnabled(False)
    p.form.addRow(cards)
    p.section("NVIDIA driver")
    p.note("Turing and newer (GTX 16xx, RTX 20xx–50xx) get NVIDIA's open-module driver from NVIDIA's Debian 13 "
           "repository; older GTX 9xx/10xx get Debian's own driver. About 500 MB download, 5–10 minutes, "
           "needs internet. With Secure Boot on, the next restart shows a blue “MOK management” screen once: "
           "choose Enroll MOK → Continue → Yes, type the password btogsos12, then Reboot.")
    row = QtWidgets.QWidget(); h = QtWidgets.QHBoxLayout(row); h.setContentsMargins(0, 0, 0, 0)
    install = QtWidgets.QPushButton(QtGui.QIcon.fromTheme("download"), "Install NVIDIA driver")
    remove = QtWidgets.QPushButton(QtGui.QIcon.fromTheme("edit-delete"), "Remove")
    reboot = QtWidgets.QPushButton(QtGui.QIcon.fromTheme("system-reboot"), "Restart now")
    for b in (install, remove, reboot):
        h.addWidget(b)
    h.addStretch(1)
    p.form.addRow("", row)
    log = QtWidgets.QPlainTextEdit(); log.setReadOnly(True); log.setMinimumHeight(180); log.hide()
    log.setFont(QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont))
    p.form.addRow(log)
    p.check("", "Drivers", "nvidia_prompt", "Open this page at login while an NVIDIA card has no driver")
    proc = QtCore.QProcess(p)
    proc.setProcessChannelMode(QtCore.QProcess.ProcessChannelMode.MergedChannels)

    def refresh():
        gpus = drivers.nvidia_gpus()
        state.setText(drivers.status_text())
        cards.setText("\n".join(f"{g.label}  ({'NVIDIA open modules' if g.flavour == 'open' else 'Debian driver' if g.flavour == 'debian' else 'not supported'})"
                                for g in gpus) or "No NVIDIA card")
        busy = proc.state() != QtCore.QProcess.ProcessState.NotRunning
        supported = any(g.flavour != "unsupported" for g in gpus)
        install.setEnabled(supported and not busy and not drivers.driver_installed())
        remove.setEnabled(not busy and drivers.driver_installed())
        reboot.setVisible(drivers.driver_installed() != drivers.driver_loaded())

    def run(action):
        log.clear(); log.show()
        log.appendPlainText(f"$ pkexec nvidia-helper {action}")
        proc.start("pkexec", [drivers.HELPER, action])
        refresh()

    proc.readyReadStandardOutput.connect(lambda: log.appendPlainText(bytes(proc.readAllStandardOutput()).decode(errors="replace").rstrip()))
    proc.finished.connect(lambda code, _s: (log.appendPlainText("Done." if code == 0 else f"Failed (exit {code}). Log: {drivers.LOG}"), refresh()))
    install.clicked.connect(lambda: run("install"))
    remove.clicked.connect(lambda: run("remove"))
    reboot.clicked.connect(lambda: subprocess.Popen(["systemctl", "reboot"]))
    p.binders.append(refresh)
    p.end()
    return p


def about_page(win: "Window") -> Page:
    p = Page(win, "About btogsOS", "A Debian system, cut to fit.")
    p.section("System")
    os_rel = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1); os_rel[k] = v.strip('"')
    except OSError:
        pass
    p.form.addRow("System:", QtWidgets.QLabel(os_rel.get("PRETTY_NAME", "btogsOS")))
    p.form.addRow("Tools:", QtWidgets.QLabel(VERSION))
    out = QtWidgets.QPlainTextEdit(); out.setReadOnly(True); out.setMinimumHeight(220)
    f = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont); out.setFont(f)
    run = QtWidgets.QPushButton("Run diagnostics (btosctl doctor)")
    run.clicked.connect(lambda: out.setPlainText(subprocess.run(["btosctl", "doctor"], capture_output=True,
                                                                text=True).stdout))
    p.form.addRow("", run); p.form.addRow(out)
    p.end()
    return p


class Window(QtWidgets.QMainWindow):
    PAGES = [("presets", "Presets", "preferences-desktop-theme-global", preset_page),
             ("dock", "Dock", "preferences-desktop-plasma", dock_page),
             ("tray", "Tray & Clock", "preferences-system-time", tray_page),
             ("startmenu", "Start Menu", "start-here-kde", menu_page),
             ("appearance", "Appearance", "preferences-desktop-color", appearance_page),
             ("software", "Software", "plasmadiscover", software_page),
             ("drivers", "Drivers", "preferences-desktop-display", drivers_page),
             ("about", "About", "help-about", about_page)]

    def __init__(self, start: str = "presets") -> None:
        super().__init__()
        self.s = Settings.load()
        self.saved = copy.deepcopy(self.s)
        self.worker: ApplyThread | None = None
        self.setWindowTitle("BtOS Settings")
        self.setWindowIcon(QtGui.QIcon(LOGO) if Path(LOGO).exists() else QtGui.QIcon.fromTheme("preferences-system"))
        self.resize(900, 640)

        central = QtWidgets.QWidget(); root = QtWidgets.QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)
        self.nav = QtWidgets.QListWidget(); self.nav.setFixedWidth(200); self.nav.setIconSize(QtCore.QSize(22, 22))
        self.nav.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.stack = QtWidgets.QStackedWidget()
        self.pages: list[Page] = []
        for key, label, icon, factory in self.PAGES:
            it = QtWidgets.QListWidgetItem(QtGui.QIcon.fromTheme(icon), label)
            it.setData(Qt.ItemDataRole.UserRole, key); it.setSizeHint(QtCore.QSize(180, 38))
            self.nav.addItem(it)
            page = factory(self); self.pages.append(page); self.stack.addWidget(page)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        right = QtWidgets.QVBoxLayout(); right.setContentsMargins(0, 0, 0, 0); right.setSpacing(0)
        right.addWidget(self.stack, 1)

        bar = QtWidgets.QFrame(); bar.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        hb = QtWidgets.QHBoxLayout(bar); hb.setContentsMargins(16, 10, 16, 12)
        self.status = QtWidgets.QLabel(""); self.status.setWordWrap(True)
        self.revert_btn = QtWidgets.QPushButton(QtGui.QIcon.fromTheme("edit-undo"), "Revert")
        self.apply_btn = QtWidgets.QPushButton(QtGui.QIcon.fromTheme("dialog-ok-apply"), "Apply")
        self.apply_btn.setDefault(True)
        self.revert_btn.clicked.connect(self.revert); self.apply_btn.clicked.connect(self.apply)
        hb.addWidget(self.status, 1); hb.addWidget(self.revert_btn); hb.addWidget(self.apply_btn)
        right.addWidget(bar)
        sep = QtWidgets.QFrame(); sep.setFrameShape(QtWidgets.QFrame.Shape.VLine)
        root.addWidget(self.nav); root.addWidget(sep); root.addLayout(right, 1)
        self.setCentralWidget(central)

        QtGui.QShortcut(QtGui.QKeySequence("Ctrl+S"), self, activated=self.apply)
        self.load_controls()
        keys = [k for k, *_ in self.PAGES]
        self.nav.setCurrentRow(keys.index(start) if start in keys else 0)
        if not kde.in_plasma():
            self.status.setText("Not in a Plasma session: settings will be saved and applied at next login.")

    # ── state ──
    def load_controls(self) -> None:
        self.loading = True
        for p in self.pages:
            p.load()
        self.loading = False
        self.update_buttons()

    def change(self, sec: str, key: str, value: str) -> None:
        if self.loading:
            return
        self.s.data.setdefault(sec, {})[key] = str(value)
        self.update_buttons()

    def changed_keys(self) -> set[tuple[str, str]]:
        out = set()
        for sec, keys in DEFAULTS.items():
            for k in keys:
                if self.s.get(sec, k) != self.saved.get(sec, k):
                    out.add((sec, k))
        return out

    def update_buttons(self) -> None:
        dirty = bool(self.changed_keys())
        busy = self.worker is not None
        self.apply_btn.setEnabled(dirty and not busy)
        self.revert_btn.setEnabled(dirty and not busy)
        if dirty and not busy:
            self.status.setText(f"{len(self.changed_keys())} unsaved change(s)")

    def revert(self) -> None:
        self.s = copy.deepcopy(self.saved)
        self.load_controls()
        self.status.setText("Reverted.")

    # ── apply ──
    def apply(self, parts: list[str] | None = None, keep_launchers: bool = True) -> None:
        errs = validate(self.s)
        if errs:
            QtWidgets.QMessageBox.warning(self, "Check these settings", "\n".join(errs))
            return
        parts = parts or core.parts_for_changes(self.changed_keys())
        self.s.save()
        self.saved = copy.deepcopy(self.s)
        if not kde.in_plasma():
            self.status.setText("Saved. Applies at next login.")
            self.update_buttons()
            return
        self.status.setText("Applying…")
        QtWidgets.QApplication.setOverrideCursor(Qt.CursorShape.BusyCursor)
        self.worker = ApplyThread(self.s, parts)
        self.worker.done.connect(self.applied)
        self.worker.start()
        self.update_buttons()

    def applied(self, rep: kde.Report) -> None:
        QtWidgets.QApplication.restoreOverrideCursor()
        self.worker = None
        self.status.setText(rep.text().replace("\n", " · "))
        if rep.errors:
            QtWidgets.QMessageBox.warning(self, "Some settings were not applied", rep.text())
        self.update_buttons()

    def apply_preset(self, name: str) -> None:
        self.s.apply_preset(name)
        self.load_controls()
        self.apply(parts=["effects", "dock"])


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="btos-settings")
    ap.add_argument("--page", default="presets", help="presets|dock|tray|startmenu|appearance|software|drivers|about")
    a, rest = ap.parse_known_args(argv)
    QtWidgets.QApplication.setDesktopFileName("org.btogsos.settings")
    app = QtWidgets.QApplication([sys.argv[0], *rest])
    app.setApplicationName("BtOS Settings")
    app.setApplicationVersion(VERSION)
    w = Window(a.page)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
