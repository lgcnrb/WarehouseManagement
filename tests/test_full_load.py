# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""The one-time load: one workbook → shelves, products, stock. Once only, all or nothing, file = balance = ledger."""
import threading
from collections import defaultdict
from datetime import date, datetime, timedelta

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from load_helpers import PASSWORD, check, content, counts, database, errors, form, new_db, picture_file, run, sound
from wms import authz
from wms.config import LOAD_ACTION, LOAD_REF
from wms.db import init_db, session_scope
from wms.errors import DomainError
from wms.models import AuditLog, Location, Movement, Product, StockBalance
from wms.services import auth, catalog, full_load, maintenance, snapshot, stock

@pytest.fixture
def e(tmp_path, monkeypatch):
    yield from database(tmp_path, monkeypatch)


def test_load_creates_everything_and_stock_matches(e, tmp_path):
    soon = date.today() + timedelta(days=90)
    data = form(e, tmp_path,
                [{"main": "a-1-1", "main_qty": 10, "small_qty": "4", "low": 2, "high": 20},
                 {"main": "A-1-1", "main_qty": 0}, {"main": "A-1-2"}, {"main_qty": "2,5", "unit": "kg"}],
                extra=[["K-1", "Ana depo", "A-1-3", 3], ["K-1", "Ana depo", "A-1-1", 6, soon]],
                shelves=[["Küçük depo", "B-9"]], machines=[["Örnek pres", "Hat 1"]])
    res = check(e, data)
    assert (res["errors"], res["new"], res["records"], res["machines"]) == (0, 4, 5, 1)
    assert res["total"] == {"adet": 23, "kg": 2.5}
    assert [u["title"].split(" · ")[-1] for u in res["unknown"]] == ["Örnek kayış 3"]       # 0 is a quantity, empty is not
    assert res["shelves"] == ["ANA:A-1-1", "ANA:A-1-2", "ANA:A-1-3"]
    assert any("giriş alanına" in i["note"] for i in res["issues"])
    assert counts(e)[0] == 0                                                                 # the check writes nothing
    out = run(e, data)
    assert out["backup"]["path"].is_file() and out["backup"]["second"].is_file()
    got = {(name, place, exp): q for (_sku, name, place, exp), q in content(e).items()}
    assert got == {("Örnek kayış 1", "ANA:A-1-1", None): 10, ("Örnek kayış 1", "KUCUK:STOK", None): 4,
                   ("Örnek kayış 1", "ANA:A-1-3", None): 3, ("Örnek kayış 1", "ANA:A-1-1", soon): 6,
                   ("Örnek kayış 4", "ANA:GIRIS", None): 2.5}
    with session_scope(e) as s:
        ids = {p.name: p.id for p in s.scalars(select(Product))}
        assert stock.product_addresses(s, ids["Örnek kayış 3"]) == ["ANA:A-1-2"]
        assert stock.get_rules(s)[ids["Örnek kayış 1"], "ANA"] == (2, 20)
        assert {m["name"] for m in maintenance.list_machines(s)} == {"Örnek pres"}
        assert {(m.type, m.ref, m.user) for m in s.scalars(select(Movement))} == {("RECEIVE", LOAD_REF, "yonetici")}
        rec = full_load.record(s)
        assert (rec["name"], rec["sha"]) == (out["backup"]["name"], out["backup"]["sha"])
    sound(e)


def test_lot_codes(e, tmp_path):
    """Same product = same code (sub-lots on its other shelves), another product or expiry date = another code."""
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": 5, "small_qty": 2}, {"main": "A-1", "main_qty": 7}],
                extra=[["K-1", "Ana depo", "A-2", 1], ["K-1", "Ana depo", "A-2", 1, "31.12.2090"]])
    run(e, data)
    with session_scope(e) as s:
        lots = defaultdict(list)
        for m in s.scalars(select(Movement).order_by(Movement.id)):
            lots[m.product_id, m.expiry].append(m.batch)
        roots = []
        for batches in lots.values():
            assert len(batches[0]) == 14 and batches[0].isdigit()
            assert batches[1:] == [f"{batches[0]}{n:02d}" for n in range(1, len(batches))]
            roots.append(batches[0])
        assert sorted(map(len, lots.values())) == [1, 1, 3] and len(set(roots)) == 3


