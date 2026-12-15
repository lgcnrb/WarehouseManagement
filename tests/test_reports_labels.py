"""Calculation accuracy of reports, label templates / drawing, scanner correction and automatic backup."""
from datetime import date, timedelta

import pytest

from wms.services import catalog, label_templates as lt, labels, report_builder as rb, stock


def _setup(s):
    cat = catalog.save_category(s, None, "Rulman", [])
    a = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman A", "category_id": cat.id,
                                       "price": 5, "supplier": "Tedarik X"})
    b = catalog.save_product(s, None, {"brand": "SKF", "code": "6205", "name": "Rulman B", "category_id": cat.id,
                                       "price": 1})
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, a.id, 10, user="ali")
    stock.receive(s, b.id, 100, user="veli")
    stock.putaway(s, a.id, 10, "ANA:GIRIS", "ANA:A1-1", user="ali")
    stock.issue(s, a.id, 4, "ANA:A1-1", user="ali")
    wrong = stock.issue(s, a.id, 2, "ANA:A1-1", user="ali")
    stock.cancel_operation(s, wrong.id, "ali")                 # wrong issue: must not count as consumption
    stock.adjust_to(s, a.id, "ANA:A1-1", 5, user="ali")         # there were 6, 5 counted → −1
    stock.issue(s, b.id, 10, "ANA:GIRIS", user="veli")
    stock.set_rule(s, a.id, "ANA", 6, 20)
    return a, b


def _p(**kw):
    return rb.Params(date.today() - timedelta(days=6), date.today(), **kw)


def _row(r, sku):
    return next(x for x in r.rows if sku in x)


def test_movement_summary_nets_cancellations(s):
    a, b = _setup(s)
    r = rb.build(s, "movement_summary", _p())
    ra = _row(r, a.sku)
    # receipt 10, consumption 4 (the cancelled 2 deducted), count −1, net = 10 − 4 − 1 = 5
    assert (ra[3], ra[5], ra[6], ra[9]) == (10, 4, -1, 5)


def test_period_overview_separates_units_and_manual_corrections(s):
    a, _ = _setup(s)
    grease = catalog.save_product(s, None, {"name": "Gres", "unit": "kg"})
    stock.receive(s, grease.id, 2.5, user="test")
    stock.adjust_to(s, a.id, "ANA:A1-1", 8, ref=stock.CORRECTION_REF, user="test")
    period = rb.build(s, "movement_summary", _p())
    row = _row(period, a.sku)
    assert (row[6], row[9], row[11]) == (-1, 8, 3)
    assert "2,5 kg" in dict(rb.quantity_summary(period))["Mal kabul"]
    assert "110 adet" in dict(rb.quantity_summary(period))["Mal kabul"]
    assert period.totals()[3] == ""
    counts = rb.build(s, "count_diffs", _p())
    assert _row(counts, a.sku)[5] == -1
    assert dict(rb.quantity_summary(counts))["Eksik çıkan"] == "1 adet"


def test_consumption_value_and_days(s):
    a, b = _setup(s)
    r = rb.build(s, "consumption", _p())
    ra = _row(r, a.sku)
    assert ra[3] == 4 and ra[5] == 5 and ra[7] == 20.0          # consumption, current, value (4 × ₺5)
    assert ra[6] == round(5 / (4 / 7))                          # how many days it lasts


def test_reorder_suggestion(s):
    a, b = _setup(s)
    r = rb.build(s, "reorder", _p())
    ra = _row(r, a.sku)
    assert ra[0] == "KRİTİK" and ra[5] == 5 and ra[8] == 15 and ra[9] == "Tedarik X"   # 20 − 5
    assert ra[12] == 75.0


def test_label_shows_approved_ifs_and_barcodes_only_the_actual_lot(s):
    from wms.services import label_content

    product = catalog.save_product(s, None, {"name": "Rulman", "ifs": "1-02-03-00000-00001"})
    data = {"kind": "item", "payload": labels.item_payload(product.sku), "sku": product.sku, "batch": None}
    assert label_content.barcode_text(data) == ""
    item, = label_content.enrich(s, [data])
    template = lt.LabelTemplate("Test")
    fields = label_content.card_fields(template, item)
    assert fields["sku"] == product.ifs
    assert fields["code_caption"] == f"IFS · {product.sku}"
    assert label_content.label_barcode(template, item) == ""
    assert label_content.label_barcode(template, {**item, "batch": "26110401010001", "barcode": product.ifs}) == "26110401010001"
    assert labels.parse_scan(item["payload"])[1]["sku"] == product.sku


