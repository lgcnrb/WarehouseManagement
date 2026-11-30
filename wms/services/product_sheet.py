# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product info sheet: everything about one product on a single page (identity, technical data, photo, stock per
warehouse, location × lot, rules, machines, recent movements). Read only. Price / stock value only with
`with_price` (the desktop, for the 'cost' permission); the web never gets them."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import units
from ..config import LOCATION_KINDS, MOVEMENT_LABELS
from ..models import Location, Movement, Product
from . import catalog, maintenance, stock

WH_NAMES = {"ANA": "Ana depo", "KUCUK": "Küçük depo", "EKIPMAN": "Ekipman alanı", "YOLDA": "Yolda"}
BOOKKEEPING = ("BATCH_ASSIGN", "BATCH_SPLIT", "TRANSIT_SPLIT")   # internal lot records: not shown as "movements"


def sheet(s: Session, product_id: int, recent: int = 12, with_price: bool = False) -> dict:
    """The data of the product info page. Raises KeyError if the product does not exist."""
    p = s.get(Product, product_id)
    if p is None:
        raise KeyError(product_id)
    d = catalog.product_dict(p)
    price = d.pop("price", None)                           # only for the cost permission (desktop), never on the web
    cat_fields = {c["id"]: c["fields"] for c in catalog.list_categories(s)}
    fields = cat_fields.get(d["category_id"], [])
    known = {f["key"] for f in fields}
    specs = d.get("specs") or {}
    tech = [(f["label"], _val(specs.get(f["key"]), f.get("unit", ""))) for f in fields
            if specs.get(f["key"]) not in (None, "")]
    tech += [(k, _val(v)) for k, v in specs.items() if k not in known and v not in (None, "")]

    rows = []                                              # location × lot, oldest lot first within a location
    per_wh = {"ANA": 0.0, "KUCUK": 0.0}
    area = transit = quarantine = 0.0
    for r in stock.stock_rows(s, product_id, by_batch=True):
        if r["qty"] <= 0:
            continue
        b = r.get("batch") or ""
        rows.append({"location": r["location"], "wh": r["wh"], "wh_name": WH_NAMES.get(r["wh"], r["wh"]),
                     "kind": r["kind"], "kind_name": LOCATION_KINDS.get(r["kind"], r["kind"]), "batch": b,
                     "batch_label": stock.batch_label(b), "qty": r["qty"],
                     "expiry": stock.effective_lot_expiry(s, product_id, b)})
        if r["kind"] == "ALAN":
            area += r["qty"]
        elif r["kind"] == "TRANSIT":
            transit += r["qty"]
        elif r["kind"] == "KARANTINA":
            quarantine += r["qty"]
        elif r["wh"] in per_wh:
            per_wh[r["wh"]] += r["qty"]
    rows.sort(key=lambda r: ({"ANA": 0, "KUCUK": 1, "EKIPMAN": 2}.get(r["wh"], 3), r["location"], r["batch"]))

    rules = {wh: {"min": mn, "max": mx} for (pid, wh), (mn, mx) in stock.get_rules(s).items() if pid == product_id}
    addresses = {wh: stock.allowed_targets(s, product_id, wh) or [] for wh in ("ANA", "KUCUK")}

    moves = list(s.scalars(select(Movement).where(Movement.product_id == product_id,
                                                  Movement.type.not_in(BOOKKEEPING))
                           .order_by(Movement.id.desc()).limit(recent)))
    loc_ids = {i for m in moves for i in (m.from_loc_id, m.to_loc_id) if i}
    locs = {l.id: l.full_code for l in s.scalars(select(Location).where(Location.id.in_(loc_ids)))} if loc_ids else {}
    undone = stock.reversed_ids(s, [m.id for m in moves]) if moves else set()
    recent_rows = [{"id": m.id, "ts": m.ts, "type": m.type, "type_label": MOVEMENT_LABELS.get(m.type, m.type),
                    "qty": units.norm(m.qty), "from": locs.get(m.from_loc_id, "—"), "to": locs.get(m.to_loc_id, "—"),
                    "batch": m.batch or "", "user": m.user or "", "ref": m.ref or "", "reversed": m.id in undone}
                   for m in moves]

    photo = maintenance.photo_path(p)
    out = {
        "product": d,
        "tech": tech,
        "barcodes": catalog.barcodes_of(s, product_id),
        "photo": str(photo) if photo else "",
        "photos": [str(x) for x in (maintenance.photo_path(p, n) for n in maintenance.PHOTO_FIELDS) if x],
        "photo_slots": [n for n in maintenance.PHOTO_FIELDS if maintenance.photo_path(p, n)],
        "totals": {"ANA": units.norm(per_wh["ANA"]), "KUCUK": units.norm(per_wh["KUCUK"]), "area": units.norm(area),
                   "transit": units.norm(transit), "quarantine": units.norm(quarantine),
                   "all": units.norm(per_wh["ANA"] + per_wh["KUCUK"] + area + transit + quarantine)},
        "stock": rows,
        "rules": rules,
        "addresses": addresses,
        "machines": maintenance.machines_of(s, product_id),
        "machine_places": maintenance.machine_places(s, product_id),       # name, line, station
        "alternatives": maintenance.alternatives(s, product_id),
        "recent": recent_rows,
        "last_move": stock.last_move(s, product_id),
        "shelf_life": p.shelf_life_months or 0,
    }
    if with_price:                                         # only for the cost permission (desktop)
        out["price"] = price
        avail = out["totals"]["ANA"] + out["totals"]["KUCUK"]
        out["value"] = round(avail * price, 2) if price is not None else None
    return out


def _val(v, unit: str = "") -> str:
    if isinstance(v, (int, float)):
        return f"{v:g}".replace(".", ",") + (f" {unit}" if unit else "")
    return str(v)