@pytest.mark.parametrize("rows, extra, shelves, text", [
    ([{"main": "A-1", "main_qty": -1}], [], [], "eksi olamaz"),
    ([{"main": "A-1", "main_qty": "10 adet"}], [], [], "sayı olmalı"),
    ([{"main": "A-1", "main_qty": "1.000"}], [], [], "belirsiz"),
    ([{"main": "A-1", "main_qty": 1.5}], [], [], "tam sayı olmalı"),
    ([{"main": "A-1", "main_qty": 0.0004, "unit": "kg"}], [], [], "ondalık basamak"),
    ([{"main": datetime(2026, 2, 1), "main_qty": 1}], [], [], "tarihe çevirmiş"),
    ([{"main": "KUCUK:A-1", "main_qty": 1}], [], [], "başka depoya ait"),
    ([{"main": "A 1?", "main_qty": 1}], [], [], "Raf kodu hatalı"),
    ([{"main": "A-1", "main_qty": 1}, {"main": "A1", "main_qty": 1}], [], [], "iki türlü"),
    ([{"main": "A-1-2"}], [], [["Ana depo", "A-01-2"]], "iki türlü"),
    ([{"main": "A-1", "main_qty": 1}], [["K-1", "Ana depo", "A-1", 1]], [], "ikinci kez"),
    ([{"main_qty": 1}], [["K-1", "Ana depo", "GIRIS", 1]], [], "ikinci kez"),
    ([{}], [["K-9", "Ana depo", "A-1", 1]], [], "Ürün bulunamadı"),
    ([{}], [["K-1", "Depo 3", "A-1", 1]], [], "Depo:"),
    ([{}], [["K-1", "Ana depo", "A-1", None, "31.12.2090"]], [], "miktar boş"),
    ([{}], [["K-1", "Ana depo", "A-1", 1, "yakında"]], [], "tarih olmalı"),
    ([{}], [["", "Ana depo", "A-1", 1]], [], "Ürün boş"),
    ([{"name": "Aynı ad"}, {"name": "Aynı ad"}], [["Aynı ad", "Ana depo", "A-1", 1]], [], "Birden çok ürüne"),
    ([{"low": 5, "high": 2}], [], [], "küçük olamaz"),
    ([{"high": 2}], [], [], "min boş"),
    ([{"name": None, "code": None, "brand": None, "cat": None, "unit": None, "main_qty": 4}], [], [], "ürün yok"),
    ([{"cat": "Olmayan", "main_qty": 4}], [], [], "kategorisi yok"),
])
def test_any_error_stops_the_whole_load(e, tmp_path, rows, extra, shelves, text):
    data = form(e, tmp_path, [*rows, {"code": "SAĞLAM", "name": "Sağlam satır", "main": "C-1", "main_qty": 5}], extra, shelves)
    assert any(text in n for n in errors(e, data)), errors(e, data)
    before = counts(e)
    with pytest.raises(DomainError, match="hiçbir şey yüklenmedi"):
        run(e, data)
    assert counts(e) == before
    assert not list(snapshot.folders()[0].glob("*")) if snapshot.folders()[0].exists() else True
    with session_scope(e) as s:
        assert full_load.status(s)["open"]


def test_similar_shelf_codes_that_are_different_places(e, tmp_path):
    assert full_load.shelf_key("Z-1-12") != full_load.shelf_key("Z-11-2")
    data = form(e, tmp_path, [{"main": "Z-1-12", "main_qty": 1}, {"main": "Z-11-2", "main_qty": 1}])
    assert errors(e, data) == []


def test_system_location_is_not_a_shelf(e, tmp_path):
    with session_scope(e) as s:
        code = s.scalar(select(Location.code).where(Location.kind.not_in(("NORMAL", "GIRIS"))))
    with session_scope(e) as s:
        loc = s.scalar(select(Location).where(Location.code == code))
        wh = loc.warehouse.code
    if wh in full_load.WAREHOUSES:
        assert any("sistem adresidir" in x for x in errors(e, form(e, tmp_path, [{}], shelves=[[full_load.WAREHOUSES[wh], code]])))