def test_company_name_prints_on_its_own_label_line():
    from wms.services import label_content as lc, zpl

    template = lt.LabelTemplate("Company", company="DEMO FABRIKA")
    output = zpl.label_zpl(template, lc.SAMPLE)
    assert "^FDDEMO FABRIKA^FS" in output
    assert "^FDIFS · " + lc.SAMPLE["sku"] + "^FS" in output
    template.show["company"] = False
    assert "DEMO FABRIKA" not in zpl.label_zpl(template, lc.SAMPLE)


def test_transfer_suggestion_uses_only_stock_ready_on_a_shelf(s):
    from wms.services import reports

    a, b = _setup(s)
    stock.set_rule(s, a.id, "KUCUK", 1, 12)
    stock.set_rule(s, b.id, "KUCUK", 1, 12)
    by_product = {row["product_id"]: row for row in reports.transfer_suggestions(s)}
    assert by_product[a.id]["qty"] == by_product[a.id]["main_qty"] == 5
    assert by_product[b.id]["qty"] == by_product[b.id]["main_qty"] == 0


def test_abc_and_value_reports(s):
    a, b = _setup(s)
    abc = rb.build(s, "abc", _p())
    assert [x[0] for x in abc.rows] == ["A", "B"]               # A: 4×5=20 (%66,7), B: 10×1=10
    sv = rb.build(s, "stock_value", _p())
    assert sv.totals()[-1] == 5 * 5 + 90 * 1


def test_user_activity_counts_split_operation_once(s):
    p = catalog.save_product(s, None, {"brand": "X", "code": "Y"})
    stock.receive(s, p.id, 3, batch="B1", user="ali")
    stock.receive(s, p.id, 3, batch="B2", user="ali")
    stock.issue(s, p.id, 5, "ANA:GIRIS", user="ali")           # split over two lots: one operation
    r = rb.build(s, "user_activity", _p())
    row = _row(r, "ali")
    assert row[1] == 2 and row[3] == 1 and row[9] == 3          # receipt 2, issue 1, total 3


def test_usage_reports_by_machine_and_purpose(s):
    a, b = _setup(s)                                            # the issues in _setup have no machine
    stock.issue(s, a.id, 2, "ANA:A1-1", user="ali", ref="Pres 3", note="Rulman değişimi")
    wrong = stock.issue(s, b.id, 7, "ANA:GIRIS", user="veli", ref="Pres 3")
    stock.cancel_operation(s, wrong.id, "veli")                 # cancelled usage is not counted
    stock.issue(s, b.id, 5, "ANA:GIRIS", user="veli", ref="Hat 2", note="Arıza")
    stock.return_from_use(s, b.id, 1, "ANA:GIRIS", user="veli", ref="Hat 2")   # 1 came back unused

    us = rb.build(s, "usage_summary", _p())
    ra, rbw = _row(us, a.sku), _row(us, b.sku)
    assert (ra[3], ra[4], ra[5]) == (6, 2, 2)                   # 4 + 2 used, 2 operations, machines: — and Pres 3
    assert (rbw[3], rbw[4]) == (14, 2)                          # 10 + 5 − 1 returned
    bm = rb.build(s, "usage_by_machine", _p())
    pres = next(x for x in bm.rows if x[0] == "Pres 3")
    assert pres[1] == a.sku and pres[4] == 2 and pres[7] == "Rulman değişimi"
    hat = next(x for x in bm.rows if x[0] == "Hat 2")
    assert hat[4] == 4 and hat[5] == 1
    assert any(x[0] == rb.NO_MACHINE for x in bm.rows)
    hist = rb.build(s, "usage_history", _p())
    assert sum(1 for x in hist.rows if x[3] > 0) == 4 and any(x[3] == -1 for x in hist.rows)
    assert stock.machines(s)[:2] == ["Hat 2", "Pres 3"]
    for key in ("shortage", "count_diffs"):                    # no amounts in maintenance reports
        assert all(c.kind != "money" for c in rb.build(s, key, _p()).columns)


