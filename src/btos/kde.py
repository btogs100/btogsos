"""Thin, explicit wrappers around KDE command-line tools and D-Bus.

Every call goes through `run()`, so failures turn into readable messages
instead of tracebacks. Tools used (all in Debian 13):
  kwriteconfig6 / kreadconfig6   libkf6config-bin
  dbus-send                       dbus-bin
  plasma-apply-desktoptheme, plasma-apply-lookandfeel, plasma-apply-colorscheme   plasma-workspace
"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field


class KdeError(RuntimeError):
    pass


@dataclass
class Report:
    live: list[str] = field(default_factory=list)       # applied right now
    next_login: list[str] = field(default_factory=list)  # needs log out / in
    unsupported: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def extend(self, other: "Report") -> "Report":
        for f in ("live", "next_login", "unsupported", "errors"):
            getattr(self, f).extend(getattr(other, f))
        return self

    def text(self) -> str:
        out = []
        if self.live:
            out.append("Applied now: " + ", ".join(self.live))
        if self.next_login:
            out.append("Takes effect at next login: " + ", ".join(self.next_login))
        if self.unsupported:
            out.append("Not supported by this Plasma version: " + ", ".join(sorted(set(self.unsupported))))
        if self.errors:
            out.append("Errors: " + "; ".join(self.errors))
        return "\n".join(out) or "Nothing to do."


DRY_RUN = os.environ.get("BTOS_DRY_RUN") == "1"


def run(cmd: list[str], *, check: bool = True, input_text: str | None = None, timeout: int = 60) -> str:
    if DRY_RUN:
        print("[dry-run]", " ".join(cmd))
        return ""
    if not shutil.which(cmd[0]):
        raise KdeError(f"'{cmd[0]}' is not installed")
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, input=input_text, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise KdeError(f"{cmd[0]} timed out") from e
    if check and p.returncode != 0:
        raise KdeError(f"{' '.join(cmd[:3])}… failed: {(p.stderr or p.stdout).strip()[:300]}")
    return p.stdout


def kwrite(file: str, groups: list[str], key: str, value, *, delete: bool = False) -> None:
    cmd = ["kwriteconfig6", "--file", file]
    for g in groups:
        cmd += ["--group", g]
    cmd += ["--key", key]
    if delete:
        cmd.append("--delete")
    elif isinstance(value, bool):
        cmd += ["--type", "bool", "true" if value else "false"]
    else:
        cmd.append(str(value))
    run(cmd)


def kread(file: str, groups: list[str], key: str, default: str = "") -> str:
    cmd = ["kreadconfig6", "--file", file]
    for g in groups:
        cmd += ["--group", g]
    cmd += ["--key", key, "--default", default]
    try:
        return run(cmd).strip()
    except KdeError:
        return default


def dbus(dest: str, path: str, method: str, *args: str, reply: bool = False) -> str:
    cmd = ["dbus-send", "--session", f"--dest={dest}", "--type=method_call"]
    if reply:
        cmd.append("--print-reply")
    cmd += [path, method, *args]
    return run(cmd)


def has_bus_name(name: str) -> bool:
    try:
        out = dbus("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus.NameHasOwner",
                   f"string:{name}", reply=True)
    except KdeError:
        return False
    return "boolean true" in out


def in_plasma() -> bool:
    return "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "") and has_bus_name("org.kde.plasmashell")


def plasma_eval(js: str) -> str:
    """Run a desktop script in plasmashell and return what it print()ed."""
    out = dbus("org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript",
               f"string:{js}", reply=True)
    # dbus-send prints:  method return …\n   string "…output…"
    start = out.find('string "')
    return out[start + 8:].rstrip().rstrip('"') if start >= 0 else out


def kwin_reconfigure() -> None:
    if has_bus_name("org.kde.KWin"):
        dbus("org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure")
