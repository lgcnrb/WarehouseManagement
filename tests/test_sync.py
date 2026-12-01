"""Screens stay in sync: a change made anywhere is detected; the desktop and
the web UI show the same pre-save warnings (one service)."""
import sqlite3

from wms.db import init_db, make_engine, session_scope
from wms.services import catalog, changes, op_warnings, stock


def _eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 's.db'}")
    init_db(e)
    return e, tmp_path / "s.db"


def test_watcher_sees_changes_from_any_connection(tmp_path):
    eng, path = _eng(tmp_path)
    w = changes.Watcher(eng)
    start = w.poll()
    assert w.poll() == start                                           # nothing changed
    with session_scope(eng) as s:
        catalog.save_product(s, None, {"brand": "X", "code": "A"})
    after_app = w.poll()
    assert after_app == start + 1                                      # this program (desktop / web server)
    other = make_engine(f"sqlite:///{path}")                         # another computer running the app on the same DB
    with session_scope(other) as s:
        catalog.save_product(s, None, {"brand": "X", "code": "B"})
    other.dispose()
    assert w.poll() == after_app + 1
    w.close()


def test_heartbeats_and_access_log_are_not_changes(tmp_path):
    """The web page redrew itself every few seconds: every request (session heartbeat, access log) is a write, and
    every write counted as a change. Only business data counts now."""
    from datetime import datetime
    from wms.models import User
    from wms.services import auth, sessions
    eng, path = _eng(tmp_path)
    with session_scope(eng) as s:
        auth.create_user(s, "ali", "Ali", "OPERATOR", "parola1234")
    w = changes.Watcher(eng)
    start = w.poll()
    with session_scope(eng) as s:
        u = s.query(User).filter_by(username="ali").one()
        sid = sessions.start(s, auth.user_dict(u), "web", "PC-1", "1.2.3.4")
        u.last_login = datetime.now()
    with session_scope(eng) as s:
        sessions.touch(s, sid)
    raw = sqlite3.connect(path)                                          # the access log is written in batches
    raw.execute("INSERT INTO web_access_log (ts, username, ip, device, method, path, action, status, ms, detail) "
                "VALUES ('2026-11-24 10:00:00', 'ali', '1.2.3.4', 'x', 'GET', '/api/version', '', 200, 3, '')")
    raw.commit()
    raw.close()
    assert w.poll() == start                                             # nothing a screen shows has changed
    with session_scope(eng) as s:
        catalog.save_product(s, None, {"brand": "X", "code": "C"})
    assert w.poll() == start + 1
    w.close()


def test_putaway_warning_is_the_same_service_for_desktop_and_web(tmp_path):
    eng, _ = _eng(tmp_path)
    with session_scope(eng) as s:
        stock.add_location(s, "ANA:A1-1")
        a = catalog.save_product(s, None, {"brand": "X", "code": "A", "ifs": "1-02-03-00000-00001"})
        b = catalog.save_product(s, None, {"brand": "X", "code": "B"})
        for p in (a, b):
            stock.set_product_addresses(s, p.id, ["ANA:A1-1"])
        lot_a = stock.receive(s, a.id, 2).batch
        stock.putaway(s, a.id, 2, "ANA:GIRIS", "ANA:A1-1", batch=lot_a)
        lot_b = stock.receive(s, b.id, 3).batch
        w = op_warnings.warnings(s, "putaway", b.id, 3, "ANA:GIRIS", "ANA:A1-1", lot_b, unit="adet")
        assert any("rafında başka ürün var" in x and a.sku in x for x in w)
        assert op_warnings.warnings(s, "putaway", a.id, 2, "ANA:GIRIS", "ANA:A1-1", None, unit="adet") == []