def test_belt_catalog_specs_and_reload(s):
    from wms.services import belts
    res = belts.seed_catalog(s, with_stock=True)
    assert res["products"] == 37
    d = {x["code"]: x for x in catalog.list_products(s)}
    s5 = d["ORNK-01-600"]["specs"]
    assert (s5["profil"], s5["hatve"], s5["dis_sayisi"], s5["toplam_kalinlik"]) == ("S5M", 5, 120, 3.4)
    assert "dis_sayisi" not in d["ORNK-07-3001.5"]["specs"]                    # unknown profile: not made up
    cv = d["ORN1-L410-W12"]["specs"]
    assert cv["tip_kodu"] == "ORN1" and cv["uzunluk"] == 410 and cv["dayanim"] == "Dayanıklı"
    assert cv["ayni_olcu"] == "ORN2-L410-W12"
    assert d["ORNK-RULO-20"]["unit"] == "rulo" and d["ORNK-RULO-20"]["specs"]["yapi"].startswith("Açık")
    pid, qty = d["ORN1-L410-W12"]["id"], belts.BELTS[0][5]
    assert stock.product_totals(s)[pid]["available"] == qty
    assert belts.seed_catalog(s, with_stock=True)["products"] == 37                # again: no duplicate product / stock
    assert len(catalog.list_products(s)) == 37 and stock.product_totals(s)[pid]["available"] == qty


def test_demo_seed_consistent(s):
    from wms.services import demo
    assert demo.seed_demo(s)["products"] == 49
    assert stock.verify_balances(s) == []
    r = rb.build(s, "usage_by_machine", rb.Params(date.today() - timedelta(days=89), date.today()))
    assert r.rows and all(x[0] != rb.NO_MACHINE for x in r.rows)


def test_usage_reports_preserve_prices_and_machine_lines(s):
    from wms.services import maintenance

    product = catalog.save_product(s, None, {"name": "Demo bearing", "code": "QA-100", "price": 100})
    machine = maintenance.save_machine(s, None, "Demo machine", "Assembly", user="admin")
    stock.receive(s, product.id, 10, user="admin")
    stock.issue(s, product.id, 2, "ANA:GIRIS", ref=machine.name, user="admin", work_order="QA-01")
    catalog.save_product(s, product.id, {**catalog.product_dict(product), "price": 150})
    maintenance.save_machine(s, machine.id, machine.name, "Packaging", user="admin")
    stock.issue(s, product.id, 3, "ANA:GIRIS", ref=machine.name, user="admin", work_order="QA-02")

    params = rb.Params(date.today() - timedelta(days=7), date.today(), product_id=product.id, cost=True)
    by_order = {row[8]: row for row in rb.build(s, "usage_history", params).rows}
    assert by_order["QA-01"][12] == "Assembly" and by_order["QA-01"][-2:] == [100, 200]
    assert by_order["QA-02"][12] == "Packaging" and by_order["QA-02"][-2:] == [150, 450]
    assert rb.build(s, "price_history", params).rows[0][3:5] == [100, 150]
    assert not stock.verify_balances(s)


def test_export_pack_csv_and_chart(s, tmp_path):
    from openpyxl import load_workbook
    from wms.services import report_export as rx
    a, b = _setup(s)
    stock.issue(s, a.id, 1, "ANA:A1-1", user="ali", ref="Pres 3", note="Arıza")
    reps = [rb.build(s, k, _p()) for k in rb.REPORTS]
    pack = rx.to_excel_pack(reps, str(tmp_path / "paket.xlsx"), "Ali", "son 7 gün")
    wb = load_workbook(pack)
    assert wb.sheetnames[0] == "Özet" and len(wb.sheetnames) == len(reps) + 1
    assert all("/" not in n for n in wb.sheetnames)                      # Excel sheet-name rule
    assert wb["Özet"]["A6"].hyperlink is not None                        # link from the summary to the report sheet
    one = rx.to_excel(rb.build(s, "usage_summary", _p()), str(tmp_path / "tek.xlsx"))
    assert load_workbook(one).active._charts                             # native Excel chart
    csv_path = rx.to_csv(rb.build(s, "usage_history", _p()), str(tmp_path / "k.csv"))
    text = open(csv_path, encoding="utf-8-sig").read().splitlines()
    assert text[0].startswith("Tarih;Stok kodu;Ürün") and any("Pres 3" in line for line in text)