def test_changed_sheets_and_titles_are_refused(e, tmp_path):
    def rename_sheet(wb):
        wb["Ek stok"].title = "Ek stoklar"

    def rename_column(wb):
        ws = wb["Veri Girişi"]
        next(c for c in ws[3] if c.value == "Ana depo miktarı").value = "Miktar"

    def rename_extra(wb):
        wb["Ek stok"]["D3"] = "Adet"
    for change, text in ((rename_sheet, "Ek stok"), (rename_column, "miktar sütunları"), (rename_extra, "başlıkları")):
        with pytest.raises(full_load.FullLoadError, match=text):
            check(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 1}], change=change))


def test_unknown_column_is_reported_but_an_information_column_is_not(e, tmp_path):
    def change(wb):
        ws = wb["Veri Girişi"]
        ws.cell(3, ws.max_column + 1).value = "Eski miktar (bilgi, yüklenmez)"
        ws.cell(4, ws.max_column).value = 99
        ws.cell(3, ws.max_column + 1).value = "Renk"
    res = check(e, form(e, tmp_path, [{"main": "A-1"}], change=change))
    assert [i["title"] for i in res["issues"] if "tanınmadı" in i["note"]] == ["Renk"]
    assert res["records"] == 0 and len(res["unknown"]) == 1


def test_only_once(e, tmp_path):
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": 5}])
    run(e, data)
    before, n = content(e), counts(e)[2]
    with pytest.raises(full_load.FullLoadError, match="tarihinde yapıldı"):
        run(e, data)
    with session_scope(e) as s:                                        # the database refuses it as well
        pid, loc = s.execute(select(StockBalance.product_id, StockBalance.location_id)).first()
        full = s.get(Location, loc).full_code
    for write in (lambda s: stock.receive(s, pid, 1, "ANA", to_addr=full, ref=LOAD_REF),
                  lambda s: auth.audit(s, "x", LOAD_ACTION, "ikinci")):
        with pytest.raises(Exception, match="yalnız"), session_scope(e) as s:
            write(s)
            s.flush()
    assert content(e) == before and counts(e)[2] == n
    sound(e)


def test_a_load_without_stock_does_not_use_up_the_load(e, tmp_path):
    """1.9.0: a workbook without quantities closed the load, and no stock could be loaded any more."""
    rows = [{"main": "A-1"}, {"main": "A-2", "main_qty": 0}]
    for _ in range(2):                                                 # as often as needed
        out = run(e, form(e, tmp_path, rows))
        assert out["records"] == 0
        with session_scope(e) as s:
            assert full_load.status(s)["open"] and s.scalar(select(Movement.id)) is None
            assert s.scalar(select(AuditLog.id).where(AuditLog.action == LOAD_ACTION)) is None
            assert full_load.record(s)["name"] == out["backup"]["name"]
    run(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 5}, {"main": "A-2", "main_qty": 7}]))
    assert sorted(content(e).values()) == [5, 7]
    with session_scope(e) as s:
        assert not full_load.status(s)["open"]
    with pytest.raises(full_load.FullLoadError, match="tarihinde yapıldı"):
        run(e, form(e, tmp_path, rows))
    sound(e)


def old_empty_load(engine):
    """A database of 1.9.0 (schema 31) whose only load had no quantities: the audit record cannot be deleted."""
    with engine.begin() as c:
        for name in ("trg_audit_load_has_stock", "trg_movement_load_once", "trg_audit_load_once"):
            c.exec_driver_sql(f"DROP TRIGGER {name}")
        c.exec_driver_sql("CREATE TRIGGER trg_movement_load_once BEFORE INSERT ON movement WHEN EXISTS (SELECT 1 FROM "
                          f"audit_log WHERE action = '{LOAD_ACTION}') BEGIN SELECT RAISE(ABORT, 'WMS: old guard'); END")
        c.exec_driver_sql("CREATE TRIGGER trg_audit_load_once BEFORE INSERT ON audit_log WHEN NEW.action = "
                          f"'{LOAD_ACTION}' AND EXISTS (SELECT 1 FROM audit_log WHERE action = '{LOAD_ACTION}') "
                          "BEGIN SELECT RAISE(ABORT, 'WMS: old guard'); END")
        c.exec_driver_sql("PRAGMA user_version = 31")
    with session_scope(engine) as s:
        auth.audit(s, "yonetici", LOAD_ACTION, "0 stok kaydı, 20 yeni raf, 0 yeni ürün · yedek=x.zip sha=" + "0" * 64)


