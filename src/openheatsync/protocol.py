# SPDX-License-Identifier: GPL-3.0-or-later
"""Heat&Sync v1 wire protocol: pure functions that build packets, no I/O.

Captured from GAMEPOWER.exe (a TURZX / Turing "UsbMonitor" build) by hooking
System.IO.Ports.SerialPort.Write inside the running app. The theme is stored and
rendered by the device itself; the host only sends numbers.

Session observed:
    00 00 00 00 00 ff                                   handshake (cmd 255)
    then every ~0.8 s:
    01 c2 b0 1c 00 a9 03 09 04 03 00 00 00 00 00 00 00 00 00 00   cmd 169, 20 bytes

Header (6 bytes) packs x, y, ex, ey as 10-bit values + command byte.
For cmd 169: x = CPU load %, y = GPU temp, ex = CPU load %, ey = 0
Payload: [6] CPU temp tens, [7] CPU temp ones, [8] GPU temp tens, [9] GPU temp ones,
         [10] = [11] = animation frame 0..7, rest 0.
"""

from __future__ import annotations

import math

CMD_SCREEN_OFF = 108  # verified: blanks the screen
CMD_SCREEN_ON = 109  # sent by the app; no visible effect, a blanked screen wakes on the next 169
CMD_BRIGHTNESS = 110  # sent by the app, but no visible effect in built-in theme mode
CMD_STATS = 169  # also wakes a screen blanked by 108 (verified 2026-12-13)
CMD_HELLO = 255

STATS_PACKET_LEN = 20
FRAMES = 8  # animation frames cycled by the app


def header(cmd: int, x: int = 0, y: int = 0, ex: int = 0, ey: int = 0) -> bytes:
    return bytes((
        (x >> 2) & 0xFF,
        (((x & 3) << 6) + (y >> 4)) & 0xFF,
        (((y & 0xF) << 4) + (ex >> 6)) & 0xFF,
        (((ex & 0x3F) << 2) + (ey >> 8)) & 0xFF,
        ey & 0xFF,
        cmd & 0xFF,
    ))


def _two_digits(value: float) -> int:
    """The theme shows two digits: clamp to 0..99 (105 °C must read 99, not 05)."""
    if not math.isfinite(value):
        return 0
    return max(0, min(99, int(value)))


def stats_packet(cpu_load: float, cpu_temp: float, gpu_temp: float, frame: int) -> bytes:
    load = max(0, min(100, int(cpu_load))) if math.isfinite(cpu_load) else 0
    ct = _two_digits(cpu_temp)
    gt = _two_digits(gpu_temp)
    pkt = bytearray(STATS_PACKET_LEN)
    pkt[0:6] = header(CMD_STATS, load, gt, load, 0)
    pkt[6], pkt[7] = ct // 10, ct % 10
    pkt[8], pkt[9] = gt // 10, gt % 10
    pkt[10] = pkt[11] = frame & (FRAMES - 1)
    return bytes(pkt)
