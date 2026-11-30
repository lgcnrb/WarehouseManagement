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
        for a in ("ANA:A1-1", "KUCUK:K1-1"):
            stock.add_location(s, a)
        pid = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman", "price": 100}).id
        stock.set_product_addresses(s, pid, ["ANA:A1-1", "KUCUK:K1-1"])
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
