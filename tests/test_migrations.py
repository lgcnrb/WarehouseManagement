"""Schema migration matrix: a database full of data is upgraded from every old schema version (0 … current-1) to the
current one.

For each starting version, things NOT YET present in that version are removed (guards, seals, current stock table),
then init_db runs. Expected: schema current, health clean, stock quantities identical, current stock = ledger, both
seal chains intact, a pre-migration backup taken, a second init_db changes nothing (repeatable)."""
import shutil
import sqlite3

import pytest

from wms import db, seal
from wms.db import SCHEMA_VERSION, health_check, init_db, make_engine, schema_version, session_scope
from wms.models import Product
from wms.services import auth, catalog, counting, stock


def _snapshot(path):
    c = sqlite3.connect(path)
    try:
        rows = c.execute("SELECT product_id, batch, ROUND(SUM(CASE WHEN to_loc_id IS NOT NULL THEN qty ELSE 0 END)"
                         " - SUM(CASE WHEN from_loc_id IS NOT NULL THEN qty ELSE 0 END), 6) FROM movement"
                         " GROUP BY product_id, batch ORDER BY 1, 2").fetchall()
        return rows, c.execute("SELECT COUNT(*) FROM movement").fetchone()[0], \
            c.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
    finally:
        c.close()


@pytest.fixture(scope="module")
def source_db(tmp_path_factory):
    """Realistic data: receipt (several packages), putaway, area, consumption, return, count, undo, user logins."""
    d = tmp_path_factory.mktemp("kaynak")
    path = d / "kaynak.db"
    e = make_engine(f"sqlite:///{path}")
    init_db(e)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "A", "ADMIN", "Parola1234")
        auth.authenticate(s, "admin", "Parola1234")
        a = catalog.save_product(s, None, {"brand": "X", "code": "A", "name": "Rulman"}).id
        b = catalog.save_product(s, None, {"brand": "X", "code": "B", "name": "Kayış"}).id
        for ad in ("ANA:A1-1", "ANA:A1-2", "KUCUK:STOK"):
            stock.add_location(s, ad)
        lots = [m.batch for m in (stock.receive(s, a, 10, user="admin") for _ in range(3))]
        for lot in lots[:2]:
            stock.putaway(s, a, 10, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="admin")
        lb = stock.receive(s, b, 5, user="admin").batch
        stock.putaway(s, b, 5, "ANA:GIRIS", "ANA:A1-2", batch=lb, user="admin")
        stock.relocate(s, a, 4, "ANA:A1-1", "KUCUK:STOK", user="admin")
        stock.relocate(s, a, 6, "ANA:A1-1", "KUCUK:STOK", user="admin")     # flow: main → line-side → area
        stock.to_area(s, a, 6, "KUCUK:STOK", user="admin")
        stock.area_take(s, a, stock.DEFAULT_AREA, 2, consume=True, user="admin", ref="Pres 3")
        stock.area_take(s, a, stock.DEFAULT_AREA, 4, consume=False, return_wh="ANA", user="admin")
        m = stock.issue(s, b, 1, "ANA:A1-2", user="admin", ref="Hat 1")
        stock.cancel_operation(s, m.id, "admin", any_user=True)
        cid = counting.open_counts(s, ["ANA:A1-2"], "admin")[0]
        counting.submit(s, cid, [(b, lb, 4)], "admin")
    with session_scope(e) as s:
        assert stock.verify_balances(s) == [] and seal.verify(s)["ok"] and seal.verify(s, seal.AUDIT)["ok"]
    e.dispose()
    return path


def _downgrade(path, v):
    """Removes what version v did not have (imitates a database left over from that version)."""
    c = sqlite3.connect(path)
    if v < 16:
        c.execute("DROP TABLE field_operation_receipt")
    for name in db.GUARDS:                                    # guards came in version 4; rebuilt afterwards
        c.execute(f"DROP TRIGGER IF EXISTS {name}")
    if v < 11:
        c.execute("UPDATE movement SET seal = ''")
    if v < 12:
        c.execute("UPDATE audit_log SET seal = ''")
    if v < 3:
        c.execute("DELETE FROM stock_balance")              # the current stock table was built from the ledger in version 3
        c.execute("DELETE FROM setting WHERE key = 'balance_v1'")
    # the columns of the newest steps are really missing (init_db must not read them before they are added)
    gone = {"product": ["ifs", "ifs_request", "ifs_request_by", "ifs_request_at"], "product_barcode": ["legacy"]} if v < 28 else {}
    if v < 29:
        gone["location"] = ["active"]
    if v < 28:                                                # …and the IFS code was the stock code
        c.execute("DROP INDEX IF EXISTS ux_product_ifs")
        c.execute("UPDATE product SET sku = '1-02-03-00000-' || substr('00000' || id, -5)")
    for table, cols in gone.items():
        for col in cols:
            c.execute(f"ALTER TABLE {table} DROP COLUMN {col}")
    c.execute(f"PRAGMA user_version = {v}")
    c.commit()
    c.close()


