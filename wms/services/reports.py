# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Dashboard and report data. Everything returns plain dicts / lists (safe after the session is closed)."""
from collections import defaultdict
from datetime import date, datetime, timedelta
import re
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, lazyload

from .. import units
from ..config import WARNING_FACTOR
from ..models import Location, Movement, Product, StockRule, Warehouse
from . import stock

_ADDR = re.compile(r"^([A-Z]+)(\d+)-(\d+)$")


def _products(s: Session) -> dict[int, Product]:
    return {p.id: p for p in s.scalars(select(Product).options(lazyload(Product.supplier))
                                      .where(Product.active.is_(True)))}


def critical_items(s: Session, factor: float = WARNING_FACTOR) -> list[dict]:
    """Status for every rule (product + warehouse). CRITICAL first, then WARNING; sorted by fill ratio."""
    avail = stock.available_map(s)
    q = (select(StockRule, Product.code, Product.name, Product.brand, Product.unit,
                Warehouse.code.label("wh"), Warehouse.name.label("wh_name"))
         .join(Product, Product.id == StockRule.product_id).join(Warehouse, Warehouse.id == StockRule.warehouse_id)
         .where(Product.active.is_(True), stock.enabled_rule()).order_by(StockRule.id))
    out = []
    for r, code, name, brand, unit, wh, wh_name in s.execute(q):
        qty = avail.get((r.product_id, r.warehouse_id), 0)
        st = stock.status_for(qty, r.min_qty, factor)
        out.append({"product_id": r.product_id, "code": code, "name": name or code, "brand": brand, "unit": unit,
                    "wh": wh, "wh_name": wh_name,
                    "qty": qty, "min": units.norm(r.min_qty),
                    "max": None if r.max_qty is None else units.norm(r.max_qty), "status": st,
                    "ratio": qty / r.min_qty if r.min_qty else 9.9})
    order = {"KRİTİK": 0, "UYARI": 1, "YETERLİ": 2}
    return sorted(out, key=lambda d: (order[d["status"]], d["ratio"]))


def kpis(s: Session, factor: float = WARNING_FACTOR, *, critical: list[dict] | None = None) -> dict:
    prods = _products(s)
    pt = stock.product_totals(s)
    crit = critical_items(s, factor) if critical is None else critical
    today = datetime.combine(date.today(), datetime.min.time())
    return {
        "products": len(prods),
        "total_qty": units.norm(sum(v["available"] for k, v in pt.items() if k in prods)),
        "critical": sum(1 for c in crit if c["status"] == "KRİTİK"),
        "warning": sum(1 for c in crit if c["status"] == "UYARI"),
        "transit": units.norm(sum(v["transit"] for v in pt.values())),
        "quarantine": units.norm(sum(v["quarantine"] for v in pt.values())),
        "area": units.norm(sum(v["area"] for v in pt.values())),
        "moves_today": s.scalar(select(func.count()).select_from(Movement).where(Movement.ts >= today)),
        "value": sum((v["available"] * (prods[k].price or 0)) for k, v in pt.items() if k in prods),
        "used_30": s.scalar(select(func.count()).select_from(Movement).where(
            Movement.type == "ISSUE", Movement.ts >= today - timedelta(days=29))) or 0,
        "machines_30": s.scalar(select(func.count(func.distinct(Movement.ref))).where(
            Movement.type == "ISSUE", Movement.ts >= today - timedelta(days=29), Movement.ref.is_not(None),
            Movement.ref != "")) or 0,
    }


def trend(s: Session, days: int = 30) -> dict:
    """Daily external in and out quantities."""
    start = datetime.combine(date.today() - timedelta(days=days - 1), datetime.min.time())
    labels = [(start + timedelta(days=i)).date() for i in range(days)]
    inn, out = defaultdict(float), defaultdict(float)
    day = func.date(Movement.ts)          # daily aggregation in the database (movements are not loaded one by one)
    q = (select(day, Movement.from_loc_id.is_(None), Movement.to_loc_id.is_(None), func.sum(Movement.qty))
         .where(Movement.ts >= start, Movement.type.not_in(("BATCH_ASSIGN", "BATCH_SPLIT"))).group_by(day, Movement.from_loc_id.is_(None), Movement.to_loc_id.is_(None)))
    for d, ext_in, ext_out, qty in s.execute(q):
        d = date.fromisoformat(d)
        if ext_in:
            inn[d] += qty
        elif ext_out:
            out[d] += qty
    return {"labels": labels, "in": [units.norm(inn[d]) for d in labels], "out": [units.norm(out[d]) for d in labels]}


