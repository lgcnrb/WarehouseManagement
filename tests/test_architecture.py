"""Architectural safeguards: database guards, versioned schema migrations, error hierarchy, health check."""
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from wms import db
from wms.db import health_check, init_db, make_engine, migrate, schema_version, session_scope
from wms.errors import DataGuardError, DomainError, SchemaVersionError, guard_message
from wms.models import AuditLog, Movement
from wms.services import auth, catalog, stock


def _with_stock(s):
    p = catalog.save_product(s, None, {"brand": "X", "code": "G1"})
    stock.receive(s, p.id, 5, user="ali")
    return p


def _raw(engine, sql):
    with engine.begin() as c:
        c.exec_driver_sql(sql)


def test_ledger_cannot_be_updated_or_deleted_even_outside_app(engine):
    with session_scope(engine) as s:
        _with_stock(s)
    for sql in ("UPDATE movement SET qty = 50", "DELETE FROM movement"):
        with pytest.raises(IntegrityError) as e:
            _raw(engine, sql)
        assert guard_message(e.value)
    with session_scope(engine) as s:
        assert s.scalar(select(Movement.qty)) == 5                 # ledger unchanged


def test_orm_update_of_movement_is_blocked(engine):
    with session_scope(engine) as s:
        _with_stock(s)
    with pytest.raises(DataGuardError, match="değiştirilemez"):     # turned into a business-rule error in the session
        with session_scope(engine) as s:
            s.scalar(select(Movement)).qty = 1


def test_balance_cannot_go_negative_and_qty_must_be_positive(engine):
    with session_scope(engine) as s:
        _with_stock(s)
    with pytest.raises(IntegrityError) as e:
        _raw(engine, "UPDATE stock_balance SET qty = -1")
    assert "eksiye" in guard_message(e.value)
    with pytest.raises(IntegrityError):
        _raw(engine, "INSERT INTO movement(ts, type, product_id, qty, user, ref, note, batch, op_id, to_loc_id) "
                     "VALUES (CURRENT_TIMESTAMP, 'RECEIVE', 1, 0, 'x', '', '', '', '', 1)")


def test_audit_log_is_append_only(engine):
    with session_scope(engine) as s:
        auth.audit(s, "ali", "SETTING", "deneme")
    with pytest.raises(IntegrityError):
        _raw(engine, "DELETE FROM audit_log")
    with session_scope(engine) as s:
        assert s.scalar(select(AuditLog.detail)) == "deneme"


def test_schema_version_and_newer_db_refused(engine):
    assert schema_version(engine) == db.SCHEMA_VERSION
    assert migrate(engine) == []                                    # running it again does nothing
    _raw(engine, f"PRAGMA user_version = {db.SCHEMA_VERSION + 1}")
    with pytest.raises(SchemaVersionError):
        init_db(engine)


