"""Manufacturer expiry: entered at goods receipt, passed to the lot via FIFO at putaway, sub-lots take the root's,
shown in the expiry list. Label barcode: Code 128 (lot code), digit runs compressed with code C."""
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope
from wms.services import catalog, shelf_life, stock
from wms.services.label_content import _C128, barcode_text, code128


@pytest.fixture
def s(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'x.db'}")
    init_db(e)
    with session_scope(e) as sess:
        yield sess
    e.dispose()


def test_receipt_expiry_goes_to_lot_fifo(s):
    p = catalog.save_product(s, None, {"brand": "X", "code": "Y1", "name": "Yapıştırıcı"})
    stock.add_location(s, "ANA:A1-1")
    stock.set_product_addresses(s, p.id, ["ANA:A1-1"])
    a, b = date.today() + timedelta(days=200), date.today() + timedelta(days=400)
    stock.receive(s, p.id, 5, batch="", expiry=b, user="t")             # old-style unlotted; the later date arrived first
    stock.receive(s, p.id, 5, batch="", expiry=a, user="t")
    stock.receive(s, p.id, 2, batch="", user="t")                       # SKT'siz
    with pytest.raises(stock.StockError, match="Partisiz|parti"):
        stock.putaway(s, p.id, 12, "ANA:GIRIS", "ANA:A1-1", batch="", user="t")   # unlotted cannot be put away
    l1 = stock.assign_lot(s, p.id, "ANA:GIRIS", 3, user="t")            # a package code is assigned
    assert stock.lot_expiry(s, l1) == b                                 # FIFO: first receipt (b)
    l2 = stock.assign_lot(s, p.id, "ANA:GIRIS", 4, user="t")
    assert stock.lot_expiry(s, l2) == a                                 # remaining 2 of b + 2 from a → the soonest
    l3 = stock.assign_lot(s, p.id, "ANA:GIRIS", user="t")               # all of the remainder (5)
    assert stock.lot_expiry(s, l3) == a                                 # remaining 3 of a + 2 without expiry
    for lot, n in ((l1, 3), (l2, 4), (l3, 5)):
        with pytest.raises(stock.StockError, match="bütün"):
            stock.putaway(s, p.id, n - 1, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="t")   # a package is not split
        assert stock.putaway(s, p.id, n, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="t").batch == lot
    d = date.today() + timedelta(days=60)                               # new flow: lot + expiry at receipt
    l4 = stock.receive(s, p.id, 6, expiry=d, user="t").batch
    assert l4 and stock.lot_expiry(s, l4) == d
    stock.add_location(s, "ANA:A1-2")
    stock.set_product_addresses(s, p.id, ["ANA:A1-1", "ANA:A1-2"])
    with pytest.raises(stock.StockError, match="FIFO"):
        stock.relocate(s, p.id, 1, "ANA:A1-1", "ANA:A1-2", batch=l2, user="t")
    child = stock.relocate(s, p.id, 1, "ANA:A1-1", "ANA:A1-2", user="t").batch
    assert child != l1 and stock.lot_expiry(s, child) == b              # FIFO uses receipt order, not the earliest expiry
    exp = {r["batch"]: r["expiry"] for r in shelf_life.lots(s)}
    assert exp[l1] == b and exp[l2] == a and exp[child] == b            # a product without shelf life is listed too
    assert stock.verify_balances(s) == []


def test_interwarehouse_transfer_requires_oldest_shelf(s):
    from datetime import datetime

    p = catalog.save_product(s, None, {"brand": "X", "code": "FIFO"})
    addresses = ["ANA:A1-1", "ANA:A1-2", "KUCUK:K1-1"]
    for address in addresses:
        stock.add_location(s, address)
    stock.set_product_addresses(s, p.id, addresses)
    older = stock.receive(s, p.id, 2, to_addr=addresses[1], ts=datetime.now() - timedelta(days=1))
    newer = stock.receive(s, p.id, 3, to_addr=addresses[0])
    with pytest.raises(stock.StockError, match="FIFO.*ANA:A1-2"):
        stock.relocate(s, p.id, 1, addresses[0], addresses[2], batch=newer.batch, warehouse_fifo=True)
    assert stock.relocate(s, p.id, 2, addresses[1], addresses[2], warehouse_fifo=True).batch == older.batch
    assert stock.relocate(s, p.id, 3, addresses[0], addresses[2], warehouse_fifo=True).batch == newer.batch


def test_product_expiry_choice_and_past_receipt_date(s):
    p = catalog.save_product(s, None, {"brand": "X", "code": "OLD", "has_expiry": True})
    old = date(1999, 12, 31)
    dated = stock.receive(s, p.id, 3, expiry=old, user="t")
    undated = stock.receive(s, p.id, 2, user="t")
    assert stock.lot_expiry(s, dated.batch) == old
    assert stock.lot_expiry(s, undated.batch) is None
    assert any(r["batch"] == dated.batch for r in shelf_life.expiring(s))
    catalog.save_product(s, p.id, {"brand": "X", "code": "OLD", "has_expiry": False, "shelf_life_months": 12})
    assert not p.has_expiry and p.shelf_life_months == 0
    with pytest.raises(stock.StockError, match="SKT"):
        stock.receive(s, p.id, 1, expiry=old, user="t")
    assert stock.lot_expiry(s, dated.batch) == old


