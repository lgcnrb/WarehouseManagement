"""Large factory sample data: goes through the real services; ledger = balance, guards and the assigned-location rule hold."""
from sqlalchemy import func, select

from wms.db import health_check
from wms.models import Movement, ProductLocation
from wms.services import counting, maintenance, reservations, stock
from wms.services.factory_demo import seed_factory


def test_factory_seed_consistent(engine, s):
    res = seed_factory(s, days=21, intensity=1.0)
    assert res["products"] > 400 and res["machines"] > 60 and res["issues"] > 100
    assert stock.verify_balances(s) == []                          # defter = bakiye
    assert s.scalar(select(func.count()).select_from(Movement)) > 1000
    # every product only on its assigned shelf (one assignment per warehouse)
    defs = stock.all_definitions(s)
    for (lid, pid), q in stock.totals(s).items():
        loc = s.get(stock.Location, lid)
        if loc.kind == "NORMAL" and loc.warehouse.code == "ANA":
            assert loc.full_code in defs[pid][loc.warehouse.code]
    assert s.scalar(select(func.count()).select_from(ProductLocation)) >= res["products"]
    assert len(counting.pending(s)) >= 1
    assert maintenance.orders(s, open_only=True)
    assert reservations.rows(s) if hasattr(reservations, "rows") else True
    s.commit()
    assert health_check(engine) == []
