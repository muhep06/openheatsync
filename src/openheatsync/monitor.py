# SPDX-License-Identifier: GPL-3.0-or-later
"""Main loop: read sensors, send them to the display, shut down cleanly."""

from __future__ import annotations

import signal
import sys
import time

from . import sensors
from .device import DryRunLCD, HeatSyncLCD
from .protocol import stats_packet


def _raise_interrupt(*_):
    """systemd stops the service with SIGTERM: unwind like Ctrl+C so the screen is blanked."""
    raise KeyboardInterrupt


RETRY_SECONDS = 5


def _open(port: str | None, dry_run: bool, wait: bool):
    """Open the display. With `wait`, keep trying quietly until it shows up."""
    announced = False
    while True:
        try:
            return DryRunLCD() if dry_run else HeatSyncLCD(port)
        except (RuntimeError, OSError) as e:  # not found, permission denied, busy
            if not wait:
                raise
            if not announced:
                print(f"waiting for the display: {e}", file=sys.stderr, flush=True)
                announced = True
            time.sleep(RETRY_SECONDS)


def run(port: str | None = None, interval: float = 0.8, once: bool = False,
        keep_on: bool = False, verbose: bool = False, dry_run: bool = False,
        cpu_sensor: str | None = None, gpu: int = 0, wait: bool = False) -> None:
    """Send sensor values until stopped. With `wait` (used by the service), a missing or
    unplugged display is waited for instead of being an error."""
    signal.signal(signal.SIGTERM, _raise_interrupt)  # before opening, so no window is left
    off = not keep_on and not once
    current = {"lcd": None}
    _on_windows_close(lambda: current["lcd"] and current["lcd"].close(screen_off=off))

    first = sensors.read(cpu_sensor, gpu)  # also primes psutil cpu_percent
    if first.cpu_temp is None:
        print(f"warning: no CPU temperature from {cpu_sensor or 'any known sensor'}, sending 0 "
              "(see `openheatsync detect`)", file=sys.stderr, flush=True)
    if first.gpu_temp is None:
        print(f"warning: no temperature for GPU {gpu}, sending 0 (see `openheatsync detect`)",
              file=sys.stderr, flush=True)
    try:
        while True:
            lcd = current["lcd"] = _open(port, dry_run, wait)
            print(f"Heat&Sync on {lcd.port}", flush=True)
            try:
                _send_loop(lcd, interval, once, verbose, dry_run, cpu_sensor, gpu)
                break
            except OSError as e:  # unplugged while running (SerialException is an OSError)
                if not wait:
                    raise
                print(f"display disconnected: {e}", file=sys.stderr, flush=True)
                lcd.close(screen_off=False)
                current["lcd"] = None
    except KeyboardInterrupt:
        pass
    finally:
        if current["lcd"]:
            current["lcd"].close(screen_off=off)


def _send_loop(lcd, interval, once, verbose, dry_run, cpu_sensor, gpu) -> None:
    while True:
        t0 = time.monotonic()
        s = sensors.read(cpu_sensor, gpu)
        cpu_t = s.cpu_temp or 0
        gpu_t = s.gpu_temp or 0
        if verbose or dry_run:
            pkt = stats_packet(s.cpu_load, cpu_t, gpu_t, lcd.frame)
            sent = "" if dry_run else f"  -> {pkt.hex(' ')}"  # dry-run prints the packet itself
            print(f"cpu {s.cpu_load:5.1f}% {cpu_t:5.1f}C  gpu {gpu_t:5.1f}C{sent}", flush=True)
        lcd.send_stats(s.cpu_load, cpu_t, gpu_t)
        if once:
            return
        time.sleep(max(0.0, interval - (time.monotonic() - t0)))


_handler_ref = None  # keep the ctypes callback alive


def _on_windows_close(cleanup):
    """Closing the console window, logoff or shutdown kills Python without running
    `finally`, so hook the console control handler to blank the screen first."""
    global _handler_ref
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
    def handler(event):
        if event in (0, 1):  # Ctrl+C / Ctrl+Break: KeyboardInterrupt path handles it
            return False
        cleanup()  # 2 close window, 5 logoff, 6 shutdown
        return False

    _handler_ref = handler
    ctypes.windll.kernel32.SetConsoleCtrlHandler(handler, True)
