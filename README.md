# openheatsync

Linux support for the **GamePower Heat&Sync v1** 3.5" case display: shows your CPU and
GPU temperature on it, like the vendor's Windows-only app does.

[Türkçe](README.tr.md)

> **Unofficial.** openheatsync is a community project. It is not made, endorsed or
> supported by GamePower. "GamePower" and "Heat&Sync" are their trademarks, used here
> only to say which hardware this works with.

## What it does

The display has its theme built in and draws it itself: the computer only sends two
numbers, the CPU and GPU temperature. openheatsync reads them from your system and
sends them every 0.8 seconds, the same way the vendor app does. It cannot show custom
images or themes: the display's firmware ignores them (see [docs/protocol.md](docs/protocol.md)).

## Supported hardware

| | |
|---|---|
| Display | GamePower Heat&Sync v1 (3.5", connects to an internal USB header) |
| USB ID | `1a86:5722`, serial `USB35INCHIPSV2`. Check with `lsusb \| grep 1a86:5722` |
| CPU temperature | AMD (`k10temp`, `zenpower`), Intel (`coretemp`), others via hwmon |
| GPU temperature | NVIDIA (NVML or `nvidia-smi`), AMD (`amdgpu`) |

Displays with the same USB ID sold under other brands may work too. If yours does,
please open an issue with the output of `openheatsync detect`.

## Install (Linux)

### Ubuntu, Linux Mint, Zorin, Pop!_OS, Debian

1. Download `openheatsync_<version>_all.deb` from the
   [Releases](https://github.com/muhep06/openheatsync/releases) page.
2. Double-click it and choose *Install*. The software center warns about an
   **unknown publisher**: that is normal for any package downloaded outside the
   distribution's own repositories. Or, in a terminal:
   `sudo apt install ./openheatsync_*_all.deb`
3. That's it: the display starts showing temperatures within a few seconds, and from
   now on at every login.

To update to a new version, run `sudo apt install ./openheatsync_*_all.deb` with the new
file: the software center only says *installed* and does not offer the update. The
display keeps running.

To remove it: `sudo apt remove openheatsync`. The screen goes dark. (A package installed
from a downloaded file does not show up in Ubuntu's App Center, so it cannot be removed
there.)

### Other distributions (from source)

You need Python 3.10 or newer:

```bash
sudo apt install git pipx       # or your distribution's equivalent
git clone https://github.com/muhep06/openheatsync
cd openheatsync
pipx install .
pipx inject openheatsync nvidia-ml-py     # NVIDIA GPU only: faster readings
```

Let your user open the display without root (once):

```bash
sudo cp packaging/linux/60-openheatsync.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

Check that everything is found, then try it:

```bash
openheatsync detect
openheatsync run -v        # Ctrl+C to stop; the screen goes dark on exit
```

Start at login:

```bash
mkdir -p ~/.config/systemd/user
cp packaging/linux/openheatsync.service ~/.config/systemd/user/
systemctl --user enable --now openheatsync
```

The service restarts by itself if the display is missing or comes back after suspend.
Logs: `journalctl --user -u openheatsync`.

## Usage

| Command | |
|---|---|
| `openheatsync` or `openheatsync run` | send live temperatures to the display |
| `openheatsync detect` | list the display, all temperature sensors and GPUs |
| `openheatsync off` / `on` | blank / wake the screen |
| `openheatsync --version` | |

Options for `run`:

| Option | |
|---|---|
| `--cpu-sensor ID` | CPU temperature sensor from `detect`, e.g. `k10temp/Tccd1`, or a chip name like `k10temp` |
| `--gpu N` | GPU number from `detect` (default 0) |
| `--interval SECONDS` | time between updates (default 0.8) |
| `--once` | send one update and exit |
| `--keep-on` | leave the screen on when exiting |
| `--dry-run` | print the packets instead of sending them: try it without the display |
| `--port PATH` | serial port, if auto-detection picks the wrong one |
| `-v` | print every packet |

By default the CPU temperature comes from `Tdie`, then `Tctl` (AMD) or `Package id 0`
(Intel). To use options with the service, run `systemctl --user edit openheatsync` and add
(with the .deb package the command is `/usr/bin/openheatsync`):

```ini
[Service]
ExecStart=
ExecStart=%h/.local/bin/openheatsync run --wait --cpu-sensor k10temp/Tccd1
```

## Troubleshooting

**`Heat&Sync display not found`**: check `lsusb | grep 1a86:5722`. If it is not listed,
check the cable on the motherboard's USB 2.0 header.

**`Could not exclusively lock port`**: another copy is already using the display, usually
the service. Stop it first: `systemctl --user stop openheatsync`.

**`Permission denied`**: install the udev rule above, then unplug and replug the display or
restart. The rule gives access to the user logged in at the computer.

**CPU or GPU shows 00**: run `openheatsync detect`. If the default sensor is missing, pick one
with `--cpu-sensor`. For NVIDIA you need the proprietary driver (`nvidia-smi` must work).

**The screen is frozen on old values**: it shows the last numbers it received. Check that
`openheatsync` is running (`systemctl --user status openheatsync`).

## Windows

Windows is not the main target, and the vendor app exists there, but openheatsync works
too. Close the GAMEPOWER app first, then:

```bat
pip install git+https://github.com/muhep06/openheatsync
openheatsync detect
openheatsync run -v
```

Windows does not let programs read the CPU temperature directly, so openheatsync reads it
from [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor):
run it as administrator and turn on *Options → Remote Web Server → Run*. Without it the
CPU temperature shows 00.

## How it works

The protocol was worked out by recording what the vendor app writes to the display's
serial port. The details, including what does not work and why, are in
[docs/protocol.md](docs/protocol.md).

## Contributing

Bug reports, test results with other hardware and pull requests are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md). You can develop without the display using `--dry-run`.

## License

[GPL-3.0-or-later](LICENSE). You may use, change and share openheatsync; if you
distribute it, changed or not, you must share the source under the same license.
