# Changelog

## 0.1.0

First public version.

- `openheatsync run`: sends CPU and GPU temperature to the GamePower Heat&Sync v1
  display every 0.8 s, blanks the screen on exit (also when stopped by systemd)
- `openheatsync detect`: lists the display, temperature sensors and GPUs
- `openheatsync off` / `on`
- `--cpu-sensor` and `--gpu` to choose the sensor and GPU, `--dry-run` to try it
  without the display
- CPU temperature from hwmon (AMD `k10temp`/`zenpower`, Intel `coretemp`, others) on
  Linux, from LibreHardwareMonitor on Windows
- GPU temperature from NVIDIA (NVML via the optional `nvidia-ml-py`, or `nvidia-smi`)
  and AMD (`amdgpu`)
- udev rule (`uaccess`) and systemd user service in `packaging/linux/`
- Protocol notes in `docs/protocol.md`
