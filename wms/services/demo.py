# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Sample (demo) data — maintenance store scenario. Only with `python run.py --demo`, on an empty database.

- Belts / conveyor belts: 37 invented items with technical specs (see belts.py).
- Other spare parts (motor, drive, bearing, sensor, pneumatics): sample codes.
- 90 days of movements: add stock (into the receiving area, unlotted) → putaway (to the shelf, the lot code is
  assigned there), main → line-side store transfer, usage per machine (machine / line + what for), equipment area,
  returned unused, counting.
- Pending work for trying things out: 6 items received today wait for putaway in receiving, one maintenance job stays
  open in the area.
Machine names are examples; in real use the engineers enter their own machine / line names."""
import random
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import auth, belts, catalog, stock

CATEGORIES = {
    "Servo motor": "Güç|sayı|kW\nVoltaj|sayı|V\nTork|sayı|Nm\nDevir|sayı|rpm",
    "Servo sürücü": "Güç|sayı|kW\nVoltaj|sayı|V\nHaberleşme|metin|",
    "Elektrik motoru": "Güç|sayı|kW\nVoltaj|sayı|V\nDevir|sayı|rpm\nFlanş|metin|",
    "Rulman": "İç çap|sayı|mm\nDış çap|sayı|mm\nGenişlik|sayı|mm\nSızdırmazlık|metin|",
    "Sensör": "Tip|metin|\nAlgılama mesafesi|sayı|mm\nÇıkış|metin|\nGövde|metin|",
    "Pnömatik": "Piston çapı|sayı|mm\nStrok|sayı|mm\nMaks. basınç|sayı|bar",
}

# (category, brand, code, name, unit, technical, main stock)
PARTS = [
    ("Servo motor", "Delta", "ECMA-C10401", "Servo motor 0,4 kW", "adet", {"guc": 0.4, "voltaj": 220, "tork": 1.27, "devir": 3000}, 6),
    ("Servo motor", "Delta", "ECMA-C10602", "Servo motor 0,6 kW", "adet", {"guc": 0.6, "voltaj": 220, "tork": 1.91, "devir": 3000}, 4),
    ("Servo sürücü", "Delta", "ASD-B3-0421-M", "Servo sürücü 0,4 kW", "adet", {"guc": 0.4, "voltaj": 220, "haberlesme": "CANopen"}, 5),
    ("Elektrik motoru", "WEG", "W22-0.75-4P", "Asenkron motor 0,75 kW", "adet", {"guc": 0.75, "voltaj": 380, "devir": 1400, "flans": "B3"}, 6),
    ("Elektrik motoru", "ABB", "M3AA-0.37-4P", "Asenkron motor 0,37 kW", "adet", {"guc": 0.37, "voltaj": 380, "devir": 1400, "flans": "B14"}, 4),
    ("Rulman", "SKF", "6204-2RS1", "Rulman 20x47x14", "adet", {"ic_cap": 20, "dis_cap": 47, "genislik": 14, "sizdirmazlik": "2RS1 (iki taraf kauçuk keçe)"}, 60),
    ("Rulman", "SKF", "6205-2RS1", "Rulman 25x52x15", "adet", {"ic_cap": 25, "dis_cap": 52, "genislik": 15, "sizdirmazlik": "2RS1 (iki taraf kauçuk keçe)"}, 40),
    ("Rulman", "NSK", "6001-ZZ", "Rulman 12x28x8", "adet", {"ic_cap": 12, "dis_cap": 28, "genislik": 8, "sizdirmazlik": "ZZ (iki taraf metal kapak)"}, 50),
    ("Sensör", "Omron", "E2E-X5ME1", "Endüktif sensör M12", "adet", {"tip": "Endüktif", "algilama_mesafesi": 5, "cikis": "PNP", "govde": "M12"}, 15),
    ("Sensör", "Omron", "E3Z-D62", "Fotoelektrik sensör", "adet", {"tip": "Fotoelektrik (cisimden yansımalı)", "algilama_mesafesi": 1000, "cikis": "PNP"}, 8),
    ("Pnömatik", "Festo", "DSNU-20-100-PPV-A", "Silindir Ø20 x 100", "adet", {"piston_capi": 20, "strok": 100, "maks_basinc": 10}, 6),
    ("Pnömatik", "SMC", "CDQ2B32-50DZ", "Kompakt silindir Ø32 x 50", "adet", {"piston_capi": 32, "strok": 50, "maks_basinc": 10}, 4),
]

MACHINES = {
    belts.CONVEYOR: ["Hat 1 konveyör", "Hat 2 konveyör", "Reflow giriş konveyörü", "AOI konveyör"],
    belts.TIMING: ["Dizgi makinesi X ekseni", "Paketleme hattı", "Kesim makinesi"],
    "Servo motor": ["Robot hücresi 1", "Dizgi makinesi X ekseni"],
    "Servo sürücü": ["Robot hücresi 1"],
    "Elektrik motoru": ["Paketleme hattı", "Aspiratör fanı", "Kompresör K-2"],
    "Rulman": ["Paketleme hattı", "Konveyör tahrik grubu", "Aspiratör fanı"],
    "Sensör": ["Hat 1 konveyör", "Hat 2 konveyör", "Paketleme hattı"],
    "Pnömatik": ["Pres 3", "Paketleme hattı"],
}
PURPOSE = {
    belts.CONVEYOR: ["Kopma", "Aşınma / kayma", "Periyodik değişim", "Çatlama"],
    belts.TIMING: ["Diş kırılması", "Periyodik değişim", "Gerginlik kaybı"],
}
PURPOSE_DEFAULT = ["Arıza", "Periyodik bakım", "Revizyon", "Ses / titreşim"]
TECHS = ["Hakan Öz", "Serkan Ateş", "Emre Çınar", "Burak Şahin"]          # technicians receiving parts (sample)
LINES = {"Hat": ["Hat 1 konveyör", "Hat 2 konveyör", "Reflow giriş konveyörü", "AOI konveyör",
                 "Dizgi makinesi X ekseni"],
         "Paketleme": ["Paketleme hattı", "Kesim makinesi"], "Pres": ["Pres 3"],
         "Robot": ["Robot hücresi 1"], "Yardımcı tesis": ["Aspiratör fanı", "Kompresör K-2", "Konveyör tahrik grubu"]}
USERS = [("admin", "Sistem Yöneticisi", "ADMIN", "admin1234"), ("muhendis", "Elif Yılmaz", "ENGINEER", "muhendis123"),
         ("operator", "Murat Kaya", "OPERATOR", "operator123"), ("izleyici", "Ayşe Demir", "VIEWER", "izleyici123")]
DAYS = 90


def _avail(s, pid, wh):
    return {r["location"]: r["qty"] for r in stock.stock_rows(s, pid, wh) if r["kind"] in ("NORMAL", "GIRIS") and r["qty"] > 0}


def seed_demo(s: Session, seed: int = 7) -> dict:
    rnd = random.Random(seed)
    now = datetime.now().replace(second=0, microsecond=0)
    for u, name, role, pw in USERS:
        auth.create_user(s, u, name, role, pw, actor="demo")
    stock.generate_locations(s, "ANA", ["A", "B", "C", "D"], 6, 3)
    stock.generate_locations(s, "KUCUK", ["K"], 4, 3)
    ana = [l["full"] for l in stock.list_locations(s, "ANA", {"NORMAL"})]
    kucuk = [l["full"] for l in stock.list_locations(s, "KUCUK", {"NORMAL"})]
    from . import maintenance
    for line, names in LINES.items():
        for n in names:
            maintenance.save_machine(s, None, n, line, user="demo")

    # ---- catalogue: real belt list + sample spare parts ----
    items = []                                  # (pid, category, main stock, usage probability, unit)
    for pid, d in belts.seed_catalog(s)["ids"]:
        dur = d["specs"].get("dayanim")
        p_use = 0.0 if d["unit"] == "rulo" else (0.012 if d["category"] == belts.TIMING else
                                                  0.07 if dur == "Dayanıksız" else 0.035)
        items.append((pid, d["category"], d["qty"], p_use, d["unit"]))
    cats = {n: catalog.save_category(s, None, n, catalog.parse_fields(f)) for n, f in CATEGORIES.items()}
    for cat, brand, code, name, unit, specs, qty in PARTS:
        p = catalog.save_product(s, None, {"brand": brand, "code": code, "name": name, "category_id": cats[cat].id,
                                           "unit": unit, "specs": specs, "description": "Örnek yedek parça"})
        items.append((p.id, cat, qty, 0.03 if cat in ("Rulman", "Sensör") else 0.012, unit))

    # ---- locations, rules, first goods receipt (straight to the shelf) ----
    home, small = {}, {}
    t0 = now - timedelta(days=DAYS, hours=3)
    for i, (pid, cat, qty, p_use, unit) in enumerate(items):
        home[pid] = ana[i % len(ana)]
        if qty > 1:                               # a rule makes no sense for single-piece stock (roll)
            stock.set_rule(s, pid, "ANA", max(1, round(qty * 0.2)), qty)
        if p_use >= 0.035:                        # frequently used items are also kept in the line-side store
            small[pid] = kucuk[len(small) % len(kucuk)]
            stock.set_rule(s, pid, "KUCUK", 2, 5)
        _receive_and_address(s, rnd, pid, qty, home[pid], t0 + timedelta(minutes=i))

    def machine(cat):
        return rnd.choice(MACHINES[cat])

    def purpose(cat):
        return rnd.choice(PURPOSE.get(cat, PURPOSE_DEFAULT))

    # ---- daily flow ----
    for day in range(DAYS - 1, -1, -1):
        base = now - timedelta(days=day)
        if base.weekday() == 6:
            continue
        clock = base.replace(hour=8, minute=0)
        if clock > now:
            clock = now - timedelta(hours=2)

        def tick():
            nonlocal clock
            clock += timedelta(minutes=rnd.randint(5, 40))
            return min(clock, now)

        for pid, cat, qty, p_use, unit in items:
            try:
                # Monday / Thursday: the line-side store is topped up to target (main → line-side, direct)
                if base.weekday() in (0, 3) and pid in small:
                    have_k = sum(_avail(s, pid, "KUCUK").values())
                    ana_av = _avail(s, pid, "ANA")
                    if have_k <= 3 and ana_av:
                        src, q = max(ana_av.items(), key=lambda x: x[1])
                        q = min(5 - have_k, q - 1 if q > 1 else q)
                        if q > 0:
                            stock.relocate(s, pid, q, src, small[pid], user="operator", ts=tick())
                if rnd.random() >= p_use:
                    continue
                q = 2 if rnd.random() < 0.15 else 1
                src_k, src_a = _avail(s, pid, "KUCUK"), _avail(s, pid, "ANA")
                src = next(iter(src_k), None) or next(iter(src_a), None)
                if not src:
                    continue
                q = min(q, (src_k or src_a)[src])
                if cat == belts.CONVEYOR and src in src_k and rnd.random() < 0.12:   # to the area (line-side only), then closed
                    mach = machine(cat)
                    stock.to_area(s, pid, q + 1 if (src_k or src_a)[src] > q else q, src, ref=mach,
                                  note="Planlı bakım", user="operator", ts=tick(), receiver=rnd.choice(TECHS))
                    stock.close_area(s, pid, stock.DEFAULT_AREA, q, user="operator", ts=tick())
                    maintenance.learn_part(s, mach, pid)
                else:
                    who = rnd.choice(["operator", "operator", "muhendis"])
                    mach = machine(cat)
                    stock.issue(s, pid, q, src, ref=mach, note=purpose(cat), user=who, ts=tick(),
                                receiver=rnd.choice(TECHS), work_order=f"İE-{rnd.randint(2400, 2999)}")
                    maintenance.learn_part(s, mach, pid)
                    if rnd.random() < 0.04:                           # wrong part: returned unused
                        stock.return_from_use(s, pid, 1, home[pid], ref="İade", note="Ölçü uymadı",
                                              user=who, ts=tick())
            except stock.StockError:
                continue
        # an order arrives every two weeks: some items below critical in the main warehouse are topped up
        if day % 14 == 3:
            for pid, cat, qty, p_use, unit in items:
                have = sum(_avail(s, pid, "ANA").values())
                if have < qty and have <= max(1, round(qty * 0.2)) and (day > 20 or rnd.random() < 0.5):
                    _receive_and_address(s, rnd, pid, qty - have, home[pid], tick())
        # month-end shelf count: small differences on a few items
        if day in (60, 30):
            for pid, cat, qty, p_use, unit in rnd.sample(items, 3):
                av = _avail(s, pid, "ANA")
                if home[pid] in av and av[home[pid]] > 2:
                    stock.adjust_to(s, pid, home[pid], av[home[pid]] - 1, user="muhendis", ts=tick(),
                                    note="Raf sayımı")
    # ---- pending work for trying things out: today's delivery in receiving (not put away), open maintenance in the area ----
    today = now - timedelta(hours=1)
    waiting = []
    for pid, cat, qty, p_use, unit in rnd.sample([x for x in items if x[4] != "rulo"], 6):
        n = max(2, round(qty * 0.5))
        stock.receive(s, pid, n, "ANA", ref=f"IRS-{rnd.randint(1000, 9999)}", user="muhendis",
                      note="Bugün gelen teslimat", ts=today)
        waiting.append(pid)
    conv = [x for x in items if x[1] == belts.CONVEYOR and x[0] not in waiting]
    for pid, cat, qty, p_use, unit in conv:
        src = _avail(s, pid, "KUCUK")                 # issue to area only from the line-side store
        if not src and pid in small:                  # flow: main → line-side first
            ana = _avail(s, pid, "ANA")
            if ana and max(ana.values()) >= 2:
                try:
                    stock.relocate(s, pid, 2, max(ana, key=ana.get), small[pid], user="operator",
                                   ts=now - timedelta(hours=3))
                except stock.StockError:
                    continue
                src = _avail(s, pid, "KUCUK")
        if src:
            addr, q = max(src.items(), key=lambda x: x[1])
            if q >= 2:
                stock.to_area(s, pid, 2, addr, ref="Hat 2 konveyör", note="Planlı bakım (devam ediyor)",
                              user="operator", ts=now - timedelta(hours=2))
                break
    # ---- orders: one partly received and overdue, one just opened (part of the shortages) ----
    belts_used = [x for x in items if x[1] in (belts.CONVEYOR, belts.TIMING) and x[4] != "rulo" and x[0] not in waiting]
    parts_used = [x for x in items if x[1] not in (belts.CONVEYOR, belts.TIMING)]
    pick1, pick2 = rnd.sample(belts_used, 2), rnd.sample(parts_used, 2)
    o1 = maintenance.create_order(s, [(pick1[0][0], 10), (pick1[1][0], 6)], "Kayış Tedarik A.Ş.",
                                  expected=now - timedelta(days=3), note="Haftalık kayış siparişi", user="muhendis",)
    stock.receive(s, pick1[0][0], 4, "ANA", order_no=o1.no, ref="IRS-KISMI", user="muhendis",
                  ts=now - timedelta(hours=3))                         # partly received, the rest overdue
    stock.putaway(s, pick1[0][0], 4, "ANA:GIRIS", home[pick1[0][0]], user="operator",
                  ts=now - timedelta(hours=2, minutes=30))
    maintenance.create_order(s, [(pick2[0][0], 20), (pick2[1][0], 2)], "Endüstri Market",
                             expected=now + timedelta(days=5), note="Rulman / yedek parça", user="muhendis")
    _seed_v15(s, rnd, items, home)
    auth.audit(s, "demo", "DEMO_SEED", "örnek veri yüklendi")
    return {"products": len(items), "users": [u[0] for u in USERS], "waiting": len(waiting)}


def sample_count(s, addr, observations, counter, opener, note):
    """Model a complete shelf count, with the sample's discrepancies for the specified lots."""
    from . import counting
    loc = stock.get_location(s, addr)
    counts = {(pid, batch): q for (lid, pid, batch), q in stock.lots(s).items() if lid == loc.id}
    counts.update({(pid, batch): q for pid, batch, q in observations})
    return counting.open_and_submit(s, addr, [(pid, batch, q) for (pid, batch), q in counts.items()],
                                    counter, opener, note)