def test_old_database_is_migrated_with_backup(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    eng = make_engine(f"sqlite:///{tmp_path / 'eski.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        _with_stock(s)
    with eng.begin() as c:                                          # like an old version: no version, no guards
        for name in db.GUARDS:
            c.exec_driver_sql(f"DROP TRIGGER {name}")
        c.exec_driver_sql("PRAGMA user_version = 0")
    assert any("korumaları eksik" in p for p in health_check(eng))
    init_db(eng)
    assert schema_version(eng) == db.SCHEMA_VERSION and health_check(eng) == []
    assert list((tmp_path / "backups" / "pre_migration").glob("wms_backup_*.db"))   # pre-migration backup when there is data
    with session_scope(eng) as s:
        assert stock.verify_balances(s) == []
    eng.dispose()


def test_error_hierarchy():
    for cls in (stock.StockError, stock.InsufficientStock, catalog.CatalogError, auth.AuthError,
                DataGuardError, SchemaVersionError):
        assert issubclass(cls, DomainError)


def test_health_check_clean(engine):
    assert health_check(engine) == []


def test_backup_restore_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    eng = make_engine(f"sqlite:///{tmp_path / 'canli.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        _with_stock(s)
    bak = db.backup_database(eng, tmp_path / "Yedek #1 %20")
    with session_scope(eng) as s:
        stock.receive(s, s.scalar(select(Movement.product_id)), 7, user="ali")
    info = db.inspect_backup(bak)
    assert info["movements"] == 1 and info["products"] == 1
    safety = db.restore_database(eng, bak)
    assert safety.exists()
    with session_scope(eng) as s:
        assert s.scalar(select(text("COUNT(*)")).select_from(Movement)) == 1
    assert health_check(eng) == []                     # guards rebuilt
    junk = tmp_path / "x.db"
    junk.write_bytes(b"not a db")
    with pytest.raises(ValueError):
        db.inspect_backup(junk)
    eng.dispose()


def test_db_guards_block_wrong_stock_even_outside_app(engine):
    """Code bug / external write: type–direction mismatch, area rule violation, lot in two locations → the database rejects."""
    with session_scope(engine) as s:
        p = _with_stock(s)
        a1 = stock.add_location(s, "ANA:A1-1").id
        stock.add_location(s, "ANA:A1-2")
        lot = stock.receive(s, p.id, 4, to_addr="ANA:A1-1", user="t").batch
        pid = p.id
        gir = stock.get_location(s, "ANA:GIRIS").id
        alan = stock.get_location(s, stock.DEFAULT_AREA).id
        a2 = stock.get_location(s, "ANA:A1-2").id
    bad = [
        f"INSERT INTO movement (ts,type,product_id,qty,from_loc_id,to_loc_id,batch,op_id,ref,user,note) "
        f"VALUES (CURRENT_TIMESTAMP,'HEDIYE',{pid},1,NULL,{a1},'','','','x','')",                  # unknown type
        f"INSERT INTO movement (ts,type,product_id,qty,from_loc_id,to_loc_id,batch,op_id,ref,user,note) "
        f"VALUES (CURRENT_TIMESTAMP,'RECEIVE',{pid},1,{a1},{a2},'','','','x','')",                 # a receipt cannot have a source
        f"INSERT INTO movement (ts,type,product_id,qty,from_loc_id,to_loc_id,batch,op_id,ref,user,note) "
        f"VALUES (CURRENT_TIMESTAMP,'ISSUE',{pid},1,{a1},{a2},'{lot}','','','x','')",              # an issue cannot have a target
        f"INSERT INTO movement (ts,type,product_id,qty,from_loc_id,to_loc_id,batch,op_id,ref,user,note) "
        f"VALUES (CURRENT_TIMESTAMP,'PUTAWAY',{pid},1,{a1},{a1},'{lot}','','','x','')",            # move to the same location
        f"INSERT INTO movement (ts,type,product_id,qty,from_loc_id,to_loc_id,batch,op_id,ref,user,note) "
        f"VALUES (CURRENT_TIMESTAMP,'AREA_OUT',{pid},1,{a1},{a2},'{lot}','','','x','')",           # issue to area: target is not an area
        f"INSERT INTO movement (ts,type,product_id,qty,from_loc_id,to_loc_id,batch,op_id,ref,user,note) "
        f"VALUES (CURRENT_TIMESTAMP,'RECEIVE',{pid},1,NULL,{alan},'','','','x','')",               # direct receipt into an area
        f"INSERT INTO stock_balance (location_id,product_id,batch,qty) VALUES ({a2},{pid},'{lot}',1)",  # lot in a 2nd location
        f"UPDATE stock_balance SET qty = qty + 1 WHERE location_id = {gir} AND product_id = {pid} AND batch = ''"
        if False else f"INSERT INTO stock_balance (location_id,product_id,batch,qty) VALUES ({gir},{pid},'{lot}',2)",
    ]
    for sql in bad:
        with pytest.raises(IntegrityError) as e:
            _raw(engine, sql)
        assert guard_message(e.value), sql
    with session_scope(engine) as s:
        assert stock.verify_balances(s) == []
        assert stock.lot_locations(s, pid, lot) == {a1: 4}
    assert health_check(engine) == []                       # the new guards are installed and counted too


def test_schema_matches_models(tmp_path, monkeypatch):
    """Every table / column in the model exists in the database (new and upgraded-from-old databases). If a new column
    is added and _NEW_COLUMNS / the migration is forgotten, this test and the health check catch it."""
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    fresh = make_engine(f"sqlite:///{tmp_path / 'yeni.db'}")
    init_db(fresh)
    assert db.missing_columns(fresh) == [] and health_check(fresh) == []
    old = make_engine(f"sqlite:///{tmp_path / 'eski.db'}")       # old database: columns added later are missing
    init_db(old)
    with old.begin() as c:
        c.exec_driver_sql("DROP TABLE purchase_line")
        c.exec_driver_sql("ALTER TABLE product DROP COLUMN photo")
        c.exec_driver_sql("PRAGMA user_version = 6")
    assert "product.photo" in db.missing_columns(old) and "purchase_line (tablo)" in db.missing_columns(old)
    assert any("Şema modelle uyumsuz" in p for p in health_check(old))
    init_db(old)                                                 # the migration completes it
    assert db.missing_columns(old) == [] and db.schema_version(old) == db.SCHEMA_VERSION
    fresh.dispose()
    old.dispose()


def test_legacy_area_group_is_narrow(engine):
    """Old Usage & return records without op_id: another user's record in the same second is not grouped in."""
    from datetime import datetime
    with session_scope(engine) as s:
        p = _with_stock(s)
        area = stock.get_location(s, stock.DEFAULT_AREA)
        gir = stock.get_location(s, "ANA:GIRIS")
        t = datetime(2025, 1, 1, 10, 0, 0)
        rows = []
        for typ, to, user in (("ISSUE", None, "ali"), ("AREA_RETURN", gir.id, "ali"), ("ISSUE", None, "veli")):
            m = Movement(type=typ, product_id=p.id, qty=1, from_loc_id=area.id, to_loc_id=to, batch="", op_id="",
                         user=user, ts=t)
            rows.append(m)
        # direct ledger record (the grouping logic is tested without affecting the balance)
        s.add_all(rows)
        s.flush()
        grp = stock.movement_group(s, rows[0])
        assert {g.id for g in grp} == {rows[0].id, rows[1].id}
        s.rollback()

def test_network_database_does_not_use_wal(tmp_path, monkeypatch):
    """WAL is unsafe on a network folder (several computers): there the rollback journal is used (2026-11-16)."""
    import sqlite3
    from contextlib import closing
    from wms import db
    assert db.is_network_path(r"\\server\share\wms\warehouse.db") and db.is_network_path("//server/share/w.db")
    assert not db.is_network_path(str(tmp_path / "w.db")) and not db.is_network_path(":memory:")
    for net, want in ((False, "wal"), (True, "delete")):
        monkeypatch.setattr(db, "is_network_path", lambda p, net=net: net)
        f = tmp_path / f"{want}.db"
        e = db.make_engine(f"sqlite:///{f.as_posix()}")
        db.init_db(e)
        e.dispose()
        with closing(sqlite3.connect(f)) as c:
            assert c.execute("PRAGMA journal_mode").fetchone()[0] == want


def test_failed_restore_trial_keeps_live_ledger(engine, tmp_path, monkeypatch):
    with session_scope(engine) as s:
        _with_stock(s)
    backup = db.backup_database(engine, tmp_path)
    before = db.inspect_backup(engine.url.database)
    monkeypatch.setattr(db, "health_check", lambda trial: ["trial failed"])
    with pytest.raises(ValueError, match="trial failed"):
        db.restore_database(engine, backup)
    assert db.inspect_backup(engine.url.database) == before
