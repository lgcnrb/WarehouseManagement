"""Stock integrity — the most critical topic. These tests push the claim 'wrong stock under no circumstances':

1. Area-heavy random flow + undoing a RANDOM OLD operation (not the last one): at every step ledger = stock table,
   no negatives, a lot in a single location, the product total only changes through in / out.
2. Concurrency: two connections (like two computers) issue from the same lot at the same time → no lost update /
   negative stock; stock drops by exactly the sum of the successful issues.
3. Fault injection: an error in the middle of a multi-movement operation → nothing is written (all or nothing).
"""
import random
import threading
from collections import defaultdict

import pytest
from sqlalchemy import func, select

from wms.db import init_db, make_engine, session_scope
from wms.models import Location, Movement, StockBalance
from wms.services import catalog, stock
from wms.ui.base import KEY_ROLE

SHELVES = ["ANA:A1-1", "ANA:A1-2", "KUCUK:STOK"]


def _snap(s):
    s.flush()
    return {(l, p, b): round(q, 6) for l, p, b, q in s.execute(
        select(StockBalance.location_id, StockBalance.product_id, StockBalance.batch, StockBalance.qty)
        .where(StockBalance.qty != 0))}


def _check(s, expected, where):
    assert stock.verify_balances(s) == [], f"{where}: defter ≠ stok tablosu"
    assert not s.scalar(select(func.count()).select_from(StockBalance).where(StockBalance.qty < -1e-9)), \
        f"{where}: eksi stok"
    places = defaultdict(set)
    tot = defaultdict(float)
    for (l, p, b), q in _snap(s).items():
        tot[p] += q
        if b and q > 0:
            places[(p, b)].add(l)
    assert not {k: v for k, v in places.items() if len(v) > 1}, f"{where}: parti iki adreste"
    for p, q in expected.items():
        assert abs(tot.get(p, 0) - q) < 1e-6, f"{where}: ürün {p} toplam {tot.get(p, 0)} ≠ beklenen {q}"


def _setup(eng, n=3):
    with session_scope(eng) as s:
        pids = [catalog.save_product(s, None, {"brand": "T", "code": f"P{i}"}).id for i in range(n)]
        for a in SHELVES:
            stock.add_location(s, a)
        stock.add_location(s, "EKIPMAN:HAT2")
        for pid in pids:                       # an assigned shelf for every product in every warehouse
            stock.set_product_addresses(s, pid, SHELVES)
    return pids