def test_receiving_stock_expiry_in_list(s):
    p = catalog.save_product(s, None, {"brand": "X", "code": "Y2", "name": "Gres"})
    d = date.today() + timedelta(days=10)
    stock.receive(s, p.id, 4, batch="", expiry=d, user="t")
    r = [x for x in shelf_life.lots(s) if x["product_id"] == p.id]
    assert r and r[0]["expiry"] == d and r[0]["location"] == "ANA:GIRIS"
    assert any(x["product_id"] == p.id for x in shelf_life.expiring(s, 30))


def test_code128_table_and_compression():
    assert len(_C128) == 107 and len(set(_C128)) == 107
    assert all(sum(map(int, p)) == (13 if i == 106 else 11) for i, p in enumerate(_C128))
    lot = code128("261108-1719-01")
    assert lot[:6] == [int(x) for x in _C128[105]]                      # starts with a digit: code C
    assert sum(lot) < sum(code128("A61108-1719-01"))                     # compression shortens the barcode
    assert code128("KNV-0002")[:6] == [int(x) for x in _C128[104]]
    with pytest.raises(ValueError):
        code128("Ş")
    assert barcode_text({"kind": "item", "batch": "261108-1719-01", "sku": "KNV-0002"}) == "261108-1719-01"
    assert barcode_text({"kind": "item", "batch": "", "sku": "KNV-0002"}) == "KNV-0002"
    assert barcode_text({"kind": "location", "payload": "L|ANA:A1-1"}) == "L|ANA:A1-1"
    assert barcode_text({"kind": "test"}) == ""


def test_receive_form_is_simple(tmp_path):
    from PyQt6.QtCore import QDate
    from PyQt6.QtWidgets import QApplication
    from wms.models import Movement, User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    app = QApplication.instance() or QApplication([])
    e = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(e)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "A", "ADMIN", "admin12345")
        pid = catalog.save_product(s, None, {"brand": "X", "code": "R1", "name": "Rulman"}).id
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(e, user))
    page.show()
    page.open_with(op="area_out")
    page.f_ref.setText("Pres 3")
    page.open_with(op="receive", product_id=pid, qty=3)
    visible = {k for k, (lb, w) in page.rows.items() if w.isVisibleTo(page)}
    assert visible == {"product", "qty", "packs", "shelf", "expiry"}     # product + qty + packages + shelf + expiry
    assert page.f_ref.text() == ""                                       # machine name does not leak
    page.f_expiry.setDate(QDate.currentDate().addDays(90))
    page.submit()
    assert "rafı yok" in page.err.text()                  # a product without a shelf: the shelf is required
    with session_scope(e) as s:                            # shelves are created on the Locations page (not typed here)
        stock.add_location(s, "ANA:A1-1")
    page.on_product()
    assert page.f_shelf.currentText() == "ANA:A1-1"
    page.submit()
    assert page.err.text() == ""
    with session_scope(e) as s:
        m = s.scalar(select(Movement).where(Movement.type == "RECEIVE"))
        assert m.expiry == date.today() + timedelta(days=90) and m.ref == "" and m.batch   # package = lot code
        assert page.label_panel.isVisibleTo(page) and page.label_panel.lots[0]["batch"] == m.batch   # etiketi bas
    page.close()
    app.processEvents()
    e.dispose()


def test_label_card_and_zpl():
    from wms.services import zpl
    from wms.services.label_content import card_fields, card_layout, code128
    from wms.services.label_templates import PRESETS
    d = {"kind": "item", "payload": "X", "sku": "KNV-0002", "name": "Bant", "batch": "261104-0101-01",
         "qty_text": "20 adet", "location": "ANA:A1-3", "expiry": "15.03.2027", "maker": "ABC X"}
    F = card_fields(PRESETS[0], d)
    cols = dict(F["cols"])
    assert F["sku"] == "KNV-0002" and F["name"] == "Bant" and cols["SKT"] == "15.03.2027"
    assert cols["PARTİ NO"] == "261104-0101-01" and cols["MİKTAR"] == "20 adet" and "Raf" not in cols
    assert "SKT" not in dict(card_fields(PRESETS[4], dict(d, expiry=""))["cols"])     # no date → no column
    for t in PRESETS:                                                   # everything inside the label at every size
        dpm = t.dpi / 25.4
        W, H = t.w_mm * dpm, t.h_mm * dpm
        mods = sum(code128(d["batch"])) + 20
        L = card_layout(W, H, dpm, mods, 3, thermal=True)
        qx, qy, qs = L["qr"]
        assert qx + qs <= W and qy + qs <= H
        bx, by, bw, bh, mod = L["bc"]
        assert bx + bw - 10 * mod <= W - L["px"] + 1 and by + bh <= H and mod >= 1
        assert L["bc_text"][1] + L["bc_text"][3] <= H
    z = zpl.label_zpl(PRESETS[2], d)
    assert "KNV-0002" in z and "STOK KODU" in z and "PARTİ NO" in z and "15.03.2027" in z and "^BCN" in z
    assert "Raf" not in z and "^FR" not in z
