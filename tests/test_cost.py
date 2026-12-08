"""Cost: price on the product card, fixed on the movement when used; usage cost, stock value and
shortage amount only for the 'cost' permission (ADMIN + ENGINEER) on the desktop — the web never gets money."""
from datetime import date, timedelta

import pytest

from wms.config import can
from wms.db import init_db, make_engine, session_scope
from wms.services import catalog, product_sheet, stock
from wms.services import report_builder as rb


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'c.db'}")
    init_db(e)
    with session_scope(e) as s:
        for a in ("ANA:A1-1", "KUCUK:STOK"):
            stock.add_location(s, a)
        pid = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman", "price": 100}).id
        stock.set_product_addresses(s, pid, ["ANA:A1-1", "KUCUK:STOK"])
        lot = stock.receive(s, pid, 10, user="admin").batch
        stock.putaway(s, pid, 10, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="admin")
        stock.issue(s, pid, 2, "ANA:A1-1", ref="Pres 3", user="admin")
    e.pid = pid
    return e


def _p(cost):
    return rb.Params(date.today() - timedelta(days=7), date.today(), cost=cost)


def test_only_admin_and_engineer_see_cost():
    assert can("ADMIN", "cost") and can("ENGINEER", "cost")
    assert not can("OPERATOR", "cost") and not can("VIEWER", "cost")


def test_usage_cost_uses_the_price_at_the_time_of_use(eng):
    with session_scope(eng) as s:
        from wms.models import Product
        p = s.get(Product, eng.pid)
        catalog.save_product(s, p.id, {**catalog.product_dict(p), "price": 150})       # price goes up later
        stock.issue(s, p.id, 1, "ANA:A1-1", ref="Pres 3", user="admin")
    with session_scope(eng) as s:
        r = rb.build(s, "usage_summary", _p(True))
        assert r.columns[-1].title == "Maliyet" and r.rows[0][-1] == 2 * 100 + 1 * 150   # past usage keeps 100
        assert ("Kullanım maliyeti", rb.money(350), "primary") in r.kpis
        hist = rb.build(s, "usage_history", _p(True))
        assert sorted(x[-1] for x in hist.rows) == [150, 200]
        by_m = rb.build(s, "usage_by_machine", _p(True))
        assert by_m.rows[0][-1] == 350 and by_m.chart[0] == "Makineye göre maliyet"
        assert rb.build(s, "machine_analysis", _p(True)).rows[0][-1] == 350


def test_without_the_permission_no_money_anywhere(eng):
    with session_scope(eng) as s:
        for key in rb.REPORTS:
            r = rb.build(s, key, _p(False))
            assert not any(c.kind == "money" for c in r.columns), key
            assert not any("₺" in k[1] for k in r.kpis), key
        assert "stock_value" not in rb.reports_for(False) and "stock_value" in rb.reports_for(True)
        assert "price" not in product_sheet.sheet(s, eng.pid) and "value" not in product_sheet.sheet(s, eng.pid)
        d = product_sheet.sheet(s, eng.pid, with_price=True)
        assert d["price"] == 100 and d["value"] == 800                                 # 8 available × 100


def test_shortage_shows_the_estimated_amount_with_the_permission(eng):
    with session_scope(eng) as s:
        stock.set_rule(s, eng.pid, "ANA", 10, 20)                                      # 8 < min 10 → critical
    with session_scope(eng) as s:
        with_cost = rb.build(s, "shortage", _p(True))
        without = rb.build(s, "shortage", _p(False))
    assert any(c.kind == "money" for c in with_cost.columns)
    assert not any(c.kind == "money" for c in without.columns)


def test_web_report_list_never_offers_cost_reports():
    from wms.services import web_views
    assert "stock_value" not in {r["key"] for r in web_views.report_list()}


def test_a_missing_price_is_never_shown_as_zero_cost(eng):
    """A part without a price: '—' in its row, the total is marked incomplete and says how much is priced."""
    with session_scope(eng) as s:
        from wms.services import catalog, stock
        a = catalog.save_product(s, None, {"brand": "X", "code": "PA", "name": "Fiyatlı", "price": 10})
        b = catalog.save_product(s, None, {"brand": "X", "code": "PB", "name": "Fiyatsız"})
        for pr in (a, b):
            stock.receive(s, pr.id, 5, warehouse="KUCUK", user="t")
            stock.issue(s, pr.id, 2, "KUCUK:GIRIS", user="t", ref="Pres 2")
        r = rb.build(s, "usage_summary", _p(True))
        cost = {row[0]: row[-1] for row in r.rows}
        assert cost[a.sku] == 20 and cost[b.sku] is None
        assert ("Kullanım maliyeti (eksik)", rb.money(200 + 20), "warning") in r.kpis      # + the fixture's 2 × 100
        assert ("Fiyatı bilinen kullanım", "%67", "warning") in r.kpis                     # 2 of 3 usages
        assert any("1 parçanın birim fiyatı girilmemiş" in n for n in r.notes)