@pytest.mark.parametrize("seed", range(5))
def test_area_flow_with_random_old_cancels(tmp_path, seed):
    rnd = random.Random(1000 + seed)
    eng = make_engine(f"sqlite:///{tmp_path / f'a{seed}.db'}")
    init_db(eng)
    pids = _setup(eng)
    expected = defaultdict(float)
    ops: list[tuple[int, dict]] = []           # (first movement id, effect of that operation on the product total)
    stats = defaultdict(int)
    with session_scope(eng) as s:
        def lots(kinds):
            locs = {l.id: l for l in s.scalars(select(Location))}
            return [(locs[l].full_code, p, b, q) for (l, p, b), q in _snap(s).items()
                    if q > 0 and locs[l].kind in kinds]
        for step in range(220):
            op = rnd.choice(["receive", "putaway", "putaway", "to_area", "to_area", "close_area", "close_area",
                             "issue", "relocate", "cancel", "cancel"])
            before, exp0 = _snap(s), dict(expected)
            delta = defaultdict(float)
            sp = s.begin_nested()
            try:
                m = None
                if op == "receive":
                    pid, n = rnd.choice(pids), rnd.randint(1, 20)
                    m = stock.receive(s, pid, n, rnd.choice(["ANA", "KUCUK"]), batch="", user="t")
                    delta[pid] += n
                elif op == "putaway":
                    c = lots({"GIRIS"})
                    if not c:
                        sp.rollback(); continue
                    a, pid, b, h = rnd.choice(c)
                    to = rnd.choice([x for x in SHELVES if x.startswith(a.split(":")[0])])
                    m = stock.putaway(s, pid, rnd.randint(1, int(h)) if h >= 1 else h, a, to,
                                      batch=rnd.choice([b, None]), user="t")
                elif op == "to_area":
                    c = [x for x in lots({"NORMAL", "GIRIS"}) if x[0].startswith("KUCUK:")]   # line-side only
                    if not c:
                        sp.rollback(); continue
                    a, pid, b, h = rnd.choice(c)
                    m = stock.to_area(s, pid, rnd.randint(1, int(h)) if h >= 1 else h, a,
                                      rnd.choice([stock.DEFAULT_AREA, "EKIPMAN:HAT2"]), batch=b, user="t", ref="Hat")
                elif op == "close_area":
                    c = lots({"ALAN"})
                    if not c:
                        sp.rollback(); continue
                    a, pid, b, h = rnd.choice(c)
                    one = rnd.random() < 0.4                     # only that lot / everything in the area
                    have = h if one else sum(x[3] for x in c if x[0] == a and x[1] == pid)
                    used = rnd.randint(0, int(have))
                    first_id = (s.scalar(select(func.max(Movement.id))) or 0) + 1
                    stock.close_area(s, pid, a, used, rnd.choice(["ANA", "KUCUK"]), batch=b if one else None,
                                     user="t")
                    m = s.get(Movement, first_id)
                    delta[pid] -= used
                elif op == "issue":
                    c = lots({"NORMAL", "GIRIS"})
                    if not c:
                        sp.rollback(); continue
                    a, pid, b, h = rnd.choice(c)
                    n = rnd.randint(1, int(h)) if h >= 1 else h
                    m = stock.issue(s, pid, n, a, batch=b, user="t", ref="Hat")
                    delta[pid] -= n
                elif op == "relocate":
                    c = lots({"NORMAL"})
                    if not c:
                        sp.rollback(); continue
                    a, pid, b, h = rnd.choice(c)
                    m = stock.relocate(s, pid, rnd.randint(1, int(h)) if h >= 1 else h, a,
                                       rnd.choice([x for x in SHELVES if x != a]), batch=b, user="t")
                elif op == "cancel":
                    if not ops:
                        sp.rollback(); continue
                    i = rnd.randrange(len(ops))                  # a RANDOM old operation
                    mid, eff = ops[i]
                    stock.cancel_operation(s, mid, "t", any_user=True)
                    sp.commit()
                    for p, d in eff.items():
                        expected[p] -= d
                    ops.pop(i)
                    stats["cancel"] += 1
                    _check(s, expected, f"adım {step} iptal #{mid}")
                    continue
                sp.commit()
            except stock.StockError:
                sp.rollback()
                assert _snap(s) == before, f"adım {step} {op}: reddedilen işlem iz bıraktı"
                expected = defaultdict(float, exp0)
                stats["refused"] += 1
                continue
            for p, d in delta.items():
                expected[p] += d
            if m is not None:
                ops.append((m.id, dict(delta)))
            stats[op] += 1
            _check(s, expected, f"adım {step} {op}")
    assert stats["close_area"] >= 5 and stats["to_area"] >= 5 and stats["cancel"] >= 5, stats
    eng.dispose()


