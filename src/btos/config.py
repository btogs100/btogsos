"""BtOS settings model: defaults, presets and the ~/.config/btogsosrc file.

btogsosrc is btogsOS's OWN file (INI). Nothing here pretends to be a Plasma
key; the mapping to real Plasma/KWin settings lives in btos.dock.apply and
btos.appearance and is documented in docs/DOCK-CONFIG-MAP.md.
"""
from __future__ import annotations

import configparser
import copy
import os
from pathlib import Path

CONFIG_PATH = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "btogsosrc"
SYSTEM_DEFAULTS = Path("/etc/xdg/btogsosrc")    # admins may override defaults here

DEFAULT_LAUNCHERS = ",".join(f"applications:{d}" for d in (
    "org.kde.dolphin.desktop", "firefox-esr.desktop", "org.kde.konsole.desktop",
    "org.kde.kate.desktop", "org.kde.discover.desktop", "systemsettings.desktop"))

DEFAULTS: dict[str, dict[str, str]] = {
    "Dock": {
        "position": "bottom",          # bottom | top | left | right
        "alignment": "center",         # start | center | end
        "floating": "true",
        "length": "fit",               # fit | fill | custom
        "custom_length": "960",
        "thickness": "52",
        "icon_size": "40",             # → theme content margins (icon = thickness - 2·padding)
        "icon_spacing": "1",           # icontasks iconSpacing, 0..3
        "roundness": "subtle",         # sharp | subtle | medium | pill
        "opacity": "0.80",             # dock fill opacity (theme)
        "opacity_mode": "adaptive",    # adaptive | translucent | opaque (Plasma panel opacity)
        "hiding": "none",              # none | autohide | dodgewindows | windowsgobelow
        "indicator": "dot",            # dot | line | none
        "indicator_color": "duo",      # duo (orange running, cyan active) | accent | neutral
        "tray": "dock",                # dock | floating | hidden
        "divider": "true",
        "clock_format": "locale",      # locale | 24h | 12h
        "clock_date": "false",
        "tray_hidden": "",             # comma list of tray plasmoid ids to hide
        "launcher": "true",
        "launcher_icon": "btogsos-launcher",
        "launcher_position": "start",  # start | center | end
        "task_labels": "false",
        "grouping": "true",
        "screens": "primary",          # primary | all
        "magnification": "false",      # not available in stock Plasma 6, kept for future
        "launchers": DEFAULT_LAUNCHERS,
    },
    "StartMenu": {
        "style": "compact",            # compact (Kickoff) | grid (Kickerdash) | list (Kicker)
        "favorites": "firefox-esr.desktop,org.kde.dolphin.desktop,org.kde.konsole.desktop,"
                     "org.kde.kate.desktop,org.kde.discover.desktop,systemsettings.desktop",
        "favorites_view": "grid",      # Kickoff: grid | list
        "apps_view": "list",           # Kickoff: list | grid
        "power_buttons": "lock-screen,logout,suspend,reboot,shutdown",
        "translucent": "true",
    },
    "Appearance": {
        "mode": "dark",                # dark | light
        "window_buttons": "right",     # right | left
        "effects": "auto",             # auto | on | off  (blur, translucency); auto = on for 4+ CPU threads and 6+ GB RAM
        "blur_strength": "6",          # KWin blur 1..15
    },
    "Software": {
        "flathub": "false",
        "update_notifier": "false",
    },
    "Drivers": {
        "nvidia_prompt": "true",       # open the Drivers page at login while an NVIDIA card has no driver
    },
}

LAUNCHER_PLUGINS = {
    "compact": "org.kde.plasma.kickoff",     # Application Launcher
    "list": "org.kde.plasma.kicker",         # Application Menu
    "grid": "org.kde.plasma.kickerdash",     # Application Dashboard
}

