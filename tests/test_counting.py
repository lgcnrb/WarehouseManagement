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


def test_stale_count_not_applied_and_reopened(eng):
    with session_scope(eng) as s:
        a, la = _lot(s, "A", 10)
        cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
        counting.submit(s, cid, [(a, la, 4)], "op1")
        stock.issue(s, a, 1, "ANA:A1-1", batch=la, user="t")                      # stock changed after the count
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
            else:
                pid, lot = rnd.choice(lots)
                cur = sum(q for (lid, p, b), q in stock.lots(s, pid).items())
                loc = next((k for k, q in stock.lots(s, pid).items() if q > 0), None)
                if loc and cur > 0:
                    stock.issue(s, pid, 1, s.get(stock.Location, loc[0]).full_code, batch=loc[2], user="t")
            _ok(s)
        assert all(q >= 0 for q in stock.lots(s).values())
