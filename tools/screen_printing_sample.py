# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# SPDX-License-Identifier: MIT
"""Create a standalone demonstration warehouse for a solar-cell screen-printing line."""
import argparse
import os
import sys
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wms_loader  # noqa: E402

LINES = {
    "Hücre besleme ve baskı": (
        "Loader", "Screen Printer 1", "Dryer 1", "Buffer 1", "Screen Printer 2", "Dryer 2",
        "Buffer & Flipper", "Screen Printer 3", "Dryer 3", "Buffer 3", "Screen Printer 4",
    ),
    "Sinterleme ve LECO": ("Sintering Furnace", "LECO"),
    "Test ve sınıflandırma": ("Test (AOI / EL / I-V)", "Sorter", "Unloader"),
    "Kaset lojistiği": ("AGV", "Packing Loader", "Cassette Buffer"),
    "Paketleme": ("Packing Station", "Film Wrapping & Shrink", "Robotic Package Buffer", "Cartoning"),
    "Offline test": ("Offline Electrical Injection", "Offline Test & Sorter", "Offline EL"),
}

CATEGORIES = {
    "Baskı sarfı": ("BSK", "Genişlik|sayı|mm\nUzunluk|sayı|m\nSertlik|sayı|Shore A"),
    "Metalizasyon pastası": ("PST", "Net ağırlık|sayı|g\nUygulama yüzü|metin|"),
    "Konveyör ve aktarma": ("KAY", "Genişlik|sayı|mm\nUzunluk|sayı|mm\nProfil|metin|"),
    "Vakum ve pnömatik": ("VAK", "Çap|sayı|mm\nBağlantı|metin|"),
    "Isıtma ve soğutma": ("ISI", "Güç|sayı|W\nVoltaj|sayı|V\nBoy|sayı|mm"),
    "Optik ve test": ("TST", "Güç|sayı|W\nÇözünürlük|sayı|MP\nTip|metin|"),
    "Otomasyon ve hareket": ("OTO", "Voltaj|sayı|V\nGüç|sayı|W\nArayüz|metin|"),
    "Paketleme sarfı": ("PKT", "Genişlik|sayı|mm\nKalınlık|sayı|µm\nEn|sayı|mm\nBoy|sayı|mm"),
}

