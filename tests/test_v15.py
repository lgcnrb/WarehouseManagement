"""1.5 features: barcode, reservation, shelf life, min/max, update, weekly report, new pages."""
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope, set_setting
from wms.models import Movement
from wms.services import catalog, minmax, reservations as rs, shelf_life, stock, updates


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'v.db'}")
    init_db(e)
    yield e
    e.dispose()


def _lot(s, code, qty, addr="ANA:A1-1", **extra):
    p = catalog.save_product(s, None, {"brand": "X", "code": code, "name": f"Parça {code}", **extra})
    if not s.scalar(select(stock.Location.id).where(stock.Location.code == addr.split(":")[1])):
        stock.add_location(s, addr)
    stock.receive(s, p.id, qty, user="t")
    m = stock.putaway(s, p.id, qty, "ANA:GIRIS", addr, user="t")
    return p.id, m.batch


# ---------------------------------------------------------------- barkod
def test_barcode_link_and_resolve(eng):
    with session_scope(eng) as s:
        a = catalog.save_product(s, None, {"brand": "X", "code": "A", "name": "A", "barcodes": ["8690 0000 1"]}).id
        b = catalog.save_product(s, None, {"brand": "X", "code": "B", "name": "B"}).id
        assert catalog.resolve_product(s, "869000001").id == a
        with pytest.raises(catalog.CatalogError, match="zaten"):
            catalog.link_barcode(s, "869000001", b)                       # one barcode, one product
        catalog.link_barcode(s, "4006381333931", b)
        assert catalog.resolve_product(s, "4006381333931").id == b
        catalog.save_product(s, b, {"brand": "X", "code": "B", "name": "B", "barcodes": []})
        assert catalog.resolve_product(s, "4006381333931") is None


# ---------------------------------------------------------------- rezervasyon
def test_reservation_does_not_move_stock(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        n = s.scalar(select(Movement.id).order_by(Movement.id.desc()))
        rs.create(s, a, 6, "ie-1", "t")
        assert s.scalar(select(Movement.id).order_by(Movement.id.desc())) == n      # ledger unchanged
        assert rs.available(s, a) == 4
        with pytest.raises(rs.ReservationError, match="Ayrılabilir"):
            rs.create(s, a, 5, "IE-2", "t")
        assert rs.issue_warning(s, a, 5, "IE-9")                                    # touches what is reserved for someone else
        assert not rs.issue_warning(s, a, 4, "IE-9")
        assert not rs.issue_warning(s, a, 6, "IE-1")                                # own work order
        stock.issue(s, a, 4, "ANA:A1-1", batch=la, user="t")
        rs.fulfill(s, a, 4, "ie-1")
        r = rs.rows(s)[0]
        assert r["qty"] == 2 and r["status"] == "ACIK"
        rs.fulfill(s, a, 2, "IE-1")
        assert rs.rows(s) == []


def test_reservation_validation(eng):
    with session_scope(eng) as s:
        a, _ = _lot(s, "A", 10)
        for args in ((0, "IE"), (1.5, "IE"), (1, "")):
            with pytest.raises(rs.ReservationError):
                rs.create(s, a, args[0], args[1], "t")


# ---------------------------------------------------------------- shelf life
def test_shelf_life_expiry(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 5, shelf_life_months=6)
        _lot(s, "B", 5)                                                  # unlimited: not tracked
        later = date.today() + timedelta(days=200)
        rows = shelf_life.lots(s, later)
        assert len(rows) == 1 and rows[0]["days_left"] < 0
        assert len(shelf_life.expiring(s, today=later)) == 1 and not shelf_life.expiring(s)
        stock.issue(s, a, 2, "ANA:A1-1", batch=la, user="t")
        assert shelf_life.lots(s)[0]["qty"] == 3
    assert shelf_life.add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_expiry_report(eng):
    from wms.services import report_builder as rb
    with session_scope(eng) as s:
        _lot(s, "A", 5, shelf_life_months=1)
        r = rb.REPORTS["expiry"][2](s, rb.Params(date.today(), date.today()))
        assert len(r.rows) == 1 and r.rows[0][9] in ("İYİ", "YAKLAŞTI")


# ---------------------------------------------------------------- min / max
def test_minmax_suggest_and_apply(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 100)
        for _ in range(9):
            stock.issue(s, a, 2, "ANA:A1-1", batch=la, user="t")             # 18 pcs
        rows = minmax.suggest(s, days=90, lead=10, safety=5, cycle=30)
        r = next(x for x in rows if x["product_id"] == a)
        assert r["min"] == 3 and r["max"] == 9                              # 0.2/day × 15 = 3; + 0.2 × 30 = 9
        minmax.apply(s, [r], "t")
        assert stock.get_rules(s)[(a, "ANA")] == (3, 9)
        assert not [x for x in minmax.suggest(s, days=90, lead=10, safety=5, cycle=30) if x["product_id"] == a]


# ---------------------------------------------------------------- update
def test_update_check(tmp_path):
    assert updates.check("") is None
    assert updates.check(str(tmp_path / "yok")) is None
    (tmp_path / "DepoYonetimi_Kurulum_1.0.0.exe").write_bytes(b"")
    assert updates.check(str(tmp_path), "1.5.0") is None
    (tmp_path / "DepoYonetimi_Kurulum_9.1.0.exe").write_bytes(b"")
    (tmp_path / "surum.txt").write_text("9.1.0\nYeni özellikler", encoding="utf-8")
    new = updates.check(str(tmp_path), "1.5.0")
    assert new["version"] == "9.1.0" and new["installer"].endswith("9.1.0.exe") and "Yeni" in new["notes"]


# ---------------------------------------------------------------- weekly report
def test_weekly_report_mail(eng):
    from wms.services import mailer
    with session_scope(eng) as s:
        _lot(s, "A", 5, shelf_life_months=1)
        assert not mailer.weekly_due(s)
        for k, v in (("report_weekly", "1"), ("mail_host", "smtp.x.com"), ("mail_to", "a@b.com"),
                     ("report_weekday", str(datetime.now().weekday())), ("mail_hour", "0")):
            set_setting(s, k, v)
        assert mailer.weekly_due(s)
        subject, html, text, att = mailer.build_weekly(s)
        assert "haftalık" in subject and att[0][0].endswith(".xlsx") and att[0][1][:2] == b"PK"
        mailer.mark_weekly_sent(s)
        assert not mailer.weekly_due(s)
        subj, html, _t, _n = mailer.build_summary(s)
        assert "günlük" in subj


# ---------------------------------------------------------------- UI
def test_weekly_excel_preview_saves_workbook_without_sending(eng, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QFileDialog
    from wms.services import mailer
    from wms.ui.base import Context
    from wms.ui.pages.settings import SettingsPage

    target = tmp_path / "weekly.xlsx"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), "Excel (*.xlsx)"))
    monkeypatch.setattr(mailer, "send", lambda *_a, **_k: pytest.fail("Preview must never send email"))
    page = SettingsPage(Context(eng, {"username": "admin", "role": "ADMIN", "full_name": "Admin"}))
    page.save_weekly_preview()
    assert target.read_bytes().startswith(b"PK")


