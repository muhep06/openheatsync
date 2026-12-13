# openheatsync: notes for contributors and AI assistants

openheatsync is an unofficial Linux driver (best-effort on Windows) for the GamePower
Heat&Sync v1 3.5" case display (USB `1a86:5722`). The display draws its built-in theme
itself; the host only sends CPU and GPU temperature in a 20-byte packet (command 169)
every 0.8 s. See `README.md` for users and `docs/protocol.md` for the protocol.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev,nvidia]'
.venv/bin/pytest                          # no hardware needed
.venv/bin/openheatsync run --dry-run -v   # whole program without the display
.venv/bin/openheatsync detect             # what the program sees on this machine
```

## Layout

```
src/openheatsync/
  protocol.py     pure packet builders (header, stats_packet); stdlib only, no I/O
  device.py       pyserial: find_port, HeatSyncLCD, DryRunLCD
  monitor.py      main loop, SIGTERM/Windows console handling, blank screen on exit
  cli.py          run (default) | detect | off | on; imports pyserial lazily
  detect.py       `detect` output, meant to be pasted into bug reports
  sensors/        cpu.py (load, hwmon temperature, sensor ids), nvidia.py (NVML, nvidia-smi),
                  amdgpu.py (sysfs), lhm.py (Windows, LibreHardwareMonitor web server)
tests/            test_protocol.py (packets captured from the vendor app), test_sensors.py
                  (fake hwmon/sysfs), test_cli.py (--dry-run)
docs/protocol.md  protocol knowledge, each item marked verified or observed
packaging/linux/  60-openheatsync.rules (uaccess), openheatsync.service (systemd user unit)
```

## Rules

- **Never add vendor material**: no files from the GAMEPOWER app (exe, dll, msi, themes)
  and no decompiled or copied vendor code, even partly. Describe findings in your own
  words in `docs/protocol.md`.
- `protocol.py` stays pure so it can be tested against captured bytes. Sensors do not
  know about the display; the display does not know about sensors.
- The golden packet must keep passing:
  `stats_packet(cpu_load=7, cpu_temp=39, gpu_temp=43, frame=0)` ==
  `01 c2 b0 1c 00 a9 03 09 04 03 00 00 00 00 00 00 00 00 00 00`.
- Only call a protocol fact **verified** after testing it on a real display. Never send
  flash commands (194, 198, 201, 212): they can overwrite the stock theme.
- Keep it small: the display shows two numbers. No config files, plugin systems or
  extra sensors unless the display can show them.
- Python 3.10+. Dependencies: pyserial, psutil; optional nvidia-ml-py.
- Every source file starts with `# SPDX-License-Identifier: GPL-3.0-or-later`.
- Code, comments and docs in English. `README.tr.md` mirrors `README.md` in Turkish:
  update both when user-facing behaviour changes.

## Verified behaviour worth knowing

- `108` blanks the screen. `109` alone does not wake it; the next `169` packet does.
  `openheatsync on` therefore sends a stats packet.
- Temperatures are clamped to 0..99 because the theme shows two digits.
- CPU sensor ids are `chip/label` as psutil reports them (`k10temp/Tctl`); a bare chip
  name picks its best label (Tdie > Tctl > Package id 0); repeats get `#2`.
- GPUs are numbered NVIDIA first, then AMD (most VRAM first).
