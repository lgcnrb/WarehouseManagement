"""Planned replacement interval per machine × part, due / overdue notifications; expiry in the bell
."""
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import select

from wms import authz
from wms.db import init_db, make_engine, session_scope
from wms.models import MachinePart, Movement
from wms.services import catalog, maintenance, report_builder as rb, stock


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(e)
    with session_scope(e) as s:
        stock.add_location(s, "KUCUK:K1-1")
        m = maintenance.save_machine(s, None, "Pres 3", line="Hat 1")
        p = catalog.save_product(s, None, {"brand": "X", "code": "BELT"})
        stock.set_product_addresses(s, p.id, ["KUCUK:K1-1"])
        maintenance.set_machine_parts(s, m.id, [p.id])
        e.ids = (m.id, p.id)
    return e


def test_status_rules():
    now = datetime(2026, 11, 22)
    assert maintenance.replacement_due(None, None, now) == (None, None, "")
    assert maintenance.replacement_due(0, None, now)[2] == "PERİYODİK DEĞİL"
    nxt, left, st = maintenance.replacement_due(90, now - timedelta(days=100), None, date(2026, 11, 22))
    assert st == "GECİKTİ" and left == -10 and nxt == date(2026, 11, 12)
    assert maintenance.replacement_due(90, now - timedelta(days=80), None, date(2026, 11, 22))[2] == "YAKLAŞIYOR"   # 10 ≤ 14
    assert maintenance.replacement_due(90, now - timedelta(days=30), None, date(2026, 11, 22))[2] == "NORMAL"


def test_interval_is_set_and_drives_due_list_and_report(eng):
    mid, pid = eng.ids
    with authz.acting("OPERATOR", "ali"), session_scope(eng) as s:
        with pytest.raises(maintenance.MaintenanceError):              # catalog permission needed
            maintenance.set_part_interval(s, mid, pid, 30)
    with session_scope(eng) as s:
        maintenance.set_part_interval(s, mid, pid, 30, "admin")
        mp = s.scalar(select(MachinePart).where(MachinePart.machine_id == mid))
        mp.created_at = datetime.now() - timedelta(days=40)             # linked 40 days ago, never replaced → overdue
    with session_scope(eng) as s:
        due = maintenance.due_replacements(s)
        assert [(d["machine"], d["status"]) for d in due] == [("Pres 3", "GECİKTİ")]
        assert maintenance.machine_parts(s, mid)[0]["interval"] == 30
        rep = rb.replacement_interval(s, rb.Params(date.today(), date.today()))
        assert [r[9] for r in rep.rows] == ["GECİKTİ"] and rep.rows[0][10] == 30
        lot = stock.receive(s, pid, 2, warehouse="KUCUK").batch
        stock.putaway(s, pid, 2, "KUCUK:GIRIS", "KUCUK:K1-1", batch=lot)
        stock.issue(s, pid, 1, "KUCUK:K1-1", ref="Pres 3")              # replaced today → normal again
    with session_scope(eng) as s:
        assert maintenance.due_replacements(s) == []
        maintenance.set_part_interval(s, mid, pid, 0, "admin")           # not periodic: never notified
        assert maintenance.machine_parts(s, mid)[0]["status"] == "PERİYODİK DEĞİL"
        assert s.scalar(select(Movement.id).where(Movement.type == "ISSUE")) is not None


def test_desktop_bell_gets_expiry_and_replacement_notices(eng, tmp_path):
    pytest.importorskip("PyQt6")
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    mid, pid = eng.ids
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        catalog.save_product(s, pid, {**catalog.product_dict(s.get(catalog.Product, pid)), "has_expiry": True})
        stock.receive(s, pid, 1, warehouse="KUCUK", expiry=date.today() + timedelta(days=5))   # expires in 5 days
        maintenance.set_part_interval(s, mid, pid, 30, "admin")
        s.scalar(select(MachinePart)).created_at = datetime.now() - timedelta(days=25)        # due in 5 days
        u = auth.user_dict(s.scalar(select(auth.User).where(auth.User.username == "admin")))
    w = MainWindow(Context(eng, u), QApplication.instance())
    titles = {n.title for n in w.notices.items}
    assert "Son kullanma tarihi yaklaşıyor" in titles and "Parça değişimi yaklaşıyor" in titles
    before = len(w.notices.items)
    w._notify_due()                                                    # nothing new: no second notice
    assert len(w.notices.items) == before
    w.close()


def test_dashboard_counts_equal_the_bell(eng):
    """To-do counts (desktop + web dashboard) come from the planned intervals only, like the bell: parts without a
    planned interval (average-based estimate in the report) and inactive machines do not raise a to-do."""
    from wms.services import web_views
    mid, pid = eng.ids
    with session_scope(eng) as s:
        lot = stock.receive(s, pid, 3, warehouse="KUCUK").batch
        stock.putaway(s, pid, 3, "KUCUK:GIRIS", "KUCUK:K1-1", batch=lot)
        for days_ago in (40, 30, 20):                               # estimate only: every 10 days, last 20 days ago
            stock.issue(s, pid, 1, "KUCUK:K1-1", ref="Pres 3", ts=datetime.now() - timedelta(days=days_ago))
        report = rb.replacement_interval(s, rb.Params(date.today(), date.today())).rows
        assert [r[9] for r in report] == ["GECİKTİ"]                # the report still shows the estimate
        texts = {t["text"]: t["n"] for t in web_views.todo(s, "ADMIN")}
        assert "parçanın değişimi gecikti" not in texts and maintenance.due_replacements(s) == []
        maintenance.set_part_interval(s, mid, pid, 7)               # planned: due → both show it
        texts = {t["text"]: t["n"] for t in web_views.todo(s, "ADMIN")}
        assert texts["parçanın değişimi gecikti"] == len(maintenance.due_replacements(s)) == 1