def category_distribution(s: Session) -> list[tuple[str, int]]:
    prods, pt = _products(s), stock.product_totals(s)
    agg: dict[str, int] = defaultdict(int)
    for pid, v in pt.items():
        if pid in prods:
            p = prods[pid]
            agg[p.category.name if p.category else "Kategorisiz"] += v["available"]
    return sorted(((k, units.norm(v)) for k, v in agg.items() if v > 0), key=lambda x: -x[1])


def warehouse_compare(s: Session) -> list[tuple[str, int]]:
    avail = stock.available_map(s)
    whs = {w.id: w.name for w in s.scalars(select(Warehouse))}
    agg: dict[str, int] = defaultdict(int)
    for (pid, wid), q in avail.items():
        agg[whs[wid]] += q
    return sorted(((k, units.norm(v)) for k, v in agg.items()), key=lambda x: -x[1])


def top_issued(s: Session, days: int = 30, n: int = 6) -> list[tuple[str, int]]:
    since = datetime.now() - timedelta(days=days)
    prods = _products(s)
    q = (select(Movement.product_id, func.sum(Movement.qty)).where(Movement.type == "ISSUE", Movement.ts >= since)
         .group_by(Movement.product_id).order_by(func.sum(Movement.qty).desc()).limit(n))
    return [(prods[pid].title if pid in prods else str(pid), units.norm(q_)) for pid, q_ in s.execute(q)]


def dead_stock(s: Session, days: int = 60, n: int = 8) -> list[dict]:
    """Products with stock that have had no movement for the last `days` days."""
    prods, pt = _products(s), stock.product_totals(s)
    last = dict(s.execute(select(Movement.product_id, func.max(Movement.ts)).group_by(Movement.product_id)).all())
    now, out = datetime.now(), []
    for pid, v in pt.items():
        if pid not in prods or v["available"] <= 0:
            continue
        idle = (now - last[pid]).days if pid in last else 9999
        if idle >= days:
            p = prods[pid]
            out.append({"product_id": pid, "code": p.code, "name": p.title, "qty": v["available"], "unit": p.unit, "idle": idle})
    return sorted(out, key=lambda d: -d["idle"])[:n]


def recent_movements(s: Session, n: int = 10) -> list[dict]:
    return movement_rows(s, limit=n)


def movement_rows(s: Session, limit: int | None = 500, types: list[str] | None = None, user: str = "",
                  since: datetime | None = None, until: datetime | None = None, text: str = "") -> list[dict]:
    q = select(Movement).order_by(Movement.id.desc())
    if types:
        q = q.where(Movement.type.in_(types))
    if user:
        q = q.where(Movement.user == user)
    if since:
        q = q.where(Movement.ts >= since)
    if until:
        q = q.where(Movement.ts < until)
    t = tr_lower(text.strip())
    if t:
        # First match products and locations (small tables) in memory, then fetch only the matching movements in SQL:
        # search without loading the whole ledger into memory (on large data: seconds → milliseconds).
        pids = [p.id for p in s.scalars(select(Product))
                if t in tr_lower(f"{p.sku or ''} {p.code} {p.name} {p.brand}")]
        lids = [l.id for l in s.scalars(select(Location)) if t in tr_lower(l.full_code)]
        like = f"%{text.strip()}%"
        conds = [Movement.batch.like(like), Movement.ref.like(like), Movement.note.like(like)]
        if pids:
            conds.append(Movement.product_id.in_(pids))
        if lids:
            conds += [Movement.from_loc_id.in_(lids), Movement.to_loc_id.in_(lids)]
        q = q.where(or_(*conds))
    moves = list(s.scalars(q.limit(limit)))
    if not moves:
        return []
    loc_ids = {i for m in moves for i in (m.from_loc_id, m.to_loc_id) if i}
    prod_ids = {m.product_id for m in moves}
    locs = {l.id: l.full_code for l in s.scalars(select(Location).where(Location.id.in_(loc_ids)))} if loc_ids else {}
    prods = {p.id: p for p in s.scalars(select(Product).where(Product.id.in_(prod_ids)))}
    undone = stock.reversed_ids(s, [m.id for m in moves])
    out = []
    for m in moves:
        p = prods[m.product_id]
        row = {"id": m.id, "ts": m.ts, "type": m.type, "type_label": stock.movement_label(m),
               "reversed": m.id in undone,
               "product_id": p.id, "sku": p.sku or "", "code": p.code, "name": p.title, "unit": p.unit,
               "qty": units.norm(m.qty), "batch": m.batch or "", "op_id": m.op_id or "",
               "from": locs.get(m.from_loc_id, "—"), "to": locs.get(m.to_loc_id, "—"),
               "ref": m.ref, "user": m.user, "note": m.note}
        out.append(row)
    return out