# One click = dock + start menu + tray/clock. Layout and behaviour only.
PRESETS: dict[str, dict] = {
    "btogsos": {
        "label": "btogsOS",
        "summary": "Floating, centred, 8 px corners, orange dots (cyan for the active app), tray in the dock.",
        "settings": {},
    },
    "windows": {
        "label": "Windows-style",
        "summary": "Full-width bar on the bottom edge, launcher left, tray far right.",
        "settings": {
            "Dock": {"floating": "false", "length": "fill", "thickness": "44", "icon_size": "30",
                     "roundness": "sharp", "opacity": "0.92", "indicator": "line", "divider": "false",
                     "launcher_position": "start", "task_labels": "false", "grouping": "true",
                     "clock_date": "true"},
            "StartMenu": {"style": "compact"},
        },
    },
    "macos": {
        "label": "macOS-style",
        "summary": "Floating centred dock, rounder corners, app grid, clock in a corner widget.",
        "settings": {
            "Dock": {"roundness": "medium", "thickness": "58", "icon_size": "46", "opacity": "0.70",
                     "indicator": "dot", "indicator_color": "neutral", "tray": "floating",
                     "divider": "false", "launcher_icon": "btogsos-app-grid", "launcher_position": "start"},
            "StartMenu": {"style": "grid"},
        },
    },
    "ubuntu": {
        "label": "Ubuntu-style",
        "summary": "Vertical dock on the left, side indicators, app grid at the bottom.",
        "settings": {
            "Dock": {"position": "left", "floating": "false", "length": "fill", "hiding": "none",
                     "roundness": "sharp", "thickness": "56", "icon_size": "42", "opacity": "0.88",
                     "indicator": "dot", "tray": "floating", "divider": "false",
                     "launcher_icon": "btogsos-app-grid", "launcher_position": "end"},
            "StartMenu": {"style": "grid"},
        },
    },
}


class Settings:
    """Dict-of-dicts with typed getters, layered: DEFAULTS < /etc/xdg < ~/.config."""

    def __init__(self, data: dict[str, dict[str, str]] | None = None) -> None:
        self.data = copy.deepcopy(DEFAULTS)
        if data:
            self.merge(data)

    # ── io ──
    @classmethod
    def load(cls) -> "Settings":
        s = cls()
        for path in (SYSTEM_DEFAULTS, CONFIG_PATH):
            if path.exists():
                cp = configparser.ConfigParser(interpolation=None)
                cp.optionxform = str
                cp.read(path, encoding="utf-8")
                s.merge({sec: dict(cp[sec]) for sec in cp.sections()})
        return s

    def save(self) -> Path:
        cp = configparser.ConfigParser(interpolation=None)
        cp.optionxform = str
        for sec, keys in self.data.items():
            cp[sec] = keys
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_PATH.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("# btogsOS settings — edit with BtOS Settings or `btosctl set`.\n")
            cp.write(f)
        tmp.replace(CONFIG_PATH)
        return CONFIG_PATH

    # ── access ──
    def merge(self, other: dict[str, dict[str, str]]) -> None:
        for sec, keys in other.items():
            self.data.setdefault(sec, {}).update({k: str(v) for k, v in keys.items()})

    def get(self, sec: str, key: str) -> str:
        return self.data.get(sec, {}).get(key, DEFAULTS.get(sec, {}).get(key, ""))

    def set(self, sec: str, key: str, value) -> None:
        if sec not in DEFAULTS or key not in DEFAULTS[sec]:
            raise KeyError(f"unknown setting {sec}.{key}")
        if isinstance(value, bool):
            value = "true" if value else "false"
        self.data.setdefault(sec, {})[key] = str(value)

    def bool(self, sec: str, key: str) -> bool:
        return self.get(sec, key).strip().lower() in ("1", "true", "yes", "on")

    def int(self, sec: str, key: str) -> int:
        try:
            return int(float(self.get(sec, key)))
        except ValueError:
            return int(float(DEFAULTS[sec][key]))

    def float(self, sec: str, key: str) -> float:
        try:
            return float(self.get(sec, key))
        except ValueError:
            return float(DEFAULTS[sec][key])

    def list(self, sec: str, key: str) -> list[str]:
        return [x.strip() for x in self.get(sec, key).split(",") if x.strip()]

    def apply_preset(self, name: str) -> None:
        if name not in PRESETS:
            raise KeyError(f"unknown preset '{name}' (have: {', '.join(PRESETS)})")
        keep_launchers = self.get("Dock", "launchers")
        keep_favs = self.get("StartMenu", "favorites")
        appearance = dict(self.data.get("Appearance", {}))
        software = dict(self.data.get("Software", {}))
        self.data = copy.deepcopy(DEFAULTS)
        self.merge(PRESETS[name]["settings"])
        # Presets change layout/behaviour, never your pinned apps or theme mode.
        self.data["Dock"]["launchers"] = keep_launchers
        self.data["StartMenu"]["favorites"] = keep_favs
        self.data["Appearance"].update(appearance)
        self.data["Software"].update(software)
        self.data.setdefault("State", {})["preset"] = name


