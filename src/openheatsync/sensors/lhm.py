# SPDX-License-Identifier: GPL-3.0-or-later
"""CPU temperature on Windows from LibreHardwareMonitor's built-in web server.

psutil cannot read CPU temperatures on Windows. Run LHM as administrator and enable
Options -> Remote Web Server -> Run. Sensors are named as LHM shows them, e.g. "CPU Package".
"""

from __future__ import annotations

import json
import re
import time
import urllib.request

LHM_URL = "http://127.0.0.1:8085/data.json"
# preferred CPU temperature sensor names in LibreHardwareMonitor, best first
LHM_CPU_NAMES = ("Core (Tctl/Tdie)", "CPU Package", "Package", "Core (Tctl)", "Tdie", "CCD1 (Tdie)")

_retry_at = 0.0


def _value(node: dict) -> float | None:
    raw = node.get("RawValue")
    if isinstance(raw, (int, float)):
        return float(raw)
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(node.get("Value", "")))
    return float(m.group().replace(",", ".")) if m else None


def cpu_temps() -> dict[str, float]:
    """All CPU temperatures LHM reports, by name. Empty if LHM is not running."""
    global _retry_at
    if time.monotonic() < _retry_at:
        return {}
    try:
        with urllib.request.urlopen(LHM_URL, timeout=0.4) as r:
            root = json.load(r)
    except Exception:
        _retry_at = time.monotonic() + 10  # not running; don't stall every tick
        return {}

    def walk(n, in_cpu=False):
        in_cpu = in_cpu or "cpu" in str(n.get("ImageURL", "")).lower()
        if in_cpu and not n.get("Children") and "°C" in str(n.get("Value", "")):
            yield n
        for c in n.get("Children", []):
            yield from walk(c, in_cpu)

    found = {n.get("Text"): _value(n) for n in walk(root)}
    return {k: v for k, v in found.items() if v is not None}


def default_name(temps: dict[str, float]) -> str | None:
    for name in LHM_CPU_NAMES:
        if name in temps:
            return name
    return max(temps, key=temps.get) if temps else None


def cpu_temp(name: str | None = None) -> float | None:
    temps = cpu_temps()
    return temps.get(name or default_name(temps))
