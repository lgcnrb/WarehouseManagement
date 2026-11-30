# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Where the vendor's private files live: ONE folder next to the project, outside the repository.

    <project>\\..\\wms_vendor\\            (override: WMS_VENDOR_DIR)
        Activation Codes.bat              launcher of tools/activation_codes.py
        license_signing.key               signs activation codes          (was ~/.depo_lisans/lisans_anahtari.key)
        devices.json                      record of issued codes          (was ~/.depo_lisans/cihazlar.json)
        update_signing.key                signs update installers         (was ~/.depo_yonetimi_imza/guncelleme.key)
        seal.key                          ledger / audit seal keys        (was ~/.depo_yonetimi_imza/muhur.key)

Never inside the project folder (it must not reach GitHub or a shared copy of the sources) and never inside the app:
the app holds only the public keys. If a file is not in the vendor folder but still at its old place, the old place is
used (nothing is ever generated silently).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_OLD_LICENSE = Path.home() / ".depo_lisans"
_OLD_SIGNING = Path.home() / ".depo_yonetimi_imza"

FILES = {                                   # new name → old location
    "license_signing.key": _OLD_LICENSE / "lisans_anahtari.key",
    "devices.json": _OLD_LICENSE / "cihazlar.json",
    "update_signing.key": _OLD_SIGNING / "guncelleme.key",
    "seal.key": _OLD_SIGNING / "muhur.key",
}


def vendor_dir() -> Path:
    """The vendor folder. The packaged licence tool (License Generator.exe) lives IN the vendor folder: its own folder."""
    if os.environ.get("WMS_VENDOR_DIR"):
        return Path(os.environ["WMS_VENDOR_DIR"])
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return ROOT.parent / "wms_vendor"


def find(name: str) -> Path:
    """Path of a vendor file: in the vendor folder, or at its old place if it only exists there."""
    new, old = vendor_dir() / name, FILES[name]
    return old if not new.exists() and old.exists() else new