def test_area_close_inherits_machine(s):
    p = catalog.save_product(s, None, {"brand": "K", "code": "B1"})
    stock.receive(s, p.id, 5, warehouse="KUCUK")
    stock.to_area(s, p.id, 5, "KUCUK:GIRIS", ref="Konveyör 1", user="ali")
    stock.close_area(s, p.id, "EKIPMAN:ALAN", 3, user="ali")
    row = _row(rb.build(s, "usage_by_machine", _p()), p.sku)
    assert row[0] == "Konveyör 1" and row[4] == 3


def test_all_reports_build_and_filter(s):
    _setup(s)
    for key in list(rb.REPORTS) + list(rb._LEGACY):
        r = rb.build(s, key, _p(warehouse="ANA"))
        assert r.title and r.columns
        for row in r.rows:
            assert len(row) == len(r.columns)


def test_dead_stock_threshold(s):
    a, b = _setup(s)
    assert rb.build(s, "dead_stock", _p(idle_days=7)).rows == []        # there is movement today
    old = date.today() - timedelta(days=400)
    c = catalog.save_product(s, None, {"brand": "Z", "code": "OLD", "price": 2})
    from datetime import datetime
    stock.receive(s, c.id, 4, ts=datetime.combine(old, datetime.min.time()))
    r = rb.build(s, "dead_stock", _p(idle_days=60))
    assert _row(r, c.sku)[7] == 8.0


# ---------------- label templates ----------------
def test_template_save_load_delete(s):
    t = lt.LabelTemplate("Benim 40x25", "roll", 40, 25, show={"sku": True, "batch": True})
    lt.save(s, t)
    lt.set_current(s, t.name)
    got = lt.current(s)
    assert (got.name, got.w_mm, got.show["sku"], got.show["name"]) == ("Benim 40x25", 40, True, False)
    with pytest.raises(ValueError):
        lt.save(s, lt.LabelTemplate(lt.PRESETS[0].name))      # a built-in template name cannot be used
    lt.delete(s, t.name)
    assert lt.current(s).name == lt.PRESETS[0].name


def test_label_printer_settings_and_zpl(s, tmp_path):
    from wms.services import zpl
    roll = lt.PRESETS[2]                                            # 100×50 rulo
    assert roll.sheet == "roll" and roll.thermal and roll.dpi == 203
    assert not lt.PRESETS[0].thermal                               # A4 laser: grey text allowed
    item = {"kind": "item", "payload": "KNV-0001|261105-1432-01|10", "sku": "KNV-0001",
            "name": "Konveyör bandı 430x20 — çok uzun ürün adı denemesi", "batch": "261105-1432-01",
            "qty_text": "10 adet", "maker": "Örnek Marka ORN-15"}
    z = zpl.render(roll, [item, item])
    assert z.count("^XA") == 2 and "^CI28" in z and "^PW799" in z and "^LL400" in z   # 100×50 mm @ 8 nokta/mm
    assert "^BQN,2," in z and "MA,KNV-0001|261105-1432-01|10" in z and "Konveyör" in z
    # 180°: the printer prints upside down; 90°: page width / height swap, warning for ZPL
    r = lt.LabelTemplate(**{**roll.to_json(), "name": "Yan", "rotate": 90, "method": "zpl"})
    assert r.page_mm == (50, 100) and any("90°" in p for p in r.problems())
    assert "^POI" in zpl.render(lt.LabelTemplate(**{**roll.to_json(), "name": "Ters", "rotate": 180}), [item])
    # QR module warning on a small label
    tiny = lt.LabelTemplate(**{**lt.PRESETS[4].to_json(), "name": "Mini", "w_mm": 20, "h_mm": 12, "qr_pct": 40})
    assert any("QR kareleri" in p for p in tiny.problems())
    assert not any("QR kareleri" in p for p in lt.PRESETS[4].problems())   # 50×30 built-in template: 0.5 mm, fine
    # save / load: new fields are kept; in an old record (no field) roll → thermal on
    lt.save(s, lt.LabelTemplate(**{**roll.to_json(), "name": "Zebra", "dpi": 300, "offset_x_mm": 1.5, "method": "zpl",
                                   "printer": "ZDesigner"}))
    z2 = lt.get(s, "Zebra")
    assert (z2.dpi, z2.offset_x_mm, z2.method, z2.printer) == (300, 1.5, "zpl", "ZDesigner")
    old = {k: v for k, v in roll.to_json().items() if k not in ("dpi", "thermal", "rotate", "method", "printer")}
    assert lt.LabelTemplate(**{**old, "name": "Eski"}).thermal is True


