"""Usage reports: line / machine / part filters, machine analysis (cost, breakdown vs maintenance), usage trend."""
from datetime import date, datetime, timedelta

import pytest

from wms.db import init_db, make_engine, session_scope
from wms.services import auth, catalog, maintenance, report_builder as rb, stock


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{(tmp_path / 'u.db').as_posix()}")
    init_db(e)
    now = datetime.now().replace(microsecond=0)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "Admin12345!")
        stock.generate_locations(s, "ANA", ["A"], 2, 1)
        a = catalog.save_product(s, None, {"brand": "T", "code": "CNT", "name": "Conta", "price": 100})
        b = catalog.save_product(s, None, {"brand": "T", "code": "FLT", "name": "Filtre", "price": 3000})
        for p, shelf in ((a, "ANA:A1-1"), (b, "ANA:A2-1")):
            m = stock.receive(s, p.id, 50, "ANA", user="admin", ts=now - timedelta(days=80))
            stock.putaway(s, p.id, 50, "ANA:GIRIS", shelf, batch=m.batch, user="admin", ts=now - timedelta(days=80))
        maintenance.save_machine(s, None, "H1 Baskı", "Hat 1")
        maintenance.save_machine(s, None, "H2 Baskı", "Hat 2")
        for days, pid, qty, mach, why, shelf in (
                (45, a.id, 10, "H1 Baskı", "Periyodik bakım", "ANA:A1-1"),    # previous period (for the trend)
                (20, a.id, 4, "H1 Baskı", "Periyodik bakım", "ANA:A1-1"),
                (10, b.id, 1, "H1 Baskı", "Arıza", "ANA:A2-1"),
                (5, a.id, 6, "H2 Baskı", "Periyodik bakım", "ANA:A1-1"),
                (3, b.id, 2, "H2 Baskı", "Periyodik bakım", "ANA:A2-1")):
            stock.issue(s, pid, qty, shelf, ref=mach, note=why, user="admin", ts=now - timedelta(days=days))
        ids = {"van": a.id, "rak": b.id}
    e.ids = ids
    yield e
    e.dispose()


def _p(**kw):
    return rb.Params(date.today() - timedelta(days=30), date.today(), **kw)


def test_machine_analysis_usage_and_breakdowns(eng):
    with session_scope(eng) as s:
        r = rb.build(s, "machine_analysis", _p())
    rows = {x[0]: x for x in r.rows}
    assert set(rows) == {"H1 Baskı", "H2 Baskı"}
    h1, h2 = rows["H1 Baskı"], rows["H2 Baskı"]
    assert (h1[1], h1[2], h1[3], h1[4], h1[5], h1[6]) == ("Hat 1", 2, 2, 5, 1, 1)   # line, uses, types, qty, fail, plan
    assert (h2[4], h2[7]) == (8, "Conta")                              # 6 conta + 2 filtre; most used part
    assert not any(c.kind == "money" for c in r.columns)                # usage only, no cost


def test_machine_analysis_does_not_add_metres_to_piece_count(eng):
    with session_scope(eng) as s:
        belt = catalog.save_product(s, None, {"brand": "T", "code": "KYS", "name": "Conta", "unit": "metre"})
        received = stock.receive(s, belt.id, 50, "ANA", user="admin")
        stock.putaway(s, belt.id, 50, "ANA:GIRIS", "ANA:A2-1", batch=received.batch, user="admin")
        stock.issue(s, belt.id, 20, "ANA:A2-1", ref="H1 Baskı", user="admin")
        r = rb.build(s, "machine_analysis", _p(machine="H1 Baskı"))
    assert r.rows[0][2:5] == [3, 3, 5]
    assert any("yalnızca adet" in note for note in r.notes)


def test_filters_line_machine_part(eng):
    with session_scope(eng) as s:
        line2 = rb.build(s, "usage_history", _p(line="Hat 2"))
        mach1 = rb.build(s, "usage_by_machine", _p(machine="H1 Baskı"))
        part = rb.build(s, "usage_summary", _p(product_id=eng.ids["rak"]))
        both = rb.build(s, "machine_analysis", _p(line="Hat 1", product_id=eng.ids["van"]))
    assert {x[5] for x in line2.rows} == {"H2 Baskı"} and len(line2.rows) == 2
    assert {x[0] for x in mach1.rows} == {"H1 Baskı"}
    assert [x[3] for x in part.rows] == [3]                             # 1 + 2 filters, both machines
    assert [(x[0], x[4]) for x in both.rows] == [("H1 Baskı", 4)]
    assert "Hat 1" in both.subtitle and "Hat 2" in line2.subtitle


def test_usage_trend_compares_with_previous_period(eng):
    with session_scope(eng) as s:
        r = rb.build(s, "usage_trend", rb.Params(date.today() - timedelta(days=29), date.today(),
                                                 product_id=eng.ids["van"]))
    assert sum(x[1] for x in r.rows) == 2 and sum(x[2] for x in r.rows) == 10    # 4 + 6 conta in 30 days
    kpi = dict((k, v) for k, v, _ in r.kpis)
    assert kpi["Kullanım sayısı"] == "2 (+100%)"                        # previous 30 days: 1 use (45 days ago, 10 pcs)
    assert kpi["Kullanılan adet"] == "10 (+0%)"                         # 10 conta vs 10 conta
    assert not any(c.kind == "money" for c in r.columns)


def test_filters_only_for_usage_reports():
    assert {"usage_summary", "usage_by_machine", "usage_history", "machine_analysis", "usage_trend",
            "replacement_interval"} == rb.USAGE_FILTERED
    assert rb.USAGE_FILTERED <= set(rb.REPORTS)
