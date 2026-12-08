"""Movement ledger seal: every write path is sealed; changing / deleting / inserting from outside is detected; an old
(unsealed) database is sealed once during migration."""
import sqlite3

from wms import seal
from wms.db import init_db, make_engine, session_scope
from wms.services import audit, catalog, stock


def _db(tmp_path, n=6):
    path = tmp_path / "m.db"
    e = make_engine(f"sqlite:///{path}")
    init_db(e)
    with session_scope(e) as s:
        p = catalog.save_product(s, None, {"brand": "X", "code": "A", "name": "Parça"})
        stock.add_location(s, "ANA:A1-1")
        lot = [stock.receive(s, p.id, 3, user="t").batch for _ in range(n)][0]
        stock.receive(s, p.id, 2, batch="", user="t")                       # old-style unlotted receipt
        stock.assign_lot(s, p.id, "ANA:GIRIS", user="t")                    # one operation with several movements
        stock.putaway(s, p.id, 3, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="t")
        m = stock.issue(s, p.id, 2, "ANA:A1-1", user="t", ref="Hat")
        stock.cancel_operation(s, m.id, "t", any_user=True)                # counter-entry
    return e, path


def _raw(path):
    c = sqlite3.connect(path)
    for t in ("trg_movement_no_update", "trg_movement_no_delete"):         # the attacker removes the guards
        c.execute(f"DROP TRIGGER IF EXISTS {t}")
    return c


def test_chain_is_valid_after_normal_use(tmp_path):
    e, _ = _db(tmp_path)
    with session_scope(e) as s:
        r = seal.verify(s)
        assert r["ok"] and r["checked"] >= 10 and r["first_bad"] is None
        assert not [f for f in audit.run(s) if f["code"] == "SEAL"]


def test_external_edit_delete_insert_detected(tmp_path):
    e, path = _db(tmp_path)
    e.dispose()
    c = _raw(path)
    c.execute("UPDATE movement SET qty = qty + 1 WHERE id = 4")             # quantity changed
    c.commit()
    e2 = make_engine(f"sqlite:///{path}")
    with session_scope(e2) as s:
        r = seal.verify(s)
        assert not r["ok"] and r["first_bad"] == 4
        assert [f for f in audit.run(s) if f["code"] == "SEAL"]
    e2.dispose()
    c.execute("UPDATE movement SET qty = qty - 1 WHERE id = 4")             # undone → still valid
    c.execute("DELETE FROM movement WHERE id = 3")                          # silme
    c.commit()
    with session_scope(make_engine(f"sqlite:///{path}")) as s:
        assert seal.verify(s)["first_bad"] == 4                             # 3 missing: what precedes 4 does not match
    c.close()


def test_forged_row_with_copied_seal_detected(tmp_path):
    e, path = _db(tmp_path, 2)
    e.dispose()
    c = _raw(path)
    last = c.execute("SELECT * FROM movement ORDER BY id DESC LIMIT 1").fetchone()
    cols = [d[0] for d in c.execute("SELECT * FROM movement LIMIT 1").description]
    row = dict(zip(cols, last))
    row.update(id=None, qty=99)                                             # fake record, copies the last seal
    c.execute(f"INSERT INTO movement ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
              [row[k] for k in cols])
    c.commit()
    c.close()
    with session_scope(make_engine(f"sqlite:///{path}")) as s:
        r = seal.verify(s)
        assert not r["ok"] and r["first_bad"] == last[0] + 1


def test_legacy_database_sealed_on_migration(tmp_path):
    e, path = _db(tmp_path, 3)
    e.dispose()
    c = _raw(path)
    c.execute("UPDATE movement SET seal = ''")                              # old version: no seal
    c.execute("PRAGMA user_version = 10")
    c.commit()
    c.close()
    e2 = make_engine(f"sqlite:///{path}")
    with session_scope(e2) as s:
        assert not seal.verify(s)["ok"]
    init_db(e2)                                                             # migration 11: seals, reinstates the guards
    with session_scope(e2) as s:
        assert seal.verify(s)["ok"]
        p = stock.Product.__table__                                         # after sealing, a new record is appended to the chain
        pid = s.execute(p.select()).first().id
        stock.receive(s, pid, 1, batch="", user="t")
    with session_scope(e2) as s:
        assert seal.verify(s)["ok"]
    try:
        with e2.begin() as conn:
            conn.exec_driver_sql("UPDATE movement SET qty = 5 WHERE id = 1")
        assert False, "güncelleme koruması geri kurulmalıydı"
    except Exception as ex:                                                  # noqa: BLE001
        assert "değiştirilemez" in str(ex)


# ---------------- audit log chain ----------------
def test_audit_log_chain_valid_and_tamper_detected(tmp_path):
    from wms.services import auth
    e, path = _db(tmp_path, 2)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "A", "ADMIN", "Parola1234")
        for _ in range(3):
            try:
                auth.authenticate(s, "admin", "yanlis-parola")
            except auth.AuthError:
                pass
        auth.authenticate(s, "admin", "Parola1234")
    with session_scope(e) as s:
        r = seal.verify(s, seal.AUDIT)
        assert r["ok"] and r["checked"] >= 2
        assert not [f for f in audit.run(s) if f["code"] == "AUDIT_SEAL"]
    e.dispose()
    c = sqlite3.connect(path)
    c.execute("DROP TRIGGER IF EXISTS trg_audit_no_update")                 # the attacker removes the guard
    first = c.execute("SELECT id FROM audit_log ORDER BY id LIMIT 1").fetchone()[0]
    c.execute("UPDATE audit_log SET username = 'baskasi' WHERE id = ?", (first,))   # deleting / changing the trace
    c.commit()
    c.close()
    with session_scope(make_engine(f"sqlite:///{path}")) as s:
        r = seal.verify(s, seal.AUDIT)
        assert not r["ok"] and r["first_bad"] == first
        assert [f for f in audit.run(s) if f["code"] == "AUDIT_SEAL"]
        assert seal.verify(s)["ok"]                                         # the movement ledger is a separate chain: intact


