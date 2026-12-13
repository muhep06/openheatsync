# SPDX-License-Identifier: GPL-3.0-or-later
"""System sensors. The display shows CPU and GPU temperature (plus CPU load in the header).

Works on Linux (primary target) and degrades gracefully on Windows.
GPUs are numbered NVIDIA first, then AMD (most VRAM first): see `openheatsync detect`.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import amdgpu, cpu, nvidia


@dataclass
class Stats:
    cpu_load: float
    cpu_temp: float | None
    gpu_temp: float | None


def gpu_temp(index: int = 0) -> float | None:
    n = nvidia.count()
    if index < n:
        return nvidia.temp(index)
    return amdgpu.temp(index - n)


def gpus() -> list[dict]:
    """Every GPU with a temperature sensor, in --gpu order."""
    out = [{"name": name, "temp": t, "source": nvidia.source()} for name, t in nvidia.devices()]
    out += [{"name": f"AMD GPU ({c['card']})", "temp": c["temp"], "source": "amdgpu"} for c in amdgpu.cards()]
    return out


def read(cpu_sensor: str | None = None, gpu: int = 0) -> Stats:
    return Stats(cpu_load=cpu.load(), cpu_temp=cpu.temp(cpu_sensor), gpu_temp=gpu_temp(gpu))
