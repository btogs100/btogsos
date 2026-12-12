#!/usr/bin/env python3
"""btogs Cleaner: free up disk space, and see what's using it.

Clean tab: app caches, thumbnails, the Trash, downloaded package files, packages nothing
needs any more, old system logs and unused Flatpak runtimes. Each shows its size first;
tick what to clean. Things outside your home folder go through one password prompt
(pkexec + a helper that only knows these fixed actions).

Space tab: the biggest folders in your home folder, with a button to open each one.
Works on the Debian (apt) and Arch (pacman) editions of btogsOS.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

Qt = QtCore.Qt
HOME = Path.home()
CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache"))
TRASH = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local/share")) / "Trash"
HELPER = str(Path(__file__).resolve().parent / "btogs-cleaner-helper")   # /usr/lib/btogs-cleaner on btogsOS
ARCH = Path("/etc/arch-release").exists()
PKG_CACHE = Path("/var/cache/pacman/pkg" if ARCH else "/var/cache/apt/archives")

C = dict(base="#1E1F22", surface="#2A2C30", surface2="#323439", border="#3A3C41", text="#C9CBCF",
         strong="#E2E3E5", muted="#9A9DA3", accent="#FF7A1A", accent_hover="#FF9447", focus="#2EC4D6")
QSS = f"""
QWidget {{ background: {C['base']}; color: {C['text']}; font-size: 10.5pt; }}
#title {{ color: {C['strong']}; font-size: 18pt; font-weight: 600; }}
#muted {{ color: {C['muted']}; }}
#row {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: 8px; }}
#row QLabel, #row QCheckBox {{ background: transparent; }}
#size {{ color: {C['strong']}; font-weight: 600; }}
QCheckBox {{ color: {C['strong']}; font-weight: 600; spacing: 10px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border: 1px solid {C['border']}; border-radius: 4px; background: {C['surface2']}; }}
QCheckBox::indicator:checked {{ background: {C['accent']}; border-color: {C['accent']}; }}
QCheckBox::indicator:disabled {{ background: {C['base']}; }}
QPushButton {{ background: transparent; border: 1px solid {C['border']}; border-radius: 5px; padding: 7px 16px; color: {C['strong']}; }}
QPushButton:hover, QPushButton:focus {{ border-color: {C['focus']}; }}
QPushButton#primary {{ background: {C['accent']}; border: 0; color: {C['base']}; font-weight: 600; }}
QPushButton#primary:hover {{ background: {C['accent_hover']}; }}
QPushButton#primary:disabled {{ background: {C['border']}; color: {C['muted']}; }}
QProgressBar {{ background: {C['surface2']}; border: 0; border-radius: 5px; height: 10px; text-align: center; }}
QProgressBar::chunk {{ background: {C['focus']}; border-radius: 5px; }}
QTabWidget::pane {{ border: 0; }}
QTabBar::tab {{ background: transparent; color: {C['muted']}; padding: 8px 16px; border: 0; }}
QTabBar::tab:selected {{ color: {C['strong']}; border-bottom: 2px solid {C['accent']}; }}
QTreeWidget {{ background: {C['surface']}; border: 1px solid {C['border']}; border-radius: 8px; }}
QHeaderView::section {{ background: {C['surface2']}; color: {C['muted']}; border: 0; padding: 6px; }}
"""


def human(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n} B"


def dir_size(p: Path, skip: Path | None = None) -> int:
    total = 0
    for root, dirs, files in os.walk(p, onerror=lambda e: None):
        if skip is not None and Path(root) == skip.parent:
            dirs[:] = [d for d in dirs if Path(root, d) != skip]
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total


def run(cmd: list[str], timeout: int = 60) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def orphan_packages() -> list[str]:
    if ARCH:
        return run(["pacman", "-Qtdq"]).split()
    out = run(["apt-get", "-s", "autoremove", "--purge"])
    return [ln.split()[1] for ln in out.splitlines() if ln.startswith(("Remv ", "Purg "))]


def journal_bytes() -> int:
    total = 0
    for d in (Path("/var/log/journal"), Path("/run/log/journal")):
        if d.exists():
            total += dir_size(d)
    return total


def flatpak_unused() -> list[str]:
    if not shutil.which("flatpak"):
        return []
    out = run(["flatpak", "uninstall", "--unused", "--assumeno"], timeout=30)
    return [ln.split()[1] for ln in out.splitlines() if ln.strip()[:1].isdigit() and len(ln.split()) > 1]


class Item:
    def __init__(self, key, title, text, root, measure):
        self.key, self.title, self.text, self.root, self.measure = key, title, text, root, measure
        self.size = 0
        self.detail = ""


ITEMS = [
    Item("thumbs", "Thumbnails", "Small previews of your pictures and videos. Made again when needed.", False,
         lambda: (dir_size(CACHE / "thumbnails"), "")),
    Item("cache", "App caches", "Temporary files apps keep to start faster. Safe to clear; apps rebuild them.", False,
         lambda: (dir_size(CACHE, skip=CACHE / "thumbnails"), "")),
    Item("trash", "Trash", "Files you deleted. Cleaning empties the Trash for good.", False,
         lambda: (dir_size(TRASH), "")),
    Item("pkgcache", "Downloaded package files",
         "Copies of installed updates kept after installing." + (" Keeps the newest copy of each." if ARCH else ""), True,
         lambda: (dir_size(PKG_CACHE), "")),
    Item("orphans", "Packages nothing needs", "Packages that were installed for something since removed.", True,
         lambda: (lambda o: (0, f"{len(o)} package{'s' * (len(o) != 1)}" if o else "none"))(orphan_packages())),
    Item("logs", "Old system logs", "Keeps the most recent 50 MB of the system log.", True,
         lambda: (max(journal_bytes() - 50 * 1024 * 1024, 0), "")),
    Item("flatpak", "Unused Flatpak runtimes", "Shared parts no installed Flatpak app uses any more.", True,
         lambda: (lambda u: (0, f"{len(u)} runtime{'s' * (len(u) != 1)}" if u else "none"))(flatpak_unused())),
]


class Scanner(QtCore.QThread):
    measured = QtCore.pyqtSignal(int, int, str)

    def run(self) -> None:
        for i, it in enumerate(ITEMS):
            try:
                size, detail = it.measure()
            except Exception:  # noqa: BLE001 - a failed measurement just shows "unknown"
                size, detail = 0, "unknown"
            self.measured.emit(i, size, detail)


class Cleaner(QtCore.QThread):
    finished_text = QtCore.pyqtSignal(str)

    def __init__(self, keys: list[str]) -> None:
        super().__init__()
        self.keys = keys

    def run(self) -> None:
        notes = []
        for key, path in (("thumbs", CACHE / "thumbnails"), ("trash", TRASH)):
            if key in self.keys:
                self._empty(path)
        if "cache" in self.keys:
            for child in CACHE.iterdir() if CACHE.exists() else []:
                if child.name != "thumbnails":
                    self._remove(child)
        if "flatpak" in self.keys and shutil.which("flatpak"):
            run(["flatpak", "uninstall", "--unused", "--user", "-y", "--noninteractive"], timeout=600)
        root = [k for k in self.keys if k in ("pkgcache", "orphans", "logs", "flatpak")]
        if root:
            r = subprocess.run(["pkexec", HELPER, *root], capture_output=True, text=True)
            if r.returncode in (126, 127):
                notes.append("System items were skipped (no password given).")
            elif r.returncode != 0:
                notes.append("Some system items couldn't be cleaned: " + (r.stderr.strip().splitlines() or ["?"])[-1])
        self.finished_text.emit(" ".join(notes))

    def _empty(self, path: Path) -> None:
        if path.exists():
            for child in path.iterdir():
                self._remove(child)

    @staticmethod
    def _remove(p: Path) -> None:
        try:
            if p.is_dir() and not p.is_symlink():
                shutil.rmtree(p, ignore_errors=True)
            else:
                p.unlink(missing_ok=True)
        except OSError:
            pass


class Window(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("btogs Cleaner")
        self.setWindowIcon(QtGui.QIcon.fromTheme("btogs-cleaner", QtGui.QIcon.fromTheme("edit-clear-all")))
        self.resize(760, 640)
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(26, 22, 26, 20); lay.setSpacing(10)
        t = QtWidgets.QLabel("btogs Cleaner"); t.setObjectName("title"); lay.addWidget(t)
        self.disk = QtWidgets.QLabel(); self.disk.setObjectName("muted"); lay.addWidget(self.disk)
        self.bar = QtWidgets.QProgressBar(); self.bar.setTextVisible(False); self.bar.setFixedHeight(10); lay.addWidget(self.bar)
        tabs = QtWidgets.QTabWidget(); lay.addWidget(tabs, 1)
        tabs.addTab(self.clean_tab(), "Clean")
        tabs.addTab(self.space_tab(), "What's using space")
        tabs.currentChanged.connect(lambda i: i == 1 and not self.tree.topLevelItemCount() and self.scan_home())
        self.update_disk()
        self.scan()

    # ── Clean tab ──
    def clean_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget(); lay = QtWidgets.QVBoxLayout(w); lay.setContentsMargins(0, 10, 0, 0); lay.setSpacing(8)
        self.checks, self.sizes = [], []
        for it in ITEMS:
            row = QtWidgets.QFrame(); row.setObjectName("row")
            rl = QtWidgets.QHBoxLayout(row); rl.setContentsMargins(14, 10, 14, 10)
            col = QtWidgets.QVBoxLayout(); col.setSpacing(2)
            cb = QtWidgets.QCheckBox(it.title + ("  🔒" if it.root else "")); cb.setChecked(not it.root and it.key != "trash")
            cb.setToolTip("Asks for your password" if it.root else "")
            d = QtWidgets.QLabel(it.text); d.setObjectName("muted"); d.setWordWrap(True)
            col.addWidget(cb); col.addWidget(d)
            size = QtWidgets.QLabel("…"); size.setObjectName("size"); size.setMinimumWidth(90)
            size.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            rl.addLayout(col, 1); rl.addWidget(size)
            lay.addWidget(row)
            self.checks.append(cb); self.sizes.append(size)
            cb.toggled.connect(self.update_total)
        lay.addStretch(1)
        foot = QtWidgets.QHBoxLayout()
        self.total = QtWidgets.QLabel("Measuring…"); self.total.setObjectName("muted")
        self.go = QtWidgets.QPushButton("Clean selected"); self.go.setObjectName("primary"); self.go.setEnabled(False)
        self.go.clicked.connect(self.clean)
        rescan = QtWidgets.QPushButton("Measure again"); rescan.clicked.connect(self.scan)
        foot.addWidget(self.total, 1); foot.addWidget(rescan); foot.addWidget(self.go)
        lay.addLayout(foot)
        return w

    def scan(self) -> None:
        self.go.setEnabled(False); self.total.setText("Measuring…")
        for s in self.sizes:
            s.setText("…")
        self.scanner = Scanner(); self.scanner.measured.connect(self.measured)
        self.scanner.finished.connect(lambda: (self.go.setEnabled(True), self.update_total()))
        self.scanner.start()

    def measured(self, i: int, size: int, detail: str) -> None:
        it = ITEMS[i]; it.size, it.detail = size, detail
        self.sizes[i].setText(detail or human(size))
        if detail == "none" or (not detail and size == 0):
            self.checks[i].setChecked(False)

    def update_total(self) -> None:
        total = sum(it.size for it, cb in zip(ITEMS, self.checks) if cb.isChecked())
        n = sum(cb.isChecked() for cb in self.checks)
        self.total.setText(f"About {human(total)} can be freed from {n} selected" if n else "Nothing selected")
        scanner = getattr(self, "scanner", None)
        self.go.setEnabled(n > 0 and scanner is not None and not scanner.isRunning())

    def clean(self) -> None:
        keys = [it.key for it, cb in zip(ITEMS, self.checks) if cb.isChecked()]
        if "trash" in keys and QtWidgets.QMessageBox.question(
                self, "Empty the Trash?", "Files in the Trash will be deleted for good.") != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        before = shutil.disk_usage("/").free
        self.go.setEnabled(False); self.total.setText("Cleaning…")
        self.worker = Cleaner(keys)
        self.worker.finished_text.connect(lambda note: self.cleaned(before, note))
        self.worker.start()

    def cleaned(self, before: int, note: str) -> None:
        freed = max(shutil.disk_usage("/").free - before, 0)
        self.update_disk()
        QtWidgets.QMessageBox.information(self, "btogs Cleaner", f"Freed {human(freed)}." + (f"\n\n{note}" if note else ""))
        self.scan()

    def update_disk(self) -> None:
        u = shutil.disk_usage("/")
        self.disk.setText(f"{human(u.free)} free of {human(u.total)} on this computer")
        self.bar.setMaximum(1000); self.bar.setValue(int(1000 * u.used / u.total))

    # ── Space tab ──
    def space_tab(self) -> QtWidgets.QWidget:
        w = QtWidgets.QWidget(); lay = QtWidgets.QVBoxLayout(w); lay.setContentsMargins(0, 10, 0, 0)
        hint = QtWidgets.QLabel("The biggest folders in your home folder. Double-click one to open it.")
        hint.setObjectName("muted"); lay.addWidget(hint)
        self.tree = QtWidgets.QTreeWidget(); self.tree.setHeaderLabels(["Folder", "Size"]); self.tree.setRootIsDecorated(False)
        self.tree.header().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.tree.itemDoubleClicked.connect(
            lambda item, _c: QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(item.data(0, Qt.ItemDataRole.UserRole))))
        lay.addWidget(self.tree, 1)
        b = QtWidgets.QPushButton("Measure again"); b.clicked.connect(self.scan_home)
        lay.addWidget(b, 0, Qt.AlignmentFlag.AlignRight)
        return w

    def scan_home(self) -> None:
        self.tree.clear()
        item = QtWidgets.QTreeWidgetItem(["Measuring…", ""]); self.tree.addTopLevelItem(item)
        self.home_scan = HomeScan(); self.home_scan.done.connect(self.home_done); self.home_scan.start()

    def home_done(self, rows: list) -> None:
        self.tree.clear()
        for path, size in rows[:20]:
            it = QtWidgets.QTreeWidgetItem([str(path).replace(str(HOME), "~", 1), human(size)])
            it.setData(0, Qt.ItemDataRole.UserRole, str(path))
            it.setTextAlignment(1, Qt.AlignmentFlag.AlignRight)
            self.tree.addTopLevelItem(it)


class HomeScan(QtCore.QThread):
    done = QtCore.pyqtSignal(list)

    def run(self) -> None:
        rows = []
        for child in HOME.iterdir():
            if child.is_dir() and not child.is_symlink():
                rows.append((child, dir_size(child)))
                if child.name in (".cache", ".local", ".var", ".config"):
                    for sub in child.iterdir():
                        if sub.is_dir() and not sub.is_symlink():
                            rows.append((sub, dir_size(sub)))
        rows.sort(key=lambda r: r[1], reverse=True)
        self.done.emit(rows)


def main() -> None:
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("btogs Cleaner"); app.setDesktopFileName("btogs-cleaner")
    app.setStyleSheet(QSS)
    w = Window(); w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
