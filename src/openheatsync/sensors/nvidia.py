# SPDX-License-Identifier: GPL-3.0-or-later
"""NVIDIA GPU temperature.

Uses NVML through the optional `nvidia-ml-py` package (pip install openheatsync[nvidia]),
which is cheap to call every tick. Falls back to running `nvidia-smi`.
"""

from __future__ import annotations

import shutil
import subprocess

_nvml = None  # the pynvml module once initialised, False if unavailable
_count = None


def _get_nvml():
    global _nvml
    if _nvml is None:
        try:
            import pynvml

            pynvml.nvmlInit()
            _nvml = pynvml
        except Exception:
            _nvml = False
    return _nvml


def source() -> str | None:
    if _get_nvml():
        return "NVML"
    return "nvidia-smi" if shutil.which("nvidia-smi") else None


def _smi(query: str, index: int | None = None) -> list[str]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    args = [exe, f"--query-gpu={query}", "--format=csv,noheader,nounits"]
    if index is not None:
        args[1:1] = ["-i", str(index)]
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=2).stdout
    except Exception:
        return []
    return [line.strip() for line in out.strip().splitlines() if line.strip()]


def parse_smi_temp(out: str) -> float | None:
    lines = out.strip().splitlines()
    try:
        return float(lines[0])
    except (IndexError, ValueError):
        return None


def count() -> int:
    """Number of NVIDIA GPUs (cached: it does not change while running)."""
    global _count
    if _count is None:
        nvml = _get_nvml()
        try:
            _count = nvml.nvmlDeviceGetCount() if nvml else len(_smi("index"))
        except Exception:
            _count = 0
    return _count


def temp(index: int = 0) -> float | None:
    nvml = _get_nvml()
    if nvml:
        try:
            handle = nvml.nvmlDeviceGetHandleByIndex(index)
            return float(nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU))
        except Exception:
            return None
    return parse_smi_temp("\n".join(_smi("temperature.gpu", index)))


def devices() -> list[tuple[str, float | None]]:
    """(name, °C) for every NVIDIA GPU."""
    nvml = _get_nvml()
    out = []
    for i in range(count()):
        if nvml:
            try:
                name = nvml.nvmlDeviceGetName(nvml.nvmlDeviceGetHandleByIndex(i))
                name = name.decode() if isinstance(name, bytes) else name
            except Exception:
                name = f"NVIDIA GPU {i}"
        else:
            name = (_smi("name", i) or [f"NVIDIA GPU {i}"])[0]
        out.append((name, temp(i)))
    return out
