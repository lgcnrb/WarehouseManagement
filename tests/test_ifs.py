# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""IFS code: optional, approved by the administrator, only for the administrator and the order list;
everyone works with the system's stock code (KNV-0001). All codes here are invented."""
import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from wms import authz
from wms.db import _ifs_separate, init_db, make_engine, session_scope
from wms.models import Product, ProductBarcode
from wms.services import catalog, importer, labels, stock

IFS, IFS2 = "1-02-03-00000-00001", "1-02-03-00000-00002"


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'i.db'}")
    init_db(e)
    yield e
    e.dispose()


def _new(s, name="Örnek", **kw):
    return catalog.save_product(s, None, {"name": name, **kw})


def test_name_is_enough_and_the_system_gives_the_code(eng):
    with session_scope(eng) as s:
        cat = catalog.save_category(s, None, "Konveyör bandı", [], "KNV")
        p = _new(s, category_id=cat.id)
        assert (p.sku, p.code, catalog.model_of(p), p.brand, p.ifs) == ("KNV-0001", "KNV-0001", "", "", "")
        assert _new(s, category_id=cat.id).sku == "KNV-0002"                        # two products without a model
        catalog.save_product(s, p.id, {**catalog.product_dict(p), "code": "M-1"})   # the model is learned later
        assert (p.sku, catalog.model_of(p)) == ("KNV-0001", "M-1")
        with pytest.raises(catalog.CatalogError, match="değiştirilemez"):
            catalog.save_product(s, p.id, {**catalog.product_dict(p), "sku": "KNV-0009"})
        with pytest.raises(catalog.CatalogError, match="adını"):
            _new(s, name=" ")


def test_administrator_saves_at_once_others_wait_for_approval(eng):
    with session_scope(eng) as s:
        with authz.acting("ADMIN", "yon"):
            a = _new(s, "A", ifs=IFS)
        assert (a.ifs, a.ifs_request) == (IFS, "")
        with authz.acting("ENGINEER", "muh"):
            b = _new(s, "B", ifs=IFS2)
            assert (b.ifs, b.ifs_request, b.ifs_request_by) == ("", IFS2, "muh")
            for code in (IFS, "ABC&1", "1-02"):                                    # taken / wrong
                with pytest.raises(catalog.CatalogError):
                    catalog._enter_ifs(s, b, code)
            with pytest.raises(catalog.CatalogError, match="yöneticiye sorun"):    # never tells whose code it is
                catalog._enter_ifs(s, b, IFS)
            catalog.save_product(s, a.id, {**catalog.product_dict(a), "ifs": ""})  # an engineer cannot remove it …
            catalog.save_product(s, a.id, {**catalog.product_dict(a), "name": "Yeni"})
            assert a.ifs == IFS
            for call in (lambda: catalog.pending_ifs(s), lambda: catalog.decide_ifs(s, b.id, IFS2, True)):
                with pytest.raises(catalog.CatalogError, match="Yetkiniz yok"):
                    call()
        with authz.acting("ADMIN", "yon"):
            assert [(r["id"], r["request"], r["by"]) for r in catalog.pending_ifs(s)] == [(b.id, IFS2, "muh")]
            with pytest.raises(catalog.CatalogError, match="değişti"):             # not the code that was on the screen
                catalog.decide_ifs(s, b.id, "1-02-03-00000-00009", True)
            catalog.decide_ifs(s, b.id, IFS2, True)
            assert (b.ifs, b.ifs_request, catalog.pending_ifs(s)) == (IFS2, "", [])
            with pytest.raises(catalog.CatalogError, match=a.sku):
                catalog.save_product(s, b.id, {**catalog.product_dict(b), "ifs": IFS})


def test_rejected_and_conflicting_requests_change_nothing(eng):
    with session_scope(eng) as s:
        with authz.acting("ENGINEER", "muh"):
            p, q = _new(s, "P", ifs=IFS), _new(s, "Q", ifs=IFS2)
        with authz.acting("ADMIN", "yon"):
            catalog.decide_ifs(s, p.id, IFS, False)
            assert (p.ifs, p.ifs_request) == ("", "")
            catalog.save_product(s, p.id, {**catalog.product_dict(p), "ifs": IFS2})      # given to P meanwhile
            with pytest.raises(catalog.CatalogError, match="başka üründe"):
                catalog.decide_ifs(s, q.id, IFS2, True)
        assert (p.ifs, q.ifs, q.ifs_request) == (IFS2, "", IFS2)


