"""Graphics driver detection for BtOS Settings, btosctl and the live welcome wizard.

The ISO never contains NVIDIA drivers. When an NVIDIA card is present they
can be installed on request (installer checkbox, BtOS Settings → Drivers, or
`btosctl drivers install`) by /usr/libexec/btogsos/nvidia-helper:

  Turing and newer (GTX 16xx, RTX 20xx–50xx; chips TU/GA/AD/GB/GH)
      → NVIDIA's own Debian 13 repository, open kernel modules
        (RTX 50 "Blackwell" only works with these; Debian 13's 550 driver is too old)
  Maxwell / Pascal / Volta (GTX 9xx/10xx; chips GM/GP/GV)
      → Debian 13's own driver (550, proprietary modules) from non-free
  older → not supported by any current driver
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

HELPER = "/usr/libexec/btogsos/nvidia-helper"
PENDING = Path("/var/lib/btogsos/nvidia-pending")
FAILED = Path("/var/lib/btogsos/nvidia-failed")
LOG = Path("/var/log/btogsos-nvidia.log")


@dataclass
class Gpu:
    slot: str
    name: str          # e.g. "GB206 [GeForce RTX 5060 Ti]"
    flavour: str       # "open" | "debian" | "unsupported"

    @property
    def label(self) -> str:
        m = re.search(r"\[([^\]]+)\]", self.name)
        return m.group(1) if m else self.name


def classify(name: str) -> str:
    if re.search(r"\b(TU|GA|AD|GB|GH)\d{3}", name) or re.search(r"RTX|GTX 16", name):
        return "open"
    if re.search(r"\b(GM|GP|GV)\d{3}", name) or re.search(r"GTX (9|10)\d\d|Titan X", name):
        return "debian"
    return "unsupported"


def nvidia_gpus() -> list[Gpu]:
    try:
        out = subprocess.run(["lspci", "-nn", "-d", "10de:"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    gpus = []
    for line in out.splitlines():
        if not re.search(r"\[03(00|02|80)\]", line):       # VGA / 3D / display controller
            continue
        slot, _, rest = line.partition(" ")
        name = rest.split(": ", 1)[-1]
        name = re.sub(r"^NVIDIA Corporation\s+", "", name)
        name = re.sub(r"\s*\[10de:[0-9a-f]{4}\].*$", "", name)
        gpus.append(Gpu(slot, name, classify(name)))
    return gpus


def driver_loaded() -> bool:
    return Path("/proc/driver/nvidia/version").exists()


def driver_installed() -> bool:
    try:
        out = subprocess.run(["dpkg-query", "-W", "-f", "${Status} ${Package}\n", "nvidia-driver"],
                             capture_output=True, text=True).stdout
    except OSError:
        return False
    return "install ok installed" in out


def status_text() -> str:
    gpus = nvidia_gpus()
    if not gpus:
        return "No NVIDIA graphics card found. Intel and AMD graphics work out of the box."
    names = ", ".join(g.label for g in gpus)
    if driver_loaded():
        return f"{names}: NVIDIA driver active."
    if driver_installed():
        return f"{names}: NVIDIA driver installed. Restart to start using it."
    if PENDING.exists():
        return f"{names}: the NVIDIA driver will be installed at the next start (needs internet)."
    if FAILED.exists():
        return f"{names}: installing the NVIDIA driver failed. Details: {LOG}"
    if gpus[0].flavour == "unsupported":
        return f"{names}: too old for current NVIDIA drivers; the open-source driver is used."
    return f"{names}: using the basic open-source driver. Install the NVIDIA driver for full speed."
