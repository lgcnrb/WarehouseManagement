# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Start in the background when Windows starts (HKCU\\...\\Run). Only for this Windows user; no admin rights needed.

The entry starts with '--tray': no login window, the app runs its background tasks in the notification area
(backup, backup copy, email summary, stock alerts). The installer can write the same entry (same name).
"""
import os
import subprocess
import sys
from pathlib import Path

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "WarehouseManagement"
LEGACY_NAME = "DepoYonetimi"            # entry name of versions up to 1.5.4 (it points to the old exe)


def supported() -> bool:
    return sys.platform == "win32"


def command() -> str:
    args = ["--tray"]
    if home := os.environ.get("WMS_HOME"):
        args.extend(("--data-dir", str(Path(home).resolve())))
    if db := os.environ.get("WMS_DB"):
        args.extend(("--db", db))
    if getattr(sys, "frozen", False):                      # kurulu .exe
        return subprocess.list2cmdline([sys.executable, *args])
    exe = Path(sys.executable)
    pyw = exe.with_name("pythonw.exe")                     # no console window
    run = Path(__file__).resolve().parents[1] / "run.py"
    return subprocess.list2cmdline([str(pyw if pyw.exists() else exe), str(run), *args])


def migrate_legacy() -> bool:
    """An old start-up entry (old name, old exe path) becomes the new one. True if there was one."""
    if not supported():
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as k:
            winreg.QueryValueEx(k, LEGACY_NAME)
            winreg.DeleteValue(k, LEGACY_NAME)
            winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, command())
        return True
    except OSError:
        return False


def is_enabled() -> bool:
    if not supported():
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as k:
            winreg.QueryValueEx(k, NAME)
            return True
    except OSError:
        return False


def set_enabled(on: bool) -> bool:
    """Turns it on / off; returns the result (actual state)."""
    if not supported():
        return False
    import winreg
    # CreateKeyEx opens the key, or creates it on a fresh Windows profile that has no Run key yet
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE) as k:
        if on:
            winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, command())
        else:
            try:
                winreg.DeleteValue(k, NAME)
            except FileNotFoundError:
                pass
    return is_enabled()