def test_qr_snaps_to_printer_dots():
    from PyQt6.QtGui import QImage, QPainter
    from wms.ui import label_render as lr
    img = QImage(400, 400, QImage.Format.Format_RGB32)
    p = QPainter(img)
    side = lr.draw_qr(p, 10.3, 10.7, 333.3, "KNV-0001|261105-1432-01|10")
    p.end()
    n = len(lr._qr_matrix("KNV-0001|261105-1432-01|10")) + 8
    assert side == int(333.3 / n) * n                             # module = whole number of dots


def test_qr_content_and_barcode_dimensions_are_independent(s):
    from wms.services import label_content as lc, zpl

    data = lc.SAMPLE
    template = lt.from_design({**lt.PRESETS[2].to_json(), "name": "Custom QR", "qr_mode": "custom",
                               "qr_text": "https://example.com/ç?a=^~", "barcode_w_mm": 38, "barcode_h_mm": 4})
    lt.save(s, template)
    saved = lt.get(s, template.name)
    assert lc.label_qr(saved, data) == template.qr_text and lc.label_qr(saved, lc.SAMPLES["location"]) == "L|ANA:A1-1"
    assert lc.label_qr(lt.LabelTemplate("IFS", qr_mode="ifs"), data) == data["ifs"]
    assert labels.parse_scan(lc.label_qr(lt.LabelTemplate("Lot", qr_mode="lot"), data)) == ("lot", data["batch"])
    assert lc.label_qr(lt.LabelTemplate("Lot", qr_mode="lot"), lc.SAMPLES["product"]) == lc.SAMPLES["product"]["payload"]
    width, height = 100 * 8, 50 * 8
    modules = sum(lc.code128(data["batch"])) + 20
    layout = lc.card_layout(width, height, 8, modules, 2, True, saved)
    assert layout["bc"][2] <= 38 * 8 and layout["bc"][3] == 4 * 8
    output = zpl.label_zpl(saved, data)
    assert "^GFA," in output and "^BCN,32,N,N,N,A^FD" + data["batch"] in output
    with pytest.raises(ValueError):
        lt.from_design({**saved.to_json(), "qr_text": "Ö" * 81})


def test_logo_is_saved_with_the_template_and_drawn_above_the_codes(s, tmp_path):
    from io import BytesIO

    from PIL import Image
    from PyQt6.QtGui import QColor

    from wms.services import label_content as lc, zpl
    from wms.ui import label_render as lr

    data = BytesIO()
    Image.new("RGB", (600, 300), "#990033").save(data, format="PNG")
    template = lt.from_design({**lt.PRESETS[0].to_json(), "name": "Logo template",
                               "logo_png": lt.make_logo(data.getvalue()), "logo_position": "right", "logo_w_mm": 24})
    lt.save(s, template)
    saved = lt.get(s, template.name)
    assert lt.logo_image(saved.logo_png).size == lt.LOGO_MAX_PIXELS
    image, x, y, band = lc.label_logo(saved, 525, 285, 5)
    assert x > 525 / 2 and y + image.height < band
    preview = lr.preview(saved, lc.SAMPLE, 5)
    assert preview.pixelColor(round(x + image.width / 2), round(y + image.height / 2)) == QColor("#990033")
    path = tmp_path / "logo.pdf"
    lr.save_pdf(str(path), saved, [lc.SAMPLE])
    assert path.read_bytes().startswith(b"%PDF-")
    output = zpl.label_zpl(saved, lc.SAMPLE)
    assert "^GFA," in output and "^BQN" in output and "^FD" + lc.SAMPLE["batch"] in output
    assert "^GFA," not in zpl.label_zpl(saved, {"kind": "test", "title": "Test", "payload": "TEST"})
    with pytest.raises(ValueError):
        lt.from_design({**saved.to_json(), "logo_png": "bad image"})


def test_template_problems():
    assert lt.PRESETS[0].problems() == [] and lt.PRESETS[1].problems() == []
    bad = lt.LabelTemplate("x", "A4", 105, 57, cols=3, rows=6)
    assert len(bad.problems()) == 2                            # fits neither beside nor below