def tr_lower(text: str) -> str:
    """Turkish-aware lower case: dotted capital I → 'i' (Python's lower() produces 'i' + combining dot and breaks search)."""
    return text.replace("İ", "i").lower()


def transfer_suggestions(s: Session, factor: float = WARNING_FACTOR) -> list[dict]:
    """Quantity to pull from the main warehouse for products below the line-side store target (limited by main stock)."""
    avail = stock.available_map(s)
    on_shelves = stock.available_map(s, on_shelves=True)
    whs = dict(s.execute(select(Warehouse.code, Warehouse.id)).all())
    q = (select(StockRule, Product.sku, Product.code, Product.name, Product.unit)
         .join(Product, Product.id == StockRule.product_id)
         .where(StockRule.warehouse_id == whs["KUCUK"], StockRule.max_qty > 0, Product.active.is_(True))
         .order_by(StockRule.id))
    out = []
    for r, sku, code, name, unit in s.execute(q):
        cur = avail.get((r.product_id, whs["KUCUK"]), 0)
        # suggest if below target (or in the warning band)
        if cur >= r.max_qty or cur > r.min_qty * factor:
            continue
        need = units.norm(r.max_qty - cur)
        have_main = on_shelves.get((r.product_id, whs["ANA"]), 0)
        qty = units.norm(min(need, have_main))
        out.append({"product_id": r.product_id, "sku": sku or "", "code": code, "name": name or code, "unit": unit, "need": need,
                    "qty": qty, "main_qty": have_main, "current": cur, "max": units.norm(r.max_qty),
                    "status": stock.status_for(cur, r.min_qty, factor)})
    return sorted(out, key=lambda d: (d["status"] != "KRİTİK", -d["need"]))


def heatmap(s: Session, wh_code: str = "ANA") -> dict:
    """Shelf occupancy map: row letter × aisle / bay number (sum of levels)."""
    locs = [l for l in s.scalars(select(Location).join(Warehouse).where(Warehouse.code == wh_code, Location.kind == "NORMAL",
                                                                         Location.active.is_(True)))]
    tot = stock.totals(s)
    per_loc: dict[int, tuple[int, int]] = {}
    for (lid, pid), q in tot.items():
        a, b = per_loc.get(lid, (0, 0))
        per_loc[lid] = (a + q, b + 1)
    cells: dict[tuple[str, int], dict] = {}
    for l in locs:
        m = _ADDR.match(l.code)
        if not m:
            continue
        row, bay = m.group(1), int(m.group(2))
        c = cells.setdefault((row, bay), {"qty": 0, "items": 0, "levels": 0, "filled": 0})
        qty, items = per_loc.get(l.id, (0, 0))
        c["qty"] += qty
        c["items"] += items
        c["levels"] += 1
        c["filled"] += 1 if qty else 0
    for c in cells.values():
        c["qty"] = units.norm(c["qty"])
    rows = sorted({k[0] for k in cells})
    bays = sorted({k[1] for k in cells})
    return {"rows": rows, "bays": bays, "cells": cells}
