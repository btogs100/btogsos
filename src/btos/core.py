"""Orchestration shared by btosctl and the BtOS Settings window."""
from __future__ import annotations

from . import appearance, kde, software
from .config import Settings

try:                      # btogsos-dock may be absent (e.g. a minimal install)
    from .dock import apply as dock_apply
except ImportError:       # pragma: no cover
    dock_apply = None

PARTS = ("mode", "buttons", "effects", "dock", "software")
# Which settings section/keys each part depends on (the GUI uses this to apply only what changed).
PART_KEYS = {
    "mode": {("Appearance", "mode")},
    "buttons": {("Appearance", "window_buttons")},
    "effects": {("Appearance", "effects"), ("Appearance", "blur_strength")},
    "software": {("Software", "update_notifier")},
}


def parts_for_changes(changed: set[tuple[str, str]]) -> list[str]:
    parts = [p for p, keys in PART_KEYS.items() if keys & changed]
    if any(sec in ("Dock", "StartMenu") for sec, _ in changed) or "effects" in parts or "mode" in parts:
        parts.append("dock")    # dock theme depends on effects; mode resets the Plasma theme
    return [p for p in PARTS if p in parts]


def apply(s: Settings, parts: list[str] | tuple[str, ...] = PARTS, *, keep_launchers: bool = True) -> kde.Report:
    rep = kde.Report()
    steps = {
        "mode": lambda: appearance.apply_mode(s),
        "buttons": lambda: appearance.apply_window_buttons(s),
        "effects": lambda: appearance.apply_effects(s),
        "software": lambda: software.apply_update_notifier(s),
        "dock": lambda: dock_apply.apply(s, keep_launchers=keep_launchers) if dock_apply
        else kde.Report(errors=["btogsos-dock is not installed"]),
    }
    for part in PARTS:
        if part in parts:
            try:
                rep.extend(steps[part]())
            except kde.KdeError as e:
                rep.errors.append(f"{part}: {e}")
    return rep