# Fictional product codes, suppliers and purchase prices. The machine names follow the process reference.
# Category, code, name, consumable type, unit, unit price, technical values, machines.
PRODUCTS = (
    ("Baskı sarfı", "SP-RP-230", "Roll Paper 230 mm", "Baskı sarfı", "rulo", 480,
     {"genislik": 230, "uzunluk": 100}, ("Screen Printer 1", "Screen Printer 2", "Screen Printer 3", "Screen Printer 4")),
    ("Baskı sarfı", "SP-RP-230B", "Roll Paper 230 mm muadil", "Baskı sarfı", "rulo", 450,
     {"genislik": 230, "uzunluk": 100}, ("Screen Printer 2",)),
    ("Baskı sarfı", "SP-SQ-75", "Squeegee lastiği 75 Shore A", "Baskı sarfı", "adet", 620,
     {"sertlik": 75}, ("Screen Printer 1", "Screen Printer 4")),
    ("Baskı sarfı", "SP-SC-230", "Screen baskı eleği 230 mm", "Baskı sarfı", "adet", 1850,
     {"genislik": 230}, ("Screen Printer 2", "Screen Printer 3")),
    ("Baskı sarfı", "SP-FB-230", "Flood bar 230 mm", "", "adet", 1250,
     {"genislik": 230}, ("Screen Printer 2", "Screen Printer 4")),
    ("Metalizasyon pastası", "SP-PST-A", "Ön yüz metalizasyon pastası 500 g", "Kimyasal", "kutu", 12400,
     {"net_agirlik": 500, "uygulama_yuzu": "Ön yüz"}, ("Screen Printer 1", "Screen Printer 2")),
    ("Metalizasyon pastası", "SP-PST-B", "Arka yüz metalizasyon pastası 500 g", "Kimyasal", "kutu", 11800,
     {"net_agirlik": 500, "uygulama_yuzu": "Arka yüz"}, ("Screen Printer 3", "Screen Printer 4")),
    ("Konveyör ve aktarma", "SP-CV-08", "Hücre taşıma bandı 8 mm", "Kayış / bant", "adet", 310,
     {"genislik": 8, "uzunluk": 620}, ("Loader", "Buffer 1", "Buffer & Flipper", "Buffer 3")),
    ("Konveyör ve aktarma", "SP-CV-20", "Kaset konveyör kayışı 20 mm", "Kayış / bant", "adet", 540,
     {"genislik": 20, "uzunluk": 1240}, ("Unloader", "Packing Loader", "Cassette Buffer")),
    ("Konveyör ve aktarma", "SP-CV-HT", "Fırın taşıma bandı 12 mm", "Kayış / bant", "adet", 960,
     {"genislik": 12, "uzunluk": 1800}, ("Dryer 1", "Dryer 2", "Dryer 3", "Sintering Furnace")),
    ("Vakum ve pnömatik", "SP-VK-12", "Hücre tutucu vakum pedi Ø12", "Conta / O-ring", "adet", 85,
     {"cap": 12, "baglanti": "M5"}, ("Loader", "Sorter", "LECO")),
    ("Vakum ve pnömatik", "SP-VF-06", "Vakum hattı filtresi Ø6", "Filtre", "adet", 120,
     {"cap": 6, "baglanti": "Hızlı bağlantı"}, ("Screen Printer 1", "LECO")),
    ("Isıtma ve soğutma", "SP-FN-24", "Buffer soğutma fanı 24 V", "", "adet", 460,
     {"guc": 12, "voltaj": 24}, ("Buffer 1", "Buffer & Flipper", "Buffer 3")),
    ("Isıtma ve soğutma", "SP-HT-2000", "Kuvars ısıtıcı lamba 2 kW", "", "adet", 2500,
     {"guc": 2000, "voltaj": 230}, ("Sintering Furnace",)),
    ("Isıtma ve soğutma", "SP-HT-1500", "Kurutucu rezistansı 1,5 kW", "", "adet", 1320,
     {"guc": 1500, "voltaj": 230}, ("Dryer 1", "Dryer 2", "Dryer 3", "Film Wrapping & Shrink")),
    ("Optik ve test", "SP-IV-XE", "I-V test xenon lambası", "Elektronik sarf", "adet", 3900,
     {"tip": "Xenon"}, ("Test (AOI / EL / I-V)", "Offline Test & Sorter")),
    ("Optik ve test", "SP-AOI-RGB", "AOI RGB aydınlatma modülü", "", "adet", 2180,
     {"guc": 24, "tip": "RGB LED"}, ("Screen Printer 1", "Test (AOI / EL / I-V)")),
    ("Optik ve test", "SP-EL-05", "EL kamera modülü 5 MP", "", "adet", 8400,
     {"cozunurluk": 5, "tip": "NIR kamera"}, ("Test (AOI / EL / I-V)", "Offline EL")),
    ("Otomasyon ve hareket", "SP-RFID", "Kaset RFID okuyucu 24 V", "", "adet", 3150,
     {"voltaj": 24, "arayuz": "Ethernet"}, ("Sorter", "AGV", "Packing Loader")),
    ("Otomasyon ve hareket", "SP-SV-400", "Servo motor 400 W", "", "adet", 5850,
     {"guc": 400, "voltaj": 230}, ("Buffer & Flipper", "Robotic Package Buffer", "Cartoning")),
    ("Otomasyon ve hareket", "SP-IO-24", "İzole I/O modülü 24 V", "", "adet", 1120,
     {"voltaj": 24, "arayuz": "Profinet"}, ("Offline Electrical Injection", "AGV", "Unloader")),
    ("Paketleme sarfı", "SP-PK-F25", "Shrink film 25 µm", "Paketleme sarfı", "rulo", 830,
     {"genislik": 420, "kalinlik": 25}, ("Film Wrapping & Shrink",)),
    ("Paketleme sarfı", "SP-PK-ET", "Termal paket etiketi 80 × 50 mm", "Paketleme sarfı", "rulo", 290,
     {"en": 80, "boy": 50}, ("Packing Station", "Cartoning")),
    ("Paketleme sarfı", "SP-PK-MK", "Hücre ara koruma mukavvası", "Paketleme sarfı", "paket", 175,
     {"en": 210, "boy": 210}, ("Packing Station",)),
)