def test_concurrent_issues_never_oversell(tmp_path):
    """Two computers issue from the same lot at the same time: cannot issue more than the total stock, no lost update."""
    db = tmp_path / "c.db"
    eng = make_engine(f"sqlite:///{db}")
    init_db(eng)
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "T", "code": "C"})
        stock.add_location(s, "ANA:A1-1")
        stock.receive(s, p.id, 50, to_addr="ANA:A1-1", user="t")
        pid = p.id
    ok, refused, errors = [], [], []

    def worker(name):
        e = make_engine(f"sqlite:///{db}")              # separate connection pool = separate computer
        for _ in range(40):
            try:
                with session_scope(e) as s:
                    stock.issue(s, pid, 1, "ANA:A1-1", user=name, ref="Hat")
                ok.append(name)
            except stock.StockError:
                refused.append(name)
            except Exception as ex:                      # noqa: BLE001
                errors.append(repr(ex))
        e.dispose()
    ts = [threading.Thread(target=worker, args=(f"pc{i}",)) for i in range(3)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert not errors, errors[:3]
    assert len(ok) == 50 and len(refused) == 70                      # 120 attempts, there were only 50 pcs
    with session_scope(eng) as s:
        assert stock.balance(s, pid, stock.get_location(s, "ANA:A1-1").id) == 0
        assert stock.verify_balances(s) == []
        assert s.scalar(select(func.count()).select_from(Movement).where(Movement.type == "ISSUE")) == 50
    eng.dispose()


@pytest.mark.parametrize("fail_at", [1, 2, 3, 4])
def test_fault_mid_operation_writes_nothing(tmp_path, monkeypatch, fail_at):
    """A fault while writing the Nth movement in multi-movement operations (assign lot code, close area, address
    transfer): the operation is rolled back completely; no half record remains."""
    eng = make_engine(f"sqlite:///{tmp_path / 'f.db'}")
    init_db(eng)
    pids = _setup(eng, 2)
    with session_scope(eng) as s:
        lot_a = stock.receive(s, pids[0], 6, user="t").batch                 # paket A
        lot_b = stock.receive(s, pids[0], 4, user="t").batch                 # package B (waiting in receiving)
        stock.receive(s, pids[0], 3, batch="", user="t")                     # old-style unlotted
        stock.putaway(s, pids[0], 6, "ANA:GIRIS", "ANA:A1-1", batch=lot_a, user="t")
        stock.relocate(s, pids[0], 4, "ANA:A1-1", "KUCUK:STOK", user="t")   # flow: main → line-side → area
        stock.to_area(s, pids[0], 4, "KUCUK:STOK", user="t", ref="Hat")
        stock.receive(s, pids[1], 5, user="t")
        stock.putaway(s, pids[1], 5, "ANA:GIRIS", "ANA:A1-1", user="t")
    real = stock._record
    scenarios = [
        lambda s: stock.assign_lot(s, pids[0], "ANA:GIRIS", user="t"),                   # out of unlotted + new code
        lambda s: stock.putaway(s, pids[0], 4, "ANA:GIRIS", "ANA:A1-2", batch=lot_b, user="t"),   # the whole package
        lambda s: stock.close_area(s, pids[0], stock.DEFAULT_AREA, 1, "ANA", user="t"),   # issue + return
        lambda s: stock.move_address(s, "ANA:A1-1", "ANA:A1-2",
                                     [(pids[0], b, q) for (l, p, b), q in stock.lots(s).items()
                                      if p == pids[0] and l == stock.get_location(s, "ANA:A1-1").id]
                                     + [(pids[1], b, 2) for (l, p, b), q in stock.lots(s).items()
                                        if p == pids[1]], user="t"),
    ]
    for run in scenarios:
        with session_scope(eng) as s:
            before = _snap(s)
            n_moves = s.scalar(select(func.count()).select_from(Movement))
        calls = {"n": 0}

        def flaky(s, m):
            calls["n"] += 1
            if calls["n"] == fail_at:
                raise RuntimeError("elektrik kesildi")
            return real(s, m)
        monkeypatch.setattr(stock, "_record", flaky)
        try:
            with session_scope(eng) as s:
                run(s)
        except RuntimeError:
            pass
        monkeypatch.setattr(stock, "_record", real)
        with session_scope(eng) as s:
            if calls["n"] >= fail_at:                   # the fault really happened inside the operation
                assert _snap(s) == before and s.scalar(select(func.count()).select_from(Movement)) == n_moves
            assert stock.verify_balances(s) == []
    eng.dispose()


def test_area_return_goes_back_to_origin_and_integrity_watch(tmp_path, monkeypatch):
    """Take back from area: the leftover returns to the warehouse it was issued from (default). The background guard
    reports an inconsistency."""
    from PyQt6.QtWidgets import QApplication
    from wms import db as _db
    from wms.models import User
    from wms.services import auth
    from wms.ui import background as bg
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    monkeypatch.setattr(_db, "DATA_DIR", tmp_path)
    eng = make_engine(f"sqlite:///{tmp_path / 'o.db'}")
    init_db(eng)
    pids = _setup(eng, 1)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Ad", "ADMIN", "admin12345")
        stock.receive(s, pids[0], 6, user="t")
        stock.putaway(s, pids[0], 6, "ANA:GIRIS", "ANA:A1-1", user="t")       # single package: the lot is unambiguous
        stock.relocate(s, pids[0], 3, "ANA:A1-1", "KUCUK:STOK", user="t")   # flow: main → line-side → area
        stock.to_area(s, pids[0], 3, "KUCUK:STOK", user="t", ref="Hat")
        assert stock.area_origin(s, pids[0], stock.DEFAULT_AREA) == "KUCUK"
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="area_close", product_id=pids[0])
    assert page.f_wh.currentData() == "KUCUK"                   # default is the source warehouse (the line-side store)
    page.f_qty.setValue(2)                                      # 2 returned, 1 stays in the area (sub-lot)
    page.submit()                                               # return: no machine / receiver asked
    assert page.err.text() == ""
    with session_scope(eng) as s:
        assert stock.balance(s, pids[0], stock.get_location(s, "KUCUK:GIRIS").id) == 2
        assert stock.balance(s, pids[0], stock.get_location(s, "ANA:GIRIS").id) == 0
        assert stock.balance(s, pids[0], stock.get_location(s, stock.DEFAULT_AREA).id) == 1
        assert stock.verify_balances(s) == []
    page.close()
    QApplication.instance().processEvents()
    jobs = bg.BackgroundJobs(eng)
    got = []
    jobs.notify.connect(lambda t, m, k: got.append((t, k)))
    jobs._integrity(force=True)
    assert got == []                                            # intact
    with eng.begin() as c:                                      # corruption from outside (bypassing the guard)
        c.exec_driver_sql("DROP TRIGGER trg_balance_upd_non_negative")
        c.exec_driver_sql("UPDATE stock_balance SET qty = qty + 5")
    jobs._integrity(force=True)
    assert got and got[0] == ("Stok tutarlılık sorunu", "error")
    jobs._integrity(force=True)                                 # the same problem is not reported again
    assert len(got) == 1
    eng.dispose()


