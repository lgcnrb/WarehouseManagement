import re

import pytest
from sqlalchemy import func, select

from wms.models import Movement, Product, StockBalance
from wms.services import auth, catalog, importer, labels, reports, stock


def prod(s, code="P1", brand="ABC", **kw):
    return catalog.save_product(s, None, {"brand": brand, "code": code, "name": "Test", "unit": "adet", **kw})


def test_full_flow(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.add_location(s, "KUCUK:K1-1")
    stock.receive(s, p.id, 10, user="t")
    stock.putaway(s, p.id, 10, "ANA:GIRIS", "ANA:A1-1")
    stock.transfer_ship(s, p.id, 4, "ANA:A1-1")
    assert stock.in_transit(s, p.id) == 4
    stock.transfer_receive(s, p.id, 4, "KUCUK:K1-1")
    stock.issue(s, p.id, 1, "KUCUK:K1-1")
    stock.return_ship(s, p.id, 3, "KUCUK:K1-1")
    stock.return_receive(s, p.id, 3, "ANA", damaged=True)
    pt = stock.product_totals(s)[p.id]
    assert pt == {"available": 6, "transit": 0, "quarantine": 3, "area": 0}


def test_no_negative_stock(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, p.id, 2)
    stock.putaway(s, p.id, 2, "ANA:GIRIS", "ANA:A1-1")
    with pytest.raises(stock.InsufficientStock):
        stock.issue(s, p.id, 3, "ANA:A1-1")
    with pytest.raises(stock.StockError):
        stock.putaway(s, p.id, 1, "ANA:A1-1", "ANA:GIRIS")  # target must be a shelf


def test_adjust(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, p.id, 5)
    stock.putaway(s, p.id, 5, "ANA:GIRIS", "ANA:A1-1")
    assert stock.adjust_to(s, p.id, "ANA:A1-1", 5) is None
    stock.adjust_to(s, p.id, "ANA:A1-1", 3)
    assert stock.balance(s, p.id, stock.get_location(s, "ANA:A1-1").id) == 3


def test_rules_and_critical(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, p.id, 3)
    stock.putaway(s, p.id, 3, "ANA:GIRIS", "ANA:A1-1")
    stock.set_rule(s, p.id, "ANA", 5, 20)
    assert [c["code"] for c in reports.critical_items(s)] == ["P1"]
    stock.clear_rule(s, p.id, "ANA")
    assert reports.critical_items(s) == []
    with pytest.raises(stock.StockError):
        stock.set_rule(s, p.id, "ANA", 10, 5)


def test_auth_lockout_and_policy(s):
    with pytest.raises(auth.AuthError):
        auth.create_user(s, "abc", "A", "ADMIN", "kisa")
    auth.create_user(s, "ali", "Ali", "OPERATOR", "sifre1234")
    s.commit()
    assert auth.authenticate(s, "ali", "sifre1234")["role"] == "OPERATOR"
    for _ in range(5):
        with pytest.raises(auth.AuthError):
            auth.authenticate(s, "ali", "yanlis123")
    with pytest.raises(auth.AuthError):
        auth.authenticate(s, "ali", "sifre1234")  # kilitli


def test_duplicate_product(s):
    prod(s)
    with pytest.raises(catalog.CatalogError):
        prod(s)


def test_labels_roundtrip(s):
    kind, val = labels.parse_scan(labels.product_payload("ABC", "X-1"))
    assert kind == "product" and val == ("ABC", "X-1")
    assert labels.parse_scan(labels.location_payload("ana:a1-1")) == ("location", "ANA:A1-1")
    p = prod(s, code="X-1")
    assert catalog.resolve_product(s, labels.product_payload("ABC", "X-1")).id == p.id


def test_importer_no_double_receive(s, tmp_path):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(["Marka", "Ürün Kodu", "Kategori", "Adet"])
    ws.append(["ABC", "B-1", "Kayış", 7])
    path = tmp_path / "i.xlsx"
    wb.save(path)
    r1 = importer.import_excel(s, str(path))
    r2 = importer.import_excel(s, str(path))
    assert r1["received"] == 7 and r2["received"] == 0
    assert sum(stock.totals(s).values()) == 7


def _mid(s, type_):
    return s.scalar(select(Movement.id).where(Movement.type == type_).order_by(Movement.id.desc()))


def test_reverse_movement(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, p.id, 10, user="t")
    stock.putaway(s, p.id, 10, "ANA:GIRIS", "ANA:A1-1")
    putaway = _mid(s, "PUTAWAY")

    rev = stock.reverse_movement(s, putaway, user="t")
    assert rev.type == "REVERSE" and rev.ref == f"STORNO-{putaway}"
    assert stock.balance(s, p.id, stock.get_location(s, "ANA:A1-1").id) == 0
    assert stock.balance(s, p.id, stock.get_location(s, "ANA:GIRIS").id) == 10
    with pytest.raises(stock.StockError):      # the same movement cannot be undone twice
        stock.reverse_movement(s, putaway, user="t")


def test_reverse_issue_restores_stock(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, p.id, 5)
    stock.putaway(s, p.id, 5, "ANA:GIRIS", "ANA:A1-1")
    stock.issue(s, p.id, 3, "ANA:A1-1")
    stock.reverse_movement(s, _mid(s, "ISSUE"), user="t")
    assert stock.balance(s, p.id, stock.get_location(s, "ANA:A1-1").id) == 5


def test_reverse_blocked_when_stock_left(s):
    """A goods receipt cannot be undone once the goods in the receiving area have been moved to a shelf."""
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, p.id, 10)
    stock.putaway(s, p.id, 10, "ANA:GIRIS", "ANA:A1-1")
    with pytest.raises(stock.InsufficientStock):
        stock.reverse_movement(s, _mid(s, "RECEIVE"), user="t")


