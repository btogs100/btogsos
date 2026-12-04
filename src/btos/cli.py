"""btosctl — command-line front end for btogsOS settings.

  btosctl status                     show settings and what this session supports
  btosctl get Dock.roundness         read one setting
  btosctl set Dock.roundness pill    change + apply live (add --no-apply to only save)
  btosctl preset macos               apply a preset (btogsos | windows | macos | ubuntu)
  btosctl reset                      back to the btogsOS default preset
  btosctl apply [part …]             re-apply: mode buttons effects dock software
  btosctl print-js                   show the Plasma script the dock would run
  btosctl doctor                     check tools, Plasma version and feature support
  btosctl flathub enable|disable     opt-in Flathub for Discover (asks for password)
  btosctl drivers [status|install|remove]   NVIDIA graphics driver (asks for password)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from . import VERSION, core, drivers, kde, software
from .config import CONFIG_PATH, DEFAULTS, PRESETS, Settings, validate


def die(msg: str, code: int = 1) -> None:
    print(f"btosctl: {msg}", file=sys.stderr)
    sys.exit(code)


def split_key(dotted: str) -> tuple[str, str]:
    if "." not in dotted:
        die(f"use SECTION.KEY, e.g. Dock.roundness (sections: {', '.join(DEFAULTS)})")
    sec, key = dotted.split(".", 1)
    if sec not in DEFAULTS or key not in DEFAULTS[sec]:
        known = ", ".join(f"{sec}.{k}" for k in DEFAULTS.get(sec, {})) or ", ".join(DEFAULTS)
        die(f"unknown setting '{dotted}'. Known: {known}")
    return sec, key


def finish(s: Settings, parts, *, apply: bool = True, keep_launchers: bool = True) -> None:
    errs = validate(s)
    if errs:
        die("invalid settings:\n  " + "\n  ".join(errs))
    s.save()
    print(f"Saved {CONFIG_PATH}")
    if not apply:
        return
    if not kde.in_plasma():
        print("Not inside a Plasma session: settings saved, they apply at next login.")
        return
    rep = core.apply(s, parts, keep_launchers=keep_launchers)
    print(rep.text())
    if rep.errors:
        sys.exit(2)


def cmd_status(_a) -> None:
    s = Settings.load()
    print(f"btogsOS tools {VERSION}  ·  config: {CONFIG_PATH} ({'exists' if CONFIG_PATH.exists() else 'defaults'})")
    print(f"Plasma session: {'yes' if kde.in_plasma() else 'no'}   preset: {s.data.get('State', {}).get('preset', 'custom/btogsos')}")
    for sec, keys in s.data.items():
        print(f"[{sec}]")
        for k, v in keys.items():
            mark = "" if DEFAULTS.get(sec, {}).get(k) == v else "   *changed"
            print(f"  {k} = {v}{mark}")


def cmd_get(a) -> None:
    sec, key = split_key(a.key)
    print(Settings.load().get(sec, key))


def cmd_set(a) -> None:
    sec, key = split_key(a.key)
    s = Settings.load()
    s.set(sec, key, a.value)
    finish(s, core.parts_for_changes({(sec, key)}), apply=not a.no_apply)


def cmd_preset(a) -> None:
    if a.list or not a.name:
        for name, p in PRESETS.items():
            print(f"  {name:9} {p['label']:15} {p['summary']}")
        return
    s = Settings.load()
    try:
        s.apply_preset(a.name)
    except KeyError as e:
        die(str(e))
    finish(s, ("effects", "dock"))


def cmd_reset(_a) -> None:
    s = Settings.load()
    s.apply_preset("btogsos")
    finish(s, ("effects", "dock"))


def cmd_apply(a) -> None:
    parts = a.parts or list(core.PARTS)
    bad = [p for p in parts if p not in core.PARTS]
    if bad:
        die(f"unknown part(s) {bad}; choose from {list(core.PARTS)}")
    finish(Settings.load(), parts, keep_launchers=not a.reset_launchers)


def cmd_print_js(_a) -> None:
    from .dock import panel
    print(panel.build_script(Settings.load()))


def cmd_doctor(_a) -> None:
    ok = True

    def line(good: bool, text: str) -> None:
        nonlocal ok
        ok &= good
        print(("  ✔ " if good else "  ✖ ") + text)

    for tool in ("kwriteconfig6", "kreadconfig6", "dbus-send", "plasma-apply-desktoptheme",
                 "plasma-apply-lookandfeel", "pkexec"):
        line(bool(shutil.which(tool)), f"{tool}")
    try:
        v = subprocess.run(["plasmashell", "--version"], capture_output=True, text=True).stdout.strip()
        line(bool(v), v or "plasmashell --version failed")
    except FileNotFoundError:
        line(False, "plasmashell not installed")
    for pid in ("org.kde.plasma.kickoff", "org.kde.plasma.kicker", "org.kde.plasma.kickerdash",
                "org.kde.plasma.icontasks", "org.kde.plasma.taskmanager", "org.kde.plasma.systemtray",
                "org.kde.plasma.digitalclock", "org.kde.plasma.panelspacer", "org.btogsos.divider"):
        found = any(Path(d, pid).exists() for d in ("/usr/share/plasma/plasmoids",
                                                    Path.home() / ".local/share/plasma/plasmoids"))
        # Some Plasma 6 applets are compiled in and have no package directory.
        line(True, f"{pid}: {'package found' if found else 'no package dir (may be built in; verify in Add Widgets)'}")
    for mod in ("draganddrop", "kquickcontrolsaddons"):
        line(Path(f"/usr/lib/x86_64-linux-gnu/qt6/qml/org/kde/{mod}").exists(),
             f"QML module org.kde.{mod} (needed by Classic list / Fullscreen grid menus)")
    for t in ("btogsos-dark", "btogsos-light"):
        line(Path(f"/usr/share/aurorae/themes/{t}").exists(), f"Aurorae theme {t}")
    if kde.in_plasma():
        probe = ('var p = panels()[0]; function has(o,k){try{return (k in o);}catch(e){return false;}}'
                 'print(p ? ["floating","lengthMode","screen","opacity"].map(function(k){return k+"="+has(p,k);})'
                 '.join(" ") : "no-panels");')
        try:
            line(True, "panel scripting: " + kde.plasma_eval(probe).strip())
        except kde.KdeError as e:
            line(False, f"evaluateScript failed: {e}")
    else:
        print("  · not in a Plasma session: live checks skipped")
    sys.exit(0 if ok else 1)


def cmd_flathub(a) -> None:
    s = Settings.load()
    enable = a.action == "enable"
    try:
        print(software.set_flathub(enable).text())
    except kde.KdeError as e:
        die(str(e))
    s.set("Software", "flathub", enable)
    s.save()


def cmd_drivers(a) -> None:
    if a.action == "status":
        print(drivers.status_text())
        for g in drivers.nvidia_gpus():
            print(f"  {g.slot}  {g.name}  → {g.flavour}")
        return
    if a.action == "check":
        # Login hook: offer the driver page while an NVIDIA card runs without its driver.
        live = Path("/run/live/medium").exists()
        s = Settings.load()
        if (live or not s.bool("Drivers", "nvidia_prompt") or drivers.driver_loaded() or drivers.driver_installed()
                or not any(g.flavour != "unsupported" for g in drivers.nvidia_gpus())):
            return
        subprocess.Popen(["btos-settings", "--page", "drivers"], start_new_session=True)
        return
    rc = subprocess.call(["pkexec", drivers.HELPER, a.action])
    if rc == 0 and a.action in ("install", "remove"):
        print("Restart the computer to finish.")
    sys.exit(rc)


def cmd_session_start(_a) -> None:
    """Autostart hook, first login only: write ~/.config/btogsosrc and apply the
    per-user bits that cannot live in /etc/xdg (the quiet Discover notifier)."""
    if CONFIG_PATH.exists():
        return
    s = Settings.load()
    s.save()
    software.apply_update_notifier(s)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="btosctl", description="btogsOS settings from the command line",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    p = sub.add_parser("get"); p.add_argument("key"); p.set_defaults(fn=cmd_get)
    p = sub.add_parser("set"); p.add_argument("key"); p.add_argument("value")
    p.add_argument("--no-apply", action="store_true"); p.set_defaults(fn=cmd_set)
    p = sub.add_parser("preset"); p.add_argument("name", nargs="?"); p.add_argument("--list", action="store_true")
    p.set_defaults(fn=cmd_preset)
    sub.add_parser("reset").set_defaults(fn=cmd_reset)
    p = sub.add_parser("apply"); p.add_argument("parts", nargs="*")
    p.add_argument("--reset-launchers", action="store_true", help="use pinned apps from settings, not the live dock")
    p.set_defaults(fn=cmd_apply)
    sub.add_parser("print-js").set_defaults(fn=cmd_print_js)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    p = sub.add_parser("flathub"); p.add_argument("action", choices=("enable", "disable")); p.set_defaults(fn=cmd_flathub)
    p = sub.add_parser("drivers"); p.add_argument("action", nargs="?", default="status",
                                                 choices=("status", "install", "remove", "check"))
    p.set_defaults(fn=cmd_drivers)
    sub.add_parser("session-start").set_defaults(fn=cmd_session_start)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