@pytest.mark.parametrize("start", list(range(0, SCHEMA_VERSION)))
def test_upgrade_from_every_version(source_db, tmp_path, monkeypatch, start):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path / "veri")
    path = tmp_path / f"v{start}.db"
    shutil.copy(source_db, path)
    before = _snapshot(path)
    _downgrade(path, start)
    e = make_engine(f"sqlite:///{path}")
    init_db(e)
    assert schema_version(e) == SCHEMA_VERSION
    assert health_check(e) == []
    with session_scope(e) as s:
        assert stock.verify_balances(s) == []
        assert seal.verify(s)["ok"] and seal.verify(s, seal.AUDIT)["ok"]
        prods = s.query(Product).all()
        assert prods and not any(catalog.is_ifs(p.sku) for p in prods) and len({p.sku for p in prods}) == len(prods)
        if start < 28:
            assert all(catalog.is_ifs(p.ifs) and catalog.by_code(s, p.ifs).id == p.id for p in prods)
    after = _snapshot(path)
    assert after[0] == before[0] and after[1] == before[1]    # stock and movement count identical
    assert list((tmp_path / "veri" / "backups").glob("**/wms_backup_*.db"))   # pre-migration backup when there is data
    e.dispose()
    once = path.read_bytes()
    e = make_engine(f"sqlite:///{path}")
    init_db(e)                                                # again: nothing changes
    e.dispose()
    assert _snapshot(path) == after
    assert schema_version(make_engine(f"sqlite:///{path}")) == SCHEMA_VERSION and len(once) > 0


def test_newer_database_is_refused(source_db, tmp_path):
    path = tmp_path / "yeni.db"
    shutil.copy(source_db, path)
    c = sqlite3.connect(path)
    c.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    c.commit()
    c.close()
    from wms.errors import SchemaVersionError
    with pytest.raises(SchemaVersionError):
        init_db(make_engine(f"sqlite:///{path}"))


def test_small_warehouse_migration_preserves_lots_and_old_movement_seals(tmp_path, monkeypatch):
    from sqlalchemy import select
    from wms.models import Location, Movement, Warehouse
    monkeypatch.setattr(db, "DATA_DIR", tmp_path / "data")
    engine = make_engine(f"sqlite:///{tmp_path / 'old.db'}")
    init_db(engine)
    with session_scope(engine) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "Admin12345!")
        wh = s.scalar(select(Warehouse).where(Warehouse.code == "KUCUK"))
        for code in ("K1-1", "K2-1"):
            s.add(Location(warehouse_id=wh.id, code=code, kind="NORMAL"))
        s.flush()
        p = catalog.save_product(s, None, {"name": "Conta"})
        first = stock.receive(s, p.id, 6, "KUCUK", to_addr="KUCUK:K1-1")
        second = stock.receive(s, p.id, 3, "KUCUK", to_addr="KUCUK:K2-1")
        counting.open_counts(s, ["KUCUK:K1-1"], "admin")
        original = {m.id: m.seal for m in (first, second)}
        lots = {first.batch: 6, second.batch: 3}
        pid = p.id
    with engine.begin() as c:
        c.exec_driver_sql("PRAGMA user_version = 36")
    init_db(engine)
    with session_scope(engine) as s:
        assert [row["full"] for row in stock.list_locations(s, "KUCUK")] == ["KUCUK:STOK"]
        assert dict(stock.batches_at(s, pid, stock.get_location(s, "KUCUK:STOK").id)) == lots
        assert all(s.get(Movement, mid).seal == value for mid, value in original.items())
        assert seal.verify(s)["ok"] and seal.verify(s, seal.AUDIT)["ok"]
        assert stock.verify_balances(s) == []
        assert not counting.open_list(s)
        with pytest.raises(stock.StockError, match="ortak stok"):
            stock.add_location(s, "KUCUK:K3-1")
