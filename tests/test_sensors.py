# SPDX-License-Identifier: GPL-3.0-or-later
"""Sensor tests with fake hwmon / sysfs data. No hardware needed."""

from collections import namedtuple

import pytest

from openheatsync.sensors import amdgpu, cpu, nvidia

T = namedtuple("T", "label current high critical")


def fake_temps(monkeypatch, temps):
    monkeypatch.setattr(cpu.psutil, "sensors_temperatures", lambda: temps, raising=False)


@pytest.mark.parametrize("entries,expected", [
    ([T("Tctl", 70.0, None, None), T("Tdie", 50.0, None, None)], 50.0),  # Tdie wins over offset Tctl
    ([T("Tctl", 44.5, None, None), T("Tccd1", 35.4, None, None)], 44.5),  # Zen 4: no Tdie
    ([T("Tccd1", 35.4, None, None)], 35.4),                              # nothing preferred: first
])
def test_cpu_temp_amd_label_preference(monkeypatch, entries, expected):
    fake_temps(monkeypatch, {"nvme": [T("Composite", 40.0, None, None)], "k10temp": entries})
    assert cpu.temp() == expected


def test_cpu_temp_intel_package(monkeypatch):
    fake_temps(monkeypatch, {"coretemp": [T("Core 0", 41.0, None, None), T("Package id 0", 48.0, None, None)]})
    assert cpu.temp() == 48.0


def test_cpu_temp_none_when_no_cpu_sensor(monkeypatch):
    fake_temps(monkeypatch, {"nvme": [T("Composite", 40.0, None, None)]})
    assert cpu.temp() is None


def make_card(root, name, vendor="0x1002", temp_milli="55000", vram="8589934592"):
    dev = root / name / "device"
    (dev / "hwmon" / "hwmon3").mkdir(parents=True)
    (dev / "vendor").write_text(vendor + "\n")
    if temp_milli is not None:
        (dev / "hwmon" / "hwmon3" / "temp1_input").write_text(temp_milli + "\n")
    if vram is not None:
        (dev / "mem_info_vram_total").write_text(vram + "\n")


def test_amdgpu_prefers_discrete_card(tmp_path, monkeypatch):
    make_card(tmp_path, "card0", temp_milli="45000", vram="536870912")    # iGPU, 512 MiB
    make_card(tmp_path, "card1", temp_milli="61000", vram="17179869184")  # dGPU, 16 GiB
    (tmp_path / "card0-DP-1").mkdir()                                      # connector, ignored
    monkeypatch.setattr(amdgpu, "DRM_ROOT", str(tmp_path))
    assert [c["card"] for c in amdgpu.cards()] == ["card1", "card0"]
    assert amdgpu.temp() == 61.0
    assert amdgpu.temp(1) == 45.0
    assert amdgpu.temp(2) is None


def test_amdgpu_ignores_other_vendors_and_cards_beyond_nine(tmp_path, monkeypatch):
    make_card(tmp_path, "card0", vendor="0x10de")  # NVIDIA
    make_card(tmp_path, "card12", temp_milli="50000")
    monkeypatch.setattr(amdgpu, "DRM_ROOT", str(tmp_path))
    assert [c["card"] for c in amdgpu.cards()] == ["card12"]


def test_amdgpu_missing_drm_root(tmp_path, monkeypatch):
    monkeypatch.setattr(amdgpu, "DRM_ROOT", str(tmp_path / "nope"))
    assert amdgpu.temp() is None


@pytest.mark.parametrize("out,expected", [("41\n", 41.0), ("", None), ("[N/A]\n", None)])
def test_nvidia_smi_parsing(out, expected):
    assert nvidia.parse_smi_temp(out) == expected


SENSORS = {
    "nvme": [T("Composite", 43.9, None, None), T("Composite", 38.9, None, None)],
    "r8169_0_700:00": [T("", 42.0, None, None)],
    "k10temp": [T("Tctl", 44.6, None, None), T("Tccd1", 36.2, None, None)],
}


def test_sensor_ids_are_unique_and_readable():
    assert cpu.sensor_ids(SENSORS) == [
        ("nvme/Composite", 43.9), ("nvme/Composite#2", 38.9),
        ("r8169_0_700:00", 42.0), ("k10temp/Tctl", 44.6), ("k10temp/Tccd1", 36.2),
    ]


@pytest.mark.parametrize("sensor,expected", [
    (None, 44.6),                  # automatic: best CPU sensor
    ("k10temp", 44.6),             # bare chip: its best label
    ("k10temp/Tccd1", 36.2),       # exact id
    ("nvme/Composite#2", 38.9),    # repeated id
    ("r8169_0_700:00", 42.0),      # chip without labels
    ("missing/Tdie", None),
])
def test_cpu_sensor_selection(monkeypatch, sensor, expected):
    fake_temps(monkeypatch, SENSORS)
    assert cpu.temp(sensor) == expected


def test_list_sensors_marks_default(monkeypatch):
    fake_temps(monkeypatch, SENSORS)
    found, default = cpu.list_sensors()
    assert default == "k10temp/Tctl" and len(found) == 5


def test_gpu_numbering_nvidia_then_amd(monkeypatch):
    import openheatsync.sensors as s
    monkeypatch.setattr(nvidia, "count", lambda: 1)
    monkeypatch.setattr(nvidia, "temp", lambda i: 41.0 + i)
    monkeypatch.setattr(amdgpu, "temp", lambda i: 60.0 + i if i == 0 else None)
    assert [s.gpu_temp(i) for i in range(3)] == [41.0, 60.0, None]
