"""Discover-related toggles: update notifier and opt-in Flathub."""
from __future__ import annotations

from pathlib import Path

from . import kde
from .config import Settings

AUTOSTART = Path.home() / ".config/autostart/org.kde.discover.notifier.desktop"
HELPER = "/usr/libexec/btogsos/flathub-helper"


def apply_update_notifier(s: Settings) -> kde.Report:
    if s.bool("Software", "update_notifier"):
        AUTOSTART.unlink(missing_ok=True)
    else:
        AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
        AUTOSTART.write_text("[Desktop Entry]\nType=Application\nName=Discover Notifier\nHidden=true\n",
                             encoding="utf-8")
    return kde.Report(next_login=["update notifier " + ("on" if s.bool("Software", "update_notifier") else "off")])


def flathub_installed() -> bool:
    return Path("/usr/bin/flatpak").exists()


def set_flathub(enable: bool) -> kde.Report:
    """Runs the root helper through pkexec (asks for your password)."""
    kde.run(["pkexec", HELPER, "enable" if enable else "disable"], timeout=1800)
    return kde.Report(live=["Flathub " + ("enabled" if enable else "disabled")])
