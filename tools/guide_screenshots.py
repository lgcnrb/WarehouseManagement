# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Produces the user-guide screenshots (docs/guide/tr/*.png; --lang en: docs/guide/en/, English UI).

    python tools/guide_screenshots.py [source.db] [--lang en]
The source (default: ~/.wms/demo_factory.db) is copied to a temp folder; the original is not written."""
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import wms_loader  # noqa: E402
wms_loader.prefer_pure_sqlalchemy()
TMP = Path(tempfile.mkdtemp(prefix="wms_kilavuz_"))
os.environ["WMS_HOME"] = str(TMP / "home")            # backup / log go to a temp folder
os.environ["WMS_NO_ANIM"] = "1"
os.environ["WMS_SETTINGS_ORG"] = "WarehouseManagement_GuideExample"
LANG = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "tr"
OUT = ROOT / "docs" / "guide" / LANG                 # same English file names in every language
# file names used in the English guide
EN_NAMES = {"01_gosterge": "01_dashboard", "02_stok": "02_stock", "03_siparisler": "03_orders",
            "04_mal_kabul": "04_goods_receipt", "05_adresleme": "05_putaway", "06_tuketim": "06_issue",
            "07_alana_ver": "07_issue_area", "08_etiketler": "08_labels", "09_adres_transferi": "09_address_transfer",
            "10_rezervasyon": "10_reservations", "11_sayim": "11_count", "12_sayim_plani": "12_count_plan",
            "13_sayim_onay": "13_count_approval", "14_terminal": "14_terminal", "15_hareketler": "15_movements",
            "16_raporlar": "16_reports", "17_denetim": "17_audit", "18_adresler": "18_locations",
            "19_urunler": "19_products", "20_stok_kurallari": "20_stock_rules", "21_makineler": "21_machines",
            "22_kullanicilar": "22_users", "23_ayarlar": "23_settings", "24_ekipman": "24_equipment"}
# --only 24_ekipman,21_makineler: only these screenshots (the others stay as they are)
ONLY = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else set()


def main():
    args = [a for i, a in enumerate(sys.argv[1:], 1) if a not in ("--lang", "--only")
            and sys.argv[i - 1] not in ("--lang", "--only")]
    src = Path(args[0]) if args else Path.home() / ".wms" / "demo_factory.db"   # WMS_HOME is a temp folder here
    db = TMP / "k.db"
    import sqlite3
    from contextlib import closing
    # consistent copy including the WAL (a plain file copy misses data still in <db>-wal); the source is only read
    with closing(sqlite3.connect(f"file:{src.as_posix()}?mode=ro", uri=True)) as a, closing(sqlite3.connect(db)) as b:
        a.backup(b)
    OUT.mkdir(parents=True, exist_ok=True)
    if (src.parent / "foto").is_dir():                   # photos next to the sample database
        shutil.copytree(src.parent / "foto", TMP / "home" / "foto", dirs_exist_ok=True)
    from PyQt6.QtGui import QFont, QFontDatabase
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    from wms import i18n
    i18n.install(LANG)
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    from wms.ui.notify import ToastCard
    from wms.ui.theme import apply_theme
    apply_theme(app, "light")
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen" and sys.platform == "win32":
        font_id = QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"]) / "Fonts" / "segoeui.ttf"))
        if font_id >= 0:
            app.setFont(QFont(QFontDatabase.applicationFontFamilies(font_id)[0], 10))
    e = make_engine(f"sqlite:///{db.as_posix()}")
    init_db(e)
    with session_scope(e) as s:
        u = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    from wms.services import counting
    with session_scope(e) as s:                          # so the Count list is not empty: a few shelves are open for counting
        if not counting.open_list(s):
            counting.open_counts(s, [r["location"] for r in counting.shelf_overview(s)][:5], "kemal.arslan", "Ay sonu")
    w = MainWindow(Context(e, u), app)
    w.resize(1440, 960)                                  # keep the operation forms and their action buttons in view
    w.show()

    def wait(sec=0.8):
        t = time.time()
        while time.time() - t < sec:
            app.processEvents()

    def shot(name, key, prep=None, **params):
        if ONLY and name not in ONLY:
            return
        w.ctx.navigate.emit(key, params)
        wait()
        if prep:
            prep(w.pages[key])
            wait(0.5)
        for t in app.allWidgets():                       # keep start-up notifications out of the screenshots
            if isinstance(t, ToastCard):
                t.hide()
        name = EN_NAMES.get(name, name)
        w.grab().save(str(OUT / f"{name}.png"))
        print("  ", name)

    def first_product(p):
        if p.f_product.count():
            p.f_product.setCurrentIndex(0)

    def pick_waiting(p):
        if p.wtable.rowCount():
            p._pick_waiting(0)

    def pick_area_stock(p):
        if p.stable.rowCount():
            p._pick_stock(0)
            p.f_qty.setValue(2)

    def pick_area_part(p):
        pick_waiting(p)
        p.f_qty.setValue(1)
        if p.op == "issue" and p._machines.stringList():
            p.f_ref.setText(p._machines.stringList()[0])

    def show_example_path(page):
        caption = "Data folder" if LANG == "en" else "Veri klasörü"
        page.path_lbl.setText(f"{caption}: C:/DemoWarehouse/Data")

    shot("01_gosterge", "dashboard")
    shot("02_stok", "stock")
    shot("04_mal_kabul", "operations", first_product, op="receive")
    shot("05_adresleme", "operations", pick_waiting, op="putaway")
    shot("06_tuketim", "area_ops", pick_area_part, op="issue")
    shot("07_alana_ver", "area_ops", pick_area_stock, op="area_out")
    shot("29_area_return", "area_ops", pick_area_part, op="area_close")
    shot("08_etiketler", "labels")
    shot("09_adres_transferi", "addr_transfer")
    shot("10_rezervasyon", "reservations")
    shot("11_sayim", "stock_adjust", lambda p: p.open_with(tab="say"))
    shot("12_sayim_plani", "stock_adjust", lambda p: p.open_with(tab="ac"))
    shot("13_sayim_onay", "stock_adjust", lambda p: p.open_with(tab="onay"))
    shot("14_terminal", "terminal")
    shot("15_hareketler", "movements")
    shot("16_raporlar", "reports")
    shot("17_denetim", "audit_log")
    shot("18_adresler", "locations")
    shot("19_urunler", "products")
    shot("20_stok_kurallari", "rules")
    shot("21_makineler", "machines")
    shot("22_kullanicilar", "users")
    shot("23_ayarlar", "settings", show_example_path, section="data")
    shot("24_ekipman", "equipment")
    shot("28_about", "settings", section="about")
    w.close()
    e.dispose()
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