def _seed_v15(s, rnd, items, home):
    """Examples of counting (one pending approval), supplier barcodes, shelf life, reservations."""
    from ..models import Product
    from . import catalog, counting, reservations
    stocked = []
    for pid, *_ in items:
        lots = [(k, q) for k, q in stock.lots(s, pid).items() if q >= 3]
        if lots:
            stocked.append((pid, lots[0]))
    # shelf life: belts / seals 24 months, a few 6 months (so the expiry report has content)
    for i, (pid, _) in enumerate(stocked[:8]):
        s.get(Product, pid).shelf_life_months = 6 if i < 2 else 24
    # barcode: sample EAN for the first three products
    for i, (pid, _) in enumerate(stocked[:3]):
        catalog.link_barcode(s, f"86900000{1000 + i}", pid)
    # counting: one shelf without difference, one with a small difference (applied), one with a large difference (pending)
    locs = {l.id: l.full_code for l in s.scalars(select(stock.Location))}
    for j, (pid, ((lid, _p, batch), q)) in enumerate(stocked[3:6]):
        counted = q if j == 0 else q - 1 if j == 1 else 0
        sample_count(s, locs[lid], [(pid, batch, counted)], "operator", "muhendis", note="Demo sayımı")
        if j == 1:                                       # small difference: approved by the engineer (applied to stock)
            c = counting.review_list(s)
            if c:
                counting.approve(s, c[-1]["id"], "muhendis")
    # count order waiting to be counted
    counting.open_counts(s, [locs[lid] for (pid, ((lid, _p, _b), _q)) in stocked[6:8]], "muhendis", "Haftalık sayım")
    # reservation: part set aside for planned maintenance
    for pid, _ in stocked[6:]:
        free = reservations.available(s, pid)
        if free >= 1:
            reservations.create(s, pid, min(2, int(free)), "IE-2026-114", "muhendis", machine="Hat 1",
                                note="Aylık planlı bakım")
            break


def _receive_and_address(s, rnd, pid, qty, shelf: str, ts: datetime):
    """New flow: a delivery enters the receiving area unlotted and is put away within a few hours (lot code assigned there)."""
    stock.receive(s, pid, qty, "ANA", ref=f"IRS-{rnd.randint(1000, 9999)}", user="muhendis", ts=ts)
    stock.putaway(s, pid, qty, "ANA:GIRIS", shelf, user="operator",
                  ts=min(ts + timedelta(minutes=rnd.randint(20, 180)), datetime.now()))
