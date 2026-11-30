"""Reason codes: undo requires a reason from the standard list; quick undo records its own reason; reason report;
'what for' on consumption comes from a fixed list."""
from datetime import date

import pytest
from PyQt6.QtWidgets import QApplication, QInputDialog
from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope
from wms.models import Movement
from wms.services import catalog, report_builder as rb, stock
from wms.ui.base import Context


@pytest.fixture
def env(tmp_path):
    QApplication.instance() or QApplication([])
    e = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(e)
    with session_scope(e) as s:
        pid = catalog.save_product(s, None, {"brand": "X", "code": "A", "name": "Rulman"}).id
        stock.add_location(s, "ANA:A1-1")
        lot = stock.receive(s, pid, 10, user="admin").batch
        stock.putaway(s, pid, 10, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="admin")
        stock.add_location(s, "KUCUK:K1-1")
        stock.relocate(s, pid, 5, "ANA:A1-1", "KUCUK:K1-1", user="admin")      # line-side stock for issue to area
    ctx = Context(e, {"username": "admin", "role": "ADMIN", "full_name": "Ad Soyad"})
    yield e, ctx, pid
    e.dispose()


def _rows(ctx):
    from wms.services import reports
    with ctx.scope() as s:
        return reports.movement_rows(s, limit=50)


def test_cancel_needs_reason_from_list(env, monkeypatch):
    from wms.ui.undo import cancel_with_confirm
    e, ctx, pid = env
    with ctx.scope() as s:
        mid = stock.issue(s, pid, 2, "ANA:A1-1", user="admin", ref="Hat").id
    row = next(r for r in _rows(ctx) if r["id"] == mid)
    asked = []

    def pick(parent, title, label, items, cur, editable):
        asked.append(list(items))
        return "", False                                           # cancelled: nothing happens
    monkeypatch.setattr(QInputDialog, "getItem", pick)
    assert cancel_with_confirm(None, ctx, row) is False
    assert asked == [stock.CANCEL_REASONS]                          # fixed list; no free text
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a: ("Yanlış miktar", True))
    assert cancel_with_confirm(None, ctx, row) is True
    with session_scope(e) as s:
        rev = s.scalar(select(Movement).where(Movement.type == "REVERSE"))
        assert rev.note.startswith("Yanlış miktar · ") and rev.ref == f"STORNO-{mid}"
        assert stock.verify_balances(s) == []


def test_quick_undo_records_reason_and_report(env):
    from wms.ui.pages.operations import OperationsPage
    e, ctx, pid = env
    page = OperationsPage(ctx)
    page.show()
    page.open_with(op="area_out", product_id=pid, qty=3)
    page.submit()
    assert page.err.text() == "" and page.done_undo.isVisibleTo(page)
    page._undo_last()                                               # Undo in the notification / banner
    with session_scope(e) as s:
        rev = s.scalar(select(Movement).where(Movement.type == "REVERSE"))
        assert rev.note.startswith(stock.QUICK_UNDO + " · ")
        m = stock.issue(s, pid, 1, "ANA:A1-1", user="veli", ref="Hat")
        stock.cancel_operation(s, m.id, "admin", any_user=True, note="Yanlış ürün")
        m = stock.issue(s, pid, 1, "ANA:A1-1", user="veli", ref="Hat")
        stock.cancel_operation(s, m.id, "admin", any_user=True)    # the old way: no reason
        r = rb.build(s, "cancel_reasons", rb.Params(date.today(), date.today()))
    reasons = {row[0]: row[3] for row in r.rows}
    assert reasons[stock.QUICK_UNDO] == 1 and reasons["Yanlış ürün"] == 1 and reasons["Belirtilmemiş"] == 1
    assert r.kpis[0][1] == "3" and r.kpis[1][1] == "1"
    page.close()


def test_consumption_reason_is_a_fixed_list(env):
    from wms.ui.pages.operations import OperationsPage
    from wms.ui.pages.operations_defs import REASONS
    e, ctx, pid = env
    with ctx.scope() as s:
        from wms.services import maintenance
        maintenance.save_machine(s, None, "Pres 3")
    page = OperationsPage(ctx)
    page.show()
    page.open_with(op="issue", product_id=pid, qty=1)
    assert not page.f_note.isEditable() and [page.f_note.itemText(i) for i in range(page.f_note.count())] == REASONS
    page.f_ref.setText("Pres 3")
    page.f_note.setText("Planlı değişim")
    page.submit()
    assert page.err.text() == ""
    with session_scope(e) as s:
        m = s.scalar(select(Movement).where(Movement.type == "ISSUE"))
        assert (m.ref, m.note, m.receiver) == ("Pres 3", "Planlı değişim", "Ad Soyad")
    page.close()