def seed(session):
    from wms.services import auth, catalog, counting, maintenance, picklists, reservations, stock
    from wms.services.demo import USERS, sample_count

    now = datetime.now().replace(second=0, microsecond=0)
    start = now - timedelta(days=365)
    for username, name, role, password in USERS:
        auth.create_user(session, username, name, role, password, actor="demo")
    for kind in ("Baskı sarfı", "Paketleme sarfı"):
        picklists.add(session, picklists.CONSUMABLE, kind, actor="muhendis")
    stock.generate_locations(session, "ANA", ["A", "B", "C", "D"], 4, 2)
    shelves = [location["full"] for location in stock.list_locations(session, "ANA", {"NORMAL"})]
    for line, stations in LINES.items():
        for station in stations:
            note = "Gerektiğinde kullanılan yardımcı istasyon." if line == "Offline test" else ""
            maintenance.save_machine(session, None, station, line, note=note, user="muhendis")
    categories = {name: catalog.save_category(session, None, name, catalog.parse_fields(fields), prefix=prefix)
                  for name, (prefix, fields) in CATEGORIES.items()}
    items = {}
    for index, (category, code, name, kind, unit, price, specs, machines) in enumerate(PRODUCTS):
        shelf = shelves[index]
        tracked = category == "Metalizasyon pastası"
        supplier = {"Baskı sarfı": "Demo Baskı Malzemeleri", "Metalizasyon pastası": "Demo Baskı Malzemeleri",
                    "Paketleme sarfı": "Demo Ambalaj"}.get(category, "Demo Bakım Tedarik")
        product = catalog.save_product(session, None, {
            "name": name, "brand": "SP Örnek", "code": code, "category_id": categories[category].id,
            "unit": unit, "price": price, "consumable": kind, "specs": specs, "supplier": supplier,
            "description": ", ".join(machines), "has_expiry": tracked, "shelf_life_months": 6 if tracked else 0,
            "ifs": f"1-02-03-00000-{index + 1:05d}", "barcodes": [f"DEMO-SP-{index + 1:03d}"],
        }, actor="admin")
        stock.set_product_addresses(session, product.id, [shelf], user="muhendis")
        stock.set_rule(session, product.id, "ANA", 8, 40)
        for machine in machines:
            maintenance.learn_part(session, machine, product.id)
        items[code] = (product, shelf, machines, tracked)

    for index, (code, (product, shelf, machines, tracked)) in enumerate(items.items()):
        def receive(qty, when):
            expiry = (when + timedelta(days=180)).date() if tracked else None
            stock.receive(session, product.id, qty, "ANA", user="operator", ts=when, ref="Demo mal kabul", expiry=expiry)
            stock.putaway(session, product.id, qty, "ANA:GIRIS", shelf, user="operator", ts=when + timedelta(minutes=30))

        receive(12, start + timedelta(minutes=index))
        if code == "SP-RP-230":
            continue
        interval = 1 if product.consumable else 4
        for number, week in enumerate(range(1, 52, interval)):
            day = start + timedelta(weeks=week, minutes=index)
            if number and number % 8 == 0:
                receive(8, day)
            machine = machines[number % len(machines)]
            stock.issue(session, product.id, 1, shelf, ref=machine, user="operator", ts=day + timedelta(hours=1),
                        note="Periyodik bakım" if number % 4 else "Arıza", work_order=f"DEMO-{week:02d}-{index:02d}")

    paper, paper_shelf, _, _ = items["SP-RP-230"]
    stock.issue(session, paper.id, 2, paper_shelf, ref="Screen Printer 2", user="operator",
                ts=now - timedelta(days=35), note="Kâğıt değişimi", work_order="DEMO-RP-01")
    catalog.save_product(session, paper.id, {**catalog.product_dict(paper), "price": 560}, actor="muhendis")
    stock.issue(session, paper.id, 3, paper_shelf, ref="Screen Printer 2", user="operator",
                note="Periyodik değişim", work_order="DEMO-RP-02")
    maintenance.set_alternatives(session, paper.id, [items["SP-RP-230B"][0].sku])

    rfid, rfid_shelf, _, _ = items["SP-RFID"]
    agv = maintenance.get_machine(session, "AGV")
    stock.issue(session, rfid.id, 1, rfid_shelf, ref=agv.name, user="operator", note="Okuyucu arızası",
                ts=now - timedelta(days=30), work_order="DEMO-AGV-01")
    maintenance.save_machine(session, agv.id, "AGV", "Paketleme lojistiği", user="muhendis")
    stock.issue(session, rfid.id, 1, rfid_shelf, ref=agv.name, user="operator", note="İstasyon değişimi",
                work_order="DEMO-AGV-02")

    stock.set_rule(session, paper.id, "KUCUK", 2, 6)
    stock.relocate(session, paper.id, 2, paper_shelf, "KUCUK:STOK", user="operator")
    stock.issue(session, paper.id, 1, "KUCUK:STOK", ref="Screen Printer 1", user="operator",
                note="Vardiya sarfı", work_order="DEMO-RP-03")
    motor, motor_shelf, _, _ = items["SP-SV-400"]
    stock.relocate(session, motor.id, 1, motor_shelf, "KUCUK:STOK", user="operator")
    stock.to_area(session, motor.id, 1, "KUCUK:STOK", ref="Robotic Package Buffer", user="operator",
                  note="Yedek servo revizyon alanında")
    reservations.create(session, motor.id, 1, "DEMO-PLAN-01", "muhendis", machine="Robotic Package Buffer",
                        needed=now + timedelta(days=7), note="Planlı eksen bakımı")
    order = maintenance.create_order(session, [(paper.id, 12)], "Demo Baskı Malzemeleri",
                                     expected=now - timedelta(days=2), user="muhendis", note="Kısmi teslimat")
    stock.receive(session, paper.id, 4, "ANA", order_no=order.no, ref="DEMO-IRS-01", user="operator")
    maintenance.create_order(session, [(motor.id, 3)], "Demo Bakım Tedarik",
                             expected=now + timedelta(days=5), user="muhendis", note="Bakım stoğu tamamlama")

    _, count_shelf, _, _ = items["SP-PK-MK"]
    location = stock.get_location(session, count_shelf)
    lid, pid, batch = next(key for key in stock.lots(session) if key[0] == location.id)
    sample_count(session, count_shelf, [(pid, batch, 0)], "operator", "muhendis", "Paketleme rafı deneme sayımı")
    counting.open_counts(session, [items["SP-SC-230"][1]], "muhendis", "Baskı elekleri haftalık sayım")
    auth.audit(session, "demo", "DEMO_SEED", "Screen Printing deneme deposu")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    path = parser.parse_args().database.resolve()
    if path.exists():
        parser.error(f"Dosya zaten var: {path}")
    os.environ["WMS_HOME"] = str(path.parent / "profil")
    wms_loader.prefer_pure_sqlalchemy()

    from sqlalchemy import func, select
    from wms.db import health_check, init_db, make_engine, session_scope
    from wms.models import Machine, Movement, Product
    from wms.services import stock

    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        database = Path(temp_dir) / path.name
        engine = make_engine(f"sqlite:///{database.as_posix()}")
        try:
            init_db(engine)
            with session_scope(engine) as session:
                seed(session)
                if stock.verify_balances(session):
                    raise RuntimeError("Hareket defteri ve stok bakiyeleri farklı.")
                for model in (Product, Machine, Movement):
                    print(model.__name__, session.scalar(select(func.count()).select_from(model)))
            if problems := health_check(engine):
                raise RuntimeError("; ".join(problems))
        finally:
            engine.dispose()
        with database.open("rb") as source, path.open("xb") as target:
            try:
                copyfileobj(source, target)
            except OSError:
                target.close()
                path.unlink()
                raise
    print(path)


if __name__ == "__main__":
    main()