def test_legacy_audit_log_sealed_on_migration(tmp_path):
    from wms.services import auth
    e, path = _db(tmp_path, 1)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "A", "ADMIN", "Parola1234")
    e.dispose()
    c = sqlite3.connect(path)
    c.execute("DROP TRIGGER IF EXISTS trg_audit_no_update")
    c.execute("UPDATE audit_log SET seal = ''")                             # old version: no seal
    c.execute("PRAGMA user_version = 11")
    c.commit()
    c.close()
    e2 = make_engine(f"sqlite:///{path}")
    init_db(e2)                                                             # migration 12: seals, reinstates the guard
    with session_scope(e2) as s:
        assert seal.verify(s, seal.AUDIT)["ok"]
        auth.authenticate(s, "admin", "Parola1234")                         # a new record is appended to the chain
    with session_scope(e2) as s:
        assert seal.verify(s, seal.AUDIT)["ok"]
    try:
        with e2.begin() as conn:
            conn.exec_driver_sql("UPDATE audit_log SET detail = 'x'")
        assert False, "denetim kaydı güncelleme koruması geri kurulmalıydı"
    except Exception as ex:                                                  # noqa: BLE001
        assert "değiştirilemez" in str(ex)

def test_chain_survives_savepoint_rollback(tmp_path):
    """If a savepoint inside a transaction is rolled back (failed sub-operation) the chain does not break: the next record
    links to the real tip."""
    e, _ = _db(tmp_path, 1)
    with session_scope(e) as s:
        p = stock.Product.__table__
        pid = s.execute(p.select()).first().id
        stock.receive(s, pid, 1, user="t")                                  # before the savepoint: permanent
        sp = s.begin_nested()
        stock.receive(s, pid, 2, user="t")                                  # to be rolled back
        sp.rollback()
        stock.receive(s, pid, 3, user="t")                                  # must link to the real tip
    with session_scope(e) as s:
        assert seal.verify(s)["ok"]

def test_seal_keys_are_not_in_source_and_go_into_the_build(tmp_path, monkeypatch):
    """The seal keys are not in the source code (the repository can be shared); a build takes them from the key file
    and compiles them into the archive as wms._seal_keys; without the key file a real build stops."""
    import json
    import sys
    from pathlib import Path
    root = Path(seal.__file__).resolve().parents[1]
    src = Path(seal.__file__).read_text(encoding="utf-8")
    assert "muhru|v1" not in src and "bytes(range(" not in src
    keys = {"movement": "11" * 32, "audit": "22" * 32}
    f = tmp_path / "muhur.key"
    f.write_text(json.dumps(keys), encoding="ascii")
    assert seal.read_key_file(f) == (bytes.fromhex(keys["movement"]), bytes.fromhex(keys["audit"]))
    sys.path.insert(0, str(root / "tools"))
    import protect_build
    monkeypatch.setattr(seal, "KEY_FILE", f)
    ns = {}
    exec(protect_build.seal_keys_module(required=True), ns)
    assert ns["MOVEMENT"] == keys["movement"] and ns["AUDIT"] == keys["audit"]
    monkeypatch.setattr(seal, "KEY_FILE", tmp_path / "yok.key")
    assert protect_build.seal_keys_module() is None
    import pytest
    with pytest.raises(SystemExit):
        protect_build.seal_keys_module(required=True)


def test_v34_ledger_keeps_original_seals_and_unknown_history(tmp_path):
    """A pre-snapshot database keeps its original signed rows during the upgrade."""
    from wms import db
    from wms.models import Movement
    path = tmp_path / "legacy.db"
    engine = make_engine(f"sqlite:///{path}")
    init_db(engine)
    with session_scope(engine) as s:
        p = catalog.save_product(s, None, {"brand": "A", "name": "Part"})
        s.add(Movement(type="RECEIVE", product_id=p.id, qty=1, to_loc_id=stock.get_location(s, "ANA:GIRIS").id,
                       ref="", user="u", note="", batch="", op_id="", receiver="", order_no="", work_order=""))
        s.flush()
        original = s.query(Movement).one().seal
    engine.dispose()
    with sqlite3.connect(path) as c:
        for field in ("machine_id", "machine_line", "cost_currency", "usage_unit"):
            c.execute(f"ALTER TABLE movement DROP COLUMN {field}")
        c.execute("PRAGMA user_version = 34")
    c.close()
    init_db(engine)
    with session_scope(engine) as s:
        m = s.query(Movement).one()
        assert m.seal == original and m.machine_line is None and m.cost_currency is None
        assert seal.verify(s)["ok"]
    assert db.schema_version(engine) == db.SCHEMA_VERSION