def test_new_pages_smoke(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from wms.models import User
    from wms.services import auth, counting
    from wms.ui.base import Context
    from wms.ui.pages.audit_log import AuditLogPage
    from wms.ui.pages.counting import CountPage
    from wms.ui.pages.reservations import ReservationsPage
    from wms.ui.pages.terminal import TerminalPage
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    e = make_engine(f"sqlite:///{tmp_path / 'p.db'}")
    init_db(e)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        auth.create_user(s, "opr", "Op", "OPERATOR", "op1234567")
        a, la = _lot(s, "A", 10)
        b, lb = _lot(s, "B", 100)
        admin = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
        op = auth.user_dict(s.scalar(select(User).where(User.username == "opr")))
    # operator: cannot count without an open count; no approval or open-count tab
    octx, actx = Context(e, op), Context(e, admin)
    pg = CountPage(octx)
    pg.show()
    pg.refresh()
    assert "onay" not in pg._pages and "ac" not in pg._pages and pg.count_id is None and not pg.go.isEnabled()
    pg.close()
    # the administrator opens the shelf for counting
    pa = CountPage(actx)
    pa.show()
    pa.open_with(tab="ac")
    pa.refresh()
    pa.t_shelves.selectRow(next(i for i in range(pa.t_shelves.rowCount())
                                if pa.t_shelves.item(i, 0).text() == "ANA:A1-1"))
    pa._open_selected()
    pa.close()
    # the operator counts (blind): cannot submit with an uncounted row; submitting does not change stock
    pg = CountPage(octx)
    pg.show()
    pg.refresh()
    assert pg.count_id and pg.addr == "ANA:A1-1"
    ia = next(i for i, r in enumerate(pg.rows) if r["product_id"] == a)
    ib = next(i for i, r in enumerate(pg.rows) if r["product_id"] == b)
    pg.spins[ia].setValue(9)
    assert not pg.go.isEnabled()
    pg.spins[ib].setValue(40)
    assert pg.go.isEnabled()
    pg.submit()
    with session_scope(e) as s:
        loc = stock.get_location(s, "ANA:A1-1").id
        assert stock.balance(s, a, loc) == 10 and stock.balance(s, b, loc) == 100
        assert len(counting.pending(s)) == 2
    pg.close()
    # the administrator approves
    pa = CountPage(actx)
    pa.show()
    pa.open_with(tab="onay")
    pa.refresh()
    assert pa.t_rev.rowCount() == 1 and pa.t_diff.rowCount() == 2
    pa._decide(True)
    with session_scope(e) as s:
        loc = stock.get_location(s, "ANA:A1-1").id
        assert stock.balance(s, a, loc) == 9 and stock.balance(s, b, loc) == 40
        assert stock.verify_balances(s) == []
    pa.open_with(tab="gecmis")
    pa.refresh()
    assert pa.t_hist.rowCount() == 1
    pa.close()
    # terminal: usage modes only (counting on the desktop); a scanned location is redirected
    t = TerminalPage(actx)
    t.show()
    t.refresh()
    assert set(t.mode.buttons) == {"area_out", "issue", "area_close"}
    t.scan.setText("ANA:A1-1")
    t.on_scan()
    assert t.item is None and "etiketini" in t.status.text()
    t.close()
    rp = ReservationsPage(actx)
    rp.show()
    rp.refresh()
    rp.f_prod.setCurrentIndex(rp.f_prod.findData(a))
    rp.f_qty.setValue(3)
    rp.f_wo.setText("IE-5")
    rp.create()
    assert rp.table.rowCount() == 1
    rp.close()
    al = AuditLogPage(actx)
    al.show()
    al.refresh()
    assert al.table.rowCount() >= 1                                            # count approval in the audit log
    al.close()
    app.processEvents()
    e.dispose()
