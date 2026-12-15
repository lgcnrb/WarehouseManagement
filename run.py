# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""WarehouseManagement (warehouse management) — launcher.

    python run.py                 # normal start (the administrator account is created on first start)
    python run.py --demo          # load sample data into an empty database and start
    python run.py --db sqlite:///path/warehouse.db
    python run.py --selftest [--report path.txt]   # installation check (does not touch real data)
    python run.py --version
    python run.py --tray          # Windows start-up: background tasks in the notification area, no window
    WarehouseManagement.exe --uninstall  # remove the installed program (fallback when Windows blocks unins000.exe)
"""
import argparse
import os
import sys
import tempfile

import wms_loader

wms_loader.install()          # packaged app: encrypted code archive (does nothing in development)

if __name__ == "__main__":
    # Output sent to a file or another program may use a code page without the Turkish letters (cp1252): a letter it
    # cannot write becomes "?" instead of stopping the program. A windowed app has no streams at all (None).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description="Depo Yönetimi")
    ap.add_argument("--db", help="örn. sqlite:///warehouse.db (varsayılan: ~/.wms/warehouse.db)")
    ap.add_argument("--data-dir", help="Veritabanı, fotoğraflar ve yerel ayar dosyalarının klasörü")
    ap.add_argument("--demo", action="store_true", help="veritabanı boşsa demo verisi yükle")
    ap.add_argument("--fabrika", action="store_true",
                    help="veritabanı boşsa büyük fabrika örnek verisi yükle (ayrı --db ile kullanın)")
    ap.add_argument("--selftest", action="store_true", help="kurulumu doğrula; sonuç selftest.txt")
    ap.add_argument("--report", help="--selftest sonuç dosyası")
    ap.add_argument("--version", action="store_true")
    ap.add_argument("--tray", action="store_true", help="Windows açılışı: pencere açmadan arka planda başla")
    ap.add_argument("--uninstall", action="store_true",
                    help="programı kaldır (Akıllı Uygulama Denetimi standart kaldırıcıyı engellerse)")
    a = ap.parse_args()
    if a.uninstall:
        from wms.uninstall import run as uninstall
        sys.exit(uninstall())
    if a.version:
        from wms.config import VERSION
        if sys.stdout is not None:
            print(VERSION)
        sys.exit(0)
    if a.selftest:
        # log / backup folder goes to a temp folder before config is imported: real data is not touched
        os.environ["WMS_HOME"] = tempfile.mkdtemp(prefix="wms_home_")
        os.environ.setdefault("WMS_NO_ANIM", "1")
        from wms.selftest import run as selftest
        sys.exit(selftest(a.report))
    if a.data_dir:
        os.environ["WMS_HOME"] = os.path.abspath(a.data_dir)
    from wms.app import run
    sys.exit(run(a.db, "fabrika" if a.fabrika else a.demo, tray=a.tray))
