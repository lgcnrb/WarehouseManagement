# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Screenshots of the desktop app's pages (offscreen Qt with the real Windows fonts) on a COPY of a database.

    python tools/desktop_screens.py                              # every page, dark + light, 1440×900
    python tools/desktop_screens.py dashboard reports --theme dark --size 1280x800 --out shots
Nothing real is touched (temporary data folder); the guide screenshots are tools/guide_screenshots.py."""
import argparse
import os
import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pages", nargs="*", help="page keys (default: all)")
    ap.add_argument("--db", default=str(Path.home() / ".wms" / "demo_factory.db"))
    ap.add_argument("--user", default="admin")
    ap.add_argument("--theme", choices=["dark", "light", "both"], default="both")
    ap.add_argument("--size", default="1440x900")
    ap.add_argument("--out", default="desktop_screens")
    a = ap.parse_args()
    src = Path(a.db)
    if not src.is_file():
        sys.exit(f"{src} yok — örnek veri: python tools/factory_sample.py --gun 120")
    home = Path(tempfile.mkdtemp(prefix="wms_desk_"))
    os.environ.update(WMS_HOME=str(home), QT_QPA_PLATFORM="offscreen", WMS_NO_ANIM="1")
    os.environ["WMS_SETTINGS_ORG"] = "WarehouseManagement_Screens"   # never the user's own settings (last page, …)
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")      # offscreen Qt has no fonts of its own
    sys.path.insert(0, str(ROOT))
    with sqlite3.connect(src) as s_src, sqlite3.connect(home / "t.db") as s_dst:
        s_src.backup(s_dst)
    if (src.parent / "foto").is_dir():
        shutil.copytree(src.parent / "foto", home / "foto")
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.navigation import NAV
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    from wms.ui.theme import apply_theme
    eng = make_engine(f"sqlite:///{(home / 't.db').as_posix()}")
    init_db(eng)
    with session_scope(eng) as s:
        u = s.query(User).filter_by(username=a.user).one_or_none()
        if u is None:
            sys.exit(f"kullanıcı yok: {a.user}")
        user = auth.user_dict(u)
    w, h = (int(x) for x in a.size.lower().split("x"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    keys = a.pages or [k for k, *_ in NAV]
    n = 0
    try:
        for theme in (["dark", "light"] if a.theme == "both" else [a.theme]):
            apply_theme(app, theme)
            win = MainWindow(Context(eng, user), app)
            win.resize(w, h)
            win.show()
            for key in keys:
                try:
                    win.go(key)
                except Exception as e:  # noqa: BLE001 — report and go on with the other pages
                    print(f"! {key}: {e}")
                    continue
                t = time.time()
                while time.time() - t < 0.6:
                    app.processEvents()
                f = out / f"{key}_{theme}.png"
                win.grab().save(str(f))
                print(f"{theme:5} {key:15} -> {f}")
                n += 1
            win.close()
    finally:
        shutil.rmtree(home, ignore_errors=True)
    print(f"{n} görüntü → {out.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
