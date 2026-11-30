# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Shelf life / expiry: if a manufacturer expiry date was entered at goods receipt it is used. Otherwise, if the
product has a shelf life (months), each lot's expiry date = the lot's first receipt date + shelf life. Sub-lots take
the date of the root lot (the product keeps ageing even if the box is split).
Unlotted stock in the receiving area is calculated from the product's oldest receipt date in that warehouse."""
from calendar import monthrange
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import units
from ..db import get_setting
from ..models import Location, Movement, Product, StockBalance


def add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, monthrange(y, m)[1]))


def root(batch: str) -> str:
    from .stock import root_batch
    return root_batch(batch)


def lots(s: Session, today: date | None = None) -> list[dict]:
    """Lots with an expiry date (soonest first). Date: the manufacturer expiry entered at goods receipt (passed on to
    the lot at putaway); otherwise, if the product has a shelf life, the lot's first receipt date + shelf life."""
    from . import stock
    q = (select(StockBalance.product_id, StockBalance.batch, StockBalance.qty, Location)
         .join(Location, Location.id == StockBalance.location_id)
         .where(StockBalance.qty > 0, Location.kind.in_(("NORMAL", "GIRIS"))))
    bal = list(s.execute(q))
    if not bal:
        return []
    maker = dict(s.execute(select(Movement.batch, func.min(Movement.expiry)).where(
        Movement.expiry.is_not(None), Movement.batch != "").group_by(Movement.batch)).all())
    has_rcv_exp = set(s.scalars(select(Movement.product_id).where(Movement.expiry.is_not(None), Movement.batch == "")))
    prods = {p.id: p for p in s.scalars(select(Product).where(Product.shelf_life_months > 0))}
    roots = {root(b) for pid, b, _, _ in bal if b and pid in prods}
    born = dict(s.execute(select(Movement.batch, func.min(Movement.ts)).where(Movement.batch.in_(roots))
                          .group_by(Movement.batch)).all()) if roots else {}
    first_rcv = dict(s.execute(select(Movement.product_id, func.min(Movement.ts)).where(
        Movement.type == "RECEIVE", Movement.product_id.in_(prods)).group_by(Movement.product_id)).all()) if prods else {}
    today = today or date.today()
    out = []
    for pid, b, qty, loc in bal:
        exp = maker.get(root(b)) if b else (stock.receiving_expiry(s, pid, loc, qty) if pid in has_rcv_exp else None)
        t = None
        if exp is None and pid in prods:
            t = born.get(root(b)) if b else first_rcv.get(pid)
            if t is not None:
                exp = add_months(t.date(), prods[pid].shelf_life_months)
        if exp is None:
            continue
        p = prods.get(pid) or s.get(Product, pid)
        out.append({"product_id": pid, "sku": p.sku, "name": p.title, "unit": p.unit, "batch": b, "qty": units.norm(qty),
                    "location": loc.full_code, "born": t.date() if t else None, "expiry": exp,
                    "days_left": (exp - today).days, "months": p.shelf_life_months, "maker": t is None})
    out.sort(key=lambda r: r["expiry"])
    return out


def warn_days(s: Session) -> int:
    return int(float(get_setting(s, "expiry_warn_days", "30") or 30))


def expiring(s: Session, days: int | None = None, today: date | None = None) -> list[dict]:
    """Lots that have expired or will expire within `days` days."""
    days = warn_days(s) if days is None else days
    return [r for r in lots(s, today) if r["days_left"] <= days]
