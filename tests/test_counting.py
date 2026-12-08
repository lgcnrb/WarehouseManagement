"""Count order: open → blind count → approve / recount. Ledger = balance at every step; stock never changes without
approval."""
import random

import pytest
from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope
from wms.models import StockCount
from wms.services import catalog, counting, stock


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'c.db'}")
    init_db(e)
    yield e
    e.dispose()


def _lot(s, code, qty, addr="ANA:A1-1"):
    p = catalog.save_product(s, None, {"brand": "X", "code": code, "name": f"Parça {code}"})
    if not s.scalar(select(stock.Location.id).where(stock.Location.code == addr.split(":")[1])):
        stock.add_location(s, addr)
    stock.receive(s, p.id, qty, user="t")
    m = stock.putaway(s, p.id, qty, "ANA:GIRIS", addr, user="t")
    return p.id, m.batch


def _bal(s, pid, addr="ANA:A1-1", batch=None):
    return stock.balance(s, pid, stock.get_location(s, addr).id, batch)


def _ok(s):
    assert stock.verify_balances(s) == []


def test_cannot_count_without_open_order(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        assert counting.open_for(s, "ANA:A1-1") is None
        with pytest.raises(counting.CountError):
            counting.submit(s, 999, [(a, la, 10)], "op1")
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        assert counting.open_for(s, "ANA:A1-1") == cid
        assert counting.open_counts(s, ["ANA:A1-1"], "muh") == []               # no second open count on the same shelf
        assert [r["sku"] for r in counting.rows_to_count(s, cid)] and counting.open_list(s)[0]["id"] == cid
        with pytest.raises(counting.CountError):
            counting.open_counts(s, ["ANA:GIRIS", "YOLDA:IADE"], "muh")           # transit / area are not counted


def test_no_diff_closes_diff_waits_for_approval(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        b, lb = _lot(s, "B", 100)
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        res = counting.submit(s, cid, [(a, la, 8), (b, lb, 100)], "op1")
        assert res == {"count_id": cid, "ok": 1, "diff": 1}
        assert _bal(s, a) == 10                                                   # stock does not change without approval
        assert s.get(StockCount, cid).status == "COUNTED"
        with pytest.raises(counting.CountError):
            counting.submit(s, cid, [(a, la, 8)], "op1")                          # cannot be submitted twice
        with pytest.raises(counting.CountError, match="iki kişi"):
            counting.approve(s, cid, "op1")
        assert counting.approve(s, cid, "muh") == {"applied": 1, "stale": 0, "reopened": None}
        assert _bal(s, a) == 8 and s.get(StockCount, cid).status == "CLOSED"
        with pytest.raises(counting.CountError):
            counting.approve(s, cid, "muh")                                       # not applied twice
        cid2 = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        assert counting.submit(s, cid2, [(a, la, 8), (b, lb, 100)], "op1")["diff"] == 0
        assert s.get(StockCount, cid2).status == "CLOSED" and not counting.review_list(s)
        _ok(s)


def test_stale_count_not_applied_and_reopened(eng, monkeypatch):
    """Today a counted shelf is locked. A database from before the lock (or changed from outside) can still have a
    movement after the count: that row is not applied and the shelf is counted again."""
    with eng.begin() as c:
        c.exec_driver_sql("DROP TRIGGER trg_movement_counting_shelf")
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        counting.submit(s, cid, [(a, la, 4)], "op1")
        with monkeypatch.context() as m:
            m.setattr(stock, "counting_at", lambda _s: {})
            stock.issue(s, a, 1, "ANA:A1-1", batch=la, user="t")                  # stock changed after the count
        res = counting.approve(s, cid, "muh")
        assert res["applied"] == 0 and res["stale"] == 1 and res["reopened"]
        assert _bal(s, a) == 9 and counting.open_for(s, "ANA:A1-1") == res["reopened"]
        _ok(s)


def test_recount_keeps_stock_and_reopens(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        counting.submit(s, cid, [(a, la, 0)], "op1")
        new = counting.recount(s, cid, "muh", "tekrar say")
        assert _bal(s, a) == 10 and not counting.pending(s)
        assert counting.open_for(s, "ANA:A1-1") == new
        counting.cancel(s, new, "muh")
        assert counting.open_for(s, "ANA:A1-1") is None
        _ok(s)


def test_found_item_and_negative_rejected(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        c = catalog.save_product(s, None, {"brand": "X", "code": "C", "name": "Bulunan"}).id
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        with pytest.raises(counting.CountError):
            counting.submit(s, cid, [(a, la, -1)], "op1")                         # "not counted" is never submitted
        assert counting.submit(s, cid, [(a, la, 10), (c, None, 3)], "op1")["diff"] == 1
        counting.approve(s, cid, "muh")
        assert _bal(s, c) == 3
        _ok(s)


def test_shelf_overview_and_accuracy(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        ov = {r["location"]: r for r in counting.shelf_overview(s)}
        assert ov["ANA:A1-1"]["last"] is None and ov["ANA:A1-1"]["state"] == ""
        counting.open_and_submit(s, "ANA:A1-1", [(a, la, 10)], "op1", "muh")
        ov = {r["location"]: r for r in counting.shelf_overview(s)}
        assert ov["ANA:A1-1"]["last"] is not None
        assert counting.accuracy(s)["pct"] == 100.0
        assert counting.counts_summary(s) == {"open": 0, "review": 0}


def _two_shelves(s):
    a, la = _lot(s, "A", 10, "ANA:A1-1")
    stock.add_location(s, "KUCUK:STOK")
    return a, la


def test_nothing_goes_in_or_out_of_a_shelf_being_counted(eng):
    with session_scope(eng) as s:
        a, la = _two_shelves(s)
        stock.receive(s, a, 5, user="t")                                           # 5 more waiting in receiving
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        before = stock.lots(s)
        for call in (lambda: stock.issue(s, a, 1, "ANA:A1-1", batch=la, user="t"),
                     lambda: stock.relocate(s, a, 2, "ANA:A1-1", "KUCUK:STOK", user="t"),
                     lambda: stock.putaway(s, a, 5, "ANA:GIRIS", "ANA:A1-1", user="t"),
                     lambda: stock.receive(s, a, 1, to_addr="ANA:A1-1", user="t"),
                     lambda: stock.adjust_to(s, a, "ANA:A1-1", 3, la, user="muh")):     # a direct adjustment too
            with pytest.raises(stock.StockError, match="ANA:A1-1 rafında açık sayım var"):
                with s.begin_nested():
                    call()
            assert stock.lots(s) == before
        assert stock.suggest_pick(s, a, 1, "ANA") == [("ANA:GIRIS", stock.lots(s, a) and next(
            b for (lid, p, b), q in stock.lots(s, a).items() if lid == stock.get_location(s, "ANA:GIRIS").id), 1)]
        counting.submit(s, cid, [(a, la, 7)], "op1")                               # counted, waiting: still locked
        with pytest.raises(stock.StockError, match="açık sayım"):
            with s.begin_nested():
                stock.issue(s, a, 1, "ANA:A1-1", batch=la, user="t")
        assert counting.approve(s, cid, "muh")["applied"] == 1                     # only its own approval writes
        assert _bal(s, a) == 7
        stock.issue(s, a, 1, "ANA:A1-1", batch=la, user="t")                       # free again
        assert _bal(s, a) == 6
        _ok(s)


def test_the_database_refuses_it_too(eng):
    """Even a movement written past the service (a bug, an outside tool) cannot touch a shelf being counted."""
    import sqlalchemy
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        loc = stock.get_location(s, "ANA:A1-1").id
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
    sql = ("INSERT INTO movement (ts, type, product_id, qty, from_loc_id, to_loc_id, batch, op_id, ref, user, note, "
           "receiver, work_order, order_no, seal) VALUES (CURRENT_TIMESTAMP, ?, ?, 1, ?, NULL, ?, 'x', ?, 't', '', '', '', '', 'x')")
    for type_, ref in (("ISSUE", ""), ("ADJUST", ""), ("ADJUST", f"SAYIM-{cid + 1}"), ("REVERSE", f"SAYIM-{cid}")):
        with pytest.raises(sqlalchemy.exc.IntegrityError, match="açık sayım"), eng.begin() as c:
            c.exec_driver_sql(sql, (type_, a, loc, la, ref))
    with eng.begin() as c:
        c.exec_driver_sql(sql, ("ADJUST", a, loc, la, f"SAYIM-{cid}"))             # the count's own approval
    with session_scope(eng) as s:
        stock.rebuild_balances(s)
        assert _bal(s, a) == 9


def test_a_count_can_be_closed_and_stock_never_changes(eng):
    from wms import authz
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        b, lb = _lot(s, "B", 4, "ANA:A1-2")
        one, two = counting.open_counts(s, ["ANA:A1-1", "ANA:A1-2"], "muh")
        ov = {r["location"]: r for r in counting.shelf_overview(s)}
        assert (ov["ANA:A1-1"]["count_id"], ov["ANA:A1-2"]["count_id"]) == (one, two)
        assert counting.cancel(s, one, "muh") == "OPEN"
        assert counting.open_for(s, "ANA:A1-1") is None
        stock.issue(s, a, 1, "ANA:A1-1", batch=la, user="t")                       # the shelf is free again
        counting.submit(s, two, [(b, lb, 1)], "op1")
        with authz.acting("OPERATOR", "op1"), pytest.raises(counting.CountError):
            counting.cancel(s, two, "op1")                                         # differences: only an approver
        assert counting.cancel(s, two, "muh", "yanlış raf") == "COUNTED"
        assert _bal(s, b, "ANA:A1-2") == 4 and not counting.pending(s)
        assert s.get(StockCount, two).status == "CANCELLED"
        with pytest.raises(counting.CountError, match="zaten kapanmış"):
            counting.cancel(s, two, "muh")
        _ok(s)


def test_a_transfer_is_not_blocked_by_an_older_lot_on_a_counted_shelf(eng):
    """Warehouse FIFO would ask for the older lot first; that shelf is locked, so the next shelf may be used."""
    with session_scope(eng) as s:
        a, old = _lot(s, "A", 3, "ANA:A1-1")
        stock.add_location(s, "ANA:A1-2")
        stock.assign_product(s, "ANA:A1-2", a, True)
        stock.receive(s, a, 4, user="t")
        new = stock.putaway(s, a, 4, "ANA:GIRIS", "ANA:A1-2", user="t").batch
        stock.add_location(s, "KUCUK:STOK")
        with pytest.raises(stock.StockError, match="FIFO"):
            with s.begin_nested():
                stock.relocate(s, a, 1, "ANA:A1-2", "KUCUK:STOK", warehouse_fifo=True, user="t")
        counting.open_counts(s, ["ANA:A1-1"], "muh")
        stock.relocate(s, a, 1, "ANA:A1-2", "KUCUK:STOK", batch=new, warehouse_fifo=True, user="t")
        assert _bal(s, a, "KUCUK:STOK") == 1 and _bal(s, a) == 3
        _ok(s)


def test_web_closes_a_count_like_the_desktop(eng):
    from wms.services import web_pages
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        counting.submit(s, cid, [(a, la, 6)], "op1")
    admin = {"username": "muh", "role": "ADMIN"}
    from wms import authz
    with session_scope(eng) as s, authz.acting("ADMIN", "muh"):
        out = web_pages.call(s, admin, "count_cancel", "w", {"id": cid})
    assert "farklar işlenmedi" in out["text"]
    with session_scope(eng) as s:
        assert _bal(s, a) == 10 and s.get(StockCount, cid).status == "CANCELLED"
        _ok(s)


def test_count_fuzz_ledger_consistent(eng):
    """Random open / count / approve / recount / issue: ledger = balance, stock never negative."""
    rnd = random.Random(7)
    with session_scope(eng) as s:
        lots = [_lot(s, f"P{i}", rnd.randint(1, 40), f"ANA:A1-{i % 3 + 1}") for i in range(6)]
        addrs = sorted({f"ANA:A1-{i % 3 + 1}" for i in range(6)})
        for step in range(150):
            r = rnd.random()
            addr = rnd.choice(addrs)
            if r < 0.25:
                counting.open_counts(s, [addr], "muh")
            elif r < 0.5 and counting.open_list(s):
                t = rnd.choice(counting.open_list(s))
                rows = counting.rows_to_count(s, t["id"])
                if rows:
                    counting.submit(s, t["id"], [(x["pid"], x["batch"], max(0, x["system"] + rnd.randint(-5, 5)))
                                                 for x in rows], rnd.choice(["op1", "op2"]))
            elif r < 0.7 and counting.review_list(s):
                c = rnd.choice(counting.review_list(s))
                who = "op2" if c["user"] == "op1" else "op1"
                (counting.approve if rnd.random() < 0.7 else counting.recount)(s, c["id"], who)
            elif r < 0.8 and counting.shelf_overview(s):
                busy = [x for x in counting.shelf_overview(s) if x["count_id"]]
                if busy:
                    x = rnd.choice(busy)
                    counting.cancel(s, x["count_id"], "muh")                      # closed: stock does not change
            else:
                pid, lot = rnd.choice(lots)
                loc = next((k for k, q in stock.lots(s, pid).items() if q > 0), None)
                if loc:
                    before = stock.lots(s)
                    addr = s.get(stock.Location, loc[0]).full_code
                    if loc[0] in stock.counting_at(s):                            # a shelf being counted is locked
                        with pytest.raises(stock.StockError, match="açık sayım"):
                            with s.begin_nested():
                                stock.issue(s, pid, 1, addr, batch=loc[2], user="t")
                        assert stock.lots(s) == before
                    else:
                        stock.issue(s, pid, 1, addr, batch=loc[2], user="t")
            _ok(s)
        assert all(q >= 0 for q in stock.lots(s).values())


def test_an_old_database_gets_the_count_lock(eng):
    """Schema 34: a database of 1.9.6 gets the guard when it is opened; open counts there are locked from then on."""
    from wms import db
    with eng.begin() as c:
        c.exec_driver_sql("DROP TRIGGER trg_movement_counting_shelf")
        c.exec_driver_sql("PRAGMA user_version = 33")
    init_db(eng)
    with eng.connect() as c:
        assert c.exec_driver_sql("SELECT 1 FROM sqlite_master WHERE name = 'trg_movement_counting_shelf'").scalar() == 1
        assert c.exec_driver_sql("PRAGMA user_version").scalar() == db.SCHEMA_VERSION >= 34


def test_counting_ui_wheel_safe_and_filters(eng):
    """Counting boxes start locked (no hover/wheel/stray-key activation), unlock on click, lock on Enter, and reopen on next click."""
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QKeyEvent, QMouseEvent, QWheelEvent
    from PyQt6.QtWidgets import QApplication
    from wms.ui.base import Context
    from wms.ui.pages.counting import UNCOUNTED, CountPage

    app = QApplication.instance() or QApplication([])
    with session_scope(eng) as s:
        _lot(s, "A1", 10)
        _lot(s, "B2", 5)
        counting.open_counts(s, ["ANA:A1-1"], "muh")
    page = CountPage(Context(eng, {"username": "op1", "role": "OPERATOR"}))
    page.refresh()
    page.show()
    app.processEvents()
    try:
        assert len(page.spins) == 2
        sp0, sp1 = page.spins
        assert sp0.value() == UNCOUNTED
        assert sp0.isReadOnly() and sp0.property("editing") == "false"
        assert sp0.focusPolicy() == Qt.FocusPolicy.NoFocus

        # Wheel while locked: ignored, value untouched
        ev = QWheelEvent(QPointF(10, 10), QPointF(10, 10), QPoint(0, 0), QPoint(0, 120),
                         Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                         Qt.ScrollPhase.NoScrollPhase, False)
        sp0.wheelEvent(ev)
        assert not ev.isAccepted() and sp0.value() == UNCOUNTED

        # Stray key while locked: ignored
        k5 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_5, Qt.KeyboardModifier.NoModifier, "5")
        sp0.keyPressEvent(k5)
        assert sp0.value() == UNCOUNTED and sp0.isReadOnly()

        # Left click unlocks for keyboard input
        click = QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(10, 10), QPointF(10, 10),
                            Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(sp0.lineEdit(), click)
        app.processEvents()
        assert not sp0.isReadOnly() and sp0.property("editing") == "true"

        # Typing + Enter commits and locks again; next row stays locked
        sp0.lineEdit().setText("7")
        ret = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
        sp0.keyPressEvent(ret)
        app.processEvents()
        assert sp0.value() == 7 and sp0.isReadOnly() and sp0.property("editing") == "false"
        assert sp0.property("counted") == "true"
        assert sp1.isReadOnly() and sp1.property("editing") == "false"

        page.only_uncounted.setChecked(True)
        assert page.table.isRowHidden(0) and not page.table.isRowHidden(1)
        page.only_uncounted.setChecked(False)
        assert not page.table.isRowHidden(0) and not page.table.isRowHidden(1)

        page.f_row_search.setText("B2")
        assert page.table.isRowHidden(0) and not page.table.isRowHidden(1)
        page.f_row_search.clear()

        # Next click reopens; Esc resets to uncounted and locks
        click2 = QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(10, 10), QPointF(10, 10),
                             Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(sp0.lineEdit(), click2)
        assert not sp0.isReadOnly() and sp0.property("editing") == "true"
        esc = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier)
        sp0.keyPressEvent(esc)
        assert sp0.value() == UNCOUNTED and sp0.isReadOnly() and sp0.property("counted") == "false"
    finally:
        page.close()