def test_stock_can_be_loaded_after_an_empty_load_of_1_9_0(e, tmp_path):
    old_empty_load(e)
    init_db(e)                                                         # the update
    with session_scope(e) as s:
        assert full_load.status(s)["open"]
    out = run(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 5}]))
    assert list(content(e).values()) == [5]
    with session_scope(e) as s:
        assert full_load.record(s)["name"] == out["backup"]["name"] and not full_load.status(s)["open"]
        pid = s.scalar(select(Product.id))
    for write in (lambda s: stock.receive(s, pid, 1, ref=LOAD_REF),
                  lambda s: auth.audit(s, "x", LOAD_ACTION, "1 stok kaydı, ikinci")):
        with pytest.raises(Exception, match="yalnız"), session_scope(e) as s:
            write(s)
            s.flush()
    sound(e)


def test_the_database_refuses_a_load_record_without_stock(e):
    for detail in ("0 stok kaydı, 5 yeni raf", "10 stok kaydı, 5 yeni raf"):
        with pytest.raises(Exception, match="Stok yüklenmeden"), session_scope(e) as s:
            auth.audit(s, "x", LOAD_ACTION, detail)
            s.flush()


def test_closed_after_a_normal_receipt(e, tmp_path):
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": 5}])
    with session_scope(e) as s:
        p = catalog.save_product(s, None, {"code": "X-1", "name": "Örnek"})
        stock.receive(s, p.id, 3)
    with pytest.raises(full_load.FullLoadError, match="Stok hareketi"):
        run(e, data)
    with pytest.raises(Exception, match="hiç stok hareketi yokken"), session_scope(e) as s:
        auth.audit(s, "x", LOAD_ACTION, "")
        s.flush()
    assert counts(e)[2] == 1


def test_password_is_checked_before_anything_else(e, tmp_path, monkeypatch):
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": 5}])
    for name in ("rehearse", "_plan"):
        monkeypatch.setattr(full_load, name, lambda *a, **k: pytest.fail("ran without the password"))
    monkeypatch.setattr(snapshot, "create", lambda *a, **k: pytest.fail("backup without the password"))
    with pytest.raises(auth.AuthError, match="yalnız yönetici"):
        full_load.run(e, "operator", PASSWORD, data)
    with pytest.raises(auth.AuthError, match="yalnız yönetici"):
        full_load.run(e, "yok", PASSWORD, data)
    for _ in range(auth.MAX_FAILED_LOGINS):
        with pytest.raises(auth.AuthError, match="Parola hatalı"):
            full_load.run(e, "yonetici", "yanlis", data)
    with pytest.raises(auth.AuthError, match="Çok fazla"):             # locked, also with the right password
        run(e, data)
    assert counts(e)[2] == 0


def test_only_the_administrator(e, tmp_path):
    data = form(e, tmp_path, [{}])
    for role in ("ENGINEER", "OPERATOR", "VIEWER"):
        with authz.acting(role, "x"), session_scope(e) as s:
            with pytest.raises(DomainError, match="Yetkiniz yok"):
                full_load.check(s, data)
            with pytest.raises(DomainError, match="Yetkiniz yok"):
                full_load.workbook(s, str(tmp_path / "x.xlsx"))


