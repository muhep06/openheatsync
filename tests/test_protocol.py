# SPDX-License-Identifier: GPL-3.0-or-later
"""Protocol tests against packets captured from the vendor app. No hardware needed."""

import itertools

import pytest

from openheatsync.protocol import CMD_HELLO, CMD_SCREEN_OFF, CMD_STATS, header, stats_packet

# Captured from GAMEPOWER.exe: CPU 7 % load, CPU 39 °C, GPU 43 °C, animation frame 0.
CAPTURED_STATS = bytes.fromhex("01 c2 b0 1c 00 a9 03 09 04 03 00 00 00 00 00 00 00 00 00 00")
CAPTURED_HELLO = bytes.fromhex("00 00 00 00 00 ff")


def decode_header(b: bytes) -> tuple[int, int, int, int, int]:
    """Inverse of header(): (cmd, x, y, ex, ey)."""
    x = (b[0] << 2) | (b[1] >> 6)
    y = ((b[1] & 0x3F) << 4) | (b[2] >> 4)
    ex = ((b[2] & 0x0F) << 6) | (b[3] >> 2)
    ey = ((b[3] & 0x03) << 8) | b[4]
    return b[5], x, y, ex, ey


def test_captured_stats_packet():
    assert stats_packet(cpu_load=7, cpu_temp=39, gpu_temp=43, frame=0) == CAPTURED_STATS


def test_captured_hello():
    assert header(CMD_HELLO) == CAPTURED_HELLO


def test_captured_header_fields():
    assert decode_header(CAPTURED_STATS) == (CMD_STATS, 7, 43, 7, 0)


@pytest.mark.parametrize("x,y,ex,ey", list(itertools.product((0, 3, 513, 1023), repeat=4)))
def test_header_roundtrip(x, y, ex, ey):
    assert decode_header(header(CMD_SCREEN_OFF, x, y, ex, ey)) == (CMD_SCREEN_OFF, x, y, ex, ey)


def test_stats_layout():
    pkt = stats_packet(cpu_load=55.9, cpu_temp=67.4, gpu_temp=81.8, frame=5)
    assert len(pkt) == 20
    assert decode_header(pkt) == (CMD_STATS, 55, 81, 55, 0)
    assert list(pkt[6:12]) == [6, 7, 8, 1, 5, 5]
    assert pkt[12:] == bytes(8)


def test_frame_wraps_to_three_bits():
    assert stats_packet(0, 0, 0, frame=9)[10:12] == bytes((1, 1))


@pytest.mark.parametrize("load,expected", [(-5, 0), (0, 0), (100, 100), (250, 100)])
def test_cpu_load_is_clamped(load, expected):
    _, x, _, ex, _ = decode_header(stats_packet(load, 40, 40, 0))
    assert x == ex == expected


@pytest.mark.parametrize("temp,digits", [(105, (9, 9)), (99.9, (9, 9)), (-3, (0, 0)), (float("nan"), (0, 0)), (7, (0, 7))])
def test_temperatures_are_clamped_to_two_digits(temp, digits):
    pkt = stats_packet(10, cpu_temp=temp, gpu_temp=temp, frame=0)
    assert tuple(pkt[6:8]) == tuple(pkt[8:10]) == digits
    _, _, y, _, _ = decode_header(pkt)
    assert y == digits[0] * 10 + digits[1]
