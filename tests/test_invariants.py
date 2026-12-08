"""Stock invariants: random operation sequences check for 'stock counted twice / not deducted' kinds of bugs.

After every step:
  1. Ledger = current stock table (verify_balances).
  2. No negative balance.
  3. A (non-empty) lot code is in at most one location.
  4. The product total only changes through in / out operations: move, putaway, area, lot split DO NOT change the
     total (the expected total is computed separately and compared).
  5. A failing operation leaves no trace (savepoint rolled back, state unchanged).
  6. Undoing the last operation returns stock, lot by lot, to its state before the operation.
"""
import os
import random
from collections import defaultdict

import pytest
from sqlalchemy import func, select

from wms.db import init_db, make_engine, session_scope
from wms.models import Location, StockBalance
from wms.services import catalog, stock

SHELVES = ["ANA:A1-1", "ANA:A1-2", "ANA:A2-1", "KUCUK:STOK"]


def _snapshot(s) -> dict:
    s.flush()
    return {(l, p, b): round(q, 6) for l, p, b, q in s.execute(
        select(StockBalance.location_id, StockBalance.product_id, StockBalance.batch, StockBalance.qty)
        .where(StockBalance.qty != 0))}


def _check(s, expected: dict, where: str):
    assert stock.verify_balances(s) == [], f"{where}: defter ≠ bakiye"
    assert not s.scalar(select(func.count()).select_from(StockBalance).where(StockBalance.qty < -1e-9)), \
        f"{where}: eksi bakiye"
    places = defaultdict(set)
    for l, p, b in _snapshot(s):
        if b:
            places[(p, b)].add(l)
    multi = {k: v for k, v in places.items() if len(v) > 1}
    assert not multi, f"{where}: parti birden çok adreste {multi}"
    shelves = {l.id for l in s.scalars(select(Location).where(Location.kind == "NORMAL")) if l.warehouse.code == "ANA"}
    loose = [(l, p) for (l, p, b), q in _snapshot(s).items() if l in shelves and not b and q > 0]
    assert not loose, f"{where}: rafta partisiz ('havadan') stok {loose}"
    tot = defaultdict(float)
    for (l, p, b), q in _snapshot(s).items():
        tot[p] += q
    for p, q in expected.items():
        assert abs(tot.get(p, 0) - q) < 1e-6, f"{where}: ürün {p} toplamı {tot.get(p, 0)} ≠ beklenen {q}"


def _lots_at(s, kinds: set[str], pid=None):
    """[(location, product, lot, qty)] — in locations of the given type."""
    locs = {l.id: l for l in s.scalars(select(Location))}
    return [(locs[l].full_code, p, b, q) for (l, p, b), q in _snapshot(s).items()
            if locs[l].kind in kinds and q > 0 and (pid is None or p == pid)]


SEEDS = int(os.environ.get("WMS_FUZZ_SEEDS", "6"))          # long scan: WMS_FUZZ_SEEDS=200 WMS_FUZZ_STEPS=400
STEPS = int(os.environ.get("WMS_FUZZ_STEPS", "160"))