def test_failures_change_nothing(e, tmp_path, monkeypatch):
    folder = tmp_path / "Resimler"
    picture_file(folder, "K-1.jpg")
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": 5}, {"main": "A-2", "main_qty": 6}])
    before = counts(e)

    def nothing():
        assert counts(e) == before
        assert not maintenance.PHOTO_DIR.exists() or not list(maintenance.PHOTO_DIR.iterdir())

    def no_backup(*a):
        raise snapshot.SnapshotError("Yedek alınamadı")
    with monkeypatch.context() as m:
        m.setattr(snapshot, "create", no_backup)
        with pytest.raises(snapshot.SnapshotError):
            run(e, data, folder=folder)
    nothing()
    real, calls = full_load._verify, []

    def second_fails(s, expected):                                     # the rehearsal passes, the real load does not
        real(s, expected)
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("power cut")
    with monkeypatch.context() as m:
        m.setattr(full_load, "_verify", second_fails)
        with pytest.raises(RuntimeError):
            run(e, data, folder=folder)
    assert len(calls) == 2
    nothing()
    with pytest.raises(full_load.FullLoadError, match="iptal"):
        run(e, data, folder=folder, progress=lambda text, *a: not text.startswith("Resimler"))
    nothing()
    create = snapshot.create

    def someone_writes(engine, reason):
        out = create(engine, reason)
        with session_scope(engine) as s:
            stock.add_location(s, "ANA:X-1")
        return out
    with monkeypatch.context() as m:
        m.setattr(snapshot, "create", someone_writes)
        with pytest.raises(full_load.FullLoadError, match="Yedekten sonra"):
            run(e, data, folder=folder)
    assert counts(e)[2] == 0
    out = run(e, data, folder=folder)                                  # and then it works
    assert out["photos_saved"] == 1
    sound(e)


def test_wrong_result_is_rolled_back(e, tmp_path, monkeypatch):
    """A quantity that is not the file's is found by the comparison, even with ledger = balance."""
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": 5}])
    real = stock.receive
    monkeypatch.setattr(stock, "receive", lambda s, pid, qty, *a, **k: real(s, pid, qty + 1, *a, **k))
    with pytest.raises(full_load.FullLoadError, match="Excel ile aynı değil"):
        run(e, data)
    assert counts(e)[2] == 0


def test_two_loads_at_the_same_time(e, tmp_path):
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": 5}])
    results, gate = [], threading.Barrier(2)

    def work():
        gate.wait()
        try:
            run(e, data)
            results.append("ok")
        except Exception as ex:
            results.append(str(ex))
    threads = [threading.Thread(target=work) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results.count("ok") == 1, results
    assert list(content(e).values()) == [5]
    sound(e)


def test_load_record_cannot_be_undone_and_is_not_a_delivery(e, tmp_path):
    run(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 5}]))
    with session_scope(e) as s:
        m = s.scalar(select(Movement))
        with pytest.raises(stock.StockError, match="sayımla düzeltin"):
            stock.reverse_movement(s, m.id, user="yonetici")
        assert stock.avg_receipt(s, m.product_id) == 0
    sound(e)


def test_download_and_load_again_gives_the_same_stock(e, tmp_path):
    """Two-way: what is stored → workbook → an empty application. Stock codes stay (printed labels), gaps included."""
    soon = date.today() + timedelta(days=60)
    run(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 10, "small_qty": 4, "low": 1, "high": 9},
                              {"main": "A-2", "main_qty": 7}, {"main": "A-3"}, {"main_qty": 3}, {"code": None, "main_qty": 0}],
                extra=[["K-1", "Ana depo", "A-9", 2], ["K-2", "Ana depo", "A-2", 5, soon], ["K-2", "Küçük depo", "B-2", 1, soon]]))
    with session_scope(e) as s:                                        # a code in the middle is no longer used
        p = s.scalar(select(Product).where(Product.code == "K-3"))
        catalog.save_product(s, p.id, {**catalog.product_dict(p), "name": p.name, "active": False})
    path = tmp_path / "out.xlsx"
    with session_scope(e) as s:
        full_load.workbook(s, str(path))
        rules = {(s.get(Product, pid).sku, wh): v for (pid, wh), v in stock.get_rules(s).items()}
        shelves = {x.full_code for x in s.scalars(select(Location).where(Location.kind == "NORMAL"))}
    other = new_db(tmp_path / "other.db")
    try:
        res = check(other, path.read_bytes())
        assert res["errors"] == 0, res["issues"]
        run(other, path.read_bytes())
        assert content(other) == content(e) and len(content(e)) == 7
        with session_scope(other) as s:
            assert {(s.get(Product, pid).sku, wh): v for (pid, wh), v in stock.get_rules(s).items()} == rules
            assert {x.full_code for x in s.scalars(select(Location).where(Location.kind == "NORMAL"))} == shelves
        sound(other)
    finally:
        other.dispose()