def test_receive_warns_if_same_product_received_recently_by_anyone(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    eng = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(eng)
    pids = _setup(eng, 1)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Ad", "ADMIN", "admin12345")
        m = stock.receive(s, pids[0], 40, batch="", user="ali")            # another user, just now
        mid = m.id
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="receive", product_id=pids[0], qty=40)
    text, tone = page._summary()
    assert tone == "warn" and "yakın zamanda stoğa eklendi" in text and "ali" in text
    with session_scope(eng) as s:
        stock.cancel_operation(s, mid, "ali", any_user=True)               # an undone receipt gives no warning
    page.open_with(op="receive", product_id=pids[0], qty=40)
    assert "yakın zamanda" not in page._summary()[0]
    page.close()
    QApplication.instance().processEvents()
    eng.dispose()


def test_putaway_waiting_list(tmp_path, monkeypatch):
    """Putaway: every PACKAGE (lot) waiting in receiving is a separate row on the side; a click selects the lot and the
    quantity becomes the whole lot. Unlotted (old) stock cannot be put away: first 'Assign lot code', then putaway."""
    from wms import db as _db
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    monkeypatch.setattr(_db, "DATA_DIR", tmp_path)
    eng = make_engine(f"sqlite:///{tmp_path / 'w.db'}")
    init_db(eng)
    pids = _setup(eng, 2)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Ad", "ADMIN", "admin12345")
        lot0 = stock.receive(s, pids[0], 4, user="t").batch                   # package: lot code at receipt
        stock.receive(s, pids[1], 2, user="t")
        stock.putaway(s, pids[1], 2, "ANA:GIRIS", "ANA:A1-2", user="t")      # on the shelf: must not be in the list
        stock.receive(s, pids[1], 3, "ANA", batch="", user="t")             # old-style unlotted
        stock.receive(s, pids[1], 1, "KUCUK", user="t")                     # ready to use, no putaway needed
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    page.set_op("putaway")
    page.refresh()
    assert page.wcard.isVisible() and page.wtable.rowCount() == 2
    keys = {page.wtable.item(r, 0).data(KEY_ROLE) for r in range(2)}
    assert keys == {(pids[0], "ANA:GIRIS", lot0), (pids[1], "ANA:GIRIS", "")}
    row = next(r for r in range(2) if page.wtable.item(r, 0).data(KEY_ROLE)[0] == pids[1])
    assert "A1-2" in page.wtable.item(row, 5).text()                          # assigned shelf in that warehouse
    assert "partisiz" in page.wtable.item(row, 3).text() and page.wtable.item(row, 2).text() == "ANA:GIRIS"
    page._pick_waiting(row)                                                    # unlotted: save disabled
    assert page.f_product.currentData() == pids[1] and page.f_from.currentText().split()[0] == "ANA:GIRIS"
    assert page._batch_value() is None and not page.go.isEnabled() and page.b_lot.isVisibleTo(page)
    page.f_to.setCurrentText("ANA:A1-2")
    assert page._summary()[1] == "need" and "parti" in page._summary()[0]
    from PyQt6.QtWidgets import QInputDialog
    monkeypatch.setattr(QInputDialog, "getInt", lambda *a, **k: (3, True))
    page._assign_lot()                                                         # assign package code → print the label
    new = page.label_panel.lots[0]["batch"]
    assert new and page._batch_value() == new and page.f_qty.value() == 3
    page.f_to.setCurrentText("ANA:A1-2")
    page.submit()
    assert page.err.text() == ""
    page._pick_waiting(next(r for r in range(page.wtable.rowCount())
                            if page.wtable.item(r, 0).data(KEY_ROLE)[0] == pids[0]))
    assert page.f_product.currentData() == pids[0] and page.f_from.currentText().split()[0] == "ANA:GIRIS"
    assert page._batch_value() == lot0 and page.f_qty.value() == 4 and page.f_qty.isReadOnly()   # the whole package
    with session_scope(eng) as s:
        assert stock.balance(s, pids[1], stock.get_location(s, "ANA:A1-2").id, new) == 3
        assert stock.balance(s, pids[1], stock.get_location(s, "ANA:GIRIS").id, "") == 0
        assert stock.verify_balances(s) == []
    page.set_op("transfer")                                                    # transfer: shelf stock per store (tabs)
    assert page.wcard.isVisible() and page.rtable.isVisible() and not page.wtable.isVisible()
    page.set_op("issue")                                                       # consume: items in the area are listed
    assert page.wcard.isVisible() and page.wtable.isVisible()
    page.set_op("area_out")                                                    # issue to area: main / line-side stock
    assert page.stable.isVisible() and page.stable.rowCount() >= 1
    sku = page.stable.item(0, 0).text()
    page.wsearch.setText(sku.lower())                                          # side search: filters
    shown = [r for r in range(page.stable.rowCount()) if not page.stable.isRowHidden(r)]
    assert shown and all(sku.lower() in page.stable.item(r, 0).text().lower() for r in shown)
    page.wsearch.setText("zzzz")
    assert all(page.stable.isRowHidden(r) for r in range(page.stable.rowCount()))
    page.wsearch.clear()
    page.close()