@pytest.mark.parametrize("seed", range(SEEDS))
def test_random_operations_keep_invariants(tmp_path, seed):
    rnd = random.Random(seed)
    eng = make_engine(f"sqlite:///{tmp_path / f'inv{seed}.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        pids = [catalog.save_product(s, None, {"brand": "T", "code": f"P{i}"}).id for i in range(3)]
        for a in SHELVES:
            stock.add_location(s, a)
    expected = defaultdict(float)
    q = lambda have: max(1, rnd.randint(1, int(have))) if have >= 1 else None
    counts = defaultdict(int)
    with session_scope(eng) as s:
        for step in range(STEPS):
            op = rnd.choice(["receive", "receive", "putaway", "putaway", "putaway", "assign_lot", "relocate",
                             "move_address", "issue", "to_area", "close_area", "return_use", "adjust",
                             "count_address", "cancel"])
            before, exp_before = _snapshot(s), dict(expected)
            delta = defaultdict(float)
            sp = s.begin_nested()
            try:
                m = None
                if op == "receive":
                    pid, n = rnd.choice(pids), rnd.randint(1, 30)
                    wh = rnd.choice(["ANA", "KUCUK"])
                    # mostly package = new lot; sometimes an old-style unlotted receipt (needs a code before putaway)
                    m = stock.receive(s, pid, n, wh, batch=rnd.choice([None, None, None, ""]), user="t")
                    delta[pid] += n
                elif op == "assign_lot":
                    c = [x for x in _lots_at(s, {"GIRIS"}) if not x[2]]
                    if not c:
                        sp.rollback()
                        continue
                    addr, pid, b, have = rnd.choice(c)
                    stock.assign_lot(s, pid, addr, rnd.choice([None, q(have)]), user="t")
                elif op == "putaway":
                    c = _lots_at(s, {"GIRIS"})
                    if not c:
                        sp.rollback()
                        continue
                    addr, pid, b, have = rnd.choice(c)
                    to = rnd.choice([x for x in SHELVES if x.startswith(addr.split(":")[0])])
                    # mostly correct (the whole lot); sometimes a wrong quantity / no lot → must be rejected
                    n = have if rnd.random() < 0.8 else q(have)
                    m = stock.putaway(s, pid, n, addr, to, batch=rnd.choice([b, b, b, None]), user="t")
                    assert m.batch and m.qty == have, f"adım {step}: adresleme partisiz / parça parti yaptı"
                elif op == "relocate":
                    c = _lots_at(s, {"GIRIS", "NORMAL"})
                    if not c:
                        sp.rollback()
                        continue
                    addr, pid, b, have = rnd.choice(c)
                    to = rnd.choice([x for x in SHELVES + ["ANA:GIRIS"] if x != addr])
                    m = stock.relocate(s, pid, q(have), addr, to, batch=b, user="t")
                elif op == "move_address":
                    c = _lots_at(s, {"GIRIS", "NORMAL"})
                    if not c:
                        sp.rollback()
                        continue
                    addr = rnd.choice(c)[0]
                    rows = [(p, b, q(h)) for a, p, b, h in c if a == addr and rnd.random() < 0.7] or \
                           [next((p, b, h) for a, p, b, h in c if a == addr)]
                    to = rnd.choice([x for x in SHELVES if x != addr])
                    m = stock.move_address(s, addr, to, rows, user="t")[0]
                elif op == "issue":
                    c = _lots_at(s, {"GIRIS", "NORMAL"})
                    if not c:
                        sp.rollback()
                        continue
                    addr, pid, b, have = rnd.choice(c)
                    n = q(have)
                    m = stock.issue(s, pid, n, addr, batch=b, user="t", ref="Hat")
                    delta[pid] -= n
                elif op == "to_area":
                    c = [x for x in _lots_at(s, {"GIRIS", "NORMAL"}) if x[0].startswith("KUCUK:")]   # line-side only
                    if not c:
                        sp.rollback()
                        continue
                    addr, pid, b, have = rnd.choice(c)
                    m = stock.to_area(s, pid, q(have), addr, batch=b, user="t", ref="Hat")
                elif op == "close_area":
                    c = _lots_at(s, {"ALAN"})
                    if not c:
                        sp.rollback()
                        continue
                    addr, pid, b, have = rnd.choice(c)
                    tot_area = sum(x[3] for x in c if x[0] == addr and x[1] == pid)
                    used = rnd.randint(0, int(tot_area))
                    stock.close_area(s, pid, addr, used, rnd.choice(["ANA", "KUCUK"]), user="t")
                    delta[pid] -= used
                elif op == "return_use":
                    pid = rnd.choice(pids)
                    r = stock.returnable(s, pid)
                    if r < 1:
                        sp.rollback()
                        continue
                    n = rnd.randint(1, int(r))
                    m = stock.return_from_use(s, pid, n, rnd.choice(SHELVES + ["ANA:GIRIS"]), user="t")
                    delta[pid] += n
                elif op == "adjust":
                    c = _lots_at(s, {"GIRIS", "NORMAL"})
                    if not c:
                        sp.rollback()
                        continue
                    addr, pid, b, have = rnd.choice(c)
                    new = max(0, have + rnd.randint(-5, 5))
                    m = stock.adjust_to(s, pid, addr, new, b, user="t")
                    delta[pid] += new - have
                elif op == "count_address":
                    addr = rnd.choice(SHELVES)
                    rows = [(p, b, max(0, h + rnd.randint(-3, 3))) for a, p, b, h in _lots_at(s, {"NORMAL"})
                            if a == addr]
                    for p, b, n in rows:
                        delta[p] += n - next(h for a, pp, bb, h in _lots_at(s, {"NORMAL"}) if a == addr and pp == p
                                             and bb == b)
                    extra = rnd.choice(pids)
                    k = rnd.randint(0, 4)
                    rows.append((extra, None, k))                      # found (unrecorded) product
                    delta[extra] += k
                    ms = stock.count_address(s, addr, rows, user="t")
                    m = ms[0] if ms else None
                elif op == "cancel":
                    last = getattr(s, "_last_op", None)
                    if not last:
                        sp.rollback()
                        continue
                    mid, snap, exp = last
                    stock.cancel_operation(s, mid, "t", any_user=True)
                    sp.commit()
                    assert _snapshot(s) == snap, f"adım {step}: geri alma önceki duruma dönmedi"
                    expected = defaultdict(float, exp)
                    s._last_op = None
                    _check(s, expected, f"adım {step} cancel")
                    counts[op] += 1
                    continue
                sp.commit()
            except stock.StockError:
                sp.rollback()
                assert _snapshot(s) == before, f"adım {step} {op}: hata veren işlem iz bıraktı"
                expected = defaultdict(float, exp_before)
                counts["refused"] += 1
                continue
            for p, d in delta.items():
                expected[p] += d
            # the undo check only makes sense for the LAST operation: reset after an operation with unknown movement id
            s._last_op = (m.id, before, exp_before) if m is not None and _snapshot(s) != before else None
            counts[op] += 1
            _check(s, expected, f"adım {step} {op}")
    assert counts["putaway"] and counts["receive"] and counts["cancel"]     # the scenario really ran
    from wms import seal
    with session_scope(eng) as s:                                           # every write path is sealed
        assert seal.verify(s)["ok"] and seal.verify(s, seal.AUDIT)["ok"]
    eng.dispose()
