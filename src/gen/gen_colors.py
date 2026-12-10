#!/usr/bin/env python3
"""Generate KDE colour schemes, system kdeglobals defaults, a Konsole scheme
and a WCAG contrast report from assets/palette.json.

usage: gen_colors.py <output-root>      (output-root mirrors / , e.g. debian/tmp)
"""
from __future__ import annotations

import sys

from common import contrast, log, mix, out_dir, palette, rgb_csv, write

SCHEMES = {"dark": ("BtogsOSDark", "btogsOS Dark"), "light": ("BtogsOSLight", "btogsOS Light")}


def group(fg: str, bg: str, bg_alt: str, p: dict, *, active: str | None = None, inactive: str | None = None) -> dict:
    return {
        "BackgroundNormal": bg,
        "BackgroundAlternate": bg_alt,
        "DecorationFocus": p["focus"],        # cyan: focus rings, active app in the dock
        "DecorationHover": p["focusHover"],   # cyan: hover outlines
        "ForegroundActive": active or p["accent"],
        "ForegroundInactive": inactive or p["secondary"],
        "ForegroundLink": p["link"],
        "ForegroundNegative": p["negative"],
        "ForegroundNeutral": p["neutral"],
        "ForegroundNormal": fg,
        "ForegroundPositive": p["positive"],
        "ForegroundVisited": p["visited"],
    }


def scheme_groups(variant: str) -> dict[str, dict[str, str]]:
    p = palette()[variant]
    dark = variant == "dark"
    # Dark: content (View) is the darkest layer, chrome (Window) one step up.
    # Light: content is white, chrome is the warm off-white base.
    window = p["surface"] if dark else p["base"]
    view = p["base"] if dark else p["surface"]
    button = p["surfaceAlt"] if dark else p["surface"]
    sel_bg = p.get("selection", p["accent"])
    g: dict[str, dict[str, str]] = {
        "Colors:Window": group(p["text"], window, mix(window, p["text"], 0.04), p),
        "Colors:View": group(p["text"], view, mix(view, p["text"], 0.03), p),
        "Colors:Button": group(p["text"], button, mix(button, p["text"], 0.05), p),
        "Colors:Header": group(p["textStrong"], window, mix(window, p["text"], 0.04), p),
        "Colors:Header][Inactive": group(p["secondary"], window, mix(window, p["text"], 0.04), p),
        "Colors:Tooltip": group(p["textStrong"], p["surface"] if dark else p["textStrong"],
                                p["surfaceAlt"] if dark else p["text"], p),
        "Colors:Complementary": group(palette()["dark"]["text"], palette()["dark"]["base"], palette()["dark"]["surface"],
                                      palette()["dark"]),
        "Colors:Selection": group(p["onAccent"], sel_bg, p["accentPressed"], p,
                                  active=p["onAccent"], inactive=mix(p["onAccent"], sel_bg, 0.25)),
    }
    if not dark:  # light tooltips are dark islands; fix their text colour
        g["Colors:Tooltip"]["ForegroundNormal"] = p["base"]
    return g


def to_kconfig(groups: dict[str, dict[str, str]], extra: dict[str, dict[str, str]]) -> str:
    out = []
    for name, keys in {**extra, **groups}.items():
        out.append(f"[{name}]")
        for k, v in keys.items():
            out.append(f"{k}={rgb_csv(v) if isinstance(v, str) and v.startswith('#') else v}")
        out.append("")
    return "\n".join(out)


def color_scheme(variant: str) -> str:
    sid, name = SCHEMES[variant]
    p = palette()[variant]
    extra = {
        "ColorEffects:Disabled": {"Color": p["disabled"], "ColorAmount": "0.55", "ColorEffect": "2",
                                  "ContrastAmount": "0.65", "ContrastEffect": "1",
                                  "IntensityAmount": "0.1", "IntensityEffect": "2"},
        "ColorEffects:Inactive": {"ChangeSelectionColor": "true", "Color": p["base"], "ColorAmount": "0.025",
                                  "ColorEffect": "2", "ContrastAmount": "0.1", "ContrastEffect": "2",
                                  "Enable": "false", "IntensityAmount": "0", "IntensityEffect": "0"},
        "General": {"ColorScheme": sid, "Name": name, "shadeSortColumn": "true"},
        "KDE": {"contrast": "4"},
        "WM": {"activeBackground": p["surface"] if variant == "dark" else p["base"],
               "activeBlend": p["textStrong"], "activeForeground": p["textStrong"],
               "inactiveBackground": p["surface"] if variant == "dark" else p["base"],
               "inactiveBlend": p["secondary"], "inactiveForeground": p["secondary"]},
    }
    return f"# Generated from assets/palette.json — do not edit by hand.\n{to_kconfig(scheme_groups(variant), extra)}"


