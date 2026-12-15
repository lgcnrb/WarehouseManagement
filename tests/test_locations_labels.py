# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Changing / deleting a shelf never touches the ledger; what each kind of label shows is chosen; the product form's
property list keeps its values."""
import pytest
from sqlalchemy import select
from sqlalchemy.exc import DatabaseError

from wms import authz, seal
from wms.db import init_db, make_engine, session_scope
from wms.models import Location, Product
from wms.services import catalog, counting, label_content as lc, label_templates as lt, stock, web_pages, zpl

A, B, K = "ANA:A1-1", "ANA:A1-2", "KUCUK:STOK"


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'l.db'}")
    init_db(e)
    with session_scope(e) as s:
        for a in (A, B, K):
            stock.add_location(s, a)
        cat = catalog.save_category(s, None, "Kayış", catalog.parse_fields("Uzunluk|sayı|mm"), "KYS")
        p = catalog.save_product(s, None, {"name": "Örnek kayış", "category_id": cat.id, "specs": {"uzunluk": 480}})
        stock.set_product_addresses(s, p.id, [A])
        lot = stock.receive(s, p.id, 5).batch
        stock.putaway(s, p.id, 5, "ANA:GIRIS", A, batch=lot)
    yield e
    e.dispose()


def _pid(s):
    return s.scalar(select(Product.id))


def _sound(e):
    with session_scope(e) as s:
        assert stock.verify_balances(s) == [] and seal.verify(s)["ok"]


def test_renamed_shelf_keeps_stock_products_and_history(eng):
    with session_scope(eng) as s:
        pid, lid = _pid(s), stock.get_location(s, A).id
        assert stock.rename_location(s, A, " c3-2 ", "yon") == "ANA:C3-2"
        assert stock.get_location(s, "ANA:C3-2").id == lid and stock.product_addresses(s, pid) == ["ANA:C3-2"]
        assert stock.location_usage(s, "ANA:C3-2")["products"][0]["qty"] == 5
        for code, text in (("A1-2", "zaten kayıtlı"), ("KUCUK:A9", "başka depoya"), ("a b/c", "yalnız harf"), ("", "yalnız harf")):
            with pytest.raises(stock.StockError, match=text):
                stock.rename_location(s, "ANA:C3-2", code)
        with pytest.raises(stock.StockError, match="sistem adresidir"):
            stock.rename_location(s, "ANA:GIRIS", "X1")
        with pytest.raises(stock.StockError, match="bulunamadı"):                # the old code opens nothing
            stock.get_location(s, A)
        moved = stock.relocate(s, pid, 5, "ANA:C3-2", K, user="yon") if stock.set_product_addresses(s, pid, ["ANA:C3-2", K]) else None
        stock.cancel_operation(s, (moved[0] if isinstance(moved, list) else moved).id, "yon", any_user=True)     # undo works
        assert stock.location_usage(s, "ANA:C3-2")["stock"] == 1
    _sound(eng)


def test_shelf_in_use_cannot_be_deleted(eng):
    with session_scope(eng) as s:
        pid = _pid(s)
        with pytest.raises(stock.StockError, match="stok var"):
            stock.delete_location(s, A)
        with pytest.raises(stock.StockError, match="stoğu var"):                 # nor taken from the product
            stock.assign_product(s, A, pid, False)
        assert stock.assign_product(s, B, pid, True) == [A, B]
        with pytest.raises(stock.StockError, match="1 ürüne tanımlı"):
            stock.delete_location(s, B)
        stock.relocate(s, pid, 5, A, B, user="yon")
        stock.assign_product(s, A, pid, False)
        cid = counting.open_counts(s, [B], "yon")[0]
        with pytest.raises(stock.StockError, match="açık sayımı"):
            stock.rename_location(s, B, "Z9")
        counting.cancel(s, cid, "yon")
        assert stock.delete_location(s, A) == "inactive"
        with pytest.raises(stock.StockError, match="sistem adresidir"):
            stock.delete_location(s, K)
        with pytest.raises(stock.StockError, match="sistem adresidir"):
            stock.delete_location(s, "ANA:GIRIS")
    _sound(eng)


def test_shelf_out_of_use_takes_no_movement_and_can_be_used_again(eng):
    with session_scope(eng) as s:
        pid = _pid(s)
        stock.assign_product(s, B, pid, True)
        m = stock.relocate(s, pid, 5, A, B, user="yon")
        mid = (m[0] if isinstance(m, list) else m).id
        stock.assign_product(s, A, pid, False)
        lid = stock.get_location(s, A).id
        assert stock.delete_location(s, A) == "inactive"
        assert A not in [x["full"] for x in stock.list_locations(s)] and A not in stock.free_shelves(s, "ANA")
        for call in (lambda: stock.get_location(s, A), lambda: stock.set_product_addresses(s, pid, [A, B]),
                     lambda: stock.cancel_operation(s, mid, "yon", any_user=True)):        # undo would put stock there
            with pytest.raises(stock.StockError, match="kullanımdan kaldırılmış"):
                call()
    with pytest.raises(DatabaseError, match="kullanımdan kaldırılmış"), eng.begin() as c:     # the database refuses it too
        c.exec_driver_sql("INSERT INTO movement (ts, type, product_id, qty, to_loc_id, batch, op_id, ref, user, note, receiver,"
                          " work_order, order_no, seal) VALUES (CURRENT_TIMESTAMP, 'REVERSE', 1, 1, ?, '', '', '', '', '', '',"
                          " '', '', '')", (lid,))
    with pytest.raises(DatabaseError, match="Stoğu olan adres"), eng.begin() as c:
        c.exec_driver_sql("UPDATE location SET active = 0 WHERE code = 'A1-2'")
    _sound(eng)
    with session_scope(eng) as s:
        assert stock.add_location(s, A).id == lid                                # the same shelf with its history
        stock.cancel_operation(s, mid, "yon", any_user=True)
        assert stock.location_usage(s, A)["stock"] == 1
        stock.relocate(s, _pid(s), 5, A, B, user="yon")
        stock.assign_product(s, A, _pid(s), False)
        stock.delete_location(s, A)
        assert stock.generate_locations(s, "ANA", ["A"], 1, 2) == 1 and stock.get_location(s, A).id == lid
        assert len(s.scalars(select(Location).where(Location.code == "A1-1")).all()) == 1
    _sound(eng)


def test_web_addresses_use_the_same_rules(eng):
    admin, operator = {"username": "yon", "role": "ADMIN"}, {"username": "op", "role": "OPERATOR"}
    with session_scope(eng) as s:
        pid = _pid(s)
        assert web_pages.call(s, admin, "location_usage", "r", {"full": A})["stock"] == 1
        assert web_pages.call(s, admin, "location_rename", "w", {"full": B, "code": "B7"})["full"] == "ANA:B7"
        web_pages.call(s, admin, "location_product", "w", {"full": "ANA:B7", "id": pid, "on": True})
        web_pages.call(s, admin, "location_product", "w", {"full": "ANA:B7", "id": pid, "on": False})
        assert "silindi" in web_pages.call(s, admin, "location_delete", "w", {"full": "ANA:B7"})["text"]
        with pytest.raises(stock.StockError, match="stok var"):
            web_pages.call(s, admin, "location_delete", "w", {"full": A})
        for name in ("location_rename", "location_delete", "location_product"):
            with pytest.raises(web_pages.PageError):
                web_pages.call(s, operator, name, "w", {"full": A, "code": "X1", "id": pid, "on": True})
        with authz.acting("OPERATOR", "op"):
            for fn in (lambda: stock.rename_location(s, A, "X1"), lambda: stock.delete_location(s, K),
                       lambda: stock.assign_product(s, A, pid, True)):
                with pytest.raises(stock.StockError, match="Yetkiniz yok"):
                    fn()


# ---------------------------------------------------------------- labels
def _texts(t, d):
    return [x[0] for x in lc.label_lines(t, d)]


def test_default_product_label_is_a_card_and_the_location_label_only_qr_and_address(eng):
    with session_scope(eng) as s:
        for t in lt.load(s):
            d = lc.SAMPLES["product"]
            card, z = lc.card_fields(t, d), zpl.label_zpl(t, d)
            assert card["sku"] == d["ifs"] and card["cols"] == [("MİKTAR", "20 adet")]        # no lot, no expiry
            assert bool(card["name"]) == t.show["name"] and bool(card["maker"]) == t.show["maker"]
            assert lc.label_barcode(t, d) == "" and "IFS" in z and "^BQN" in z and "^BCN" not in z
            assert "ANA:A1-3" not in str(card)                                       # added fields are off at first
            d = lc.SAMPLES["location"]
            z = zpl.label_zpl(t, d)
            assert _texts(t, d) == ["ANA:A1-1"] and lc.label_barcode(t, d) == ""     # no product on the shelf label
            assert "^BQN" in z and "^BCN" not in z and d["payload"] in z and "KNV-0002" not in z
            assert lc.label_barcode(t, lc.SAMPLE) == "26110401010001"                 # a lot label keeps its code


@pytest.mark.parametrize("custom", [False, True])
def test_content_is_chosen_per_kind_and_kept_with_the_template(eng, custom):
    with session_scope(eng) as s:
        name = lt.PRESETS[0].name
        if custom:
            t = lt.get(s, name)
            t.name = name = "Benim"
            lt.save(s, t)
        lt.set_content(s, name, "product", ["barcode", "sku", "name", "bogus"], "  Depo   1 ")
        lt.set_content(s, name, "location", ["address", "products"])
        lt.set_content(s, name, "lot", [])
    with session_scope(eng) as s:
        t = lt.get(s, name)
        card = lc.card_fields(t, lc.SAMPLES["product"])
        assert (card["sku"], card["name"], card["maker"], card["cols"]) == (
            lc.SAMPLE["ifs"], "Konveyör bandı 480x15", "Depo 1", [])
        assert lc.label_barcode(t, lc.SAMPLES["product"]) == ""
        assert _texts(t, lc.SAMPLES["location"])[1].startswith("KNV-0002")
        card = lc.card_fields(t, lc.SAMPLE)
        assert not any(card[k] for k in ("sku", "name", "maker", "cols", "date"))
        assert lc.label_barcode(t, lc.SAMPLE) == lc.SAMPLE["batch"]
        assert "KNV-0002&" in zpl.label_zpl(t, lc.SAMPLE)                             # the QR is always there
        assert lt.get(s, lt.PRESETS[1].name).fields("product") == {"sku", "name", "qty", "barcode"}      # others unchanged
        assert lt.PRESETS[0].content == {}                                           # the built-in list itself is not changed
        lt.set_content(s, name, "product", None)
        assert lt.get(s, name).fields("product") == {"company", "sku", "name", "qty", "maker", "barcode"}
        for bad in (("yok", "product"), (name, "yok")):
            with pytest.raises(ValueError):
                lt.set_content(s, *bad, ["name"])


def test_label_data_is_filled_from_the_product_and_the_shelf(eng):
    with session_scope(eng) as s:
        p = s.get(Product, _pid(s))
        item, loc = lc.enrich(s, [web_pages.label_data({"kind": "product", "sku": p.sku, "name": p.name, "unit": "adet"}),
                                  web_pages.label_data({"kind": "location", "full": A})])
        assert (item["category"], item["specs"], item["shelf"]) == ("Kayış", "Uzunluk: 480 mm", A)
        assert loc["products"] == f"{p.sku} Örnek kayış" and loc["warehouse"] == "Ana depo"
        assert lc.enrich(s, [{"kind": "location", "payload": "L|ANA:YOK", "title": "ANA:YOK"}])[0]["products"] == ""
        user = {"username": "op", "role": "OPERATOR"}
        r = web_pages.call(s, user, "label_content", "w", {"name": lt.PRESETS[0].name, "kind": "location",
                                                           "fields": ["address", "warehouse"], "text": ""})
        assert r["fields"] == ["address", "warehouse"]
        with pytest.raises(web_pages.PageError):
            web_pages.call(s, user, "label_content", "w", {"name": "yok", "kind": "location", "fields": []})


def test_equipment_labels_use_the_chosen_content(eng, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.models import Equipment
    from wms.services import label_jobs
    from wms.ui.base import Context
    from wms.ui.pages.equipment import EquipmentPage
    from wms.ui.pages.labels import LabelsPage
    with session_scope(eng) as s:
        s.add_all([Equipment(code="EKP-0001", name="Dijital kumpas"), Equipment(code="EKP-0002", name="Eski", status="HURDA")])
    user = {"username": "op", "role": "OPERATOR"}
    with session_scope(eng) as s:
        items = web_pages.call(s, user, "label_items", "r", {"mode": "equipment", "q": "ekp"})
        assert [x["title"] for x in items] == ["EKP-0001"]                               # scrapped ones are not offered
        web_pages.call(s, user, "label_content", "w", {"name": lt.current(s).name, "kind": "equipment",
                                                       "fields": ["name"], "text": "Atölye"})
        t, rows, _skip = web_pages.label_output(s, {"items": items})
        assert rows[0]["payload"] == "EKP-0001" and _texts(t, rows[0]) == ["Dijital kumpas", "Atölye"]
        assert lc.label_barcode(t, rows[0]) == "" and label_jobs.summarize(rows) == "EKP-0001"
    ctx = Context(eng, {"username": "yon", "role": "ADMIN"})
    page = LabelsPage(ctx)
    page.mode.set_current("equipment")
    assert [k for k, cb in page.content_checks.items() if cb.isChecked()] == ["name"]
    assert len(page.items) == 1 and page._data(page.items[0]) == rows[0]
    printed = []
    monkeypatch.setattr("wms.ui.label_render.print_labels", lambda parent, t, data: printed.append((t, data)))
    eq = EquipmentPage(ctx)
    monkeypatch.setattr(eq, "_selected", lambda: {"code": "EKP-0001", "name": "Dijital kumpas"})
    eq.print_label()
    t, data = printed[0]
    assert t.w_mm < 100 and _texts(t, data[0]) == ["Dijital kumpas", "Atölye"]           # A4: small labels, the same content


def test_a_product_without_a_model_shows_one_code():
    p = {"sku": "KNV-0001", "code": "KNV-0001", "brand": "", "name": "Örnek"}
    assert catalog.product_line(p) == "KNV-0001 — Örnek"
    assert catalog.product_line({**p, "code": "X-1", "brand": "Örnek Marka"}) == "KNV-0001 · Örnek Marka X-1 — Örnek"


def test_every_label_fits_and_its_qr_is_large_enough():
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.ui import label_render as lr
    long = {**lc.SAMPLES["product"], "name": "Çok uzun bir ürün adı: paslanmaz çelik gövdeli fotoelektrik sensör 24 V DC PNP"}
    for t in lt.PRESETS:
        for kind, d in (*lc.SAMPLES.items(), ("product", long), ("product", {**long, "name": "X" * 120})):
            full = lt.replace(t, content={kind: {"fields": list(lt.CONTENT[kind]), "text": "Ek yazı"}})
            for x in (t, full, lt.replace(t, content={kind: {"fields": [], "text": ""}})):
                img = lr.preview(x, d, 8)
                assert not img.isNull() and zpl.label_zpl(x, d).endswith("^XZ")
        dpm = t.dpi / 25.4
        W, H = t.w_mm * dpm, t.h_mm * dpm
        L = lc.simple_layout(t, W, H, dpm, False)
        modules = len(lc.qr_matrix(lc.SAMPLES["location"]["payload"]))
        assert L["qr"] / dpm / modules >= 0.33 and L["qr"] + 2 * L["pad"] <= H + 1     # mm per QR square


def test_labels_page_changes_the_content_of_the_chosen_kind(eng):
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.ui.base import Context
    from wms.ui.pages.labels import LabelsPage
    page = LabelsPage(Context(eng, {"username": "yon", "role": "ADMIN"}))
    page.refresh()
    default = {"company", "sku", "name", "qty", "maker", "barcode"}
    assert {k for k, cb in page.content_checks.items() if cb.isChecked()} == default - {"barcode"}
    page.content_checks["sku"].click()
    page.mode.set_current("location")
    assert [k for k, cb in page.content_checks.items() if cb.isChecked()] == ["address"]
    page.f_text.setText("Raf")
    page.f_text.editingFinished.emit()
    with session_scope(eng) as s:
        t = lt.current(s)
        assert t.fields("product") == default - {"sku"} and t.text_of("location") == "Raf" and t.fields("location") == {"address"}
    page.mode.set_current("product")
    page.content_reset.click()
    assert page.template.fields("product") == default and page.content_checks["sku"].isChecked()


# ---------------------------------------------------------------- product form: properties
def test_property_list_keeps_values_and_extends_the_category(eng):
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.ui.base import Context
    from wms.ui.spec_editor import SpecEditor
    ctx = Context(eng, {"username": "yon", "role": "ADMIN"})
    with session_scope(eng) as s:
        other = catalog.save_category(s, None, "Rulman", catalog.parse_fields("İç çap|sayı|mm"), "RLM").id
        cats = catalog.list_categories(s)
    belt = next(c["id"] for c in cats if c["name"] == "Kayış")
    ed = SpecEditor(ctx, cats)
    ed.load({"uzunluk": 480, "Gerilim": "24 V", "eski not": "x y"})
    ed.set_category(belt)
    assert ed.value() == {"uzunluk": 480, "Gerilim": "24 V", "eski not": "x y"}       # nothing lost, nothing changed
    ed.rows["uzunluk"][0].setText("500,5")
    ed.set_category(other)                                                            # typed values survive the change
    assert ed.value()["uzunluk"] == 500.5
    ed.set_category(belt)
    assert ed.rows["uzunluk"][0].text() == "500,5"
    ed.add_to_category("  Diş   sayısı ", True, "")
    ed.rows[catalog.slug("Diş sayısı")][0].setText("96")
    assert ed.value()[catalog.slug("Diş sayısı")] == 96
    for name in ("UZUNLUK", "", "a|b"):
        with pytest.raises(catalog.CatalogError):
            ed.add_to_category(name, False)
    ed.remove_property("Gerilim")
    assert "Gerilim" not in ed.value()
    ed.values["uzunluk"] = "uzun"
    ed.rows.pop("uzunluk")
    with pytest.raises(ValueError, match="Uzunluk"):
        ed.value()


def test_save_and_new_keeps_brand_category_and_unit(eng, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog
    with session_scope(eng) as s:
        catalog._pl.add(s, "brand", "Örnek Marka")
        cid = catalog.list_categories(s)[0]["id"]
    ctx = Context(eng, {"username": "muh", "role": "ENGINEER", "full_name": "M"})
    dlg = ProductDialog(ctx, None, prefill={"brand": "Örnek Marka", "category_id": cid, "unit": "metre"}, many=True)
    assert (dlg.brand.value(), dlg.category.currentData(), dlg.unit.currentText()) == ("Örnek Marka", cid, "metre")
    assert dlg.tabs.currentWidget() is dlg.basic_page
    assert "uzunluk" in dlg.specs.rows                                                # its properties are there at once
    dlg.name.setText("İkinci kayış")
    dlg.ifs.setText("1-02-03-00000-00008")
    dlg.save(again=True)
    assert dlg.again and dlg.next_prefill() == {"brand": "Örnek Marka", "category_id": cid, "unit": "metre"}
    with session_scope(eng) as s:
        p = s.get(Product, dlg.saved_id)
        assert (p.sku, p.ifs, p.ifs_request, p.ifs_request_by) == ("KYS-0002", "", "1-02-03-00000-00008", "muh")
    edit = ProductDialog(ctx, dlg.saved_id)
    edit.name.setText("Yeni ad")
    edit.save()
    admin = ProductDialog(Context(eng, {"username": "yon", "role": "ADMIN"}), dlg.saved_id)
    admin.save()                                                                      # an untouched field decides nothing
    with session_scope(eng) as s:
        assert s.get(Product, dlg.saved_id).ifs_request == "1-02-03-00000-00008"
