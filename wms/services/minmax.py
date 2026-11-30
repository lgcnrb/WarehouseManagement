# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Min / max suggestion: critical (min) and target (max) level from past usage.

  daily avg. = consumption in the period (cancellations deducted) / days
  min = daily avg. × (lead time + safety days)      — the level at which to order
  max = min + daily avg. × order interval            — the level reached when the order arrives
Counted units are rounded up. No suggestion is made for a product without usage (the current rule is kept).
Suggestions are for the MAIN warehouse only; line-side store targets are set manually.
"""
import math
from datetime import date, timedelta

from sqlalchemy.orm import Session

from .. import units
from . import report_builder as rb
from . import stock
from .. import authz
from .stock import StockError

DEFAULTS = {"days": 180, "lead": 14, "safety": 7, "cycle": 30}


def suggest(s: Session, days: int = 180, lead: int = 14, safety: int = 7, cycle: int = 30,
            today: date | None = None) -> list[dict]:
    today = today or date.today()
    p = rb.Params(today - timedelta(days=days - 1), today)
    used = rb._consumption(s, p)
    prods = rb._products(s, p)
    rules = stock.get_rules(s)
    out = []
    for pid, qty in used.items():
        pr = prods.get(pid)
        if pr is None or qty <= 0:
            continue
        avg = qty / days
        mn = avg * (lead + safety)
        mx = mn + avg * cycle
        if units.is_count_unit(pr.unit):
            mn, mx = math.ceil(mn), max(math.ceil(mx), math.ceil(mn) + 1)
        else:
            mn, mx = units.norm(mn), units.norm(mx)
        cur = rules.get((pid, "ANA"))
        cmin, cmax = (cur[0], cur[1]) if cur else (None, None)
        if cur and units.norm(cmin) == units.norm(mn) and units.norm(cmax or 0) == units.norm(mx):
            continue
        out.append({"product_id": pid, "sku": pr.sku, "name": pr.title, "unit": pr.unit, "used": units.norm(qty),
                    "avg": round(avg, 3), "cur_min": cmin, "cur_max": cmax, "min": mn, "max": mx})
    out.sort(key=lambda r: -r["used"])
    return out


@authz.needs("rules", StockError)
def apply(s: Session, rows: list[dict], user: str = ""):
    from . import auth
    for r in rows:
        stock.set_rule(s, r["product_id"], "ANA", r["min"], r["max"])
    if rows:
        auth.audit(s, user, "RULE_SUGGEST", f"{len(rows)} ürüne önerilen min/max uygulandı")
