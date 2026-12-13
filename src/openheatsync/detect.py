# SPDX-License-Identifier: GPL-3.0-or-later
"""`openheatsync detect`: what the program sees. Paste this output into bug reports."""

from __future__ import annotations

import platform
import time

from . import __version__, sensors
from .protocol import stats_packet
from .sensors import cpu


def _fmt(t: float | None) -> str:
    return f"{t:5.1f} °C" if t is not None else "   n/a"


def detect() -> int:
    print(f"openheatsync {__version__}, Python {platform.python_version()}, {platform.platform()}")

    print("\nDisplay:")
    try:
        from .device import list_devices
        found = list_devices()
    except ImportError:
        found = None
        print("  pyserial is not installed")
    if found == []:
        print("  not found (USB 1a86:5722). Is the USB header connected?")
    for p in found or []:
        print(f"  {p.device}  {p.vid:04x}:{p.pid:04x}  serial {p.serial_number}  {p.description}")

    sensors_list, default = cpu.list_sensors()
    print("\nTemperature sensors (use with --cpu-sensor ID), * = default for CPU:")
    if not sensors_list:
        print("  none found" + ("" if platform.system() != "Windows"
                                else " (start LibreHardwareMonitor with its web server)"))
    width = max((len(sid) for sid, _ in sensors_list), default=0)
    for sid, t in sensors_list:
        print(f"  {'*' if sid == default else ' '} {sid:<{width}}  {_fmt(t)}")

    print("\nGPUs (use with --gpu N):")
    gpus = sensors.gpus()
    if not gpus:
        print("  none found (NVIDIA needs nvidia-ml-py or nvidia-smi; AMD needs the amdgpu driver)")
    for i, g in enumerate(gpus):
        print(f"  {i}  {g['name']}  {_fmt(g['temp'])}  via {g['source']}")

    sensors.read()  # prime cpu_percent
    time.sleep(0.5)
    s = sensors.read()
    print(f"\nWould send: CPU {s.cpu_load:.0f} %  CPU {_fmt(s.cpu_temp)}  GPU {_fmt(s.gpu_temp)}")
    print(f"  {stats_packet(s.cpu_load, s.cpu_temp or 0, s.gpu_temp or 0, 0).hex(' ')}")
    return 0
