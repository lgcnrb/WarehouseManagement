# PyInstaller build definition — Depo Yonetimi (Windows, folder installation)
# Directly:  pyinstaller --noconfirm --clean wms.spec      (recommended: build.ps1)
# Output:    dist\WarehouseManagement\WarehouseManagement.exe  (the whole folder is distributed)
#
# Why not a single file (onefile): it unpacks to a temp folder on every start (slow start) and antivirus tools raise
# false alarms more often. A folder installation starts fast, and updating just means replacing the folder.
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, copy_metadata

# All application modules (from the file system; independent of the build environment's sys.path)
WMS_MODULES = sorted(".".join(p.with_suffix("").parts).removesuffix(".__init__")
                     for p in Path("wms").rglob("*.py"))

APP = "WarehouseManagement"
ICON = os.path.join("assets", "wms.ico")
VERSION_FILE = os.path.join("build", "version_info.txt")     # produced by build.ps1 (file properties → Details)

a = Analysis(
    ["run.py"],
    pathex=["build"],              # _wmskey (produced by tools/protect_build.py)
    binaries=collect_dynamic_libs("pypdfium2_raw"),
    datas=[("assets/wms.ico", "assets"), ("assets/wms.png", "assets"),
           # illustrated user guide (menu → User guide): Markdown + screenshots
           ("docs/USER_GUIDE.tr.md", "docs"), ("docs/USER_GUIDE.en.md", "docs"),
           ("docs/RELEASE_NOTES.tr.md", "docs"), ("docs/RELEASE_NOTES.en.md", "docs"),
           # single-file guide opened in the browser (produced by tools/guide_html.py; 'Open in browser' in the guide window)
           ("docs/USER_GUIDE.tr.html", "docs"), ("docs/USER_GUIDE.en.html", "docs"),
           ("docs/guide/tr", "docs/guide/tr"), ("docs/guide/en", "docs/guide/en"),
           ("docs/flow", "docs/flow"),
           # Settings → About: MIT licence + usage information, personal data text (also in the zip package)
           ("LICENSE", "docs/legal"), ("docs/legal", "docs/legal"),
           # built-in web UI (Settings → Web UI): the page served to phones / tablets / browsers
           ("wms/web/static", "wms/web/static")] + collect_data_files("pypdfium2_raw") + copy_metadata("pypdfium2"),
    # Pages are loaded by name with importlib in the main window (wms.ui.pages.*): PyInstaller cannot see them by itself.
    # The QtSvg binding (unsigned .pyd, may be blocked by Smart App Control) is deliberately NOT included: icons are drawn
    # by Qt's image plug-in (imageformats/qsvg.dll, shipped with QtGui) — see wms/ui/icons.py render_svg.
    hiddenimports=WMS_MODULES + ["PyQt6.QtPrintSupport", "PyQt6.QtNetwork",                   # Network: tek kopya
                                 "wms_loader", "_wmskey", "winrt.windows.foundation",
                                 "winrt.windows.foundation.collections"],
    excludes=[
        "tkinter", "pytest", "_pytest",
        "numpy", "pandas", "matplotlib", "scipy", "cv2", "IPython",       # optional imports, not needed
        "PyQt6.QtSvg", "PyQt6.QtSvgWidgets",
        "PyQt6.QtWebEngineCore", "PyQt6.QtWebEngineWidgets", "PyQt6.QtQml", "PyQt6.QtQuick",
        "PyQt6.QtMultimedia", "PyQt6.Qt3DCore", "PyQt6.QtBluetooth", "PyQt6.QtPositioning",
    ],
    noarchive=False,
)
# SQLAlchemy's compiled accelerators (*_cy.pyd) are unsigned: when Windows Smart App Control / AppLocker blocks them
# the app does not start at all. They are removed from the package and the pure-Python versions (*_cy.py) are added —
# SQLAlchemy uses them automatically (measured: screens < 0.2 s with 60k movements).
import sqlalchemy as _sa
_SA = Path(_sa.__file__).parent
a.binaries = [b for b in a.binaries if not (b[0].replace("\\", "/").startswith("sqlalchemy/") and "_cy." in b[0])]
a.datas += [(p.relative_to(_SA.parent).as_posix(), str(p), "DATA") for p in _SA.rglob("*_cy.py")]
# Code protection: application modules do NOT go into the package as plain .pyc; they load from the encrypted, sealed app.bin (wms_loader).
# The analysis still runs on the source so that every library used is taken into the package.
a.pure = [m for m in a.pure if not (m[0] == "wms" or m[0].startswith("wms."))]
a.datas += [("app.bin", os.path.join("build", "app.bin"), "DATA")]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name=APP,
    icon=ICON,
    version=VERSION_FILE if os.path.exists(VERSION_FILE) else None,
    console=False,                 # windowed app; errors are written to ~/.wms/error.log and logs/wms.log
    upx=False,                     # UPX compression increases antivirus false alarms
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name=APP)
