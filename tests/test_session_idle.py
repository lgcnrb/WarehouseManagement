"""Session timeout: when the time is up the session ends and the audit log records it; waits while a confirmation
dialog is open."""
from types import SimpleNamespace

from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope, set_setting
from wms.models import AuditLog
from wms.ui import background as bg


def _fake(engine):
    ended = []
    f = SimpleNamespace(engine=engine, win=SimpleNamespace(ctx=SimpleNamespace(username="ali", closing=False)), ended=ended)
    f._end_session = lambda why: (ended.append(why), setattr(f, "win", None))
    f.open_ui = lambda: None
    return f


def test_idle_signs_out(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    e = make_engine(f"sqlite:///{tmp_path / 'i.db'}")
    init_db(e)
    assert bg.idle_limit_min(e) == bg.IDLE_DEFAULT_MIN
    f = _fake(e)
    monkeypatch.setattr(bg, "system_idle_seconds", lambda: 10 * 60)            # 10 min: not yet
    bg.AppController._check_idle(f)
    assert f.ended == []
    monkeypatch.setattr(bg, "system_idle_seconds", lambda: 31 * 60)
    bg.AppController._check_idle(f)
    assert f.ended == ["idle timeout"]
    with session_scope(e) as s:
        assert s.scalar(select(AuditLog).where(AuditLog.action == "LOGOUT")) is not None
        set_setting(s, "session_idle_min", "0")                                  # off
    f = _fake(e)
    bg.AppController._check_idle(f)
    assert f.ended == []


def test_no_sign_out_while_the_application_closes_after_a_reset(tmp_path, monkeypatch):
    """The new database does not know this session: neither the timeout nor the heartbeat may act on it."""
    e = make_engine(f"sqlite:///{tmp_path / 'i.db'}")
    init_db(e)
    f = _fake(e)
    f.win.ctx.closing, f._sid = True, 999
    monkeypatch.setattr(bg, "system_idle_seconds", lambda: 31 * 60)
    bg.AppController._check_idle(f)
    bg.AppController._heartbeat(f)
    assert f.ended == [] and f._sid == 999
