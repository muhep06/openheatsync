# SPDX-License-Identifier: GPL-3.0-or-later
"""Serial connection to the Heat&Sync display.

USB CDC serial, VID:PID 1a86:5722, serial "USB35INCHIPSV2".
115200 8N1, DTR + RTS enabled, write-only (the vendor app never reads).
"""

from __future__ import annotations

import os
import threading
import time

import serial
from serial.tools import list_ports

from .protocol import CMD_HELLO, CMD_SCREEN_OFF, CMD_SCREEN_ON, FRAMES, header, stats_packet

VID, PID = 0x1A86, 0x5722
BAUD = 115200


def list_devices() -> list:
    """All connected Heat&Sync displays (pyserial ListPortInfo)."""
    return [p for p in list_ports.comports() if p.vid == VID and p.pid == PID]


def find_port() -> str:
    for p in list_devices():
        return p.device
    raise RuntimeError(
        "Heat&Sync display not found (USB 1a86:5722). Is the USB header connected? "
        "On Windows, close the GAMEPOWER app first."
    )


class HeatSyncLCD:
    def __init__(self, port: str | None = None):
        self.port = port or find_port()
        self._lock = threading.Lock()
        self.frame = 0
        # exclusive: two programs writing at once would garble the packets (Linux uses
        # flock; Windows ports are always exclusive and reject the option)
        self.ser = serial.Serial(self.port, BAUD, bytesize=8, parity="N", stopbits=1,
                                 timeout=1, write_timeout=5,
                                 exclusive=True if os.name == "posix" else None)
        self.ser.dtr = True
        self.ser.rts = True
        self.hello()

    def _write(self, data: bytes):
        with self._lock:
            self.ser.write(data)

    def hello(self):
        time.sleep(0.1)
        self._write(header(CMD_HELLO))
        time.sleep(0.3)
        self._write(header(CMD_SCREEN_ON))  # sent like the vendor app; the first stats packet wakes the screen

    def send_stats(self, cpu_load: float, cpu_temp: float, gpu_temp: float):
        self._write(stats_packet(cpu_load, cpu_temp, gpu_temp, self.frame))
        self.frame = (self.frame + 1) % FRAMES

    def screen_off(self):
        self._write(header(CMD_SCREEN_OFF))

    def screen_on(self):
        self._write(header(CMD_SCREEN_ON))

    def close(self, screen_off: bool = True):
        """Blank the screen (like the GAMEPOWER app does on exit) and release the port."""
        if not self.ser.is_open:
            return
        try:
            if screen_off:
                self.screen_off()
                self.ser.flush()
                time.sleep(0.1)
        except Exception:
            pass
        try:
            self.ser.close()
        except Exception:
            pass


class DryRunLCD(HeatSyncLCD):
    """Prints every packet instead of writing it: try openheatsync without the display."""

    def __init__(self, port: str | None = None):
        self.port = "dry-run"
        self._lock = threading.Lock()
        self.frame = 0
        self.hello()

    def _write(self, data: bytes):
        print(f"[dry-run] {data.hex(' ')}", flush=True)

    def hello(self):
        self._write(header(CMD_HELLO))
        self._write(header(CMD_SCREEN_ON))

    def close(self, screen_off: bool = True):
        if screen_off:
            self.screen_off()