def test_a_new_row_never_takes_a_kept_stock_code(e, tmp_path):
    data = form(e, tmp_path, [{"main_qty": 1}, {"sku": "KYS-0001", "main_qty": 2}, {"sku": "KYS-0007", "main_qty": 3}])
    assert errors(e, data) == []
    run(e, data)
    skus = {name: sku for (sku, name, _p, _x) in content(e)}
    assert skus["Örnek kayış 2"] == "KYS-0001" and skus["Örnek kayış 3"] == "KYS-0007"
    assert skus["Örnek kayış 1"] not in ("KYS-0001", "KYS-0007")
    again = form(new := new_db(tmp_path / "n.db"), tmp_path, [{"sku": "KYS-0001"}, {"sku": "kys-0001"}])
    assert any("Aynı stok kodu" in x for x in errors(new, again))
    with session_scope(new) as s:                                      # with products: an unknown code is a mistake
        catalog.save_product(s, None, {"code": "X-1", "name": "Örnek"})
    assert any("Stok kodu bulunamadı" in x for x in errors(new, again))
    new.dispose()


def test_ifs_codes_of_the_load_wait_for_the_administrator(e, tmp_path):
    from wms.services import op_warnings
    code = "1-02-03-00000-00001"
    run(e, form(e, tmp_path, [{"ifs": code, "main": "A-1", "main_qty": 5}]))
    with session_scope(e) as s:
        p = s.scalar(select(Product))
        assert (p.ifs, p.ifs_request, p.ifs_request_by) == ("", code, "yonetici")
        assert code in op_warnings.warnings(s, "transfer", p.id, 1)[0]
        full_load.workbook(s, str(tmp_path / "out.xlsx"))
    other = new_db(tmp_path / "o.db")                                  # the waiting code is in the download as well
    run(other, (tmp_path / "out.xlsx").read_bytes())
    with session_scope(other) as s:
        assert s.scalar(select(Product.ifs_request)) == code
    other.dispose()
    sound(e)


def test_stock_outside_the_shelves_is_listed_not_lost(e, tmp_path):
    run(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 10, "small_qty": 4}]))
    with session_scope(e) as s:
        stock.to_area(s, s.scalar(select(Product.id)), 4, "KUCUK:STOK")
        full_load.workbook(s, str(tmp_path / "out.xlsx"))
    ws = load_workbook(tmp_path / "out.xlsx")[full_load.OUTSIDE]
    assert [c.value for c in ws[4]][4] in (4, "4")
    sound(e)


def test_pictures_come_with_the_workbook_and_go_back(e, tmp_path):
    folder = tmp_path / "Resimler"
    picture_file(folder, "K-1.jpg")
    picture_file(folder, "K-1_etiket.jpg")
    out = run(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 1}]), folder=folder)
    assert out["photos_saved"] == 2
    with session_scope(e) as s:
        full_load.workbook(s, str(tmp_path / "pics.xlsx"), pictures=True)
    other = new_db(tmp_path / "other.db")
    res = run(other, (tmp_path / "pics.xlsx").read_bytes())
    assert (res["photos_saved"], res["photo_errors"]) == (2, [])
    with session_scope(other) as s:
        p = s.scalar(select(Product))
        assert maintenance.photo_path(p, 1) and maintenance.photo_path(p, 2)
    other.dispose()


def test_the_report_lists_problems_and_missing_quantities(e, tmp_path):
    res = check(e, form(e, tmp_path, [{"main": "A-1", "main_qty": -1}, {"main": "A-2"}]))
    assert [u["row"] for u in res["unknown"]] == [5]                   # a wrong quantity is an error, not an empty one
    ws = load_workbook(full_load.save_report(res, str(tmp_path / "r.xlsx"))).active
    text = [" ".join(str(c) for c in r) for r in ws.iter_rows(values_only=True)]
    assert any("eksi olamaz" in t for t in text) and any("Stok girilmeyecek" in t for t in text)


