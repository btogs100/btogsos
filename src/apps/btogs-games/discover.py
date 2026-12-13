"""btogs Games: Discover, a shelf of free games from the system's own repositories.

The catalogue (catalog.json) lists each game's package name(s) for Debian and Arch. Discover
asks the package manager which of them it can install (games the repositories don't offer are
hidden), whether they're installed, and how big they are. Installing and removing go through
btogs-games-helper with pkexec, which only accepts names from the same catalogue.
"""
from __future__ import annotations

import json
import re
import shlex
import shutil
import sys
import subprocess
import time
from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

from common import CARD, CYAN, LINE, MUTED, ORANGE, PANEL

Qt = QtCore.Qt
HERE = Path(__file__).resolve().parent
CATALOG = json.loads((HERE / "catalog.json").read_text())["games"]
HELPER = HERE / "btogs-games-helper"
ARCH = shutil.which("pacman") is not None and shutil.which("apt-cache") is None   # Arch, Manjaro, EndeavourOS…
SUPPORTED = ARCH or shutil.which("apt-cache") is not None                          # …or Debian, Ubuntu, Mint…


def _run(cmd, timeout=60):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                              env={"LANG": "C", "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(Path.home())})
    except (OSError, subprocess.TimeoutExpired):
        return None


# ── Arch: a private copy of the package lists ──
# Arch install images ship without pacman's sync databases (mkarchiso deletes them), so on a
# fresh system "pacman -Si" knows nothing until someone runs "pacman -Sy". Discover keeps its
# own copy, the way checkupdates does: fakeroot pacman -Sy into a folder in ~/.cache, with the
# real local database linked in. No password, and the system's own lists are never touched
# (so no partial-upgrade risk). Refreshed when older than six hours.
PACDB = Path.home() / ".cache/btogs-games/pacman"


def arch_dbpath() -> str | None:
    """--dbpath to use for "pacman -Si", or None for the system's own."""
    sysdb = list(Path("/var/lib/pacman/sync").glob("*.db"))
    if sysdb and time.time() - max(p.stat().st_mtime for p in sysdb) < 3 * 86400:
        return None                                   # the system's lists are recent enough
    if not shutil.which("fakeroot"):
        return None
    try:
        (PACDB / "sync").mkdir(parents=True, exist_ok=True)
        local = PACDB / "local"
        if not local.is_symlink():
            if local.exists():
                shutil.rmtree(local)
            local.symlink_to("/var/lib/pacman/local")
    except OSError:
        return None
    dbs = list((PACDB / "sync").glob("*.db"))
    if not dbs or time.time() - min(p.stat().st_mtime for p in dbs) > 6 * 3600:
        # pacman 7 downloads as the "alpm" user inside a filesystem sandbox, which can't write
        # to a folder in our home; Arch's own checkupdates turns that sandbox off the same way.
        base = ["fakeroot", "--", "pacman", "-Sy", "--dbpath", str(PACDB), "--logfile", "/dev/null"]
        r = _run(base[:4] + ["--disable-sandbox-filesystem"] + base[4:], timeout=180)
        if r is not None and r.returncode and "disable-sandbox" in (r.stderr or ""):
            r = _run(base, timeout=180)                  # an older pacman without that option
        if r is not None and r.returncode:
            print("btogs Games: couldn't load the package lists:", (r.stderr or "").strip()[-300:], file=sys.stderr)
    return str(PACDB) if list((PACDB / "sync").glob("*.db")) else None


def lists_missing() -> bool:
    """True when the package manager has no package lists to look games up in."""
    if ARCH:
        return not list(Path("/var/lib/pacman/sync").glob("*.db")) and not list((PACDB / "sync").glob("*.db"))
    return not list(Path("/var/lib/apt/lists").glob("*_Packages*"))


EXTRAS = ("-data", "-common")   # big games keep their data in packages named like this


def query(names: list[str]) -> dict:
    """{package: {"available": bool, "installed": bool, "size": "about 123 MB" or ""}}
    The size counts the game's own -data / -common packages too, when the repositories have them."""
    info = _query(names)
    avail = [n for n in names if info[n]["available"]]
    extra = _query([n + e for n in avail for e in EXTRAS])
    for n in avail:
        mib = info[n]["mib"] + sum(extra[n + e]["mib"] for e in EXTRAS if extra[n + e]["available"])
        info[n]["size"] = f"about {human(mib, 'MiB')}" if mib else ""
    for v in info.values():
        v.pop("mib", None)
    return info


def _query(names: list[str]) -> dict:
    info = {n: {"available": False, "installed": False, "size": "", "mib": 0.0} for n in names}
    if not names:
        return info
    if ARCH:
        db = arch_dbpath()
        r = _run(["pacman", "-Si", *(["--dbpath", db] if db else []), *names])
        if r:
            for block in r.stdout.split("\n\n"):
                m = re.search(r"^Name\s*:\s*(\S+)", block, re.M)
                if m and m.group(1) in info:
                    info[m.group(1)]["available"] = True
                    sz = re.search(r"^Installed Size\s*:\s*([\d.]+)\s*(\S+)", block, re.M)
                    if sz:
                        info[m.group(1)]["mib"] = to_mib(float(sz.group(1)), sz.group(2))
        r = _run(["pacman", "-Q", *names])
        if r:
            for line in r.stdout.splitlines():
                n = line.split()[0] if line.split() else ""
                if n in info:
                    info[n]["installed"] = True
    else:
        r = _run(["apt-cache", "policy", *names])
        if r:
            for block in re.split(r"^(?=\S+:$)", r.stdout, flags=re.M):
                m = re.match(r"(\S+):\n", block)
                if not m or m.group(1) not in info:
                    continue
                n = m.group(1)
                inst = re.search(r"Installed:\s*(\S+)", block)
                cand = re.search(r"Candidate:\s*(\S+)", block)
                info[n]["installed"] = bool(inst and inst.group(1) != "(none)")
                info[n]["available"] = bool(cand and cand.group(1) != "(none)") or info[n]["installed"]
        avail = [n for n in names if info[n]["available"]]
        if avail:
            r = _run(["apt-cache", "show", "--no-all-versions", *avail])
            if r:
                for block in r.stdout.split("\n\n"):
                    m = re.search(r"^Package:\s*(\S+)", block, re.M)
                    sz = re.search(r"^Installed-Size:\s*(\d+)", block, re.M)
                    if m and sz and m.group(1) in info:
                        info[m.group(1)]["mib"] = to_mib(int(sz.group(1)), "KiB")
    return info


def to_mib(value: float, unit: str) -> float:
    return value * {"B": 1 / 1048576, "KiB": 1 / 1024, "MiB": 1, "GiB": 1024}.get(unit, 1)


def human(value: float, unit: str) -> str:
    mib = to_mib(value, unit)
    return f"{mib / 1024:.1f} GB" if mib >= 1024 else f"{max(1, round(mib))} MB"


# ── web games: one HTML page each, played in the browser or kept as an offline copy ──
WEBDIR = Path.home() / ".local/share/btogs-games/web"
APPS = Path.home() / ".local/share/applications"


def web_file(g) -> Path:
    return WEBDIR / f"{g['id']}.html"


def web_online(url: str) -> bool:
    import urllib.request
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "btogs-games"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return 200 <= r.status < 400
    except Exception:
        return False


def web_install(g) -> str | None:
    """Download the game page and add a menu launcher. Returns an error message, or None."""
    import urllib.request
    try:
        req = urllib.request.Request(g["web"], headers={"User-Agent": "btogs-games"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        WEBDIR.mkdir(parents=True, exist_ok=True)
        web_file(g).write_bytes(data)
        APPS.mkdir(parents=True, exist_ok=True)
        (APPS / f"btogs-web-{g['id']}.desktop").write_text(
            "[Desktop Entry]\nType=Application\n"
            f"Name={g['name']}\nComment={g['blurb']}\n"
            f"Exec=xdg-open {web_file(g)}\nIcon=btogs-games\nCategories=Game;\n", encoding="utf-8")
        return None
    except Exception as e:
        return str(e)


def web_remove(g):
    for f in (web_file(g), APPS / f"btogs-web-{g['id']}.desktop"):
        try:
            f.unlink()
        except OSError:
            pass


class Prober(QtCore.QThread):
    done = QtCore.pyqtSignal(dict)

    def run(self):
        key = "arch" if ARCH else "debian"
        info = query(sorted({n for g in CATALOG for n in g.get(key, [])})) if SUPPORTED else {}
        for g in CATALOG:
            if "web" in g:
                have = web_file(g).exists()
                info["web:" + g["id"]] = {"available": have or web_online(g["web"]), "installed": have,
                                         "size": "plays in your browser"}
        self.done.emit(info)


def game_icon(g, size=48) -> QtGui.QPixmap:
    for name in g.get("icon", []) + [g["id"]]:
        ic = QtGui.QIcon.fromTheme(name)
        if not ic.isNull():
            return ic.pixmap(size, size)
    # no icon in the theme: a tile with the game's initial
    pm = QtGui.QPixmap(size, size); pm.fill(Qt.GlobalColor.transparent)
    p = QtGui.QPainter(pm); p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    hue = sum(map(ord, g["id"])) * 47 % 360
    p.setBrush(QtGui.QColor.fromHsv(hue, 150, 210)); p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QtCore.QRectF(2, 2, size - 4, size - 4), 10, 10)
    p.setPen(QtGui.QColor("#1E1F22")); f = p.font(); f.setPixelSize(int(size * .5)); f.setBold(True); p.setFont(f)
    p.drawText(QtCore.QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, g["name"][0])
    p.end()
    return pm


class GameCard(QtWidgets.QFrame):
    action = QtCore.pyqtSignal(str, str)   # (verb, game id)

    def __init__(self, g):
        super().__init__()
        self.g = g
        self.setObjectName("gcard")
        self.setStyleSheet(f"#gcard {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 8px; }}"
                           f"#gcard QLabel {{ background: transparent; }}"
                           f"#gcard #gname {{ font-size: 12pt; font-weight: 600; }}"
                           f"#gcard #gmeta {{ color: {MUTED}; font-size: 9pt; }}")
        lay = QtWidgets.QHBoxLayout(self); lay.setContentsMargins(14, 12, 14, 12); lay.setSpacing(12)
        ic = QtWidgets.QLabel(); ic.setPixmap(game_icon(g)); ic.setFixedSize(52, 52)
        ic.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(ic)
        col = QtWidgets.QVBoxLayout(); col.setSpacing(2)
        n = QtWidgets.QLabel(g["name"]); n.setObjectName("gname"); col.addWidget(n)
        self.meta = QtWidgets.QLabel(g["category"]); self.meta.setObjectName("gmeta"); col.addWidget(self.meta)
        b = QtWidgets.QLabel(g["blurb"]); b.setWordWrap(True); col.addWidget(b)
        self.status = QtWidgets.QLabel(""); self.status.setObjectName("gmeta"); self.status.hide(); col.addWidget(self.status)
        self.bar = QtWidgets.QProgressBar(); self.bar.setRange(0, 0); self.bar.setTextVisible(False); self.bar.hide()
        col.addWidget(self.bar)
        lay.addLayout(col, 1)
        btns = QtWidgets.QVBoxLayout(); btns.setSpacing(6)
        self.main = QtWidgets.QPushButton("Install"); self.main.setObjectName("primary"); self.main.setMinimumWidth(96)
        self.main.clicked.connect(lambda: self.action.emit("play" if self.installed else "install", g["id"]))
        self.remove = QtWidgets.QPushButton("Remove"); self.remove.setObjectName("danger"); self.remove.hide()
        self.remove.clicked.connect(lambda: self.action.emit("remove", g["id"]))
        btns.addWidget(self.main); btns.addWidget(self.remove); btns.addStretch(1)
        lay.addLayout(btns)
        self.installed = False

    def set_state(self, installed: bool, size: str, busy: str = ""):
        self.installed = installed
        where = size if "web" in self.g else (size and f"{size} on disk")
        self.meta.setText(" · ".join(x for x in (self.g["category"], where) if x))
        self.main.setText("Play" if installed else "Install")
        self.main.setObjectName("primary" if not installed else "")
        self.main.setStyleSheet(f"background: {CYAN}; border-color: {CYAN}; color: #1E1F22; font-weight: 600;" if installed else "")
        self.main.style().unpolish(self.main); self.main.style().polish(self.main)
        self.remove.setVisible(installed and not busy)
        self.main.setEnabled(not busy)
        self.bar.setVisible(bool(busy)); self.status.setVisible(bool(busy)); self.status.setText(busy)


class DiscoverPage(QtWidgets.QWidget):
    installed_changed = QtCore.pyqtSignal()

    def __init__(self):
        super().__init__()
        self.info, self.cards, self.proc, self.busy_id = {}, {}, None, None
        lay = QtWidgets.QVBoxLayout(self); lay.setContentsMargins(24, 20, 24, 16); lay.setSpacing(12)
        top = QtWidgets.QHBoxLayout()
        t = QtWidgets.QLabel("Discover"); t.setObjectName("title"); top.addWidget(t)
        top.addStretch(1)
        self.search = QtWidgets.QLineEdit(); self.search.setPlaceholderText("Search games…")
        self.search.setClearButtonEnabled(True); self.search.setFixedWidth(240)
        self.search.textChanged.connect(self.filter)
        top.addWidget(self.search)
        self.refresh_btn = QtWidgets.QPushButton("Refresh")
        self.refresh_btn.setToolTip("Reload the list of games your system can install")
        self.refresh_btn.clicked.connect(self.refresh_lists)
        top.addWidget(self.refresh_btn)
        lay.addLayout(top)
        sub = QtWidgets.QLabel("Free games from your system's own software sources. Installing asks for your password.")
        sub.setObjectName("help"); lay.addWidget(sub)
        chips = QtWidgets.QHBoxLayout(); chips.setSpacing(6)
        self.cat = "All"; self.chips = {}
        for c in ["All"] + sorted({g["category"] for g in CATALOG}):
            b = QtWidgets.QPushButton(c); b.setCheckable(True); b.setChecked(c == "All")
            b.clicked.connect(lambda _=False, c=c: self.set_cat(c)); chips.addWidget(b); self.chips[c] = b
        chips.addStretch(1)
        lay.addLayout(chips)
        self.note = QtWidgets.QLabel("Checking which games your system can install…"); self.note.setObjectName("help")
        lay.addWidget(self.note)
        scroll = QtWidgets.QScrollArea(); scroll.setWidgetResizable(True)
        holder = QtWidgets.QWidget(); self.grid = QtWidgets.QGridLayout(holder)
        self.grid.setContentsMargins(0, 0, 6, 0); self.grid.setSpacing(12)
        scroll.setWidget(holder)
        lay.addWidget(scroll, 1)
        for g in CATALOG:
            card = GameCard(g); card.action.connect(self.on_action); card.hide()
            self.cards[g["id"]] = card
        self.layout_cards()
        self.chip_style()
        self.probe()

    # ── state ──
    def pkg_for(self, g):
        """The package name the system offers for this game (or None)."""
        if "web" in g:
            return "web:" + g["id"] if self.info.get("web:" + g["id"], {}).get("available") else None
        for n in g.get("arch" if ARCH else "debian", []):
            if self.info.get(n, {}).get("installed") or self.info.get(n, {}).get("available"):
                return n
        return None

    def probe(self):
        self.prober = Prober(); self.prober.done.connect(self.got_info); self.prober.start()

    def got_info(self, info):
        self.info = info
        shown = 0
        for g in CATALOG:
            card, pkg = self.cards[g["id"]], self.pkg_for(g)
            card.available = pkg is not None
            if pkg:
                shown += 1
                i = info[pkg]
                card.set_state(i["installed"], i["size"], "Working…" if self.busy_id == g["id"] else "")
        if SUPPORTED and lists_missing():
            self.note.setText("Your system hasn't loaded its list of software yet. Press Load the game list "
                              "(it asks for your password once), or check your internet connection.")
            self.refresh_btn.setText("Load the game list")
        elif not SUPPORTED:
            self.note.setText("Discover installs games with apt or pacman, so it works on Debian, Ubuntu, Mint and "
                              "Arch-based systems. On this system, look for these games in your software centre.")
        elif shown:
            self.note.setText(f"{shown} games ready to install from your software sources.")
        else:
            self.note.setText("Couldn't find these games in your software sources. Check your internet "
                              "connection, then press Refresh.")
        self.filter()
        self.installed_changed.emit()

    def installed_games(self):
        return [g for g in CATALOG if (pkg := self.pkg_for(g)) and self.info[pkg]["installed"]]

    # ── layout / filtering ──
    def layout_cards(self):
        cols = 2 if self.width() > 860 else 1
        vis = [c for c in self.cards.values() if getattr(c, "available", False) and self.matches(c.g)]
        while self.grid.count():
            self.grid.takeAt(0)
        for card in self.cards.values():
            card.setVisible(card in vis)
        for i, card in enumerate(vis):
            self.grid.addWidget(card, i // cols, i % cols)
        self.grid.setRowStretch(len(vis) // cols + 1, 1)

    def matches(self, g):
        q = self.search.text().strip().lower()
        return (self.cat == "All" or g["category"] == self.cat) and (not q or q in (g["name"] + " " + g["blurb"] + " " + g["category"]).lower())

    def filter(self):
        self.layout_cards()

    def set_cat(self, c):
        self.cat = c
        for k, b in self.chips.items():
            b.setChecked(k == c)
        self.chip_style(); self.filter()

    def chip_style(self):
        for k, b in self.chips.items():
            b.setStyleSheet("QPushButton { border-radius: 13px; padding: 4px 12px; }"
                            + (f"QPushButton {{ background: {ORANGE}; border-color: {ORANGE}; color: #1E1F22; font-weight: 600; }}"
                               if k == self.cat else f"QPushButton {{ background: {PANEL}; }}"))

    def resizeEvent(self, e):
        super().resizeEvent(e); self.layout_cards()

    # ── actions ──
    def on_action(self, verb, gid):
        g = next(x for x in CATALOG if x["id"] == gid)
        if verb == "play":
            launch(g, self)
            return
        if self.proc is not None:
            QtWidgets.QMessageBox.information(self, "btogs Games", "Another game is still being installed or removed. "
                                              "Try again when it's done.")
            return
        pkg = self.pkg_for(g)
        if verb == "remove" and QtWidgets.QMessageBox.question(
                self, "Remove game", f"Remove {g['name']}? Your saves in your home folder stay.") != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        if "web" in g:                     # no password needed: it's a file in your home folder
            if verb == "install":
                err = web_install(g)
                self.note.setText(f"Couldn't download {g['name']} ({err}). Check your internet connection." if err
                                  else f"{g['name']} is installed: it's in your app menu and works offline.")
            else:
                web_remove(g)
            self.probe()
            return
        self.run_helper([verb, pkg], gid, f"{'Installing' if verb == 'install' else 'Removing'} {g['name']}…")

    def refresh_lists(self):
        if self.proc is None:
            self.run_helper(["refresh"], None, "Reloading software sources…")

    def run_helper(self, args, gid, text):
        self.busy_id, self.last_args, self.output = gid, args, ""
        self.proc = QtCore.QProcess(self)
        self.proc.setProcessChannelMode(QtCore.QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.on_output)
        self.proc.finished.connect(lambda code, _s: self.on_finished(code, args))
        if gid:
            card = self.cards[gid]; card.set_state(card.installed, "", text)
        self.note.setText(text); self.refresh_btn.setEnabled(False)
        self.proc.start("pkexec", [str(HELPER), *args])

    def on_output(self):
        data = bytes(self.proc.readAllStandardOutput()).decode(errors="replace")
        self.output += data
        lines = [l.strip() for l in re.split(r"[\r\n]", data) if l.strip()]
        if lines and self.busy_id:
            self.cards[self.busy_id].status.setText(lines[-1][:120])

    def offer_terminal(self, args):
        term = terminal_command(["sudo", str(HELPER), *args])
        if term is None:
            self.note.setText("No password window could open, and no terminal was found. In a terminal, run: "
                              f"sudo {HELPER} {' '.join(args)}")
            return
        if QtWidgets.QMessageBox.question(
                self, "btogs Games", "Your desktop couldn't show a password window. Do it in a terminal instead? "
                "It asks for your password there.") == QtWidgets.QMessageBox.StandardButton.Yes:
            proc = QtCore.QProcess(self)
            proc.finished.connect(lambda *_: self.probe())
            proc.start(term[0], term[1:])
            self.note.setText("Finish in the terminal window; this list updates when it closes.")

    def on_finished(self, code, args):
        self.proc = None; self.refresh_btn.setEnabled(True)
        gid, self.busy_id = self.busy_id, None
        no_agent = "authentication agent" in self.output.lower() or "no session for cookie" in self.output.lower()
        if no_agent:                    # nothing on this desktop can show a password window
            self.offer_terminal(args)
        elif code in (126, 127):        # pkexec: cancelled or not allowed
            self.note.setText("Cancelled.")
        elif code != 0:
            name = next((g["name"] for g in CATALOG if g["id"] == gid), "The software sources")
            self.note.setText(f"Something went wrong ({name}). Check your internet connection and try again.")
        self.refresh_btn.setText("Refresh")
        self.probe()


def terminal_command(cmd):
    """Run cmd in a terminal window that waits for Enter at the end, or None if there's none."""
    inner = " ".join(shlex.quote(c) for c in cmd) + "; echo; read -r -p 'Done. Press Enter to close.' _"
    shell = ["bash", "-c", inner]
    for term, flag in (("ptyxis", "--"), ("konsole", "-e"), ("kgx", "--"), ("gnome-terminal", "--"),
                       ("xfce4-terminal", "-x"), ("tilix", "-e"), ("alacritty", "-e"), ("kitty", ""), ("xterm", "-e"),
                       ("x-terminal-emulator", "-e")):
        if shutil.which(term):
            if term == "ptyxis":   # ptyxis needs --standalone to wait for the command
                return [term, "--standalone", "--", *shell]
            return [term, *([flag] if flag else []), *shell]
    return None


def launch(g, parent=None):
    if "web" in g:   # the offline copy if there is one, otherwise the page online
        url = QtCore.QUrl.fromLocalFile(str(web_file(g))) if web_file(g).exists() else QtCore.QUrl(g["web"])
        return QtGui.QDesktopServices.openUrl(url)
    for cmd in g["run"]:
        exe = shutil.which(cmd) or (f"/usr/games/{cmd}" if Path(f"/usr/games/{cmd}").exists() else None)
        if exe:
            QtCore.QProcess.startDetached(exe, [])
            return True
    QtWidgets.QMessageBox.warning(parent, "btogs Games", f"Couldn't start {g['name']}. Try reinstalling it from Discover.")
    return False