# ---------------- okuyucu ----------------
def test_scanner_layout_mismatch_is_corrected():
    # scanner on US layout + Windows Turkish-Q: | → ;  : → S-cedilla  - → *  . → c-cedilla
    assert labels.parse_scan("KNV*0002;261104*01;2ç5") == ("item", {"sku": "KNV-0002", "maker": None,
                                                                     "batch": "261104-01", "qty": 2.5})
    assert labels.parse_scan("L;ANAŞA1*1") == ("location", "ANA:A1-1")
    assert labels.normalize_scan("KNV-0002|B|1") == "KNV-0002|B|1"   # correctly received content stays as is
    # new format: & → /  / → .  . → c-cedilla  , → o-umlaut  I → dotted I  + → _
    us_on_trq = str.maketrans({"&": "/", "/": ".", ".": "ç", ",": "ö", "-": "*", "I": "İ", "+": "_"})
    good = labels.item_payload("KNV-0002", "261104-0101-01", 2.5, maker="HTD 5M/I+640")
    assert good == "KNV-0002&HTD 5M/I+640&261104-0101-01&2.5"
    assert labels.normalize_scan(good.translate(us_on_trq)) == good
    assert labels.parse_scan(good.translate(us_on_trq))[1]["maker"] == "HTD 5M/I+640"
    assert labels.normalize_scan("AB/CD-12") == "AB/CD-12"   # a real maker barcode containing '/' is not converted
    assert labels.normalize_scan(good) == good


# ---------------- backup ----------------
def test_auto_backup_once_a_day_and_file_not_locked(engine, tmp_path, monkeypatch):
    import wms.db as dbmod
    monkeypatch.setattr(dbmod, "DATA_DIR", tmp_path / "veri")
    first = dbmod.auto_backup(engine)
    assert first is not None and first.exists()
    assert dbmod.auto_backup(engine) is None                   # not taken twice on the same day
    first.unlink()                                             # if the handle had stayed open it could not be deleted on Windows


def test_label_jobs_record_and_reprint(tmp_path):
    import zipfile
    from wms.db import init_db, make_engine, session_scope
    from wms.services import label_jobs, support
    eng = make_engine(f"sqlite:///{tmp_path / 'l.db'}")
    init_db(eng)
    items = [{"kind": "item", "payload": "KNV-1|261104-01|5", "sku": "KNV-1", "name": "Bant", "batch": "261104-01",
              "qty_text": "5 adet", "maker": "X"}] * 3 + \
            [{"kind": "item", "payload": "KNV-2", "sku": "KNV-2", "name": "B", "batch": None, "qty_text": "", "maker": ""},
             {"kind": "item", "payload": "KNV-3||2", "sku": "KNV-3", "name": "C", "batch": "", "qty_text": "2", "maker": ""},
             {"kind": "location", "payload": "L|ANA:A1-1", "title": "ANA:A1-1"}]
    with session_scope(eng) as s:
        label_jobs.record(s, "ali", "A4 · 3×8", "PDF", items)
    with session_scope(eng) as s:
        jobs = label_jobs.recent(s)
        assert len(jobs) == 1 and jobs[0]["count"] == 6 and jobs[0]["output_text"] == "PDF"
        assert jobs[0]["summary"].startswith("KNV-1 · 261104-01 ×3") and "ANA:A1-1" in jobs[0]["summary"]
        assert label_jobs.recent(s, text="ANA:A1")[0]["id"] == jobs[0]["id"] and not label_jobs.recent(s, text="yok")
        name, back = label_jobs.job_items(s, jobs[0]["id"])
    assert name == "A4 · 3×8" and len(back) == 6
    assert back[3]["batch"] is None and back[4]["batch"] == ""           # product without lot ≠ unlotted stock
    assert back[0]["payload"] == items[0]["payload"]

    info = dict(support.system_info(eng))
    assert info["Sağlık kontrolü"] == "sorun yok" and "1 etiket baskısı" in info["Kayıtlar"]
    z = support.make_bundle(eng, tmp_path, include_db=True)
    with zipfile.ZipFile(z) as f:
        names = f.namelist()
        assert "system_info.txt" in names and "label_templates.json" in names and "database/warehouse.db" in names
        f.extract("database/warehouse.db", tmp_path / "x")
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(tmp_path / "x" / "database" / "warehouse.db")) as c:
        assert all(r[0] == "" for r in c.execute("SELECT password_hash FROM app_user"))
    eng.dispose()
