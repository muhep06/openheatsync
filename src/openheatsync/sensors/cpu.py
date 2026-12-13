# SPDX-License-Identifier: GPL-3.0-or-later
"""CPU load and temperature (Linux hwmon via psutil, Windows via LibreHardwareMonitor).

Sensors are named "chip/label" as psutil reports them, e.g. "k10temp/Tctl" or
"coretemp/Package id 0". A bare chip name ("k10temp") picks that chip's best label.
"""

from __future__ import annotations

from collections import Counter

import psutil

from . import lhm

# hwmon drivers that report the CPU temperature, best first
CPU_SENSOR_NAMES = ("k10temp", "zenpower", "coretemp", "cpu_thermal", "acpitz")
# labels within a driver, best first. Tdie is the real die temperature; on some
# older Ryzen CPUs Tctl carries a +10..27 °C fan-control offset (on Zen 3/4 they match).
PREFERRED_LABELS = ("Tdie", "Tctl", "Package id 0")


def load() -> float:
    return psutil.cpu_percent(interval=None)


def _hwmon() -> dict | None:
    fn = getattr(psutil, "sensors_temperatures", None)
    return fn() if fn else None


def sensor_ids(temps: dict) -> list[tuple[str, float]]:
    """Every temperature as (id, °C). Repeated ids (two NVMe drives) get "#2", "#3"."""
    out, seen = [], Counter()
    for chip, entries in temps.items():
        for e in entries:
            base = f"{chip}/{e.label}" if e.label else chip
            seen[base] += 1
            out.append((base if seen[base] == 1 else f"{base}#{seen[base]}", e.current))
    return out


def _best_in_chip(chip: str, temps: dict) -> str | None:
    ids = [sid for sid, _ in sensor_ids({chip: temps.get(chip) or []})]
    for label in PREFERRED_LABELS:
        if f"{chip}/{label}" in ids:
            return f"{chip}/{label}"
    return ids[0] if ids else None


def default_sensor(temps: dict) -> str | None:
    for chip in CPU_SENSOR_NAMES:
        sid = _best_in_chip(chip, temps)
        if sid:
            return sid
    return None


def resolve(sensor: str | None, temps: dict) -> str | None:
    """The sensor id actually used for `sensor` (None = automatic)."""
    if not sensor:
        return default_sensor(temps)
    if "/" not in sensor and "#" not in sensor and sensor in temps:
        return _best_in_chip(sensor, temps)
    return sensor


def temp(sensor: str | None = None) -> float | None:
    temps = _hwmon()
    if temps is None:
        return lhm.cpu_temp(sensor)
    return dict(sensor_ids(temps)).get(resolve(sensor, temps))


def list_sensors() -> tuple[list[tuple[str, float]], str | None]:
    """All temperature sensors and the one used by default."""
    temps = _hwmon()
    if temps is None:
        found = lhm.cpu_temps()
        return list(found.items()), lhm.default_name(found)
    return sensor_ids(temps), default_sensor(temps)
