# SPDX-License-Identifier: GPL-3.0-or-later
"""Unofficial Linux driver for the GamePower Heat&Sync v1 3.5" case LCD."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("openheatsync")
except PackageNotFoundError:  # running from a source checkout without installing
    __version__ = "0.0.0"
