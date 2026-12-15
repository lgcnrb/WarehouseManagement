# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Data for the full web UI pages (dashboard, stock, movements, products, reports) — the same services the desktop
pages use, shaped as plain JSON-ready dicts. Quantities only: price / value fields are never returned
(user, 2026-11-17: no cost on any screen)."""
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import money, units
from ..config import LOCATION_KINDS, PERMISSIONS, WARNING_FACTOR, can
from ..models import Warehouse
from ..navigation import NAV, SECTION_OF
from . import catalog, report_builder as rb, reports, stock

PAGES = [(key, title, SECTION_OF[key], perm) for key, title, _icon, perm, _module, _cls in NAV]
assert all(p[3] is None or p[3] in PERMISSIONS for p in PAGES)


def nav(role, pages: list[str] | None = None) -> list[dict]:
    """Menu of a user (dict: the administrator's page choice applies) or of a role."""
    from ..navigation import hosted_for, pages_for
    user = role if isinstance(role, dict) else {"role": role, "pages": pages}
    mine, inside = set(pages_for(user)), hosted_for(user)
    return [{"key": k, "title": t, "group": g} for k, t, g, perm in PAGES
            if (perm is None or can(user["role"], perm)) and k in mine and k not in inside]


def hosted(user: dict) -> dict[str, str]:
    """Pages this user finds inside another page: page → its web address (old links still work)."""
    from ..navigation import hosted_for
    return {k: v[2] for k, v in hosted_for(user).items()}


# ---------------------------------------------------------------- shell + dashboard (the desktop's data)
def _factor(s) -> float:
    from ..db import get_setting
    try:
        return float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
    except ValueError:
        return WARNING_FACTOR


TODO_TEXTS = ["ürün kritik seviyede — satın alma gerekli", "ürün adreslenmeyi bekliyor", "ürün küçük depoya transfer bekliyor",
              "parçanın değişimi gecikti", "parçanın değişimi yaklaştı", "ürün alanda, kapatılmadı", "sayım onay bekliyor",
              "partinin son kullanma tarihi yaklaştı / geçti", "raf sayılmayı bekliyor",
              "ekipmanın kalibrasyonu yaklaştı / geçti"]


def todo(s: Session, role, crit: list | None = None) -> list[dict]:
    """The dashboard's 'Yapılacaklar' (same tasks, same order and colours as the desktop). role: a role or a user
    dict (then a task whose page is not in the user's menu is not offered)."""
    from . import counting, equipment
    from ..navigation import pages_for
    user = role if isinstance(role, dict) else {"role": role, "pages": None}
    role = user["role"]
    mine = set(pages_for(user))
    crit = crit if crit is not None else reports.critical_items(s, _factor(s))
    entry, area = stock.pending_stock_counts(s)
    small = [c for c in crit if c["wh"] == "KUCUK" and c["status"] != "YETERLİ"]
    main = [c for c in crit if c["wh"] == "ANA" and c["status"] == "KRİTİK"]
    from . import maintenance
    due = maintenance.due_replacements(s)             # planned intervals only: the same list as the bell
    overdue = [r for r in due if r["status"] == "GECİKTİ"]
    soon = [r for r in due if r["status"] == "YAKLAŞIYOR"]
    cs = counting.counts_summary(s)
    try:
        from . import shelf_life
        expiring = len(shelf_life.expiring(s))
    except ImportError:
        expiring = 0
    op = can(role, "operate") and "operations" in mine
    rep = "reports" in mine
    cnt = "stock_adjust" in mine
    from . import catalog
    ifs = catalog.ifs_alerts(s, crit)
    tasks = [(ifs["pending"], "IFS kodu onaylanmadı, sipariş listesine girmez", "danger", "#/products/ifs",
              "products" in mine and can(role, "ifs")),
             (ifs["order"], "sipariş gereken üründe onaylı IFS kodu yok", "danger", "#/report/shortage",
              rep and can(role, "ifs")),
             (len(main), "ürün kritik seviyede — satın alma gerekli", "danger", "#/report/shortage",
              rep and can(role, "catalog")),
             (entry, "ürün adreslenmeyi bekliyor", "warning", "#/op/putaway", op),
             (len(small), "ürün küçük depoya transfer bekliyor", "warning", "#/op/transfer", op),
             (len(overdue), "parçanın değişimi gecikti", "warning", "#/report/replacement_interval", rep),
             (len(soon), "parçanın değişimi yaklaştı", "primary", "#/report/replacement_interval", rep),
             (area, "ürün alanda, kapatılmadı", "primary", "#/op/area_close", op),
             (cs["review"], "sayım onay bekliyor", "danger", "#/stock_adjust/review", cnt and can(role, "approve")),
             (expiring, "partinin son kullanma tarihi yaklaştı / geçti", "warning", "#/report/expiry", rep),
             (cs["open"], "raf sayılmayı bekliyor", "primary", "#/stock_adjust/count", cnt and can(role, "count")),
             (len(equipment.calibration_due(s)), "ekipmanın kalibrasyonu yaklaştı / geçti", "warning", "#/equipment/cal",
              "equipment" in mine)]
    if not can(role, "ifs"):                            # IFS work is only the administrator's: not even greyed out
        tasks = tasks[2:]
    simple = role == "OPERATOR"                         # operators: only work they can do
    return [{"n": n, "text": x, "tone": tone, "href": href, "allowed": ok} for n, x, tone, href, ok in tasks
            if n and (ok or not simple)]


def shell(s: Session, role) -> dict:
    """Menu badge (lots waiting for putaway) and the alert banners of the desktop."""
    crit = reports.critical_items(s, _factor(s))
    small = [c for c in crit if c["wh"] == "KUCUK" and c["status"] != "YETERLİ"]
    main = [c for c in crit if c["wh"] == "ANA" and c["status"] == "KRİTİK"]
    who = role["role"] if isinstance(role, dict) else role
    ifs = catalog.ifs_gaps(s) if can(who, "ifs") else {"missing": 0, "pending": 0}
    tip = lambda lst: [f"{c['code']} · {c['name']}: {units.fmt(c['qty'])} / min {units.fmt(c['min'])}" for c in lst[:15]]
    _, area_waiting = stock.pending_stock_counts(s)
    from .user_messages import notification_counts
    counts = notification_counts(s, role["username"]) if isinstance(role, dict) and role.get("username") else {"general": 0, "private": 0, "notes": 0}
    return {"badges": {"operations": len(stock.receiving_lots(s)), "area_ops": area_waiting},
            "alerts": {"ifs": ifs, "small": len(small), "small_tip": tip(small), "main": len(main), "main_tip": tip(main),
                       "sig_small": ",".join(sorted(str(c["product_id"]) for c in small)),
                       "sig_main": ",".join(sorted(str(c["product_id"]) for c in main))},
            "todo": todo(s, role, crit), "unread_messages": counts["general"] + counts["private"], "chat_counts": counts}


def dashboard(s: Session, role="VIEWER", days: int = 30, heat_wh: str = "ANA") -> dict:
    f = _factor(s)
    crit = reports.critical_items(s, f)
    k = reports.kpis(s, f, critical=crit)
    k.pop("value", None)                                  # never money
    tr = reports.trend(s, days)
    heat = reports.heatmap(s, heat_wh if heat_wh in ("ANA", "KUCUK") else "ANA")
    return {
        "kpis": k,
        "small": sum(1 for c in crit if c["wh"] == "KUCUK" and c["status"] != "YETERLİ"),
        "todo": todo(s, role, crit),
        "critical": [{"product_id": c["product_id"], "name": c["name"], "code": c["code"], "wh": c["wh"],
                      "wh_name": c["wh_name"], "qty": c["qty"], "min": c["min"], "unit": c["unit"],
                      "status": c["status"]} for c in crit if c["status"] != "YETERLİ"][:6],
        "trend": {"labels": [d.isoformat() for d in tr["labels"]], "in": tr["in"], "out": tr["out"]},
        "recent": [_move(m) for m in reports.recent_movements(s, 7)],
        "transfers": reports.transfer_suggestions(s, f)[:6],
        "cats": reports.category_distribution(s),
        "whs": reports.warehouse_compare(s),
        "top": reports.top_issued(s, 30, 6),
        "dead": reports.dead_stock(s, 60, 6),
        "heat": {"rows": heat["rows"], "bays": heat["bays"],
                 "cells": [{"row": r, "bay": b, **c} for (r, b), c in heat["cells"].items()]},
    }


def _move(m: dict) -> dict:
    return {"id": m["id"], "ts": m["ts"], "type": m["type"], "type_label": m["type_label"], "reversed": m["reversed"],
            "product_id": m["product_id"], "sku": m["sku"], "name": m["name"], "unit": m["unit"], "qty": m["qty"],
            "batch": m["batch"], "from": m["from"], "to": m["to"], "ref": m["ref"] or "", "user": m["user"] or "",
            "note": m["note"] or ""}


# ---------------------------------------------------------------- stock / movements / products
def stock_rows(s: Session, text: str = "", wh: str = "", limit: int = 800) -> dict:
    rows, n, total = stock.search_stock(s, text, wh, limit)
    return {"count": n, "total": total, "rows": [
        {"location": r["location"], "wh": r["wh"], "kind": r["kind"], "kind_name": LOCATION_KINDS.get(r["kind"], r["kind"]),
         "product_id": r["product_id"], "sku": r["sku"], "ifs": r["ifs"], "name": r["name"], "brand": r["brand"], "code": r["code"],
         "category": r["category"], "batch": r.get("batch", ""), "qty": r["qty"], "unit": r["unit"]} for r in rows]}


def movement_data(s: Session, text="", days=30, limit: int | None = 2000, types=None, user="", start="", end=""):
    first = (date.fromisoformat(start) if start else
             (None if days <= 0 else date.today() - timedelta(days=max(1, days) - 1)))
    last = date.fromisoformat(end) if end else None
    if last is not None and first is not None and first > last and start:
        first, last = last, first
    since = datetime.combine(first, datetime.min.time()) if first else None
    until = datetime.combine(last + timedelta(days=1), datetime.min.time()) if last else None
    return reports.movement_rows(s, limit=limit, types=types or None, user=user, since=since, until=until, text=text)


def movements(s: Session, text: str = "", days: int = 30, limit: int = 2000, types: list[str] | None = None,
              user: str = "", start: str = "", end: str = "") -> list[dict]:
    return [_move(m) for m in movement_data(s, text, days, limit, types, user, start, end)]


def products(s: Session, text: str = "", category_id: int | None = None, inactive: bool = False) -> dict:
    available, totals = stock.available_map(s), stock.product_totals(s)
    warehouses = dict(s.execute(select(Warehouse.code, Warehouse.id)).all())
    rows = []
    categories = catalog.list_categories(s)
    cat_fields = {c["id"]: c["fields"] for c in categories}
    rules = stock.get_rules(s)
    factor = _factor(s)
    for p in catalog.list_products(s, text, category_id, inactive_only=inactive):
        q = {wh: available.get((p["id"], warehouses.get(wh)), 0) for wh in ("ANA", "KUCUK")}
        area = totals.get(p["id"], {}).get("area", 0)
        st = ""
        for wh, key in (("ANA", "ANA"), ("KUCUK", "KUCUK")):
            r = rules.get((p["id"], wh))
            if r:
                x = stock.status_for(q.get(key, 0), r[0], factor)
                st = x if x == "KRİTİK" or (x == "UYARI" and st != "KRİTİK") else (st or x)
        rows.append({"id": p["id"], "sku": p["sku"], "brand": p["brand"], "code": p["model"], "name": p["name"],
                     "ifs_code": p["ifs_code"], "ifs_state": p["ifs_state"],
                     "category": p["category"], "unit": p["unit"], "ana": q.get("ANA", 0), "kucuk": q.get("KUCUK", 0),
                     "area": area, "specs": catalog.specs_summary(p, cat_fields), "active": p["active"],
                     "status": st if p["active"] else "PASİF",
                     "has_expiry": p["has_expiry"], "shelf_life_months": p["shelf_life_months"],
                     "consumable": p.get("consumable", ""), "inactive_reason": p.get("inactive_reason", "")})
    return {"rows": rows, "categories": [{"id": c["id"], "name": c["name"]} for c in categories]}


# ---------------------------------------------------------------- reports
def report_list() -> list[dict]:
    return [{"key": key, "title": r[0], "desc": r[1], "dates": r[3], "idle": r[4], "wh": r[5], "group": group}
            for group, keys in rb.REPORT_GROUPS for key in keys if (r := rb.REPORTS.get(key))]


def params(start: str = "", end: str = "", wh: str = "", category: str = "", line: str = "", machine: str = "",
           product: str = "", idle: str = "") -> rb.Params:
    e = date.fromisoformat(end) if end else date.today()
    st = date.fromisoformat(start) if start else e - timedelta(days=29)
    if st > e:
        st, e = e, st
    return rb.Params(start=st, end=e, warehouse=wh if wh in ("ANA", "KUCUK") else "",
                     category_id=int(category) if category else None, idle_days=max(7, min(3650, int(idle))) if idle else 60,
                     line=line, machine=machine,
                     product_id=int(product) if product else None)


def report_options(s: Session) -> dict:
    """Filter lists of the Reports page (category, line, machine) + the most used parts (left card)."""
    from . import maintenance
    machines = maintenance.report_machines(s)
    return {"categories": [{"id": c["id"], "name": c["name"]} for c in catalog.list_categories(s)],
            "lines": sorted({m["line"] for m in machines if m["line"]}),
            "machines": sorted({m["name"] for m in machines}),
            "machine_lines": sorted({(m["name"], m["line"] or "") for m in machines}),
            "usage": sorted(rb.USAGE_FILTERED),
            "top": reports.top_issued(s, 30, 10)}


def report(s: Session, key: str, p: rb.Params) -> dict:
    if key not in rb.REPORTS:                              # cost-oriented legacy reports are not offered
        raise KeyError(key)
    from .report_export import cell_text
    r = rb.build(s, key, p)
    cols = [c for c in r.columns if c.kind != "money"]    # never money
    idx = [i for i, c in enumerate(r.columns) if c.kind != "money"]
    tot = r.totals()
    return {"key": key, "title": r.title, "subtitle": r.subtitle,
            "columns": [{"title": c.title, "kind": c.kind, "total": c.total} for c in cols],
            "rows": [[{"t": cell_text(row[i], r.columns[i].kind),
                       "tone": rb.STATUS_TONES.get(row[i], "muted") if r.columns[i].kind == "status" else "",
                       "v": row[i].isoformat() if isinstance(row[i], date) else row[i] if isinstance(row[i], (int, float)) else None}
                      for i in idx] for row in r.rows],
            "totals": [cell_text(tot[i], r.columns[i].kind) if isinstance(tot[i], (int, float)) else tot[i]
                       for i in idx] if tot else None,
            "kpis": [{"title": a, "value": b, "tone": c} for a, b, c in r.kpis if money.symbol() not in str(b)],
            "notes": r.notes, "chart": r.chart, "quantities": rb.quantity_summary(r)}
