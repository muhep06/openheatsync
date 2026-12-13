# SPDX-License-Identifier: GPL-3.0-or-later
"""Command line tests in --dry-run mode. No display needed."""

import pytest

from openheatsync import cli, sensors


@pytest.fixture
def fake_sensors(monkeypatch):
    calls = []

    def read(cpu_sensor=None, gpu=0):
        calls.append((cpu_sensor, gpu))
        return sensors.Stats(cpu_load=7, cpu_temp=39, gpu_temp=43)

    monkeypatch.setattr(sensors, "read", read)
    return calls


def test_run_is_the_default_command(fake_sensors, capsys):
    assert cli.main(["--dry-run", "--once"]) == 0
    out = capsys.readouterr().out
    assert "[dry-run] 00 00 00 00 00 ff" in out                                         # handshake
    assert "[dry-run] 01 c2 b0 1c 00 a9 03 09 04 03 00 00 00 00 00 00 00 00 00 00" in out  # captured packet
    assert "00 00 00 00 00 6c" not in out                                               # --once keeps it on


def test_options_reach_the_sensors(fake_sensors):
    cli.main(["run", "--dry-run", "--once", "--cpu-sensor", "k10temp/Tccd1", "--gpu", "1"])
    assert fake_sensors[-1] == ("k10temp/Tccd1", 1)


def test_missing_display_is_a_clean_error(monkeypatch, capsys):
    import openheatsync.device as device
    monkeypatch.setattr(device, "list_devices", lambda: [])
    assert cli.main(["off"]) == 1
    assert "not found" in capsys.readouterr().err


def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(["--version"])
    assert e.value.code == 0 and capsys.readouterr().out.startswith("openheatsync ")


class FakeLCD:
    """Stands in for the display. 1st open: not found. 2nd: unplugged after 2 updates. 3rd: fine."""

    opened = []

    def __init__(self, port=None):
        FakeLCD.opened.append("missing" if not FakeLCD.opened else "open")
        if FakeLCD.opened[-1] == "missing":
            raise RuntimeError("Heat&Sync display not found")
        self.port, self.frame, self.sent = "/dev/fake", 0, 0
        self.unplug_after = 2 if len(FakeLCD.opened) == 2 else None

    def send_stats(self, *values):
        if self.sent == self.unplug_after:
            raise OSError("write failed: device disconnected")
        self.sent += 1

    def close(self, screen_off=True):
        pass


def test_wait_survives_missing_and_unplugged_display(fake_sensors, monkeypatch, capsys):
    import openheatsync.monitor as monitor
    FakeLCD.opened = []
    monkeypatch.setattr(monitor, "HeatSyncLCD", FakeLCD)
    monkeypatch.setattr(monitor, "RETRY_SECONDS", 0)
    real_loop = monitor._send_loop

    def loop(lcd, *args):
        # 1st display: keep sending until the unplug; 2nd display: one update (--once) and stop
        return real_loop(lcd, 0, len(FakeLCD.opened) == 3, False, False, None, 0)

    monkeypatch.setattr(monitor, "_send_loop", loop)
    monitor.run(wait=True)
    err = capsys.readouterr().err
    assert FakeLCD.opened == ["missing", "open", "open"]
    assert "waiting for the display" in err and "display disconnected" in err


def test_without_wait_a_missing_display_is_an_error(monkeypatch):
    import openheatsync.monitor as monitor
    FakeLCD.opened = []
    monkeypatch.setattr(monitor, "HeatSyncLCD", FakeLCD)
    with pytest.raises(RuntimeError):
        monitor.run(wait=False)
