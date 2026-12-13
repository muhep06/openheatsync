# Heat&Sync v1 protocol notes

How the GamePower Heat&Sync v1 3.5" display talks to the computer, worked out for
interoperability by recording what the vendor's Windows app (GAMEPOWER v2.2.1.0) writes
to the serial port. No vendor code is included in this project.

Status labels: **verified** = tested on a real display with openheatsync;
**observed** = seen in the vendor app's traffic, not independently tested.

## The device

| | |
|---|---|
| USB | `1a86:5722` (QinHeng), product "UsbMonitor", serial `USB35INCHIPSV2` |
| Class | USB CDC ACM: no driver needed, Linux shows it as `/dev/ttyACM*` |
| Port settings | 115200 baud, 8N1, DTR and RTS on |
| Direction | write-only: the vendor app never reads from the device |

The vendor app is a rebranded build of the TURZX / Turing "UsbMonitor" software, locked
to an OEM mode. The same VID:PID and serial are used by the Turing 3.5" "revision A"
screens that [turing-smart-screen-python](https://github.com/mathoudebine/turing-smart-screen-python)
supports, but this firmware behaves differently (see [Bitmaps](#bitmaps-custom-themes-do-not-work)).

**The theme is stored in and drawn by the display itself.** The computer only sends
numbers; it never sends images.

## Packet header

Every command starts with a 6-byte header: four 10-bit values `x, y, ex, ey` packed
into five bytes, then the command byte.

```
b0 = x >> 2
b1 = ((x & 3) << 6) | (y >> 4)
b2 = ((y & 15) << 4) | (ex >> 6)
b3 = ((ex & 63) << 2) | (ey >> 8)
b4 = ey & 255
b5 = command
```

Commands without parameters send the header with all values 0.

## Commands

| Cmd | Hex | Name | Bytes | Status |
|---|---|---|---|---|
| 255 | `ff` | hello / handshake | 6 | observed: always sent first |
| 169 | `a9` | stats (built-in theme) | 20 | **verified** |
| 108 | `6c` | screen off | 6 | **verified**: blanks the screen |
| 109 | `6d` | screen on | 6 | **verified: no visible effect** (see below) |
| 110 | `6e` | brightness | 6 | observed, no visible effect in built-in theme mode |
| 121 | `79` | orientation / resolution | 16 | observed in unlocked mode only |
| 122 | `7a` | mirror | 16 | observed in unlocked mode only |
| 197 | `c5` | bitmap (RGB565) | 6 + data | ignored by this firmware |

Other themes of the vendor software use more commands (130, 161, 162, 164, 166, 180)
whose meaning has not been worked out. Theme upload to flash uses 194, 198, 201 and 212;
these were **not** tried, because they could overwrite the stock theme.

### 169: stats

The only thing the display needs. The vendor app sends it about every 0.8 s.

```
offset  value
0..5    header: x = CPU load %, y = GPU °C, ex = CPU load %, ey = 0, cmd = 169
6       CPU °C, tens digit
7       CPU °C, ones digit
8       GPU °C, tens digit
9       GPU °C, ones digit
10, 11  animation frame 0..7 (same value in both; the app counts up and wraps)
12..19  0
```

Captured example (CPU 7 % load, CPU 39 °C, GPU 43 °C, frame 0):

```
01 c2 b0 1c 00 a9 03 09 04 03 00 00 00 00 00 00 00 00 00 00
```

The theme shows two digits, so openheatsync clamps temperatures to 0..99. What the
vendor app sends at 100 °C or more is unknown. Whether the display uses the CPU load
in the header for anything visible is also unknown.

### Session

What the vendor app sends, and what openheatsync sends:

```
00 00 00 00 00 ff          hello
00 00 00 00 00 6d          screen on (openheatsync only; harmless)
<169 packet>               every 0.8 s
00 00 00 00 00 6c          screen off, when the app exits
```

### Waking the screen: verified 2026-12-13

After `108`, sending `255` + `109` alone leaves the screen dark. **The next `169`
packet wakes it** and shows the values. That is why `openheatsync on` sends a stats
packet.

## Bitmaps: custom themes do not work

The GAMEPOWER build is locked to OEM mode 11. Forcing the mode to 0 in the running app
(by patching it in memory while recording) brings up the unbranded "1STPLAYER CC"
variant, which has an NZXT_BLUR theme and a Run button that draws the screen from the
computer. Its start-up sequence:

```
00 00 00 00 00 ff                          hello
00 00 00 00 00 6e                          110 brightness 0
00 00 00 00 00 6d                          109 screen on
00 00 00 00 00 7a + 10 x 00                122 mirror 0
00 00 00 00 00 79 66 01 e0 01 40 + 5 x 00  121 landscape, 480x320
1c 00 00 00 00 6e                          110 brightness 112
00 00 07 7d 3f c5 + 307200 bytes           197 full frame (RGB565, little endian)
then 197 partial updates
```

Sending exactly these bytes from Python to a display in its normal state changed
nothing: the stock theme stayed frozen. This firmware does not show 197 bitmaps. The
only remaining route to a custom theme is uploading one to the display's flash
(194/198/201/212), which risks overwriting the stock theme, and which this GAMEPOWER
build offers no screen for.

## What the vendor app reads

From the strings in GAMEPOWER.exe (the app's own text is encrypted, so this is partial):

- The only GPU library the app calls directly is NVIDIA's NVML (`nvml.dll`); the user can
  pick which GPU. No AMD library (ADL) or dynamic library loading was found, so an AMD
  GPU temperature most likely needs the AIDA64 option below. This was not tested with an
  AMD card. openheatsync reads AMD GPUs directly.
- The user picks the CPU temperature sensor from a list. openheatsync mirrors this with
  `--cpu-sensor` and `openheatsync detect`.
- There are options to read CPU, GPU and disk values from AIDA64 (a separate, paid program)
  and to show Fahrenheit.
- The app contains assets for other brands (ZEBRONICS, ihavecpu), so the same display is
  probably sold under other names. Reports are welcome.