def kdeglobals_defaults() -> str:
    """System-wide defaults (/etc/xdg/kdeglobals). KConfig cascades this under
    each user's ~/.config/kdeglobals, so new users start dark, accented,
    with Papirus — before any theme was 'applied'."""
    extra = {
        "General": {"ColorScheme": "BtogsOSDark", "accentColorFromWallpaper": "false",
                    "TerminalApplication": "konsole", "TerminalService": "org.kde.konsole.desktop",
                    # crisp text on laptop screens (also /etc/fonts/local.conf for GTK apps)
                    "XftAntialias": "true", "XftHintStyle": "hintslight", "XftSubPixel": "rgb"},
        "Icons": {"Theme": "btogsos-papirus-dark"},
        "KDE": {"LookAndFeelPackage": "org.btogsos.desktop", "widgetStyle": "Breeze",
                "SingleClick": "false", "contrast": "4",
                "AnimationDurationFactor": "0.5"},
    }
    return "# btogsOS system defaults (btogsos-settings). Users override in ~/.config/kdeglobals.\n" + \
        to_kconfig(scheme_groups("dark"), extra)


def konsole_scheme(variant: str) -> str:
    p = palette()[variant]
    dark = variant == "dark"
    ansi = (["#1E1F22", "#E5534B", "#4FB878", "#E2A33A", "#6CA7E0", "#C58AE0", "#4FB8B8", "#C9CBCF"] if dark else
            ["#2B2D31", "#C8382F", "#2E8A55", "#A86A00", "#2F6DB0", "#8A4FB0", "#24807F", "#ECEAE7"])
    lines = ["[General]", f"Description=btogsOS {variant.title()}",
             "Blur=false", "Opacity=1",
             "Wallpaper=", "",
             "[Background]", f"Color={rgb_csv(p['base'])}", "",
             "[BackgroundIntense]", f"Color={rgb_csv(p['surface'])}", "",
             "[BackgroundFaint]", f"Color={rgb_csv(p['base'])}", "",
             "[Foreground]", f"Color={rgb_csv(p['text'])}", "",
             "[ForegroundIntense]", f"Color={rgb_csv(p['textStrong'])}", "",
             "[ForegroundFaint]", f"Color={rgb_csv(p['secondary'])}", ""]
    for i, c in enumerate(ansi):
        bright = mix(c, "#FFFFFF" if dark else "#000000", 0.25)
        faint = mix(c, p["base"], 0.35)
        lines += [f"[Color{i}]", f"Color={rgb_csv(c)}", "",
                  f"[Color{i}Intense]", f"Color={rgb_csv(bright)}", "",
                  f"[Color{i}Faint]", f"Color={rgb_csv(faint)}", ""]
    return "\n".join(lines)


def contrast_report() -> str:
    rows = ["btogsOS contrast report (WCAG 2.x: 4.5 body text, 3.0 large text / UI parts)", ""]
    for v in ("dark", "light"):
        p = palette()[v]
        sel = p.get("selection", p["accent"])
        checks = [
            ("text on base", p["text"], p["base"]), ("text on surface", p["text"], p["surface"]),
            ("headings on base", p["textStrong"], p["base"]), ("secondary on base", p["secondary"], p["base"]),
            ("disabled on base", p["disabled"], p["base"]),
            ("onAccent on accent", p["onAccent"], p["accent"]),
            ("onAccent on selection", p["onAccent"], sel),
            ("accent on base (icons, dots)", p["accent"], p["base"]), ("link on base", p["link"], p["base"]),
            ("link on surface", p["link"], p["surface"]), ("cyan focus on base", p["focus"], p["base"]),
        ]
        rows.append(f"[{v}]")
        for label, fg, bg in checks:
            r = contrast(fg, bg)
            verdict = "AA" if r >= 4.5 else ("large/UI only" if r >= 3 else ("disabled-ok" if "disabled" in label else "FAIL"))
            rows.append(f"  {label:32} {fg} on {bg}  {r:5.2f}:1  {verdict}")
        rows.append("")
    rows.append("Note: light-theme selections use 'selection' (#BF5309) so white text passes AA;")
    rows.append("the brighter accent #E0620A is kept for indicators, focus rings and icons.")
    return "\n".join(rows) + "\n"


def main() -> None:
    root = out_dir(sys.argv)
    for v, (sid, _) in SCHEMES.items():
        write(root / f"usr/share/color-schemes/{sid}.colors", color_scheme(v))
        write(root / f"usr/share/konsole/btogsOS-{v.title()}.colorscheme", konsole_scheme(v))
    write(root / "etc/xdg/kdeglobals", kdeglobals_defaults())
    report = contrast_report()
    write(root / "usr/share/doc/btogsos-theme/contrast-report.txt", report)
    sys.stderr.write(report)
    if "FAIL" in report:
        log("WARNING: some colour pairs fail contrast; see the report above.")
    log(f"colour schemes written to {root}")


if __name__ == "__main__":
    main()
