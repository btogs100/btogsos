"""Dark/light mode, window buttons and effects."""
from __future__ import annotations

from . import kde
from .config import Settings

LNF = {"dark": "org.btogsos.desktop", "light": "org.btogsos.desktop.light"}
# KDecoration button letters: M menu, S on-all-desktops, H help, I minimize,
# A maximize, X close, F keep-above, B keep-below, L shade.
BUTTONS = {
    "right": ("M", "IAX"),     # app menu left; minimize, maximize, close right
    "left": ("XIA", "M"),      # close, minimize, maximize left; app menu right
}


def apply_mode(s: Settings) -> kde.Report:
    rep = kde.Report()
    mode = s.get("Appearance", "mode")
    # Applies colours, icons, window decoration and the base Plasma theme;
    # never the panel layout (that would need --resetLayout).
    kde.run(["plasma-apply-lookandfeel", "--apply", LNF[mode]])
    rep.live.append(f"{mode} mode")
    return rep


def apply_window_buttons(s: Settings) -> kde.Report:
    left, right = BUTTONS[s.get("Appearance", "window_buttons")]
    kde.kwrite("kwinrc", ["org.kde.kdecoration2"], "ButtonsOnLeft", left)
    kde.kwrite("kwinrc", ["org.kde.kdecoration2"], "ButtonsOnRight", right)
    kde.kwin_reconfigure()
    return kde.Report(live=[f"window buttons on the {s.get('Appearance', 'window_buttons')}"])


def apply_effects(s: Settings) -> kde.Report:
    on = s.get("Appearance", "effects") == "on"
    kde.kwrite("kwinrc", ["Plugins"], "blurEnabled", on)
    kde.kwrite("kwinrc", ["Plugins"], "contrastEnabled", False)   # cheap win on Jasper Lake
    kde.kwrite("kwinrc", ["Effect-blur"], "BlurStrength", s.int("Appearance", "blur_strength"))
    kde.kwin_reconfigure()
    return kde.Report(live=["effects " + ("on (blur)" if on else "off (no blur, opaque dock)")])
