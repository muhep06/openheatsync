# Contributing to openheatsync

Thanks for helping. Issues and pull requests can be written in English or Turkish.

## Reporting a problem

Please include the output of:

```bash
openheatsync detect
```

It shows your version, the display, every temperature sensor and GPU found, and the
packet that would be sent. If the display shows something wrong, say what it shows.

**Other brands:** if a display with USB ID `1a86:5722` from another brand works (or does
not), an issue with `detect` output and the brand/model is very useful.

## Development setup

```bash
git clone https://github.com/muhep06/openheatsync
cd openheatsync
python3 -m venv .venv
.venv/bin/pip install -e '.[dev,nvidia]'
.venv/bin/pytest
```

The tests need no hardware. Without the display you can still run the whole program:

```bash
.venv/bin/openheatsync run --dry-run -v
```

## Layout

```
src/openheatsync/
  protocol.py     builds packets; pure functions, no I/O, no dependencies
  device.py       serial port: find, open, hello, write, close
  monitor.py      main loop and clean shutdown
  cli.py          commands and options
  detect.py       `openheatsync detect`
  sensors/        cpu.py (load + temperature), nvidia.py, amdgpu.py, lhm.py (Windows)
tests/            pytest; protocol tests use packets captured from the vendor app
docs/protocol.md  everything known about the protocol
packaging/linux/  udev rule and systemd user service
```

Rules of thumb:

- `protocol.py` stays pure, so it can be tested against captured packets.
- Sensors do not know about the display; the display does not know about sensors.
- Keep it small. The display shows two numbers.

## Protocol findings

New findings go in [docs/protocol.md](docs/protocol.md) with the raw bytes and how they
were obtained, marked **verified** only if tested on a real display.

**Do not add vendor files or decompiled code** to this repository: no `.exe`, `.dll`,
installers, theme files or code copied from the vendor app, even partly. Describe what
you learned in your own words. This keeps the project legally clean for everyone.

Flash commands (194, 198, 201, 212) can overwrite the display's built-in theme. Do not
send them to a display you cannot afford to lose.

## License

By contributing you agree that your contribution is licensed under
[GPL-3.0-or-later](LICENSE), like the rest of the project. Start new source files with:

```python
# SPDX-License-Identifier: GPL-3.0-or-later
```

## Security and conduct

Report security problems and critical bugs privately, see [SECURITY.md](SECURITY.md).
Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md).