def strong_hardware() -> bool:
    """Enough CPU and RAM for blur and translucency to stay smooth."""
    try:
        mem_kb = next(int(line.split()[1]) for line in open("/proc/meminfo", encoding="utf-8")
                      if line.startswith("MemTotal:"))
    except (OSError, StopIteration, ValueError):
        return False
    return (os.cpu_count() or 1) >= 4 and mem_kb >= 6 * 1024 * 1024


def effects_enabled(s: Settings) -> bool:
    """Resolve Appearance.effects (auto | on | off) for this machine."""
    v = s.get("Appearance", "effects")
    return v == "on" or (v == "auto" and strong_hardware())


def validate(s: Settings) -> list[str]:
    """Human-readable problems; empty list = OK."""
    errs = []
    choices = {
        ("Dock", "position"): {"bottom", "top", "left", "right"},
        ("Dock", "alignment"): {"start", "center", "end"},
        ("Dock", "length"): {"fit", "fill", "custom"},
        ("Dock", "roundness"): {"sharp", "subtle", "medium", "pill"},
        ("Dock", "hiding"): {"none", "autohide", "dodgewindows", "windowsgobelow"},
        ("Dock", "indicator"): {"dot", "line", "none"},
        ("Dock", "indicator_color"): {"duo", "accent", "neutral"},
        ("Dock", "tray"): {"dock", "floating", "hidden"},
        ("Dock", "clock_format"): {"locale", "24h", "12h"},
        ("Dock", "launcher_position"): {"start", "center", "end"},
        ("Dock", "screens"): {"primary", "all"},
        ("Dock", "opacity_mode"): {"adaptive", "translucent", "opaque"},
        ("StartMenu", "style"): set(LAUNCHER_PLUGINS),
        ("StartMenu", "favorites_view"): {"grid", "list"},
        ("StartMenu", "apps_view"): {"grid", "list"},
        ("Appearance", "mode"): {"dark", "light"},
        ("Appearance", "window_buttons"): {"left", "right"},
        ("Appearance", "effects"): {"auto", "on", "off"},
    }
    for (sec, key), allowed in choices.items():
        if s.get(sec, key) not in allowed:
            errs.append(f"{sec}.{key}={s.get(sec, key)!r} (allowed: {', '.join(sorted(allowed))})")
    ranges = {("Dock", "thickness"): (28, 128), ("Dock", "icon_size"): (16, 120), ("Dock", "icon_spacing"): (0, 3),
              ("Dock", "custom_length"): (200, 8000), ("Appearance", "blur_strength"): (1, 15)}
    for (sec, key), (lo, hi) in ranges.items():
        if not lo <= s.int(sec, key) <= hi:
            errs.append(f"{sec}.{key}={s.get(sec, key)} (range {lo}..{hi})")
    if s.int("Dock", "icon_size") > s.int("Dock", "thickness") - 4:
        errs.append("Dock.icon_size must be at least 4 px smaller than Dock.thickness")
    if not 0.2 <= s.float("Dock", "opacity") <= 1.0:
        errs.append("Dock.opacity must be between 0.2 and 1.0")
    return errs