def test_part_of_a_lot_to_the_area_splits_it_and_the_rest_stays(tmp_path):
    """User 2026-11-20: 10 of a 15-piece lot go to the area → 10 leave as a sub-lot, 5 stay in the lot on the shelf."""
    eng = make_engine(f"sqlite:///{tmp_path / 'split.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        stock.add_location(s, "KUCUK:STOK")
        pid = catalog.save_product(s, None, {"brand": "X", "code": "S1", "name": "Sigorta"}).id
        stock.set_product_addresses(s, pid, ["KUCUK:STOK"])
        m = stock.receive(s, pid, 15, warehouse="KUCUK")
        lot = m.batch
    with session_scope(eng) as s:
        stock.to_area(s, pid, 10, "KUCUK:STOK", batch=lot)
    with session_scope(eng) as s:
        shelf = stock.get_location(s, "KUCUK:STOK")
        area = stock.get_location(s, stock.DEFAULT_AREA)
        assert stock.batches_at(s, pid, shelf.id) == [(lot, 5)]                 # the rest stays in the same lot
        at_area = stock.batches_at(s, pid, area.id)
        assert len(at_area) == 1 and at_area[0][1] == 10 and at_area[0][0] != lot
        assert stock.parent_batch(at_area[0][0]) == lot                        # the part taken = a sub-lot of it
        assert not stock.verify_balances(s)