def test_cost_summary_compares_with_the_previous_period(eng):
    from datetime import datetime
    with session_scope(eng) as s:
        from wms.services import catalog, stock
        pr = catalog.save_product(s, None, {"brand": "X", "code": "PC", "name": "Parça", "price": 100})
        stock.receive(s, pr.id, 10, warehouse="KUCUK", user="t", ts=datetime.now() - timedelta(days=12))
        stock.issue(s, pr.id, 1, "KUCUK:GIRIS", user="t", ts=datetime.now() - timedelta(days=10))    # previous week
        stock.issue(s, pr.id, 3, "KUCUK:GIRIS", user="t", ref="Pres 2")                                # this week
        r = rb.build(s, "cost_summary", _p(True))
    assert "cost_summary" in rb.reports_for(True) and "cost_summary" not in rb.reports_for(False)
    # this week: 3 × 100 here + the fixture's 2 × 100 (Pres 3); the week before: 1 × 100
    assert r.rows[0][3] == 500 and r.rows[0][5] == 100 and r.rows[0][6] == 400.0 and r.rows[0][4] == 100.0
    kp = {k: v for k, v, _ in r.kpis}
    assert kp["Dönem maliyeti"] == rb.money(500) and kp["Önceki dönem"] == rb.money(100) and kp["Değişim"] == "+%400"
    assert r.chart[1] == [("Pres 2", 300.0), ("Pres 3", 200.0)] and rb.COST_RULE in r.notes


def test_percentages_read_naturally():
    from wms.services.report_export import cell_text
    assert (cell_text(34.94, "pct"), cell_text(-8.7, "pct"), cell_text(None, "pct")) == ("%34,9", "−%8,7", "—")


def test_price_history_preserves_unknown_prices_and_currency(eng):
    from wms import money
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "X", "name": "Yeni"})
        stock.receive(s, p.id, 5, warehouse="KUCUK")
        stock.issue(s, p.id, 1, "KUCUK:GIRIS")
        data = catalog.product_dict(p)
        catalog.save_product(s, p.id, {**data, "price": 20}, actor="selim")
        stock.issue(s, p.id, 1, "KUCUK:GIRIS")
        money.save(s, "USD")
        try:
            catalog.save_product(s, p.id, {**data, "price": 5}, actor="ali")
            stock.issue(s, p.id, 2, "KUCUK:GIRIS")
            params = _p(True)
            params.product_id = p.id
            rows = rb.build(s, "usage_history", params).rows
            assert [r[-3:] for r in rows] == [["USD", 5, 10], ["TRY", 20, 20], ["—", None, None]]
            assert ("Toplam tutar (eksik)", rb.money(10), "warning") in rb.build(s, "usage_history", params).kpis
            changes = [r for r in rb.build(s, "price_history", params).rows if r[1] == p.sku]
            assert [r[3:] for r in changes] == [[20, 5, "USD", "ali"], [None, 20, "TRY", "selim"]]
            assert not rb.build(s, "price_history", _p(False)).rows
        finally:
            money.save(s, "TRY")


def test_usage_recorded_before_the_currency_was_stored_keeps_its_cost(eng):
    """A database from before 1.9.8: its usage rows have no currency or unit. Their cost is not lost."""
    from wms.models import Movement
    with session_scope(eng) as s:
        m = s.query(Movement).filter(Movement.type == "ISSUE").one()
        assert m.cost_currency is not None
    with eng.begin() as c:                                         # the state of an old database
        c.exec_driver_sql("DROP TRIGGER trg_movement_no_update")
        c.exec_driver_sql("UPDATE movement SET cost_currency = NULL, usage_unit = NULL, machine_line = NULL, "
                          "machine_id = NULL WHERE type = 'ISSUE'")
    with session_scope(eng) as s:
        r = rb.build(s, "usage_summary", _p(True))
        h = rb.build(s, "usage_history", _p(True))
    assert r.rows[0][-1] == 200 and ("Kullanım maliyeti", rb.money(200), "primary") in r.kpis
    unit = [c.title for c in h.columns].index("Birim")
    assert h.rows[0][unit] == "adet"
