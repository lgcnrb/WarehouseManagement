# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Build helpers (called by build.ps1).

    python tools/build_helpers.py icon       # assets/wms.ico + wms.png (from the app icon)
    python tools/build_helpers.py version    # build/version_info.txt (Windows file properties)
    python tools/build_helpers.py print-version
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def icon():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtGui import QGuiApplication
    icon.app = QGuiApplication([])                  # kept alive: needed for QImage / SVG — needed for QImage/SVG
    from wms.ui.app_icon import image, write_ico
    (ROOT / "assets").mkdir(exist_ok=True)
    ok = write_ico(ROOT / "assets" / "wms.ico") and image(512).save(str(ROOT / "assets" / "wms.png"))
    print("ikon:", "tamam" if ok else "HATA")
    return 0 if ok else 1


def version():
    from wms.config import AUTHOR, VERSION
    nums = [int(x) for x in VERSION.split(".")[:3]] + [0]
    while len(nums) < 4:
        nums.append(0)
    t = tuple(nums[:4])
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0,
                    date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('041F04B0', [
      StringStruct('CompanyName', '{AUTHOR}'),
      StringStruct('FileDescription', 'Warehouse Management'),
      StringStruct('FileVersion', '{VERSION}'),
      StringStruct('InternalName', 'WarehouseManagement'),
      StringStruct('OriginalFilename', 'WarehouseManagement.exe'),
      StringStruct('ProductName', 'Warehouse Management'),
      StringStruct('ProductVersion', '{VERSION}'),
      StringStruct('LegalCopyright', 'Copyright (c) 2026 {AUTHOR}. MIT License.')])]),
    VarFileInfo([VarStruct('Translation', [0x041F, 1200])])
  ]
)
"""
    out = ROOT / "build" / "version_info.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("sürüm dosyası:", out)
    return 0


def print_version():
    from wms.config import VERSION
    print(VERSION)
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    sys.exit({"icon": icon, "version": version, "print-version": print_version}.get(cmd, lambda: (print(__doc__), 2)[1])())
