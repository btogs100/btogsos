#!/usr/bin/env python3
"""Build AUR packages (and the AUR packages they depend on) into a local repository.

    aur-build.py PACKAGES.txt OUTDIR

Run as a normal user with passwordless sudo (makepkg refuses to run as root).
Dependencies found in the official repositories are installed by makepkg -s;
dependencies only in the AUR are built first, in order, and installed (-i) so the
next build can use them. Every built package lands in OUTDIR.
"""
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

RPC = "https://aur.archlinux.org/rpc/v5/info?"
work = Path.home() / "aur-build"


def log(msg):
    print(f"[aur] {msg}", flush=True)


def official(name: str) -> bool:
    """True if pacman can install it from the official repos (also via 'provides')."""
    return subprocess.run(["pacman", "-Sp", "--print-format", "%n", name],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def bare(dep: str) -> str:
    return re.split(r"[<>=]", dep, maxsplit=1)[0].strip()


def aur_info(names):
    if not names:
        return {}
    q = urllib.parse.urlencode([("arg[]", n) for n in names])
    with urllib.request.urlopen(RPC + q, timeout=60) as r:
        data = json.load(r)
    return {p["Name"]: p for p in data.get("results", [])}


def main():
    targets = [l.strip() for l in Path(sys.argv[1]).read_text().splitlines() if l.strip() and not l.startswith("#")]
    out = Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    work.mkdir(exist_ok=True)

    order, seen = [], set()

    def visit(name, chain):
        if name in seen:
            return
        seen.add(name)
        info = aur_info([name]).get(name)
        if not info:
            # maybe it's provided by another AUR package: search by provides
            sys.exit(f"[aur] {name} is neither in the official repos nor in the AUR (needed by {' -> '.join(chain)})")
        deps = [bare(d) for d in info.get("Depends", []) + info.get("MakeDepends", [])]
        for d in deps:
            if d and not official(d):
                log(f"{name} needs {d} from the AUR")
                visit(d, chain + [d])
        order.append(info)

    for t in targets:
        if official(t):
            log(f"{t} is in the official repos now; not building it")
            continue
        visit(t, [t])

    built = set()
    for info in order:
        base = info["PackageBase"]
        if base in built:
            continue
        built.add(base)
        d = work / base
        if d.exists():
            shutil.rmtree(d)
        log(f"building {base} {info['Version']}")
        subprocess.run(["git", "clone", "--depth", "1", f"https://aur.archlinux.org/{base}.git", str(d)], check=True)
        subprocess.run(["makepkg", "-si", "--noconfirm", "--needed", "--nocheck", "--skippgpcheck"], cwd=d, check=True)
        for pkg in d.glob("*.pkg.tar.*"):
            if pkg.name.endswith(".sig") or "-debug-" in pkg.name:
                continue
            shutil.copy2(pkg, out)
            log(f"  -> {pkg.name}")
    log("done")


if __name__ == "__main__":
    main()