# ---------------------------------------------------------------- the full backup
def test_snapshot_is_complete_and_a_changed_one_is_refused(e, tmp_path):
    maintenance.PHOTO_DIR.mkdir()
    (maintenance.PHOTO_DIR / "x.jpg").write_bytes(b"jpeg")
    b = snapshot.create(e, "test")
    assert snapshot.file_hash(b["path"]) == snapshot.file_hash(b["second"]) == b["sha"]
    assert snapshot.verify(b["path"])["photos"] == 1
    (maintenance.PHOTO_DIR / "x.jpg").unlink()
    assert snapshot.restore_photos(b["path"]) == 1 and (maintenance.PHOTO_DIR / "x.jpg").read_bytes() == b"jpeg"
    b["path"].write_bytes(b["path"].read_bytes()[:-50])
    assert snapshot.find(b["name"], b["sha"]) == b["second"]           # the other copy is used
    b["second"].unlink()
    with pytest.raises(snapshot.SnapshotError, match="bulunamadı"):
        snapshot.find(b["name"], b["sha"])
    with pytest.raises(snapshot.SnapshotError, match="Geçersiz"):
        snapshot.find("../x.zip", b["sha"])


def test_the_second_backup_is_outside_the_data_folder():
    from wms.config import DATA_DIR
    first, second = snapshot.folders()
    assert DATA_DIR in first.parents and DATA_DIR not in second.parents


def test_legacy_small_shelves_import_into_shared_stock(e, tmp_path):
    def legacy(wb):
        sheet = wb["Veri Girişi"]
        col = sheet.max_column + 1
        sheet.cell(3, col, "Küçük depo rafı")
        sheet.cell(4, col, "K1-1")

    data = form(e, tmp_path, [{"small_qty": 4}],
                extra=[["K-1", "Küçük depo", "K2-1", 2]], change=legacy)
    assert not errors(e, data)
    run(e, data)
    assert {(place, qty) for (_, _, place, _), qty in content(e).items()} == {("KUCUK:STOK", 6)}
    sound(e)


def test_numbered_dotted_categories_skus_and_qr_labels(e, tmp_path):
    """Numbered category prefixes (01.1.02) and dotted SKUs (01.1.02-0001) load, generate, and scan cleanly."""
    from wms.services import labels as lab

    def add_numbered_cats(wb):
        ws = wb["Kategoriler"]
        ws.append(["01.1.01 SCR ve Tristör Güç Kontrolörleri", "Nominal akım", "Sayı", "A"])
        ws.append(["01.1.02 Katı Hal Röleleri (SSR)", "Nominal akım", "Sayı", "A"])

    data = form(
        e, tmp_path,
        [{"sku": "01.1.02-0001", "cat": "01.1.02 Katı Hal Röleleri (SSR)",
          "code": "ORNEK-SSR-40", "name": "Örnek SSR 40 A", "main": "A-1", "main_qty": 3}],
        change=add_numbered_cats,
    )
    assert errors(e, data) == []
    run(e, data)
    with session_scope(e) as s:
        cats = {c["name"]: c for c in catalog.list_categories(s)}
        assert "01.1.01 SCR ve Tristör Güç Kontrolörleri" in cats
        assert cats["01.1.01 SCR ve Tristör Güç Kontrolörleri"]["prefix"] == "01.1.01"
        assert cats["01.1.02 Katı Hal Röleleri (SSR)"]["prefix"] == "01.1.02"
        p = catalog.by_code(s, "01.1.02-0001")
        assert p is not None and p.sku == "01.1.02-0001"
        p2 = catalog.save_product(s, None, {
            "name": "Örnek SSR 60 A", "code": "ORNEK-SSR-60",
            "category_id": cats["01.1.02 Katı Hal Röleleri (SSR)"]["id"],
        })
        assert p2.sku == "01.1.02-0002"

    payload = lab.item_payload("01.1.02-0001", "26120714000001", 3, "ORNEK-SSR-40")
    kind, parsed = lab.parse_scan(payload)
    assert kind == "item" and parsed["sku"] == "01.1.02-0001" and parsed["qty"] == 3
    # US-layout scanner on Turkish-Q keyboard turns '.' → 'ç', '-' → '*', '&' → '/'
    trq = "01ç1ç02*0001/ORNEK*SSR*40/26120714000001/3"
    assert lab.parse_scan(trq)[1]["sku"] == "01.1.02-0001"
    sound(e)