def test_only_the_administrator_sees_the_code(eng):
    from wms.services import product_sheet, web_pages, web_views
    with session_scope(eng) as s:
        p = _new(s, "Gizli", ifs=IFS)
        pid = p.id
    users = {r: {"username": r.lower(), "role": r} for r in ("ADMIN", "ENGINEER", "OPERATOR", "VIEWER")}
    for role, user in users.items():
        with authz.acting(role, user["username"]), session_scope(eng) as s:
            form = web_pages.call(s, user, "product_form", "r", {"id": pid})
            assert (IFS in str(form)) == (role == "ADMIN")
            everything = [catalog.list_products(s), product_sheet.sheet(s, pid), web_views.products(s),
                          stock.search_stock(s, "", "", None), web_pages.export_file(s, "products", {}, user)]
            assert IFS not in str(everything)
            assert catalog.list_products(s, IFS) == [] and catalog.by_code(s, IFS) is None     # cannot be looked up
            if role != "ADMIN":
                for name, mode in (("ifs_pending", "r"), ("ifs_decide", "w")):
                    with pytest.raises(web_pages.PageError):
                        web_pages.call(s, user, name, mode, {"id": pid, "code": IFS, "approve": True})


def test_old_database_gets_its_own_codes_and_old_labels_still_work(eng):
    with session_scope(eng) as s:
        cat = catalog.save_category(s, None, "Konveyör bandı", [], "KNV")
        stock.add_location(s, "ANA:A1-1")
        ids = [_new(s, f"Ürün {n}", category_id=cat.id, code=f"M-{n}").id for n in range(4)]
        stock.set_product_addresses(s, ids[0], ["ANA:A1-1"])
        lot = stock.receive(s, ids[0], 5).batch
        stock.putaway(s, ids[0], 5, "ANA:GIRIS", "ANA:A1-1", batch=lot)
    with eng.begin() as c:                              # as it was before schema 28: the IFS code was the stock code
        c.exec_driver_sql("UPDATE product SET sku = ? WHERE id = ?", (IFS, ids[0]))
        c.exec_driver_sql("INSERT INTO product_barcode (code, product_id, created_at) VALUES ('KNV-0007', ?, CURRENT_TIMESTAMP)", (ids[0],))
        c.exec_driver_sql("UPDATE product SET sku = ? WHERE id = ?", (IFS2, ids[1]))
        c.exec_driver_sql("INSERT INTO product_barcode (code, product_id, created_at) VALUES ('8690000000017', ?, CURRENT_TIMESTAMP)", (ids[1],))
    for _ in range(2):                                  # running it again changes nothing
        _ifs_separate(eng)
        with session_scope(eng) as s:
            p = [s.get(Product, i) for i in ids]
            assert [(x.sku, x.ifs) for x in p] == [("KNV-0007", IFS), ("KNV-0008", IFS2), ("KNV-0003", ""), ("KNV-0004", "")]
            for x, code in ((p[0], IFS), (p[0], "KNV-0007"), (p[1], IFS2)):
                assert catalog.by_code(s, code).id == x.id
            assert catalog.resolve_product(s, f"{IFS}&M-0&{lot}&5").id == ids[0]
            assert catalog.current_sku(s, IFS) == "KNV-0007"
            assert catalog.barcodes_of(s, ids[0]) == [] and catalog.barcodes_of(s, ids[1]) == ["8690000000017"]
            assert stock.verify_balances(s) == [] and sum(stock.totals(s, ids[0]).values()) == 5
            from wms import seal
            assert seal.verify(s)["ok"]
    with session_scope(eng) as s:
        catalog.set_barcodes(s, ids[0], [])              # saving the product form keeps the old label codes
        assert catalog.by_code(s, IFS).id == ids[0]
        # an IFS code that moves to another product does not change what an old label opens
        x, y = s.get(Product, ids[0]), s.get(Product, ids[2])
        catalog.save_product(s, x.id, {**catalog.product_dict(x), "ifs": ""})
        catalog.save_product(s, y.id, {**catalog.product_dict(y), "ifs": IFS})
        assert (y.ifs, catalog.by_code(s, IFS).id) == (IFS, ids[0])


def test_a_code_on_an_old_label_is_never_given_to_a_new_product(eng):
    with session_scope(eng) as s:
        cat = catalog.save_category(s, None, "Konveyör bandı", [], "KNV")
        p = _new(s, category_id=cat.id)
        s.add(ProductBarcode(code="KNV-0005", product_id=p.id, legacy=True))
        s.flush()
        assert _new(s, "Yeni", category_id=cat.id).sku == "KNV-0006"
        with pytest.raises(catalog.CatalogError, match="kullanılıyor"):
            _new(s, "Başka", category_id=cat.id, sku="KNV-0005")


def test_labels_with_an_ifs_code_are_still_read():
    kind, val = labels.parse_scan(f"{IFS}&ORN-BURC&&3")
    assert kind == "item" and val["sku"] == IFS
    assert labels.parse_scan(IFS)[0] == "item" and not stock.is_lot_code(IFS)       # never taken for a lot code
    kind, val = labels.parse_scan(labels.item_payload("KNV-0001", "26110401010001", 5))     # a product without a model
    assert (val["sku"], val["maker"], val["batch"], val["qty"]) == ("KNV-0001", None, "26110401010001", 5)