def test_totals_cache_invalidated_on_write(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    assert stock.totals(s) == {}               # the first read was cached
    stock.receive(s, p.id, 4)                  # move() must clear the cache
    loc = stock.get_location(s, "ANA:GIRIS")
    assert stock.totals(s).get((loc.id, p.id)) == 4
    assert stock.totals(s, p.id) == {(loc.id, p.id): 4}


def test_generate_locations_idempotent(s):
    assert stock.generate_locations(s, "ANA", ["A"], 2, 2) == 4
    assert stock.generate_locations(s, "ANA", ["A"], 2, 2) == 0
    assert len(stock.list_locations(s, "ANA", {"NORMAL"})) == 4


def _area_setup(s, qty=10):
    p = prod(s)
    stock.add_location(s, "KUCUK:K1-1")
    stock.receive(s, p.id, qty, warehouse="KUCUK")
    stock.putaway(s, p.id, qty, "KUCUK:GIRIS", "KUCUK:K1-1")
    return p


def test_to_area_moves_out_of_available(s):
    p = _area_setup(s)
    stock.to_area(s, p.id, 10, "KUCUK:K1-1")
    area = stock.get_location(s, "EKIPMAN:ALAN")
    assert stock.balance(s, p.id, area.id) == 10
    assert stock.product_totals(s)[p.id] == {"available": 0, "transit": 0, "quarantine": 0, "area": 10}
    assert not any(wid == area.warehouse_id for (_, wid) in stock.available_map(s))
    assert reports.kpis(s)["area"] == 10


def test_to_area_rejects_bad_source_and_target(s):
    p = _area_setup(s)
    stock.to_area(s, p.id, 4, "KUCUK:K1-1")
    with pytest.raises(stock.StockError):
        stock.to_area(s, p.id, 1, "EKIPMAN:ALAN")               # not from area to area
    with pytest.raises(stock.StockError):
        stock.to_area(s, p.id, 1, "KUCUK:K1-1", "KUCUK:GIRIS")  # target is not an area


def test_to_area_only_from_line_side_store(s):
    """Flow (user, 2026-11-18): receiving → main → line-side store → area. The main warehouse cannot issue to an
    area directly (shelf or receiving); after a move to the line-side store it can. Nothing is written on refusal."""
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.add_location(s, "KUCUK:K1-1")
    stock.receive(s, p.id, 10)
    with pytest.raises(stock.StockError, match="küçük depodan"):
        stock.to_area(s, p.id, 1, "ANA:GIRIS")                          # not from main receiving either
    stock.putaway(s, p.id, 10, "ANA:GIRIS", "ANA:A1-1")
    n = s.scalar(select(func.count(Movement.id)))
    with pytest.raises(stock.StockError, match="küçük depodan"):
        stock.to_area(s, p.id, 2, "ANA:A1-1")
    assert s.scalar(select(func.count(Movement.id))) == n                # refused: no movement written
    stock.relocate(s, p.id, 4, "ANA:A1-1", "KUCUK:K1-1")                 # main → line-side (back is still allowed)
    stock.to_area(s, p.id, 3, "KUCUK:K1-1")
    stock.relocate(s, p.id, 1, "KUCUK:K1-1", "ANA:A1-1")
    assert stock.balance(s, p.id, stock.get_location(s, "EKIPMAN:ALAN").id) == 3
    assert stock.balance(s, p.id, stock.get_location(s, "ANA:A1-1").id) == 7
    assert stock.verify_balances(s) == []


def test_close_area_issue_and_return(s):
    p = _area_setup(s)
    stock.to_area(s, p.id, 10, "KUCUK:K1-1")
    assert stock.close_area(s, p.id, "EKIPMAN:ALAN", 7, "KUCUK", user="t") == (7, 3)
    assert stock.balance(s, p.id, stock.get_location(s, "EKIPMAN:ALAN").id) == 0
    assert stock.balance(s, p.id, stock.get_location(s, "KUCUK:GIRIS").id) == 3
    types = list(s.scalars(select(Movement.type).order_by(Movement.id)))[-2:]
    assert types == ["ISSUE", "AREA_RETURN"]
    assert reports.top_issued(s)[0][1] == 7


def test_close_area_all_used_or_all_returned(s):
    p = _area_setup(s)
    stock.to_area(s, p.id, 6, "KUCUK:K1-1")
    assert stock.close_area(s, p.id, "EKIPMAN:ALAN", 0, "ANA") == (0, 6)
    assert stock.balance(s, p.id, stock.get_location(s, "ANA:GIRIS").id) == 6
    with pytest.raises(stock.StockError):                      # the area is empty now
        stock.close_area(s, p.id, "EKIPMAN:ALAN", 0)


def test_close_area_overuse_writes_nothing(s):
    p = _area_setup(s)
    stock.to_area(s, p.id, 5, "KUCUK:K1-1")
    before = s.scalar(select(func.count()).select_from(Movement))
    with pytest.raises(stock.InsufficientStock):
        stock.close_area(s, p.id, "EKIPMAN:ALAN", 6)
    with pytest.raises(stock.StockError):
        stock.close_area(s, p.id, "EKIPMAN:ALAN", -1)
    assert s.scalar(select(func.count()).select_from(Movement)) == before


def test_area_locations_get_area_kind(s):
    assert stock.add_location(s, "EKIPMAN:HAT1").kind == "ALAN"
    assert stock.generate_locations(s, "EKIPMAN", ["M"], 2, 1) == 2
    assert {l["kind"] for l in stock.list_locations(s, "EKIPMAN")} == {"ALAN"}
    assert stock.add_location(s, "ANA:Z1-1").kind == "NORMAL"


# ---------------- in transit: transfer and return are separate ----------------
def _two_way(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.add_location(s, "KUCUK:K1-1")
    stock.receive(s, p.id, 10)
    stock.putaway(s, p.id, 10, "ANA:GIRIS", "ANA:A1-1")
    stock.transfer_ship(s, p.id, 6, "ANA:A1-1")
    stock.transfer_receive(s, p.id, 6, "KUCUK:K1-1")
    return p


def test_return_cannot_be_received_as_transfer(s):
    p = _two_way(s)
    stock.return_ship(s, p.id, 3, "KUCUK:K1-1")
    assert stock.in_transit(s, p.id, "return") == 3 and stock.in_transit(s, p.id, "transfer") == 0
    with pytest.raises(stock.InsufficientStock):          # a return cannot be taken back into the line-side store via a transfer delivery
        stock.transfer_receive(s, p.id, 3, "KUCUK:K1-1")
    stock.return_receive(s, p.id, 3, "ANA")
    assert stock.in_transit(s, p.id) == 0
    assert stock.product_totals(s)[p.id]["transit"] == 0


def test_transit_split_migration_moves_pending_returns(s):
    """In the old version returns were written to YOLDA:TRANSIT; the migration only moves pending returns."""
    p = _two_way(s)
    old = stock.get_location(s, "YOLDA:TRANSIT")
    k = stock.get_location(s, "KUCUK:K1-1")
    stock.transfer_ship(s, p.id, 2, "ANA:A1-1")                       # 2 transfers in transit
    legacy = Movement(type="RETURN_OUT", product_id=p.id, qty=4, from_loc_id=k.id, to_loc_id=old.id)
    s.add(legacy)                                                    # old-format return, 4 pcs
    s.add(Movement(type="RETURN_IN", product_id=p.id, qty=1, from_loc_id=old.id,
                   to_loc_id=stock.get_location(s, "ANA:GIRIS").id))  # 1 of it delivered
    s.flush()
    stock.rebuild_balances(s)                                        # an old database is built from the ledger at start-up
    assert stock.migrate_transit_split(s) == 3
    assert stock.in_transit(s, p.id, "transfer") == 2
    assert stock.in_transit(s, p.id, "return") == 3
    assert stock.migrate_transit_split(s) == 0                       # running it a second time does nothing


def test_reverse_legacy_return_uses_return_transit(s):
    p = _two_way(s)
    old, k = stock.get_location(s, "YOLDA:TRANSIT"), stock.get_location(s, "KUCUK:K1-1")
    stock.transfer_ship(s, p.id, 2, "ANA:A1-1")
    legacy = Movement(type="RETURN_OUT", product_id=p.id, qty=3, from_loc_id=k.id, to_loc_id=old.id)
    s.add(legacy)
    s.flush()
    stock.rebuild_balances(s)
    stock.migrate_transit_split(s)
    stock.reverse_movement(s, legacy.id, user="t")                    # comes back from the return path, does not touch the transfer stock
    assert stock.in_transit(s, p.id, "return") == 0
    assert stock.in_transit(s, p.id, "transfer") == 2
    assert stock.balance(s, p.id, k.id) == 6


def test_init_db_runs_migration_once(engine):
    from wms.db import get_setting, init_db, session_scope
    with session_scope(engine) as s:
        assert get_setting(s, "transit_split_v1") == "1"
        n = s.scalar(select(func.count()).select_from(Movement))
    init_db(engine)
    with session_scope(engine) as s:
        assert s.scalar(select(func.count()).select_from(Movement)) == n
        assert stock.get_location(s, "YOLDA:IADE").kind == "TRANSIT"


def test_transfer_and_return_need_depot_source(s):
    p = _two_way(s)
    stock.to_area(s, p.id, 1, "KUCUK:K1-1")
    with pytest.raises(stock.StockError):
        stock.return_ship(s, p.id, 1, "EKIPMAN:ALAN")
    with pytest.raises(stock.StockError):
        stock.transfer_ship(s, p.id, 1, "EKIPMAN:ALAN")


# ---------------- excel import ----------------
def _xlsx(tmp_path, name, header, *rows):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    path = tmp_path / name
    wb.save(path)
    return str(path)


def test_import_keeps_existing_fields_and_inactive(s, tmp_path):
    p = prod(s, code="B-1", category_id=None, price=12.5, supplier="Tedarik A", description="eski")
    p.specs = {"genislik": 10}
    stock.receive(s, p.id, 1)
    catalog.deactivate_product(s, p.id)                              # has movements → inactive
    path = _xlsx(tmp_path, "a.xlsx", ["Marka", "Ürün Kodu", "Ürün Adı", "Uzunluk (mm)"], ["ABC", "B-1", "Yeni ad", 500])
    importer.import_excel(s, path)
    s.refresh(p)
    assert (p.name, p.price, p.supplier.name, p.description) == ("Yeni ad", 12.5, "Tedarik A", "eski")
    assert p.specs == {"genislik": 10, "uzunluk_mm": 500}
    assert p.active is False


def test_import_no_double_receive_after_stock_used(s, tmp_path):
    path = _xlsx(tmp_path, "b.xlsx", ["Marka", "Ürün Kodu", "Adet"], ["ABC", "C-1", 5])
    assert importer.import_excel(s, path)["received"] == 5
    pid = s.scalar(select(Product.id).where(Product.code == "C-1"))
    stock.issue(s, pid, 5, "ANA:GIRIS")                              # stock ran out
    r = importer.import_excel(s, path)
    assert r["received"] == 0 and r["skipped"] == 1
    assert stock.totals(s, pid) == {}


def test_import_fractional_qty_by_unit(s, tmp_path):
    path = _xlsx(tmp_path, "c.xlsx", ["Marka", "Ürün Kodu", "Birim", "Adet"],
                 ["ABC", "K-1", "metre", 2.5], ["ABC", "K-2", "adet", 2.5])
    r = importer.import_excel(s, path)
    assert r["received"] == 2.5                       # metre takes decimals
    assert len(r["warnings"]) == 1 and "K-2" in r["warnings"][0]   # pcs does not, a warning is given


# ---------------- decimal quantities ----------------
def test_decimal_quantities_for_measure_units(s):
    p = prod(s, code="YAG", unit="litre")
    stock.add_location(s, "ANA:A1-1")
    stock.receive(s, p.id, 10.5)
    stock.putaway(s, p.id, 10.5, "ANA:GIRIS", "ANA:A1-1")
    for _ in range(3):
        stock.issue(s, p.id, 0.1, "ANA:A1-1")       # floating-point leftovers must not accumulate
    loc = stock.get_location(s, "ANA:A1-1")
    assert stock.balance(s, p.id, loc.id) == 10.2
    assert stock.totals(s, p.id) == {(loc.id, p.id): 10.2}
    stock.adjust_to(s, p.id, "ANA:A1-1", 10)
    assert stock.balance(s, p.id, loc.id) == 10 and isinstance(stock.balance(s, p.id, loc.id), int)
    with pytest.raises(stock.InsufficientStock):
        stock.issue(s, p.id, 10.001, "ANA:A1-1")


def test_count_units_reject_fractions(s):
    p = prod(s)                                       # pcs
    with pytest.raises(stock.StockError, match="tam sayı"):
        stock.receive(s, p.id, 1.5)


def test_unit_change_to_count_blocked_with_fractional_stock(s):
    p = prod(s, code="KAYIS-M", unit="metre")
    stock.receive(s, p.id, 2.5)
    with pytest.raises(catalog.CatalogError, match="küsuratlı"):
        catalog.save_product(s, p.id, {"brand": "ABC", "code": "KAYIS-M", "unit": "adet"})
    catalog.save_product(s, p.id, {"brand": "ABC", "code": "KAYIS-M", "unit": "kg"})   # switching to a measured unit is allowed


def test_fmt_turkish():
    from wms import units
    assert units.fmt(1250) == "1.250" and units.fmt(2.5) == "2,5" and units.fmt(1250.125) == "1.250,125"
    assert units.fmt(3.0) == "3" and units.fmt(0.1 + 0.2) == "0,3"


# ---------------- iptal / geri alma ----------------
def _shelf(s, qty=10, user="ali"):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.add_location(s, "KUCUK:K1-1")
    stock.receive(s, p.id, qty, user=user)
    stock.putaway(s, p.id, qty, "ANA:GIRIS", "ANA:A1-1", user=user)
    return p


def test_cancel_return_shipment(s):
    p = _shelf(s)
    stock.transfer_ship(s, p.id, 4, "ANA:A1-1", user="ali")
    stock.transfer_receive(s, p.id, 4, "KUCUK:K1-1", user="ali")
    m = stock.return_ship(s, p.id, 3, "KUCUK:K1-1", user="ali")
    stock.cancel_operation(s, m.id, "ali")
    assert stock.in_transit(s, p.id, "return") == 0
    assert stock.balance(s, p.id, stock.get_location(s, "KUCUK:K1-1").id) == 4
    with pytest.raises(stock.StockError, match="zaten"):
        stock.cancel_operation(s, m.id, "ali")


def test_cancel_area_close_reverts_both(s):
    p = _shelf(s)
    stock.relocate(s, p.id, 10, "ANA:A1-1", "KUCUK:K1-1", user="ali")   # main → line-side
    stock.to_area(s, p.id, 10, "KUCUK:K1-1", user="ali")
    stock.close_area(s, p.id, "EKIPMAN:ALAN", 7, "ANA", user="ali")
    issue_id = s.scalar(select(Movement.id).where(Movement.type == "ISSUE"))
    revs = stock.cancel_operation(s, issue_id, "ali")
    assert len(revs) == 2                                            # ISSUE + AREA_RETURN birlikte
    assert stock.balance(s, p.id, stock.get_location(s, "EKIPMAN:ALAN").id) == 10
    assert stock.balance(s, p.id, stock.get_location(s, "ANA:GIRIS").id) == 0
    rows = reports.movement_rows(s, limit=10)
    assert {r["type"] for r in rows if r["reversed"]} == {"ISSUE", "AREA_RETURN"}


def test_cancel_permissions(s):
    from datetime import datetime, timedelta
    p = _shelf(s)
    m = stock.issue(s, p.id, 1, "ANA:A1-1", user="ali")
    with pytest.raises(stock.StockError, match="kendi"):
        stock.cancel_operation(s, m.id, "veli")                     # a clerk cannot undo someone else's
    old = stock.issue(s, p.id, 1, "ANA:A1-1", user="ali", ts=datetime.now() - timedelta(days=2))
    with pytest.raises(stock.StockError, match="Önceki günlerin"):
        stock.cancel_operation(s, old.id, "ali")
    stock.cancel_operation(s, old.id, "muhendis", any_user=True)     # sorumlu alabilir
    rev = s.scalar(select(Movement.id).where(Movement.type == "REVERSE").order_by(Movement.id.desc()))
    with pytest.raises(stock.StockError, match="tekrar geri alınamaz"):
        stock.cancel_operation(s, rev, "muhendis", any_user=True)


def test_cancel_blocked_when_stock_moved_on_is_atomic(s):
    p = _shelf(s)
    stock.relocate(s, p.id, 10, "ANA:A1-1", "KUCUK:K1-1", user="ali")   # main → line-side
    stock.to_area(s, p.id, 10, "KUCUK:K1-1", user="ali")
    stock.close_area(s, p.id, "EKIPMAN:ALAN", 7, "ANA", user="ali")  # 3 returned to ANA:GIRIS
    stock.issue(s, p.id, 3, "ANA:GIRIS", user="ali")                 # ...and went out
    issue_id = s.scalar(select(Movement.id).where(Movement.type == "ISSUE").order_by(Movement.id))
    n = s.scalar(select(func.count()).select_from(Movement))
    with pytest.raises(stock.InsufficientStock, match="önce o işlemi"):
        with s.begin_nested():
            stock.cancel_operation(s, issue_id, "ali")
    assert s.scalar(select(func.count()).select_from(Movement)) == n


# ---------------- deactivating a product ----------------
def test_deactivate_without_movements_deletes_with_rules(s):
    p = prod(s)
    stock.set_rule(s, p.id, "ANA", 2, 5)
    assert catalog.deactivate_product(s, p.id) == "deleted"
    s.flush()                                                        # there must be no FK error
    assert s.get(Product, p.id) is None and stock.get_rules(s) == {}


def test_deactivate_and_reactivate(s):
    p = prod(s)
    stock.receive(s, p.id, 1)
    assert catalog.deactivate_product(s, p.id) == "deactivated"
    catalog.save_product(s, p.id, {"brand": "ABC", "code": "P1", "name": "x"})
    assert p.active is False                                         # editing does not undo deactivation
    catalog.reactivate_product(s, p.id)
    assert p.active is True


# ---------------- sign-in ----------------
def test_disabled_account_revealed_only_with_correct_password(s):
    u = auth.create_user(s, "veli", "Veli", "OPERATOR", "sifre1234")
    u.active = False
    s.commit()
    with pytest.raises(auth.AuthError, match="hatalı"):
        auth.authenticate(s, "veli", "yanlis123")
    with pytest.raises(auth.AuthError, match="devre dışı"):
        auth.authenticate(s, "veli", "sifre1234")


# ---------------- user management ----------------
def _admin_and_op(s):
    a = auth.create_user(s, "yonetici", "Yönetici", "ADMIN", "sifre1234")
    o = auth.create_user(s, "ali", "Ali", "OPERATOR", "sifre1234")
    s.commit()
    return a, o


def test_admin_cannot_lock_themselves_out(s):
    a, o = _admin_and_op(s)
    with pytest.raises(auth.AuthError, match="Kendi"):
        auth.update_user(s, a.id, "Yönetici", "ADMIN", False, actor="yonetici")
    with pytest.raises(auth.AuthError, match="Kendi"):
        auth.update_user(s, a.id, "Yönetici", "OPERATOR", True, actor="yonetici")
    with pytest.raises(auth.AuthError, match="Kendi"):
        auth.delete_user(s, a.id, actor="yonetici")
    with pytest.raises(auth.AuthError, match="Son aktif yönetici"):    # another administrator cannot remove the last administrator either
        auth.set_active(s, a.id, False, actor="baska")


def test_unlock_and_status(s):
    a, o = _admin_and_op(s)
    for _ in range(5):
        with pytest.raises(auth.AuthError):
            auth.authenticate(s, "ali", "yanlis123")
    st = {u["username"]: u for u in auth.list_users(s)}["ali"]
    assert st["locked"] and st["status"] == "Kilitli"
    auth.unlock_user(s, o.id, actor="yonetici")
    assert auth.authenticate(s, "ali", "sifre1234")["username"] == "ali"
    auth.update_user(s, o.id, "Ali", "OPERATOR", True, actor="yonetici", must_change=True)
    assert {u["username"]: u for u in auth.list_users(s)}["ali"]["status"] == "Parola bekliyor"


def test_delete_only_without_history(s):
    a, o = _admin_and_op(s)
    p = prod(s)
    stock.receive(s, p.id, 1, user="ali")
    with pytest.raises(auth.AuthError, match="Pasife"):
        auth.delete_user(s, o.id, actor="yonetici")
    temp = auth.create_user(s, "gecici", "Geçici", "VIEWER", "sifre1234")
    auth.delete_user(s, temp.id, actor="yonetici")
    assert "gecici" not in {u["username"] for u in auth.list_users(s)}
    assert auth.list_audit(s, 5, text="gecici")[0]["action"] == "USER_DELETE"


def test_generated_password_meets_policy():
    for _ in range(50):
        pw = auth.generate_password()
        auth._check_password_policy(pw)
        assert not set(pw) & set("0O1lI")


def test_user_activity_merges_moves_and_audit(s):
    a, o = _admin_and_op(s)
    p = prod(s)
    stock.receive(s, p.id, 2, user="ali")
    auth.authenticate(s, "ali", "sifre1234")
    kinds = {x["kind"] for x in auth.user_activity(s, "ali")}
    assert kinds == {"Stok", "Hesap"}
    rows = {u["username"]: u for u in auth.list_users(s)}
    assert rows["ali"]["moves_30d"] == 1


# ---------------- concurrency ----------------
def test_open_session_holds_write_lock(engine):
    """While one session is open another connection cannot take the write lock (stock check + write cannot be split)."""
    import sqlite3
    from wms.db import session_scope
    with session_scope(engine) as s:
        s.execute(select(1))
        other = sqlite3.connect(engine.url.database, timeout=0.2, isolation_level=None)
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            other.execute("BEGIN IMMEDIATE")
        other.close()


# ---------------- unique stock code ----------------
def test_prefixes_and_sequential_sku(s):
    knv = catalog.save_category(s, None, "Konveyör bandı", [])
    snk = catalog.save_category(s, None, "Senkron kayış", [])
    srv = catalog.save_category(s, None, "Servo motor", [])
    ssr = catalog.save_category(s, None, "Servo sürücü", [])
    assert (knv.prefix, snk.prefix, srv.prefix, ssr.prefix) == ("KNV", "SNK", "SRV", "SSR")
    a = prod(s, code="A", category_id=knv.id)
    b = prod(s, code="B", category_id=knv.id)
    c = prod(s, code="C", category_id=snk.id)
    g = prod(s, code="G")                                             # without category
    assert (a.sku, b.sku, c.sku, g.sku) == ("KNV-0001", "KNV-0002", "SNK-0001", "GEN-0001")
    catalog.save_product(s, a.id, {"brand": "ABC", "code": "A", "category_id": snk.id})
    assert a.sku == "KNV-0001"                                        # the code stays fixed even if the category changes
    assert catalog.resolve_product(s, "knv-0002").id == b.id          # found by stock code
    with pytest.raises(catalog.CatalogError):
        catalog.save_category(s, None, "Kayış", [], prefix="KNV")    # prefix unique


def test_ensure_codes_backfills_old_rows(s):
    cat = catalog.save_category(s, None, "Rulman", [])
    cat.prefix = ""
    p = prod(s, code="6204", category_id=cat.id)
    p.sku = None
    s.flush()
    assert catalog.ensure_codes(s) == 1
    assert cat.prefix == "RLM" and p.sku == "RLM-0001"


# ---------------- QR: stock code & maker code & lot & qty ----------------
def test_item_qr_roundtrip():
    payload = labels.item_payload("KNV-0002", "b2411", 20, maker="ornek-480 l480")
    assert payload == "KNV-0002&ORNEK-480 L480&B2411&20"
    assert labels.parse_scan(payload) == ("item", {"sku": "KNV-0002", "maker": "ORNEK-480 L480", "batch": "B2411",
                                                   "qty": 20.0})
    # product label (empty lot), label without quantity, empty maker code
    assert labels.item_payload("KNV-0002", None, 2.5, maker="X") == "KNV-0002&X&&2.5"
    assert labels.parse_scan("KNV-0002&X&&2,5")[1] == {"sku": "KNV-0002", "maker": "X", "batch": None, "qty": 2.5}
    assert labels.parse_scan("KNV-0002&&B1&")[1] == {"sku": "KNV-0002", "maker": None, "batch": "B1", "qty": None}
    # maker code: Turkish letters to ASCII, separator characters escaped; fields split correctly even with '&' in the code
    assert labels.maker_code("  Kayış  şerit&ölçü|1 ") == "KAYIS SERIT+OLCU/1"
    assert labels.parse_scan("KNV-0002&A&B&C1&4")[1] == {"sku": "KNV-0002", "maker": "A&B", "batch": "C1", "qty": 4.0}
    assert labels.maker_matches("KAYIS-1", "kayış-1") and labels.maker_matches(None, "X")
    assert not labels.maker_matches("Y-2", "X-1")
    # old labels are still read
    assert labels.parse_scan("KNV-0002|B2411|20")[1] == {"sku": "KNV-0002", "maker": None, "batch": "B2411", "qty": 20.0}
    assert labels.parse_scan("KNV-0002||2,5")[1]["batch"] is None
    assert labels.parse_scan("KNV-0002")[1]["batch"] is None                                      # code only
    assert labels.parse_scan("L|ana:a1-1") == ("location", "ANA:A1-1")
    assert labels.parse_scan("P|ABC|X-1") == ("product", ("ABC", "X-1"))
    for bad in ("KNV-0002|B1|abc", "KNV-0002&X&B1&abc", "KNV-0002&X&B1&0", "KNV-0002&X&B1", "XX&A&B&1"):
        with pytest.raises(ValueError):
            labels.parse_scan(bad)


# ---------------- stock per lot ----------------
def _two_batches(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.add_location(s, "KUCUK:K1-1")
    stock.receive(s, p.id, 5, batch="B1", user="ali")
    stock.receive(s, p.id, 8, batch="b2", user="ali")                 # lower case → B2
    with pytest.raises(stock.StockError, match="parti"):              # two packages: which one is unclear
        stock.putaway(s, p.id, 13, "ANA:GIRIS", "ANA:A1-1", user="ali")
    stock.putaway(s, p.id, 5, "ANA:GIRIS", "ANA:A1-1", batch="b1", user="ali")   # each package with its own lot
    stock.putaway(s, p.id, 8, "ANA:GIRIS", "ANA:A1-1", batch="B2", user="ali")
    return p, stock.get_location(s, "ANA:A1-1")


def test_batches_follow_stock_and_fifo(s):
    p, a1 = _two_batches(s)
    assert stock.batches_at(s, p.id, a1.id) == [("B1", 5), ("B2", 8)]
    m = stock.issue(s, p.id, 7, "ANA:A1-1", user="ali")               # 5 × B1 + 2 × B2
    grp = stock.movement_group(s, m)
    assert [(x.batch, x.qty) for x in grp] == [("B1", 5), ("B2", 2)] and len({x.op_id for x in grp}) == 1
    assert stock.batches_at(s, p.id, a1.id) == [("B2", 6)]
    assert stock.suggest_pick(s, p.id, 4) == [("ANA:A1-1", "B2", 4)]


def test_explicit_batch_and_shortage(s):
    p, a1 = _two_batches(s)
    stock.issue(s, p.id, 3, "ANA:A1-1", batch="B2", user="ali")
    assert stock.balance(s, p.id, a1.id, "B1") == 5 and stock.balance(s, p.id, a1.id, "B2") == 5
    with pytest.raises(stock.InsufficientStock, match="B1"):
        stock.issue(s, p.id, 6, "ANA:A1-1", batch="B1", user="ali")
    with pytest.raises(stock.InsufficientStock):
        stock.issue(s, p.id, 11, "ANA:A1-1", user="ali")             # total 10


def test_batch_survives_transfer_and_cancel_restores_split(s):
    p, a1 = _two_batches(s)
    m = stock.transfer_ship(s, p.id, 10, "ANA:A1-1", user="ali")
    stock.transfer_receive(s, p.id, 10, "KUCUK:K1-1", user="ali")
    k1 = stock.get_location(s, "KUCUK:K1-1")
    # 5 of B2's 8 left: the part that left became a sub-lot (B2-1), the B2 code only remained in A1-1
    assert stock.batches_at(s, p.id, k1.id) == [("B1", 5), ("B2-1", 5)]
    assert stock.batches_at(s, p.id, a1.id) == [("B2", 3)]
    with pytest.raises(stock.InsufficientStock):                      # goods delivered: cancel the delivery first
        stock.cancel_operation(s, m.id, "ali")
    tin = s.scalar(select(Movement.id).where(Movement.type == "TRANSFER_IN"))
    assert len(stock.cancel_operation(s, tin, "ali")) == 2            # a delivery with two lots is undone together
    assert len(stock.cancel_operation(s, m.id, "ali")) == 4           # everything including the split is undone
    assert stock.batches_at(s, p.id, a1.id) == [("B1", 5), ("B2", 8)]


def test_lot_is_never_in_two_places(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    stock.add_location(s, "ANA:A1-2")
    stock.set_product_addresses(s, p.id, ["ANA:A1-1", "ANA:A1-2"])          # product assigned to two shelves
    lot = stock.receive(s, p.id, 10, user="ali").batch
    stock.putaway(s, p.id, 10, "ANA:GIRIS", "ANA:A1-1", user="ali")
    with pytest.raises(stock.InsufficientStock, match="zaten oraya adreslenmiş"):   # cannot be put away twice
        stock.putaway(s, p.id, 10, "ANA:GIRIS", "ANA:A1-2", batch=lot, user="ali")
    with pytest.raises(stock.StockError, match="bölünemez"):                        # direct split is blocked
        stock.move(s, "PUTAWAY", p.id, 4, stock.get_location(s, "ANA:A1-1"), stock.get_location(s, "ANA:A1-2"),
                   batch=lot)
    stock.putaway(s, p.id, 4, "ANA:A1-1", "ANA:A1-2", user="ali")       # workflow: opens a sub-lot
    where = {b: [l for (l, pid, bb), q in stock.lots(s, p.id).items() if bb == b]
             for b in {bb for (_, _, bb) in stock.lots(s, p.id)}}
    assert all(len(v) == 1 for v in where.values()) and set(where) == {lot, f"{lot}01"}   # sub-lot: +2 digits
    assert stock.suggest_pick(s, p.id, 10)[0][1] == lot                  # FIFO with the root's age for the sub-lot


def test_return_from_use_cannot_exceed_issued(s):
    p = prod(s)
    stock.receive(s, p.id, 10)
    with pytest.raises(stock.StockError, match="en çok 0"):              # no issue at all: no return possible
        stock.return_from_use(s, p.id, 1, "ANA:GIRIS")
    m = stock.issue(s, p.id, 4, "ANA:GIRIS", user="ali")
    stock.return_from_use(s, p.id, 3, "ANA:GIRIS")
    assert stock.returnable(s, p.id) == 1
    with pytest.raises(stock.StockError, match="en çok 1"):
        stock.return_from_use(s, p.id, 2, "ANA:GIRIS")
    stock.cancel_operation(s, m.id, "ali")                               # issue cancelled: nothing left to return
    assert stock.returnable(s, p.id) == 0


def test_recent_duplicate(s):
    p = prod(s)
    stock.receive(s, p.id, 5, user="ali")
    assert stock.recent_duplicate(s, "ali", "RECEIVE", p.id, 5, to_addr="ANA:GIRIS") is not None
    assert stock.recent_duplicate(s, "ali", "RECEIVE", p.id, 6) is None
    assert stock.recent_duplicate(s, "veli", "RECEIVE", p.id, 5) is None


def test_close_area_with_batches_and_adjust_per_batch(s):
    p, a1 = _two_batches(s)
    stock.relocate(s, p.id, 9, "ANA:A1-1", "KUCUK:K1-1", user="ali")   # main → line-side
    stock.to_area(s, p.id, 9, "KUCUK:K1-1", user="ali")                 # 5 B1 + 4 B2
    used, rest = stock.close_area(s, p.id, "EKIPMAN:ALAN", 6, "ANA", user="ali")
    assert (used, rest) == (6, 3)
    recv = stock.get_location(s, "ANA:GIRIS")
    assert stock.batches_at(s, p.id, recv.id) == [("B2-1", 3)]      # B1 fully used; 1 from B2-1 which went to the area
    stock.adjust_to(s, p.id, "ANA:A1-1", 2, batch="B2", user="ali")
    assert stock.balance(s, p.id, a1.id, "B2") == 2


def test_auto_batch_codes(s):
    from datetime import datetime, timedelta
    p = prod(s)
    t = datetime(2026, 1, 2, 3, 4)
    m1 = stock.receive(s, p.id, 2, ts=t)                              # no lot given → system code
    m2 = stock.receive(s, p.id, 3, ts=t)
    assert (m1.batch, m2.batch) == ("26010203040001", "26010203040002")   # date-time + the day's sequence number (4 digits)
    assert stock.next_batch(s, t + timedelta(minutes=1)) == "26010203050003"   # the counter continues within the day
    assert stock.next_batch(s, t + timedelta(days=1)) == "26010303040001"      # from 0001 the next day
    stock.issue(s, p.id, 1, "ANA:GIRIS")
    assert stock.return_from_use(s, p.id, 1, "ANA:GIRIS", ts=t).batch == "26010203040003"
    assert all("-" not in b for b in (m1.batch, m2.batch)) and stock.is_lot_code(m1.batch)
    assert stock.child_batch(s, m1.batch) == "2601020304000101" and stock.root_batch("2601020304000102") == m1.batch
    assert stock.is_lot_code("261110-1232-01-1") and not stock.is_lot_code("86900000123456")   # old format / GTIN


def test_assign_batches_to_unbatched_stock(s):
    a, b = prod(s, code="A"), prod(s, code="B")
    for p in (a, b):
        stock.receive(s, p.id, 4, batch="")                          # old / unlotted stock
    g = stock.get_location(s, "ANA:GIRIS")
    res = stock.assign_batches(s, user="t")
    codes = [r[2] for r in res]
    assert len(set(codes)) == 2 and all(re.match(r"^\d{14}$", c) for c in codes)   # a separate code per product
    assert stock.batches_at(s, a.id, g.id) == [(codes[0], 4)]                                  # quantity and location the same
    assert stock.verify_balances(s) == [] and stock.assign_batches(s) == []
    m = s.scalar(select(Movement.id).where(Movement.type == "BATCH_ASSIGN"))
    assert len(stock.cancel_operation(s, m, "t")) == 2                  # undone as a single operation
    assert stock.batches_at(s, a.id, g.id) == [("", 4)]


def test_import_with_batch_column(s, tmp_path):
    path = _xlsx(tmp_path, "d.xlsx", ["Marka", "Ürün Kodu", "Adet", "Parti"], ["ABC", "Z-1", 4, "L77"])
    r = importer.import_excel(s, path)
    pid = s.scalar(select(Product.id).where(Product.code == "Z-1"))
    [(code, q)] = stock.batches_at(s, pid, stock.get_location(s, "ANA:GIRIS").id)
    assert q == 4 and re.match(r"^\d{14}$", code)        # into the receiving area with a system lot code (L77 ignored)
    assert any("Parti" in w for w in r["warnings"])


def test_balance_table_matches_ledger(s):
    """The balance table equals the ledger after every operation; if corrupted it can be rebuilt."""
    p, a1 = _two_batches(s)
    stock.transfer_ship(s, p.id, 4, "ANA:A1-1", user="ali")
    stock.relocate(s, p.id, 3, "ANA:A1-1", "KUCUK:K1-1", user="ali")   # main → line-side
    stock.to_area(s, p.id, 3, "KUCUK:K1-1", user="ali")
    stock.close_area(s, p.id, "EKIPMAN:ALAN", 1, "ANA", user="ali")
    m = stock.issue(s, p.id, 2, "ANA:A1-1", user="ali")
    stock.cancel_operation(s, m.id, "ali")
    stock.adjust_to(s, p.id, "ANA:A1-1", 9, user="ali")
    assert stock.verify_balances(s) == []
    s.execute(StockBalance.__table__.update().values(qty=999))      # bozulma
    assert stock.verify_balances(s)
    stock.rebuild_balances(s)
    assert stock.verify_balances(s) == []


def test_filtered_stock_export_and_catalog_price_visibility(s, tmp_path):
    from openpyxl import load_workbook
    from wms.services import importer

    p = catalog.save_product(s, None, {"brand": "TEST", "code": "XLS", "name": "Pompa", "price": 17})
    stock.receive(s, p.id, 3, "ANA", user="tester")
    stock.receive(s, p.id, 2, "KUCUK", user="tester")
    stock_file = tmp_path / "stock.xlsx"
    importer.export_stock(s, str(stock_file), text="Pompa", warehouse="KUCUK")
    with open(stock_file, "rb") as handle:
        book = load_workbook(handle, read_only=True)
        exported = list(book.active.values)[1:]
        book.close()
    assert len(exported) == 1 and exported[0][0] == "KUCUK:GIRIS" and exported[0][7] == 2

    product_file = tmp_path / "products.xlsx"
    importer.export_products(catalog.list_products(s), stock.product_totals(s), str(product_file), include_price=False)
    with open(product_file, "rb") as handle:
        book = load_workbook(handle, read_only=True)
        headers = next(book.active.values)
        book.close()
    assert "Fiyat" not in headers and "Tedarikçi" in headers


def test_movement_rows_limit(s):
    p = prod(s)
    stock.add_location(s, "ANA:A1-1")
    for i in range(5):
        stock.receive(s, p.id, 1, ref=f"R{i}")
    rows = reports.movement_rows(s, limit=3)
    assert len(rows) == 3 and rows[0]["ref"] == "R4"     # last 3 movements from SQL
    assert len(reports.movement_rows(s, limit=3, text="R2")) == 1


def test_putaway_needs_lot_whole_package_and_undo(tmp_path):
    """NEVER a putaway without a lot code: unlotted receiving stock is rejected, a package code is assigned first with
    assign_lot. A package is not split (quantity = the whole lot). When undone the lot returns to receiving. Move
    (receiving → shelf) follows the same rule."""
    from wms.db import init_db, make_engine, session_scope
    eng = make_engine(f"sqlite:///{tmp_path / 'p.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "X", "code": "P1"})
        for a in ("ANA:A1-1", "ANA:A1-2"):
            stock.add_location(s, a)
        stock.set_product_addresses(s, p.id, ["ANA:A1-1", "ANA:A1-2"])
        stock.receive(s, p.id, 30, batch="", user="ali")                     # old-style unlotted
        gir = stock.get_location(s, "ANA:GIRIS")
        for kw in ({}, {"batch": ""}):
            with pytest.raises(stock.StockError, match="[Pp]arti"):
                stock.putaway(s, p.id, 30, "ANA:GIRIS", "ANA:A1-1", user="ali", **kw)
        with pytest.raises(stock.StockError, match="[Pp]arti"):
            stock.relocate(s, p.id, 5, "ANA:GIRIS", "ANA:A1-2", user="ali")
        assert stock.balance(s, p.id, gir.id, "") == 30                       # nothing was written
        lot = stock.assign_lot(s, p.id, "ANA:GIRIS", 12, user="ali")          # a package of 12
        assert stock.balance(s, p.id, gir.id, "") == 18 and stock.balance(s, p.id, gir.id, lot) == 12
        with pytest.raises(stock.StockError, match="bütün"):
            stock.putaway(s, p.id, 5, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="ali")   # a package is not split
        m = stock.putaway(s, p.id, 12, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="ali")
        assert m.batch == lot and stock.lot_locations(s, p.id, lot) == {stock.get_location(s, "ANA:A1-1").id: 12}
        stock.cancel_operation(s, m.id, "ali")
        assert stock.balance(s, p.id, gir.id, lot) == 12 and stock.balance(s, p.id, gir.id) == 30
        m2 = stock.relocate(s, p.id, 12, "ANA:GIRIS", "ANA:A1-2", batch=lot, user="ali")    # from the move screen
        assert m2.type == "PUTAWAY" and m2.batch == lot and stock.balance(s, p.id, gir.id) == 18
        with pytest.raises(stock.StockError):
            stock.assign_lot(s, p.id, "ANA:GIRIS", 19, user="ali")            # no more than the unlotted quantity
        with pytest.raises(stock.StockError):
            stock.putaway(s, p.id, 1, "ANA:A1-2", "ANA:A1-2", user="ali")
        assert stock.verify_balances(s) == []
    eng.dispose()


# ---------------- possible-error audit ----------------
def test_audit_finds_receive_while_entry_and_duplicates(tmp_path):
    from datetime import timedelta
    from wms.db import NestedTransactionError, init_db, make_engine, session_scope
    from wms.services import audit
    eng = make_engine(f"sqlite:///{tmp_path / 'au.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "X", "code": "K1"})
        q = catalog.save_product(s, None, {"brand": "X", "code": "K2"})
        stock.add_location(s, "ANA:A1-1")
        stock.receive(s, p.id, 40, user="ali")                                 # waiting in receiving (package)
        bad = stock.receive(s, p.id, 40, to_addr="ANA:A1-1", user="ali")       # receipt instead of putaway
        stock.putaway(s, p.id, 40, "ANA:GIRIS", "ANA:A1-1", user="ali")         # the right way: not suspicious
        stock.receive(s, q.id, 10, to_addr="ANA:A1-1", user="ali")             # q not in receiving: not suspicious
        i1 = stock.issue(s, q.id, 2, "ANA:A1-1", user="ali", ref="Hat 1")
        i2 = stock.issue(s, q.id, 2, "ANA:A1-1", user="ali", ref="Hat 1")       # the same right after
        stock.issue(s, q.id, 2, "ANA:A1-1", user="ali", ref="Hat 2")            # another machine: not a duplicate
        bad, i1, i2 = bad.id, i1.id, i2.id
        pid, qid, qsku = p.id, q.id, q.sku
    fs = audit.audit_database(eng)
    codes = [f["code"] for f in fs]
    rwe = [f for f in fs if f["code"] == "RECEIVE_WHILE_ENTRY"]
    assert len(rwe) == 1 and rwe[0]["ids"] == [bad] and rwe[0]["severity"] == "warning"
    dup = [f for f in fs if f["code"] == "DUPLICATE"]
    assert len(dup) == 1 and dup[0]["ids"] == [i1, i2]
    assert "LEDGER" not in codes and "MULTI_LOC" not in codes and "HEALTH" not in codes
    with session_scope(eng) as s:                                               # an undone one is not suspicious
        stock.cancel_operation(s, bad, "ali", any_user=True)
        stock.cancel_operation(s, i2, "ali", any_user=True)
    codes = [f["code"] for f in audit.audit_database(eng)]
    assert "RECEIVE_WHILE_ENTRY" not in codes and "DUPLICATE" not in codes
    # waiting in receiving for a long time
    with session_scope(eng) as s:
        stock.receive(s, qid, 3, batch="", user="ali")
    later = audit.audit_database(eng, now=__import__("datetime").datetime.now() + timedelta(days=10))
    assert any(f["code"] == "ENTRY_WAITING" and f["sku"] == qsku for f in later)
    # nested write transaction: an immediate clear error instead of a 15 s lock
    import time
    t = time.time()
    with pytest.raises(NestedTransactionError):
        with session_scope(eng) as s1:
            s1.get(Product, pid)
            with session_scope(eng) as s2:
                s2.get(Product, pid)
    assert time.time() - t < 3
    eng.dispose()


def test_product_defined_addresses_rule(tmp_path):
    """A product only goes to its assigned shelf; with no assignment in the warehouse the first putaway assigns it; undo is
    allowed; a location still holding stock cannot be removed from the assignment. A lot code finds the product /
    location."""
    from wms.db import init_db, make_engine, session_scope
    from wms.services import labels
    eng = make_engine(f"sqlite:///{tmp_path / 'pl.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "X", "code": "D1"})
        for a in ("ANA:A1-1", "ANA:A1-2", "KUCUK:K1-1"):
            stock.add_location(s, a)
        pa = stock.receive(s, p.id, 6, user="ali").batch                       # two packages
        pb = stock.receive(s, p.id, 4, user="ali").batch
        assert stock.allowed_targets(s, p.id, "ANA") is None                  # no assignment
        stock.putaway(s, p.id, 6, "ANA:GIRIS", "ANA:A1-1", batch=pa, user="ali")       # the first putaway assigns
        assert stock.product_addresses(s, p.id) == ["ANA:A1-1"]
        with pytest.raises(stock.StockError, match="tanımlı adresine"):
            stock.putaway(s, p.id, 4, "ANA:GIRIS", "ANA:A1-2", batch=pb, user="ali")
        with pytest.raises(stock.StockError, match="tanımlı adresine"):
            stock.adjust_to(s, p.id, "ANA:A1-2", 3, user="ali")               # not put on another shelf in a count either
        m2 = stock.relocate(s, p.id, 2, "ANA:A1-1", "KUCUK:K1-1", user="ali")  # first in the line-side store: assigns
        assert set(stock.product_addresses(s, p.id)) == {"ANA:A1-1", "KUCUK:K1-1"}
        with pytest.raises(stock.StockError, match="stoğu var"):
            stock.set_product_addresses(s, p.id, ["ANA:A1-2"])                 # stock is held in A1-1
        stock.set_product_addresses(s, p.id, ["ANA:A1-1", "ANA:A1-2", "KUCUK:K1-1"])
        stock.putaway(s, p.id, 4, "ANA:GIRIS", "ANA:A1-2", batch=pb, user="ali")   # now assigned
        with pytest.raises(stock.StockError, match="raf"):
            stock.set_product_addresses(s, p.id, ["ANA:GIRIS"])
        stock.cancel_operation(s, m2.id, "ali", any_user=True)                 # undo is not caught by the rule
        assert stock.balance(s, p.id, stock.get_location(s, "ANA:A1-1").id) == 6
        lot = s.scalar(select(Movement.batch).where(Movement.type == "PUTAWAY", Movement.to_loc_id ==
                                                    stock.get_location(s, "ANA:A1-2").id))
        found = stock.find_lot(s, lot)
        assert found["location"] == "ANA:A1-2" and found["qty"] == 4 and found["sku"] == p.sku
        assert labels.parse_scan(lot) == ("lot", lot)
        assert labels.parse_scan(lot + "01") == ("lot", lot + "01")              # sub-lot (+2 digits)
        assert labels.parse_scan("261110-1232-01-1") == ("lot", "261110-1232-01-1")   # the old format is read too
        assert catalog.resolve_product(s, lot).id == p.id
        defs = stock.all_definitions(s)
        assert stock.can_place(defs, p.id, "ANA:A1-2") and not stock.can_place(defs, p.id, "ANA:B9-9")
        assert stock.can_place(defs, p.id, "ANA:GIRIS", "GIRIS")
    eng.dispose()


def test_receiving_to_other_warehouse_shelf_follows_lot_rule(tmp_path):
    """A move from the receiving area to a shelf of ANOTHER warehouse (ANA:GIRIS → KUCUK shelf) also follows the putaway
    rule: unlotted stock cannot go, a package is not split. (A gap found by the long random scan: address transfer
    escaped through this path.)"""
    from wms.db import init_db, make_engine, session_scope
    eng = make_engine(f"sqlite:///{tmp_path / 'x.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "X", "code": "XW"})
        stock.add_location(s, "KUCUK:K1-1")
        stock.receive(s, p.id, 6, batch="", user="ali")                         # unlotted
        lot = stock.receive(s, p.id, 4, user="ali").batch
        gir, k11 = stock.get_location(s, "ANA:GIRIS").id, stock.get_location(s, "KUCUK:K1-1").id
        for call in (lambda: stock.relocate(s, p.id, 6, "ANA:GIRIS", "KUCUK:K1-1", batch="", user="ali"),
                     lambda: stock.relocate(s, p.id, 2, "ANA:GIRIS", "KUCUK:K1-1", batch=lot, user="ali"),
                     lambda: stock.move_address(s, "ANA:GIRIS", "KUCUK:K1-1", [(p.id, "", 6)], user="ali")):
            with pytest.raises(stock.StockError, match="[Pp]arti"):
                call()
        assert stock.balance(s, p.id, k11) == 0
        m = stock.relocate(s, p.id, 4, "ANA:GIRIS", "KUCUK:K1-1", batch=lot, user="ali")   # the whole package: allowed
        assert m.type == "TRANSFER_OUT" and m.batch == lot and stock.balance(s, p.id, k11, lot) == 4
        assert stock.balance(s, p.id, gir, "") == 6 and stock.verify_balances(s) == []
    eng.dispose()
