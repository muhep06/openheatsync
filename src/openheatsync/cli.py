# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line interface.

    openheatsync                    # same as `openheatsync run`
    openheatsync run --once -v      # send one packet and print it
    openheatsync run --dry-run      # print packets instead of sending them (no display needed)
    openheatsync detect             # display, CPU temperature sensors and GPUs found
    openheatsync off | on           # blank / wake the screen
"""

from __future__ import annotations

import argparse
import sys

from . import __version__

COMMANDS = ("run", "detect", "off", "on")


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="openheatsync",
        description="Unofficial driver for the GamePower Heat&Sync v1 case LCD. "
                    "Without a command, `run` is used.")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="command", metavar="{run,detect,off,on}")

    port = argparse.ArgumentParser(add_help=False)
    port.add_argument("--port", help="serial port (auto-detected, e.g. /dev/ttyACM0)")

    run = sub.add_parser("run", parents=[port], help="send live CPU/GPU temperatures to the display")
    run.add_argument("--interval", type=float, default=0.8, help="seconds between updates (default 0.8, like the vendor app)")
    run.add_argument("--once", action="store_true", help="send a single update and exit")
    run.add_argument("--keep-on", action="store_true", help="leave the screen on when exiting")
    run.add_argument("--dry-run", action="store_true", help="print packets instead of sending them")
    run.add_argument("--cpu-sensor", metavar="ID",
                     help='CPU temperature sensor, e.g. "k10temp/Tctl" or "k10temp" (see `detect`)')
    run.add_argument("--gpu", type=int, default=0, metavar="N", help="GPU number from `detect` (default 0)")
    run.add_argument("--wait", action="store_true",
                     help="wait for a missing or unplugged display instead of exiting (used by the service)")
    run.add_argument("-v", "--verbose", action="store_true", help="print every packet")

    sub.add_parser("detect", help="list the display, temperature sensors and GPUs")
    sub.add_parser("off", parents=[port], help="blank the screen")
    sub.add_parser("on", parents=[port], help="wake the screen (sends one update)")
    return ap


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    first = next((a for a in argv if not a.startswith("-")), None)
    if first not in COMMANDS and not {"-h", "--help", "--version"} & set(argv):
        argv.insert(0, "run")
    a = _parser().parse_args(argv)
    try:
        if a.command == "detect":
            from .detect import detect
            return detect()
        if a.command in ("off", "on"):
            from .device import HeatSyncLCD
            lcd = HeatSyncLCD(a.port)
            if a.command == "off":
                lcd.screen_off()
            else:  # 109 alone does not wake a blanked screen; a stats packet does (verified)
                from . import sensors
                s = sensors.read()
                lcd.send_stats(s.cpu_load, s.cpu_temp or 0, s.gpu_temp or 0)
            lcd.close(screen_off=False)
            return 0
        from .monitor import run  # imported late so --help/--version work without pyserial
        run(port=a.port, interval=a.interval, once=a.once, keep_on=a.keep_on, verbose=a.verbose,
            dry_run=a.dry_run, cpu_sensor=a.cpu_sensor, gpu=a.gpu, wait=a.wait)
        return 0
    except (RuntimeError, OSError) as e:  # not found, permission denied, unplugged (SerialException)
        print(f"openheatsync: {e}", file=sys.stderr)
        if "ermission" in str(e):
            print("Hint: install the udev rule from packaging/linux so normal users can use the display.",
                  file=sys.stderr)
        elif "lock" in str(e):
            print("Hint: another program is using the display. Is the service running? "
                  "Stop it with: systemctl --user stop openheatsync", file=sys.stderr)
        return 1