def test_excel_from_the_purchasing_table_fills_ifs_codes(eng, tmp_path):
    with session_scope(eng) as s:
        _new(s, "Örnek film", brand="ÖRNEK MARKA", code="ORN-FILM-01")
    wb = Workbook()
    ws = wb.active
    ws.append(["NO", "IFS KODU", "MARKA", "TANIM", "MODEL", "Talep Miktarı", "BİRİM"])
    ws.append([1, IFS2, "ÖRNEK MARKA", "ÖRNEK FİLM", "ORN-FILM-01", 100, "ADET"])
    ws.append([2, "1-02-03-00000-00003", "ÖRNEK MARKA", "ÖRNEK KILAVUZ MİLİ", "ORN-MIL-01", 300, "ADET"])
    f = tmp_path / "talep.xlsx"
    wb.save(f)
    with session_scope(eng) as s:
        importer.import_excel(s, str(f))
    with session_scope(eng) as s:
        film = s.scalar(select(Product).where(Product.code == "ORN-FILM-01"))
        mil = s.scalar(select(Product).where(Product.code == "ORN-MIL-01"))
        assert film.ifs == IFS2 and not catalog.is_ifs(film.sku)                # existing product got its IFS code
        assert mil.ifs == "1-02-03-00000-00003" and mil.name == "ÖRNEK KILAVUZ MİLİ"
        assert "Talep Miktarı" not in (film.specs or {}) and not stock.totals(s, mil.id)   # request qty is not stock


def test_order_list_has_the_approved_ifs_code_only(eng, tmp_path):
    from wms.services.report_export import purchase_request
    with session_scope(eng) as s:
        for n, (code, ifs) in enumerate((("ORN-BURC-01", IFS), ("", ""))):
            addr = f"ANA:A1-{n + 1}"
            stock.add_location(s, addr)
            p = _new(s, f"Örnek burç {n}", brand="Örnek Marka", code=code, ifs=ifs)
            stock.set_product_addresses(s, p.id, [addr])
            lot = stock.receive(s, p.id, 2).batch
            stock.putaway(s, p.id, 2, "ANA:GIRIS", addr, batch=lot)
            stock.set_rule(s, p.id, "ANA", 5, 20)                               # 2 < 5 → critical, suggested 18
        with authz.acting("ENGINEER", "muh"):
            catalog._enter_ifs(s, p, IFS2)                                      # only a request: not on the order list
    with session_scope(eng) as s:
        path, n, missing = purchase_request(s, str(tmp_path / "t.xlsx"), "Ali", "ABC Fabrika")
    ws = load_workbook(path).active
    assert [c.value for c in ws[1]] == ["NO", "IFS KODU", "MARKA", "TANIM", "MODEL", "Talep Miktarı", "BİRİM"]
    rows = sorted([c.value or "" for c in r][1:] for r in ws.iter_rows(min_row=2))
    assert n == 2 and rows == [[IFS, "Örnek Marka", "ÖRNEK BURÇ 0", "ORN-BURC-01", 18, "ADET"],
                               ["ONAY BEKLİYOR", "Örnek Marka", "ÖRNEK BURÇ 1", "", 18, "ADET"]]      # never the code
    assert missing == 1 and IFS2 not in str(rows)
    with session_scope(eng) as s:
        importer.import_excel(s, path)                                          # read back: the text is not a code
    with session_scope(eng) as s:
        assert "ONAY" not in "".join(f"{p.ifs}{p.ifs_request}{p.sku}" for p in s.scalars(select(Product)))


def test_unapproved_codes_are_critical(eng):
    """Counts only (never a code): waiting codes, and products to order without an approved code."""
    from wms.services import data_quality, reports, web_views
    with session_scope(eng) as s:
        p = _new(s, "Örnek burç", brand="Örnek Marka", code="ORN-BURC-01", ifs="")
        stock.add_location(s, "ANA:A1-1")
        stock.set_product_addresses(s, p.id, ["ANA:A1-1"])
        stock.set_rule(s, p.id, "ANA", 5, 20)
        pid = p.id

        def alerts():
            return catalog.ifs_alerts(s, reports.critical_items(s, 1.2))

        def tasks(role):
            return {x["text"]: x for x in web_views.todo(s, role, reports.critical_items(s, 1.2)) if "IFS" in x["text"]}
        assert alerts() == {"pending": 0, "order": 1} and data_quality.product_issues(s, pid)[0] == "ifs"
        with authz.acting("ENGINEER", "muh"):
            catalog._enter_ifs(s, p, IFS)
        s.flush()
        assert alerts() == {"pending": 1, "order": 1}
        assert data_quality.product_issues(s, pid)[0] == "ifs_pending" and data_quality.SEVERITY["ifs_pending"] == "danger"
        admin, engineer = tasks("ADMIN"), tasks("ENGINEER")
        assert len(admin) == 2 and all(x["tone"] == "danger" and x["allowed"] for x in admin.values())
        assert [x["allowed"] for x in engineer.values()] == [False, True]        # only the administrator can approve
        assert not tasks("OPERATOR") and IFS not in str((admin, engineer))
        catalog.decide_ifs(s, pid, IFS, True)
        assert alerts() == {"pending": 0, "order": 0} and not tasks("ADMIN")
