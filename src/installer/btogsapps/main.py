#!/usr/bin/env python3
# btogsOS: the optional btogs apps are already on the live system (and so copied to the new
# one). This job removes the ones that weren't ticked on the "Extra apps" page (the netinstall
# module, which records the ticked packages in GlobalStorage "packageOperations").
import os

import libcalamares
from libcalamares.utils import target_env_call


def pretty_name():
    return "Setting up the extra btogs apps"


def chosen_packages():
    chosen = set()
    for op in libcalamares.globalstorage.value("packageOperations") or []:
        if not isinstance(op, dict):
            continue
        for key in ("install", "try_install"):
            for p in op.get(key) or []:
                name = p.get("package") if isinstance(p, dict) else p
                if name:
                    chosen.add(str(name))
    return chosen


def run():
    apps = libcalamares.job.configuration.get("apps", [])
    chosen = chosen_packages()
    drop = [a for a in apps if a not in chosen]
    libcalamares.utils.debug("btogsapps: chosen {}, removing {}".format(sorted(chosen), drop))
    if not drop:
        return None
    root = libcalamares.globalstorage.value("rootMountPoint") or "/"
    if os.path.exists(os.path.join(root, "etc/arch-release")):
        installed = [a for a in drop if target_env_call(["pacman", "-Q", a]) == 0]
        if installed:
            target_env_call(["pacman", "-Rns", "--noconfirm"] + installed)
    else:
        installed = [a for a in drop if target_env_call(["dpkg", "-s", a]) == 0]
        if installed:
            target_env_call(["env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "purge", "-y"] + installed)
    return None
