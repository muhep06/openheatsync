# SPDX-License-Identifier: GPL-3.0-or-later
"""AMD GPU temperature on Linux via sysfs/hwmon (amdgpu driver)."""

from __future__ import annotations

import glob
import os
import re

DRM_ROOT = "/sys/class/drm"
AMD_VENDOR = "0x1002"
_CARD = re.compile(r"card\d+$")  # skip connector entries like card0-DP-1


def _read(path: str) -> str | None:
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None


def cards() -> list[dict]:
    """AMD GPUs with a temperature sensor, discrete (most VRAM) first."""
    found = []
    for name in sorted(os.listdir(DRM_ROOT) if os.path.isdir(DRM_ROOT) else []):
        if not _CARD.match(name):
            continue
        dev = os.path.join(DRM_ROOT, name, "device")
        if _read(os.path.join(dev, "vendor")) != AMD_VENDOR:
            continue
        temp = None
        for t in sorted(glob.glob(os.path.join(dev, "hwmon", "hwmon*", "temp1_input"))):
            raw = _read(t)
            if raw and raw.lstrip("-").isdigit():
                temp = int(raw) / 1000
                break
        if temp is None:
            continue
        vram = _read(os.path.join(dev, "mem_info_vram_total"))
        found.append({"card": name, "temp": temp, "vram": int(vram) if vram and vram.isdigit() else 0})
    return sorted(found, key=lambda c: -c["vram"])


def temp(index: int = 0) -> float | None:
    found = cards()
    return found[index]["temp"] if index < len(found) else None
