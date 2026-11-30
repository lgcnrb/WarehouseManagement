# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Application icon: isometric box on a rounded blue tile + green check badge.
Generated from vector (SVG); multi-size QIcon for window / taskbar, .ico for shortcuts / packaging."""
from pathlib import Path

from PyQt6.QtGui import QIcon, QImage, QPixmap

from .icons import render_svg

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
<defs>
 <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#5B7CFF"/><stop offset="1" stop-color="#2B3FC2"/>
 </linearGradient>
 <linearGradient id="t" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#FFFFFF" stop-opacity=".45"/><stop offset="1" stop-color="#FFFFFF" stop-opacity=".18"/>
 </linearGradient>
</defs>
<rect x="8" y="8" width="240" height="240" rx="58" fill="url(#g)"/>
<path d="M124 46 L198 86 L124 126 L50 86 Z" fill="url(#t)"/>
<path d="M124 46 L198 86 L198 166 L124 206 L50 166 L50 86 Z" fill="none" stroke="#FFFFFF" stroke-width="14"
      stroke-linejoin="round"/>
<path d="M50 86 L124 126 L198 86 M124 126 L124 206" fill="none" stroke="#FFFFFF" stroke-width="14"
      stroke-linejoin="round" stroke-linecap="round"/>
<path d="M87 66 L161 106 L161 136" fill="none" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="10"
      stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="192" cy="192" r="42" fill="#2B3FC2"/>
<circle cx="192" cy="192" r="34" fill="#14B8A6"/>
<polyline points="176,193 188,205 209,182" fill="none" stroke="#FFFFFF" stroke-width="10"
          stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)
_icon: QIcon | None = None


def image(size: int) -> QImage:
    return render_svg(SVG, size, size)            # without the QtSvg binding (see icons.render_svg)


def pixmap(size: int, ratio: float = 2.0) -> QPixmap:
    pm = QPixmap.fromImage(image(round(size * ratio)))
    pm.setDevicePixelRatio(ratio)
    return pm


def app_icon() -> QIcon:
    global _icon
    if _icon is None:
        _icon = QIcon()
        for s in SIZES:
            _icon.addPixmap(QPixmap.fromImage(image(s)))
    return _icon


def write_ico(path: str | Path) -> bool:
    """Windows .ico file (256 px); for shortcuts or PyInstaller --icon."""
    return image(256).save(str(path), "ICO")


def set_windows_app_id(app_id: str = "lgcnrb.WarehouseManagement"):
    """Make the Windows taskbar show the app's own icon instead of python.exe."""
    import sys
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except (AttributeError, OSError):
            pass
