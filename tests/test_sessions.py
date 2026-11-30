"""One platform at a time per user; administrators unlimited."""
from datetime import datetime, timedelta

import pytest

from wms.db import init_db, make_engine, session_scope
from wms.models import UserSession
from wms.services import sessions

OP = {"username": "operator", "role": "OPERATOR"}
ADMIN = {"username": "admin", "role": "ADMIN"}


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 's.db'}")
    init_db(e)
    return e


def test_second_platform_refused_then_taken_over(eng):
    with session_scope(eng) as s:
        desk = sessions.start(s, OP, "desktop", "PC-1")
        with pytest.raises(sessions.SessionBusy) as e:
            sessions.start(s, OP, "web", "iPhone")
        assert "Masaüstü · PC-1" in str(e.value)
        web = sessions.start(s, OP, "web", "iPhone", takeover=True)
        assert sessions.touch(s, web) and not sessions.touch(s, desk)       # the desktop signs out on its heartbeat
        assert "Web" in sessions.ended_reason(s, desk)


def test_admin_unlimited_and_stale_session_frees_itself(eng):
    with session_scope(eng) as s:
        sessions.start(s, ADMIN, "desktop", "PC-1")
        sessions.start(s, ADMIN, "web", "Android")                         # no limit for administrators
        sid = sessions.start(s, OP, "web", "Android")
        s.get(UserSession, sid).last_seen = datetime.now() - timedelta(minutes=10)   # browser closed long ago
        sessions.start(s, OP, "desktop", "PC-2")                           # not busy any more
        assert not sessions.touch(s, sid)
        sessions.end(s, None)                                              # no-op


def test_web_login_busy_and_takeover(tmp_path):
    """Through the web API: 409 + busy while the desktop session is alive; takeover signs in."""
    import json
    import ssl
    import urllib.error
    import urllib.request
    from wms.services import auth
    from wms.web.server import WebServer
    e = make_engine(f"sqlite:///{(tmp_path / 'w.db').as_posix()}")
    init_db(e)
    with session_scope(e) as s:
        auth.create_user(s, "ali", "Ali", "OPERATOR", "parola1234")
        from wms.models import User
        u = s.query(User).filter_by(username="ali").one()
        u.web_access, u.must_change = True, False
        sessions.start(s, {"username": "ali", "role": "OPERATOR"}, "desktop", "PC-1")
    srv = WebServer(e, tmp_path / "data", port=0, host="127.0.0.1")
    srv.start()
    ctx = ssl.create_default_context(cafile=str(tmp_path / "data" / "web" / "ca.pem"))

    def login(**extra):
        req = urllib.request.Request(f"https://127.0.0.1:{srv.port}/api/login", method="POST",
                                     data=json.dumps({"username": "ali", "password": "parola1234", **extra}).encode(),
                                     headers={"Content-Type": "application/json", "X-WMS": "1"})
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())
    try:
        st, body = login()
        assert st == 409 and body["busy"] and "PC-1" in body["error"]
        st, body = login(takeover=True)
        assert st == 200 and body.get("username") == "ali"
    finally:
        srv.stop()


def test_same_device_signs_in_again_without_question(eng):
    with session_scope(eng) as s:
        old = sessions.start(s, OP, "desktop", "PC-1")              # the app crashed, the row still looks alive
        new = sessions.start(s, OP, "desktop", "PC-1")
        assert not sessions.touch(s, old) and sessions.touch(s, new)
        with pytest.raises(sessions.SessionBusy):
            sessions.start(s, OP, "desktop", "PC-2")                 # another computer still asks
