# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Shared desktop workflows exposed to web clients through named read / write actions.

    @read("locations")            → GET  /api/r/locations?…   (page permission checked first)
    @write("location_add", "catalog") → POST /api/w/location_add {…}

Each handler is (s, user, p) → JSON-ready data. The page permission in the registry is the first gate; the stock /
catalog / count services check their own permission again (authz) and every business rule (flow, assigned shelves,
lots, ledger seal) — the web cannot do anything the desktop would refuse. Quantities only: never price / value."""
import base64
import math
import re
import tempfile
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import select

from .. import units
from ..config import LOCATION_KINDS, PERMISSION_LABELS, PERMISSIONS, ROLES, ROLE_INFO, UNITS, can
from ..models import Movement, Product
from . import auth, catalog, counting, field_ops, maintenance, reservations, stock

REG: dict[str, tuple] = {}          # name → (function, "r" | "w", permission | None)
PREVIEW_ACTIONS = {"ai_prompt", "ai_parse", "ai_product_question", "receive_document", "receive_document_row"}
RETRYABLE_STOCK_WRITES = {"receive", "receive_batch", "putaway", "assign_lot", "stock_correct"}
EXPORT_NAMES = ("access_log", "stock", "movements", "products", "template_products", "template_machines",
                "template_filled")


class PageError(Exception):
    pass


def read(name: str, perm: str | None = None):
    def deco(fn):
        REG[name] = (fn, "r", perm)
        return fn
    return deco


def write(name: str, perm: str | None = None):
    def deco(fn):
        REG[name] = (fn, "w", perm)
        return fn
    return deco


def call(s, user: dict, name: str, mode: str, p: dict):
    """Runs a registered action after the page permission check (the services check again)."""
    if name not in REG:
        raise KeyError(name)
    fn, m, perm = REG[name]
    if m != mode:
        raise KeyError(name)
    if perm and not can(user["role"], perm):
        raise PageError(f"Yetkiniz yok: {PERMISSION_LABELS.get(perm, perm)}")
    if mode == "w" and name in RETRYABLE_STOCK_WRITES and "request_id" in p:
        data = {k: v for k, v in p.items() if k != "request_id"}
        return field_ops.record_once(s, user, p["request_id"], {"action": name, "data": data},
                                     lambda: fn(s, user, data))
    return fn(s, user, p)


def _f(p: dict, k: str, default=0.0) -> float:
    try:
        value = float(str(p.get(k, default)).replace(",", "."))
        if not math.isfinite(value):
            raise ValueError
        return units.norm(value)
    except ValueError:
        raise PageError("Miktar sayı olmalı") from None


def _i(p: dict, k: str) -> int:
    try:
        return int(p[k])
    except (KeyError, TypeError, ValueError):
        raise PageError("Geçersiz istek") from None


def _kw(user: dict, **extra) -> dict:
    return {"user": user["username"], "op_id": uuid.uuid4().hex, **extra}


def _first_mid(s, op_id: str) -> int | None:
    from sqlalchemy import func
    return s.scalar(select(func.min(Movement.id)).where(Movement.op_id == op_id))


# ================================================================ shell (menu badges, alert banners, notifications)
@read("shell")
def shell(s, user, p):
    from . import web_views
    return web_views.shell(s, user)


@read("user_messages")
def user_mailbox(s, user, p):
    from . import user_messages
    return user_messages.mailbox(s, user["username"], p.get("box", "inbox"), _i(p, "before") if "before" in p else 0,
                                 query=p.get("q", ""), kind=p.get("kind", ""), unread=p.get("unread") == "1",
                                 partner=_i(p, "partner") if p.get("partner") else None)


@read("chat_notifications")
def chat_notifications(s, user, p):
    from . import user_messages
    after = {key: max(0, _i(p, key)) for key in ("general", "private")} if "general" in p and "private" in p else None
    return user_messages.notification_feed(s, user["username"], after)


@write("user_message_send")
def user_message_send(s, user, p):
    from . import chat_attachments, user_messages
    user_messages.send(s, user["username"], _i(p, "recipient"), p.get("kind"), p.get("body"),
                       reply_to=_i(p, "reply_to") if p.get("reply_to") is not None else None,
                       attachment=chat_attachments.unpack(p.get("attachment")))
    return {"ok": True}


@write("user_message_read")
def user_message_read(s, user, p):
    from . import user_messages
    user_messages.mark_read(s, user["username"], _i(p, "id"))
    return {"ok": True}


@write("team_chat_send")
def team_chat_send(s, user, p):
    from . import chat_attachments, user_messages
    user_messages.send_general(s, user["username"], p.get("body"), attachment=chat_attachments.unpack(p.get("attachment")))
    return {"ok": True}


@write("team_chat_read")
def team_chat_read(s, user, p):
    from . import user_messages
    user_messages.mark_general_read(s, user["username"], _i(p, "through"))
    return {"ok": True}


@read("team_chat_board")
def team_chat_board(s, user, p):
    from . import user_messages
    return user_messages.board(s, user["username"], p.get("view", "tasks"), _i(p, "before") if "before" in p else 0)


@write("team_chat_entry_add")
def team_chat_entry_add(s, user, p):
    from . import user_messages
    user_messages.add_board_entry(s, user["username"], p.get("kind"), p.get("body"))
    return {"ok": True}


@write("team_chat_task_complete")
def team_chat_task_complete(s, user, p):
    from . import user_messages
    user_messages.set_task_done(s, user["username"], _i(p, "id"), p.get("done"))
    return {"ok": True}


@write("user_conversation_read")
def user_conversation_read(s, user, p):
    from . import user_messages
    user_messages.mark_conversation_read(s, user["username"], _i(p, "partner"), _i(p, "through"))
    return {"ok": True}


@read("settings", "settings")
def settings(s, user, p):
    from ..config import VERSION, WARNING_FACTOR
    from ..db import get_setting
    return {"company_name": get_setting(s, "company_name", ""),
            "warning_factor": get_setting(s, "warning_factor", str(WARNING_FACTOR)),
            "expiry_warn_days": get_setting(s, "expiry_warn_days", "30"),
            "session_idle_min": get_setting(s, "session_idle_min", "30"),
            "report_weekly": get_setting(s, "report_weekly", "0"),
            "report_weekday": get_setting(s, "report_weekday", "0"), "version": VERSION}


@write("setting_save", "settings")
def setting_save(s, user, p):
    from ..db import set_setting
    from ..setup_config import clean_company
    key, value = p.get("key"), p.get("value")
    if key == "company_name" and isinstance(value, str):
        value = clean_company(value)
    elif key == "warning_factor":
        factor = float(value)
        if not 1 <= factor <= 5 or round(factor, 2) != factor:
            raise PageError("Geçersiz uyarı eşiği")
        value = str(factor)
    else:
        bounds = {"expiry_warn_days": (1, 365), "session_idle_min": (0, 480),
                  "report_weekly": (0, 1), "report_weekday": (0, 6)}
        if key not in bounds:
            raise PageError("Geçersiz ayar")
        lo, hi = bounds[key]
        number = int(str(value))
        if not lo <= number <= hi:
            raise PageError("Geçersiz ayar")
        value = str(number)
    set_setting(s, key, value)
    auth.audit(s, user["username"], "SETTING", f"{key}={value}")
    return {"value": value, "text": "Kaydedildi"}


@read("access_log", "settings")
def access_log(s, user, p):
    from . import web_log
    days = min(max(int(p.get("days", 1)), 1), web_log.RETENTION_DAYS)
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    rows = web_log.query(s, since=today - timedelta(days=days - 1), user=p.get("user", ""),
                         kind=p.get("kind", "important"), text=p.get("q", ""))
    return {"rows": rows, "users": web_log.users(s), "summary": web_log.summary(s, today)}


@read("endpoint_stats", "settings")
def endpoint_stats(s, user, p):
    from . import web_log
    from ..web.server import endpoint_catalog
    days = int(p.get("days", 1))
    if days not in (1, 7, 30, 90):
        raise PageError("Geçersiz tarih aralığı")
    result = web_log.endpoint_stats(s, days)
    result["catalog"] = endpoint_catalog()
    return result


@read("transfer_suggestions", "operate")
def transfer_suggestions(s, user, p):
    """The line-side store suggestions (transfer step), same list as the desktop."""
    from ..config import WARNING_FACTOR
    from ..db import get_setting
    from . import reports
    return reports.transfer_suggestions(s, float(get_setting(s, "warning_factor", str(WARNING_FACTOR))))


@read("dashboard")
def dashboard(s, user, p):
    from . import web_views
    days = int(p.get("days", 30))
    if not 1 <= days <= 90:
        raise ValueError("Dashboard period must be between 1 and 90 days")
    return web_views.dashboard(s, user, days, p.get("heat", "ANA"))


@read("report_options")
def report_options(s, user, p):
    from . import web_views
    return web_views.report_options(s)


@read("report")
def report_view(s, user, p):
    from . import web_views
    return web_views.report(s, p["key"], web_views.params(p.get("start", ""), p.get("end", ""), p.get("wh", ""),
                                                          p.get("category", ""), p.get("line", ""),
                                                          p.get("machine", ""), p.get("product", ""), p.get("idle", "")))


@read("movements")
def movement_list(s, user, p):
    from . import web_views
    from ..config import MOVEMENT_LABELS
    rows = web_views.movements(s, limit=2001, **_movement_filters(p))
    return {"rows": rows[:2000], "truncated": len(rows) > 2000, "types": MOVEMENT_LABELS,
            "users": [u["username"] for u in auth.list_users(s)]}


def _movement_filters(p):
    return {"text": p.get("q", ""), "days": int(p.get("days", 30)),
            "types": [value for value in p.get("types", "").split(",") if value],
            "user": p.get("user", ""), "start": p.get("start", ""), "end": p.get("end", "")}


@read("catalog")
def catalog_list(s, user, p):
    from . import web_views
    return web_views.products(s, p.get("q", ""), int(p["cat"]) if p.get("cat") else None, p.get("inactive") == "1")


@read("stock_rows")
def stock_list(s, user, p):
    from . import web_views
    return web_views.stock_rows(s, p.get("q", ""), p.get("wh", ""), 1500)


@read("stock_correction", "stock_correct")
def stock_correction(s, user, p):
    pid = _i(p, "id")
    locations = stock.correction_locations(s, pid)
    product = s.get(Product, pid)
    return {"sku": product.sku, "name": product.name, "unit": product.unit,
            "decimals": units.decimals_for(product.unit), "has_expiry": product.has_expiry,
            "locations": locations}


@write("stock_correct", "stock_correct")
def stock_correct(s, user, p):
    pid = _i(p, "id")
    address, batch, reason = p.get("address"), p["batch"], p.get("reason")
    if not isinstance(address, str) or not isinstance(reason, str) or (batch is not None and not isinstance(batch, str)):
        raise PageError("Geçersiz istek")
    try:
        quantity, expected = (float(str(p[key]).replace(",", ".")) for key in ("quantity", "expected"))
    except ValueError:
        raise PageError("Geçerli bir stok miktarı girin.") from None
    if any(not math.isfinite(n) or n < 0 or n > 1e12 for n in (quantity, expected)):
        raise PageError("Geçerli bir stok miktarı girin.")
    expiry = date.fromisoformat(p["expiry"]) if p.get("expiry") else None
    result = stock.correct_stock(s, pid, address, batch, units.norm(quantity), units.norm(expected), reason, expiry)
    if result is None:
        raise PageError("Miktar değişmedi.")
    return {"movement_id": result.id, "text": "Stok düzeltmesi kaydedildi."}


@read("part_quantities")
def part_quantities(s, user, p):
    rows = stock.part_quantities(s, p.get("q", ""))
    for row in rows:
        row["photo_slots"] = [slot for slot, name in enumerate(row.pop("photos"), 1) if name]
    return rows


@read("part_stock_catalog")
def part_stock_catalog(s, user, p):
    from ..i18n import t

    def minimum(key):
        return float(p.get(key, "").replace(",", ".") or 0)

    result = stock.part_stock_catalog(s, text=p.get("q", ""), warehouse=p.get("warehouse", "all"),
                                      sort=p.get("sort", "name"), category=int(p["category"]) if p.get("category") else None,
                                      brand=p.get("brand", ""), photo=p.get("photo", ""), min_main=minimum("min_main"),
                                      min_small=minimum("min_small"), page=int(p.get("page", 0)))
    for row in result["rows"]:
        row["photo_slots"] = [slot for slot, name in enumerate(row.pop("photos"), 1) if name]
    result["filters"] = {name: [[key, t(label)] for key, label in options] for name, options in (
        ("warehouse", stock.PART_STOCK_WAREHOUSES), ("sort", stock.PART_STOCK_SORTS), ("photo", stock.PART_STOCK_PHOTOS))}
    return result


# ================================================================ operations (desktop: İşlemler)
@write("receive_document", "operate")
def receive_document(s, user, p):
    from . import receiving_document

    def with_ai_options(result):
        result["ai_available"] = bool(receiving_document.vision_config(s)[0])
        result["ai_prompt"] = receiving_document.AI_DOCUMENT_PROMPT
        result["ai_browser_url"] = receiving_document.AI_DOCUMENT_BROWSER_URL
        return result

    try:
        pasted = p.get("pasted")
        if isinstance(pasted, str) and pasted.strip():
            return with_ai_options(receiving_document.parse_pasted_document(s, pasted, doc_hash=str(p.get("doc_hash") or "")))

        mode = str(p.get("mode") or "").strip().lower()
        if mode == "ai" and isinstance(p.get("pages"), list) and p.get("pages"):
            return with_ai_options(receiving_document.extract_with_ai(s, p["pages"]))

        data = p.get("file", "")
        if not isinstance(data, str) or "," not in data:
            raise PageError("Excel (.xlsx), CSV, PDF veya fotoğraf seçin.")
        try:
            content = base64.b64decode(data.split(",", 1)[1], validate=True)
        except ValueError:
            raise PageError("Belge okunamadı.") from None
        filename = str(p.get("filename") or "")
        pages = receiving_document.read_document(content, filename=filename)
        if mode == "ai":
            return with_ai_options(receiving_document.extract_with_ai(s, pages))
        return with_ai_options(receiving_document.review_document(s, pages))
    except receiving_document.DocumentError as error:
        raise PageError(str(error)) from None


@write("receive_document_row", "operate")
def receive_document_row(s, user, p):
    from . import receiving_document

    try:
        product_id = _i(p, "product_id") if "product_id" in p else None
        return receiving_document.correct_draft_row(s, p, product_id)
    except receiving_document.DocumentError as error:
        raise PageError(str(error)) from None


@write("receive_batch", "operate")
def receive_batch(s, user, p):
    from . import receiving_document

    try:
        return receiving_document.commit_batch(
            s,
            p.get("items") or [],
            wh=str(p.get("wh") or "ANA"),
            user=user["username"],
            doc_ref=str(p.get("doc_ref") or ""),
            doc_hash=str(p.get("doc_hash") or ""),
        )
    except receiving_document.DocumentError as error:
        raise PageError(str(error)) from None


@read("transfer_shelves", "operate")
def transfer_shelves(s, user, p):
    wh = p.get("wh", "ANA")
    if wh not in ("ANA", "KUCUK"):
        raise ValueError("Geçersiz depo")
    return [dict(r, batch_label=stock.batch_label(r["batch"]))
            for r in stock.stock_rows(s, wh_code=wh, by_batch=True)
            if r["kind"] == "NORMAL" and r["qty"] > 0]


@read("transfer_pick", "operate")
def transfer_pick(s, user, p):
    return field_ops.pick_transfer_shelf(s, int(p["id"]), p.get("location", ""), p.get("batch", ""))


@read("receive_lookup", "operate")
def receive_lookup(s, user, p):
    """Goods receipt: product from a scanned / typed code, its assigned shelf per warehouse or a suggested free one."""
    code = (p.get("code") or "").strip()
    pr = None
    if p.get("id"):
        pr = s.get(Product, int(p["id"]))
    elif code:
        from .labels import normalize_scan, parse_scan
        text = normalize_scan(code)
        try:
            kind, val = parse_scan(text)
            if kind == "item":
                pr = catalog.by_code(s, val["sku"])
        except ValueError:
            pass
        pr = pr or catalog.by_ifs(s, text) or catalog.by_barcode(s, text) or catalog.resolve_product(s, text)
    if pr is None:
        raise PageError("Ürün bulunamadı — masaüstünde Ürünler → Yeni ürün ile tanımlayın")
    wh = p.get("wh") or "ANA"
    defined = stock.allowed_targets(s, pr.id, wh)
    return {"product": {"id": pr.id, "sku": pr.sku, "name": pr.title, "brand": pr.brand, "code": pr.code,
                        "unit": pr.unit, "whole": units.is_count_unit(pr.unit), "photo": bool(maintenance.photo_path(pr)),
                        "has_expiry": pr.has_expiry},
            "defined": defined or [], "suggest": None if defined else stock.suggest_address(s, pr.id, wh),
            "free": [] if defined else stock.free_shelves(s, wh)[:200], "next_lot": stock.next_batch(s)}


@write("receive", "operate")
def receive(s, user, p):
    pid, wh = _i(p, "product_id"), (p.get("wh") or "ANA")
    if str(p.get("packages") or "1") != "1":                         # a page opened before the update: never store less
        raise PageError("Paket sayısı kaldırıldı, kayıt yapılmadı. Sayfayı yenileyin ve gelen toplam miktarı yazın")
    qty = _f(p, "qty")
    expiry = date.fromisoformat(p["expiry"]) if p.get("expiry") else None
    shelf = (p.get("shelf") or "").strip().upper()
    if shelf and stock.allowed_targets(s, pid, wh) is None:          # the product has no shelf yet: define it now
        if ":" not in shelf:
            shelf = f"{wh}:{shelf}"
        try:
            stock.get_location(s, shelf)
        except stock.StockError:
            if not re.fullmatch(r"[A-Z]+\d+-\d+", shelf.split(":", 1)[1]):
                raise PageError(f"Raf kodu hatalı: {shelf} (ör. {wh}:A1-1)") from None
            stock.add_location(s, shelf)
        stock.assign_first_address(s, pid, shelf, user=user["username"])
    kw = _kw(user, expiry=expiry)
    stock.receive(s, pid, qty, wh, batch=None, **kw)
    lots = stock.new_lots_of_op(s, kw["op_id"])
    return {"movement_id": _first_mid(s, kw["op_id"]), "lots": lots,
            "text": f"Stok eklendi · {stock.receiving_address(wh)} · {units.fmt(qty)}"}


@read("receiving", "operate")
def receiving(s, user, p):
    """Packages waiting in the receiving areas (for putaway)."""
    out = []
    defs = stock.all_definitions(s)                          # product → {warehouse: defined shelves}
    for r in stock.receiving_lots(s):
        pr = s.get(Product, r["pid"])
        shelves = sorted(defs.get(r["pid"], {}).get(r["loc"].split(":")[0], set()))
        out.append({"product_id": r["pid"], "location": r["loc"], "batch": r["batch"], "qty": r["qty"],
                    "sku": pr.sku, "name": pr.title, "unit": pr.unit,
                    "shelves": ", ".join(x.split(":", 1)[1] for x in shelves)})
    return sorted(out, key=lambda r: (r["location"], r["sku"], r["batch"]))


@read("op_warnings", "operate")
def op_warnings(s, user, p):
    """The desktop's pre-save warnings for an operation (same service: services/op_warnings.py)."""
    from datetime import date as _date
    from . import op_warnings as ow
    from .. import i18n
    pr = s.get(Product, int(p.get("id") or 0))
    if pr is None:
        return {"warnings": []}
    try:
        qty = float(str(p.get("qty") or 0).replace(",", "."))
    except ValueError:
        qty = 0.0
    try:
        exp = _date.fromisoformat(str(p.get("expiry") or "")[:10]) if p.get("expiry") else None
    except ValueError:
        exp = None
    found = ow.warnings(s, str(p.get("op") or ""), pr.id, qty, str(p.get("src") or ""), str(p.get("dst") or ""),
                        str(p.get("batch") or "") or None, exp, False, pr.unit)
    return {"warnings": [i18n.t(x) for x in found]}


@read("putaway_lookup", "operate")
def putaway_lookup(s, user, p):
    """A lot in a receiving area → product, quantity (the whole package) and the shelves it may go to."""
    lot = stock.norm_batch(p.get("lot", ""))
    found = stock.find_lot(s, lot) if lot else None
    if found is None:
        raise PageError(f"{lot or 'Parti'} stokta yok")
    if found["kind"] != "GIRIS":
        raise PageError(f"{lot} giriş alanında değil (şu an {found['location']}); taşımak için Taşı / transfer")
    pr = s.get(Product, found["product_id"])
    wh = found["location"].split(":")[0]
    allowed = stock.allowed_targets(s, pr.id, wh)
    shelves = allowed if allowed is not None else [l["full"] for l in stock.list_locations(s, wh, {"NORMAL"})]
    return {"product": {"id": pr.id, "sku": pr.sku, "name": pr.title, "unit": pr.unit, "brand": pr.brand,
                        "code": pr.code, "photo": bool(maintenance.photo_path(pr))},
            "lot": lot, "from": found["location"], "qty": found["qty"], "targets": shelves,
            "first": allowed is None}


@write("putaway", "operate")
def putaway(s, user, p):
    info = putaway_lookup(s, user, p)
    to = (p.get("to") or "").strip().upper()
    if not to:
        raise PageError("Rafı seçin")
    kw = _kw(user)
    m = stock.putaway(s, info["product"]["id"], info["qty"], info["from"], to, batch=info["lot"], **kw)
    return {"movement_id": _first_mid(s, kw["op_id"]), "text": f"Adreslendi · {info['from']} → {to} · parti {m.batch}"}


@write("assign_lot", "operate")
def assign_lot(s, user, p):
    """Unlotted (old) stock in a receiving area gets a package lot code (then it can be put away)."""
    code = stock.assign_lot(s, _i(p, "product_id"), p["location"], _f(p, "qty") or None, user=user["username"])
    return {"lot": code, "text": f"Parti kodu verildi: {code}"}


@read("return_lookup", "operate")
def return_lookup(s, user, p):
    """Returned unused: product + how much can come back + where (assigned shelves / receiving areas)."""
    r = receive_lookup(s, user, {"code": p.get("code"), "id": p.get("id")})
    pid = r["product"]["id"]
    max_back = stock.returnable(s, pid)
    if max_back <= 0:
        raise PageError(f"{r['product']['sku']} kullanıma çıkmamış veya hepsi dönmüş — geri dönecek miktar yok")
    targets = []
    for wh in ("KUCUK", "ANA"):
        allowed = stock.allowed_targets(s, pid, wh)
        targets += (allowed or []) + [f"{wh}:GIRIS"]
    return {"product": r["product"], "returnable": max_back, "targets": targets}


@write("return_use", "operate")
def return_use(s, user, p):
    kw = _kw(user)
    stock.return_from_use(s, _i(p, "product_id"), _f(p, "qty"), p["to"], **kw)
    return {"movement_id": _first_mid(s, kw["op_id"]), "lots": stock.new_lots_of_op(s, kw["op_id"]),
            "text": f"{units.fmt(_f(p, 'qty'))} kullanılmadan döndü → {p['to']}"}


@read("area_items", "operate")
def area_items(s, user, p):
    """What is in the equipment areas (Consume / Return from area work lists)."""
    return [{"product_id": r["product_id"], "sku": r["sku"], "name": r["name"], "unit": r["unit"],
             "location": r["location"], "qty": r["qty"]}
            for r in stock.stock_rows(s) if r["kind"] == "ALAN" and r["qty"] > 0]


# ================================================================ labels (desktop: Etiketler)
@read("label_items", "labels")
def label_items(s, user, p):
    from .label_content import label_selection
    items, total = label_selection(s, p.get("mode", "lots"), p.get("q") or "", p.get("warehouse") or "")
    return {"items": items, "total": total} if p.get("summary") == "1" else items


@read("label_templates", "labels")
def label_templates(s, user, p):
    from . import label_templates as lt
    cur = lt.current(s).name
    return [{"name": x.name, "sheet": x.sheet, "per_page": x.per_page, "w": x.w_mm, "h": x.h_mm, "current": x.name == cur,
             "design": {**x.to_json(), "show": {k: k in x.fields("lot") for k in lt.FIELDS}}, "builtin": x.builtin,
             "content": {k: {"fields": [f for f in lt.CONTENT[k] if f in x.fields(k)], "text": x.text_of(k)}
                         for k in lt.CONTENT}}
            for x in lt.load(s)]


@read("label_designer", "labels")
def label_designer(s, user, p):
    from . import label_templates as lt, rawprint
    return {"fields": {k: value for k, value in lt.FIELDS.items() if k != "barcode"},
            "content": {kind: {k: value for k, value in fields.items() if k != "barcode" or kind in ("location", "equipment")}
                        for kind, fields in lt.CONTENT.items()}, "qr_modes": lt.QR_MODES, "qr_max": lt.QR_MAX_BYTES,
            "logo_positions": lt.LOGO_POSITIONS, "logo_max_bytes": lt.LOGO_MAX_BYTES, "logo_size": lt.LOGO_MAX_PIXELS,
            "max_text": lt.MAX_TEXT, "ranges": lt.DESIGN_RANGES, "printers": rawprint.printers(unattended=True),
            "default_printer": rawprint.default_printer()}


@write("label_template_select", "labels")
def select_label_template(s, user, p):
    from . import label_templates as lt
    if lt.get(s, p["name"]).name != p["name"]:
        raise PageError("Şablon bulunamadı")
    lt.set_current(s, p["name"])
    return {}


@write("label_content", "labels")
def label_content_save(s, user, p):
    from . import label_templates as lt
    fields = p.get("fields")
    if fields is not None and not isinstance(fields, list):
        raise PageError("Geçersiz istek")
    try:
        t = lt.set_content(s, str(p.get("name") or ""), str(p.get("kind") or ""), fields, str(p.get("text") or ""))
    except ValueError as e:
        raise PageError(str(e)) from e
    kind = p["kind"]
    return {"fields": [f for f in lt.CONTENT[kind] if f in t.fields(kind)], "text": t.text_of(kind)}


@write("label_template_save", "labels")
def save_label_template(s, user, p):
    from . import label_templates as lt
    try:
        t = lt.from_design(p["design"])
        warnings = t.problems()
        if warnings and p.get("confirm") is not True:
            return {"warnings": warnings}
        lt.save(s, t)
    except ValueError as e:
        raise PageError(str(e)) from e
    lt.set_current(s, t.name)
    return {"name": t.name, "text": "Etiket şablonu kaydedildi"}


@write("label_template_delete", "labels")
def delete_label_template(s, user, p):
    from . import label_templates as lt
    if lt.get(s, p["name"]).builtin:
        raise PageError("Hazır şablon silinemez")
    lt.delete(s, p["name"])
    return {"name": lt.current(s).name}


def label_data(it: dict, qty: float | None = None) -> dict:
    """Drawing data of one label (the same as the desktop Labels page)."""
    from . import labels
    if it["kind"] == "location":
        return {"kind": "location", "payload": labels.location_payload(it["full"]), "title": it["full"]}
    if it["kind"] == "equipment":
        return {k: str(it.get(k) or "") for k in ("kind", "payload", "title", "name", "cal")}
    if it["kind"] == "lot":
        batch, q = it["batch"], it["qty"]
    else:
        batch, q = None, (units.norm(qty) if qty else None)
        if q is not None and (q < 0 or (units.is_count_unit(it["unit"]) and not units.is_whole(q))):
            raise PageError(f"Geçersiz etiket miktarı: {it['sku']} ({it['unit']})")
    exp = it.get("expiry") or ""
    if exp and re.fullmatch(r"\d{4}-\d{2}-\d{2}", exp):
        exp = date.fromisoformat(exp).strftime("%d.%m.%Y")
    return {"kind": "item", "payload": labels.item_payload(it["sku"], batch, q, maker=it.get("mcode", "")),
            "sku": it["sku"], "name": it["name"], "batch": batch,
            "qty_text": f"{units.fmt(q)} {it['unit']}" if q else "", "maker": it.get("maker", ""),
            "location": it.get("location", ""), "expiry": exp}


def lot_label_items(s, lots: list[dict]) -> list[dict]:
    """New lots of an operation (receipt, sub-lot…) as label items."""
    out = []
    for l in lots:
        pr = s.get(Product, l["product_id"]) if l.get("product_id") else catalog.get_by_sku(s, l.get("sku", ""))
        if pr is None:
            continue
        found = stock.find_lot(s, l["batch"]) or {}
        if found and found["product_id"] != pr.id:
            continue
        expiry = stock.effective_lot_expiry(s, pr.id, l["batch"])
        out.append({"kind": "lot", "sku": pr.sku, "name": pr.title, "unit": pr.unit,
                    "maker": f"{pr.brand} {catalog.model_of(pr)}".strip(), "mcode": catalog.model_of(pr), "batch": l["batch"],
                    "location": found.get("location", ""), "qty": l.get("qty") or found.get("qty", 0),
                    "expiry": expiry.isoformat() if expiry else ""})
    return out


@read("label_jobs", "labels")
def label_job_list(s, user, p):
    from . import label_jobs
    return label_jobs.recent(s, 300, p.get("q", ""))


def label_output(s, d: dict):
    from . import label_content, label_jobs, label_templates as lt
    t = lt.from_design(d["design"]) if "design" in d else lt.get(s, d["template"]) if d.get("template") else lt.current(s)
    copies, skip = int(d.get("copies", 1)), int(d.get("skip") or 0)
    if not 1 <= copies <= 500 or not 0 <= skip <= 99:
        raise PageError("Geçersiz kopya veya boş etiket sayısı")
    if d.get("job_id"):
        name, rows = label_jobs.job_items(s, int(d["job_id"]))
        t = lt.get(s, name)
    elif d.get("calibration"):
        rows = label_content.calibration_items(t)
    else:
        qty = float(d["qty"]) if d.get("qty") not in ("", None) else None
        items = list(d.get("items") or []) + lot_label_items(s, d.get("lots") or [])
        rows = [label_data(it, qty) for it in items]
    if not rows:
        raise PageError("Basılacak etiket seçilmedi")
    if len(rows) * copies > 10000:
        raise PageError("Bir baskıda en çok 10000 etiket seçilebilir")
    rows = label_content.enrich(s, rows)
    return t, [it for it in rows for _ in range(copies)], skip


# ================================================================ address transfer (desktop: Adres transferi)
@read("addr_sources", "operate")
def addr_sources(s, user, p):
    return [l["full"] for l in stock.list_locations(s, kinds={"NORMAL", "GIRIS"})]


@read("addr_contents", "operate")
def addr_contents(s, user, p):
    addr = (p.get("addr") or "").strip().upper()
    if addr.startswith("L|"):
        addr = addr[2:]
    rows = stock.location_contents(s, addr)
    from .. import i18n
    return {"location": addr, "rows": [{**r, "batch_label": stock.batch_label(r["batch"]),
                                        "ifs_warning": i18n.t(catalog.ifs_warning(s.get(Product, r["product_id"])))}
                                       for r in rows]}


@read("addr_targets", "operate")
def addr_targets(s, user, p):
    """Shelves where ALL selected products may go (their assigned shelves), never the source."""
    src = (p.get("from") or "").upper()
    pids = [int(x) for x in str(p.get("pids", "")).split(",") if x.strip()]
    shelves = [l["full"] for l in stock.list_locations(s, kinds={"NORMAL"})]
    ok = []
    for a in shelves:
        if a == src:
            continue
        wh = a.split(":")[0]
        if all((lambda al: al is None or a in al)(stock.allowed_targets(s, pid, wh)) for pid in pids):
            ok.append(a)
    return ok


@write("addr_move", "operate")
def addr_move(s, user, p):
    items = [(int(x["product_id"]), str(x.get("batch", "")), _f(x, "qty")) for x in p.get("items", [])]
    kw = _kw(user)
    stock.move_address(s, p["from"], p["to"], items, **kw)
    return {"movement_id": _first_mid(s, kw["op_id"]), "lots": stock.new_lots_of_op(s, kw["op_id"]),
            "text": f"{len(items)} satır taşındı · {p['from']} → {p['to']}"}


# ================================================================ reservations
@read("reservations")
def reservation_list(s, user, p):
    return {"rows": reservations.rows(s, open_only=p.get("open", "1") == "1"),
            "machines": maintenance.machine_names(s), "statuses": reservations.STATUS_TEXT}


@write("reservation_create", "plan")
def reservation_create(s, user, p):
    needed = datetime.fromisoformat(p["needed"]) if p.get("needed") else None
    r = reservations.create(s, _i(p, "product_id"), _f(p, "qty"), p.get("work_order", ""), user["username"],
                            machine=p.get("machine", ""), needed=needed, note=p.get("note", ""))
    return {"id": r.id, "text": f"Rezervasyon kaydedildi · {r.work_order}"}


@write("reservation_status", "plan")
def reservation_status(s, user, p):
    reservations.set_status(s, _i(p, "id"), p["status"], user["username"])
    return {"text": "Rezervasyon güncellendi"}


# ================================================================ counting (desktop: Sayım)
@read("count_products", "count")
def count_products(s, user, p):
    from ..models import Location, StockCount
    count = s.get(StockCount, _i(p, "id"))
    if count is None or count.status != "OPEN":
        raise PageError("Açık sayım yok")
    location = s.get(Location, count.location_id)
    definitions = stock.all_definitions(s)
    return [{"pid": product.id, "sku": product.sku, "ifs": product.ifs or "", "name": product.title, "unit": product.unit,
             "whole": units.is_count_unit(product.unit)}
            for product in s.scalars(select(Product).where(Product.active.is_(True)).order_by(Product.sku))
            if stock.can_place(definitions, product.id, location.full_code, location.kind)]


@read("count_scan", "count")
def count_scan(s, user, p):
    from .labels import normalize_scan, parse_scan
    code = normalize_scan(p.get("code", ""))
    if product := catalog.by_ifs(s, code):
        return {"sku": product.sku, "batch": None, "qty": 1}
    if ":" in code and "|" not in code and "&" not in code:
        return {"location": code.upper()}
    try:
        kind, value = parse_scan(code)
    except ValueError as exc:
        if product := catalog.by_barcode(s, code):
            return {"sku": product.sku, "batch": None, "qty": 1}
        raise PageError(str(exc)) from exc
    if kind == "location":
        return {"location": value}
    if kind == "lot":
        if stock.find_lot(s, value) is None and (product := catalog.by_barcode(s, code)):
            return {"sku": product.sku, "batch": None, "qty": 1}
        return {"batch": value, "qty": 1}
    if kind == "item":
        return {"sku": catalog.current_sku(s, value["sku"]), "batch": value["batch"], "qty": value["qty"] or 1}
    if product := catalog.resolve_product(s, code):
        return {"sku": product.sku, "batch": None, "qty": 1}
    raise PageError("Raf, parti kodu veya ürün / parti etiketi okutun")


@read("issue_warning", "operate")
def issue_warning(s, user, p):
    return {"warning": reservations.issue_warning(s, _i(p, "product_id"), _f(p, "qty"))}


@read("count_overview", "count")
def count_overview(s, user, p):
    out = {"open": field_ops.counts(s), "summary": counting.counts_summary(s)}
    if can(user["role"], "adjust"):
        out["shelves"] = counting.shelf_overview(s)
    if can(user["role"], "approve"):
        out["review"] = counting.review_list(s)
        out["history"] = counting.history(s, int(p.get("days", 90)))
        out["accuracy"] = counting.accuracy(s, int(p.get("days", 90)))
    return out


@write("count_open", "adjust")
def count_open(s, user, p):
    ids = counting.open_counts(s, list(p.get("addrs", [])), user["username"], p.get("note", ""))
    return {"ids": ids, "text": f"{len(ids)} raf sayıma açıldı"}


@write("count_cancel", "adjust")
def count_cancel(s, user, p):
    was = counting.cancel(s, _i(p, "id"), user["username"], p.get("note", ""))
    return {"text": "Sayım kapatıldı; farklar işlenmedi, stok değişmedi" if was == "COUNTED"
            else "Sayım kapatıldı; stok değişmedi"}


@write("count_approve", "approve")
def count_approve(s, user, p):
    r = counting.approve(s, _i(p, "id"), user["username"], p.get("note", ""))
    return {**r, "text": "Sayım onaylandı ve stoğa işlendi"}


@write("count_recount", "approve")
def count_recount(s, user, p):
    cid = counting.recount(s, _i(p, "id"), user["username"], p.get("note", ""))
    return {"id": cid, "text": "Raf yeniden sayıma açıldı"}


# ================================================================ movements: cancel with a reason
@read("cancel_reasons")
def cancel_reasons(s, user, p):
    return list(stock.CANCEL_REASONS)


@write("cancel", "operate")
def cancel(s, user, p):
    reason = p.get("reason", "")
    if reason not in stock.CANCEL_REASONS:
        raise PageError("Geri alma nedenini listeden seçin")
    note = reason + (f" · {p['note'].strip()}" if p.get("note", "").strip() else "")
    revs = stock.cancel_operation(s, _i(p, "movement_id"), user["username"], any_user=can(user["role"], "cancel_any"),
                                  note=note)
    return {"text": f"Geri alındı · {len(revs)} hareket"}


# ================================================================ audit log
@read("audit", "audit")
def audit_list(s, user, p):
    days = int(p.get("days", 30))
    since = datetime.now() - timedelta(days=days) if days else None
    rows = auth.list_audit(s, 2000, p.get("user", ""), p.get("q", ""))
    return [r for r in rows if since is None or r["ts"] >= since]


# ================================================================ locations
@read("locations")
def location_list(s, user, p):
    from ..db import SMALL_STOCK
    wh = p.get("wh") or None
    qty: dict[int, float] = {}
    items: dict[int, int] = {}
    for (lid, _pid), q in stock.totals(s).items():
        if q > 0:
            qty[lid] = units.norm(qty.get(lid, 0) + q)
            items[lid] = items.get(lid, 0) + 1
    out = []
    for l in stock.list_locations(s, wh):
        small_store = l["full"] == SMALL_STOCK
        if l["kind"] == "TRANSIT" or (l["wh"] == "KUCUK" and not small_store):
            continue
        out.append({**l, "kind_name": "Rafsız stok alanı" if small_store else LOCATION_KINDS.get(l["kind"], l["kind"]),
                    "editable": l["wh"] == "ANA" and l["kind"] == "NORMAL", "items": items.get(l["id"], 0),
                    "qty": qty.get(l["id"], 0)})
    return out


@write("location_add", "catalog")
def location_add(s, user, p):
    loc = stock.add_location(s, (p.get("full") or "").strip().upper())
    return {"text": f"Adres eklendi: {loc.full_code}"}


@read("location_usage", "catalog")
def location_usage(s, user, p):
    return stock.location_usage(s, str(p.get("full") or ""))


@write("location_rename", "catalog")
def location_rename(s, user, p):
    new = stock.rename_location(s, str(p.get("full") or ""), str(p.get("code") or ""), user=user["username"])
    auth.audit(s, user["username"], "LOCATION_SAVE", f"{p.get('full')} → {new} (web)")
    return {"full": new, "text": f"Adres değişti: {new}. Raf etiketini yeniden basın"}


@write("location_delete", "catalog")
def location_delete(s, user, p):
    full = str(p.get("full") or "").strip().upper()
    done = stock.delete_location(s, full, user=user["username"])
    auth.audit(s, user["username"], "LOCATION_SAVE", f"{full} {'silindi' if done == 'deleted' else 'kullanımdan kaldırıldı'} (web)")
    return {"text": f"Adres silindi: {full}" if done == "deleted" else f"Adres kullanımdan kaldırıldı: {full}"}


@write("location_product", "catalog")
def location_product(s, user, p):
    full, pid, on = str(p.get("full") or "").strip().upper(), _i(p, "id"), p.get("on") is True
    stock.assign_product(s, full, pid, on, user=user["username"])
    sku = s.get(Product, pid).sku
    auth.audit(s, user["username"], "PRODUCT_SAVE", f"{sku} tanımlı adres {'+' if on else '-'} {full} (web)")
    return {"text": f"{sku} bu rafa tanımlandı" if on else f"{sku} bu raftan kaldırıldı"}


@write("location_generate", "catalog")
def location_generate(s, user, p):
    rows = [r.strip().upper() for r in str(p.get("rows", "")).replace(",", " ").split() if r.strip()]
    n = stock.generate_locations(s, p["wh"], rows, int(p["bays"]), int(p["levels"]))
    return {"text": f"{n} yeni adres oluşturuldu"}


# ================================================================ products (form, categories, photo, import)
def _list_options(s) -> list[list[str]]:
    """Every shared list the Lists page edits (same as the desktop): brand, supplier, sarf type, technical values,
    machine nameplate property names + their value lists."""
    from . import nameplate, picklists
    return [[picklists.BRAND, "Markalar"], [picklists.SUPPLIER, "Tedarikçiler"], [picklists.CONSUMABLE, "Sarf türleri"],
            *[[picklists.spec_kind(name), name] for name in picklists.spec_props(s)],
            [nameplate.PROP_KIND, "Özellik adları"], *[[nameplate.kind(p_), p_] for p_ in nameplate.list_props(s)],
            [picklists.EQ_TYPE, "Ekipman türleri"], [picklists.PERSON, "Kişiler"], [picklists.EQ_PLACE, "Yerler"]]


@read("picklists", "catalog")
def picklist_view(s, user, p):
    from . import data_quality, nameplate, picklists
    tab = p.get("tab", "quality")
    options = _list_options(s)
    if tab == "quality":
        groups = data_quality.scan(s)
        return {"total": data_quality.active_count(s), "rows": [
            {"key": key, "name": title, "tone": tone, "hint": hint, "products": groups[key]}
            for key, title, tone, hint in data_quality.CHECKS if key != "price"]}
    first_spec = next((k for k, _ in options if k.startswith("spec:")), "brand")
    kind = p.get("kind") or (tab if tab in ("brand", "supplier", "consumable") else first_spec if tab == "spec"
                             else nameplate.PROP_KIND if tab == "plate" else picklists.EQ_TYPE if tab == "equipment"
                             else "brand")
    if kind not in dict(options):
        raise PageError("Liste bulunamadı")
    if tab == "similar":
        return {"kind": kind, "options": options, "groups": picklists.similar_groups(s, kind)}
    if p.get("name"):
        return {"products": picklists.products_using(s, kind, p["name"])}
    return {"kind": kind, "options": options, "rows": picklists.rows(s, kind)}


@write("picklist_edit", "catalog")
def picklist_edit(s, user, p):
    from . import picklists
    kind = p["kind"]
    if kind not in {k for k, _ in _list_options(s)}:
        raise PageError("Liste bulunamadı")
    actor, action = user["username"], p["action"]
    if action == "add":
        if p.get("reuse_existing") is True:
            key = picklists.key(p["name"])
            existing = next((name for name in picklists.values(s, kind) if picklists.key(name) == key), None)
            if existing:
                return {"name": existing}
        try:
            name = picklists.add(s, kind, p["name"], actor, confirm_similar=p.get("confirm_similar") is True)
        except picklists.SimilarExists as exc:
            return {"similar": exc.similar}
        return {"name": name}
    if action == "rename":
        return {"name": picklists.rename(s, kind, p["old"], p["name"], actor)}
    if action == "toggle":
        picklists.set_active(s, kind, p["name"], p["active"] is True, actor)
        return {}
    if action == "merge":
        changed = picklists.merge(s, kind, p["keep"], p["others"], actor)
        return {"changed": changed}
    raise PageError("Geçersiz işlem")


@read("product_form")
def product_form(s, user, p):
    from . import picklists, spec_presets
    cats = catalog.list_categories(s)
    shelves = {"ANA": [l["full"] for l in stock.list_locations(s, "ANA", {"NORMAL"})]}
    base = {"categories": cats, "units": UNITS, "suppliers": [x["name"] for x in catalog.list_suppliers(s)],
            "shelves": shelves, "can_edit": can(user["role"], "catalog"), "can_rules": can(user["role"], "rules")}
    base.update(spec_presets=spec_presets.PRESETS, spec_choices=spec_presets.CHOICES)
    base["brands"] = picklists.values(s, picklists.BRAND)
    base["suppliers"] = picklists.values(s, picklists.SUPPLIER)
    base["spec_values"] = {name: picklists.values(s, picklists.spec_kind(name)) for name in picklists.spec_props(s)}
    base["ifs"] = catalog.ifs_info(s, int(p["id"]) if p.get("id") else None)
    base["can_ifs"] = can(user["role"], "ifs")
    if not p.get("id"):
        return {**base, "product": None}
    pid = int(p["id"])
    pr = s.get(Product, pid)
    if pr is None:
        raise PageError("Ürün bulunamadı")
    d = catalog.product_dict(pr)
    d.pop("price", None)                                   # never shown; kept unchanged on save
    if d["has_expiry"] is None:
        d["has_expiry"] = bool(pr.shelf_life_months or s.scalar(select(Movement.id).where(
            Movement.product_id == pr.id, Movement.expiry.is_not(None)).limit(1)))
    rules = {wh: {"min": mn, "max": mx} for (q, wh), (mn, mx) in stock.get_rules(s, include_disabled=True).items() if q == pid}
    return {**base, "product": {**d, "shelf_life_months": pr.shelf_life_months or 0,
                                "barcodes": catalog.barcodes_of(s, pid),
                                "addresses": stock.product_addresses(s, pid),
                                "alternatives": [a["sku"] for a in maintenance.alternatives(s, pid)],
                                "rules": rules, "photo": bool(maintenance.photo_path(pr)),
                                "photo2": bool(maintenance.photo_path(pr, 2)),
                                "photo3": bool(maintenance.photo_path(pr, 3))}}


@read("product_matches", "catalog")
def product_matches(s, user, p):
    from .data_quality import product_entry_matches
    return product_entry_matches(s, _i(p, "id") or None, p.get("name", ""), p.get("code", ""), p.get("brand", ""),
                                 _i(p, "category_id") or None)


@write("product_save", "catalog")
def product_save(s, user, p):
    pid = int(p["id"]) if p.get("id") else None
    old = s.get(Product, pid) if pid else None
    data = {"brand": p.get("brand", ""), "code": p.get("code", ""), "name": p.get("name", ""),
            "category_id": int(p["category_id"]) if p.get("category_id") else None, "unit": p.get("unit") or "adet",
            "description": p.get("description", ""), "specs": dict(p.get("specs") or {}),
            "supplier": p.get("supplier", ""), "price": old.price if old else None,      # the price is not edited on the web
            "shelf_life_months": int(p.get("shelf_life_months") or 0),
            "barcodes": [b for b in (p.get("barcodes") or []) if str(b).strip()]}
    if "has_expiry" in p:
        data["has_expiry"] = p["has_expiry"]
    if "ifs" in p:
        data["ifs"] = str(p["ifs"] or "")
    if data["category_id"] and p.get("ai_category_fields"):
        from .product_ai import register_category_fields
        fields = [f for f in p["ai_category_fields"] if catalog.slug(str(f.get("label", ""))) in data["specs"]]
        register_category_fields(s, data["category_id"], fields)
    pr = catalog.save_product(s, pid, data, actor=user["username"])
    if "addresses" in p:
        stock.set_product_addresses(s, pr.id, [a for a in p["addresses"] if a], user=user["username"])
    if "alternatives" in p:
        maintenance.set_alternatives(s, pr.id, [a for a in p["alternatives"] if a])
    if can(user["role"], "rules"):
        for wh, r in (p.get("rules") or {}).items():
            if r and str(r.get("min", "")).strip() != "":
                mx = r.get("max")
                stock.set_rule(s, pr.id, wh, _f(r, "min"), _f(r, "max") if mx is not None and str(mx).strip() else None)
            elif r is not None:
                stock.clear_rule(s, pr.id, wh)
    auth.audit(s, user["username"], "PRODUCT_SAVE", f"{pr.sku} (web)")
    return {"id": pr.id, "sku": pr.sku, "text": f"Ürün kaydedildi · {pr.sku}"}


@read("ifs_pending", "ifs")
def ifs_pending(s, user, p):
    return [{**r, "at": r["at"].isoformat() if r["at"] else ""} for r in catalog.pending_ifs(s)]


@write("ifs_decide", "ifs")
def ifs_decide(s, user, p):
    ok = p.get("approve") is True
    if isinstance(p.get("items"), list):                     # several at once
        done, problems = catalog.decide_ifs_many(s, [(_i(x, "id"), str(x.get("code") or "")) for x in p["items"]], ok)
        for sku in done:
            auth.audit(s, user["username"], "PRODUCT_SAVE", f"{sku} IFS kodu {'onaylandı' if ok else 'reddedildi'} (web)")
        return {"text": f"{len(done)} IFS kodu {'onaylandı' if ok else 'reddedildi'}", "problems": problems}
    pr = catalog.decide_ifs(s, _i(p, "id"), str(p.get("code") or ""), ok)
    auth.audit(s, user["username"], "PRODUCT_SAVE", f"{pr.sku} IFS kodu {'onaylandı' if ok else 'reddedildi'} (web)")
    return {"text": f"{pr.sku}: IFS kodu {'onaylandı' if ok else 'reddedildi'}"}


@write("product_active", "catalog")
def product_active(s, user, p):
    pid = _i(p, "id")
    if p.get("active"):
        catalog.reactivate_product(s, pid)
        msg = "Ürün yeniden aktif"
    else:
        reason = " ".join(str(p.get("reason") or "").split())
        if not reason:
            raise catalog.CatalogError("Pasife alma nedenini seçin")
        catalog.deactivate_product(s, pid, reason)
        msg = f"Ürün pasife alındı — {reason}"
    auth.audit(s, user["username"], "PRODUCT_ACTIVE", f"#{pid} {msg} (web)")
    return {"text": msg}


@write("product_photo", "catalog")
def product_photo(s, user, p):
    pid = _i(p, "id")
    slot = int(p.get("slot", 1))
    if slot not in maintenance.PHOTO_FIELDS:
        raise PageError("Geçersiz fotoğraf alanı")
    if not p.get("data"):
        maintenance.set_photo(s, pid, None, slot)
        return {"text": "Fotoğraf kaldırıldı"}
    raw = base64.b64decode(str(p["data"]).split(",", 1)[-1], validate=False)
    if len(raw) > 10 * 1024 * 1024:
        raise PageError("Fotoğraf en fazla 10 MB olabilir")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "upload.img"
        f.write_bytes(raw)
        maintenance.set_photo(s, pid, f, slot)
    return {"text": "Fotoğraf kaydedildi"}


@write("category_field_add", "catalog")
def category_field_add(s, user, p):
    fields = catalog.add_category_field(s, _i(p, "id"), str(p.get("name") or ""), p.get("number") is True,
                                        str(p.get("unit") or ""))
    return {"fields": fields, "text": "Özellik kategoriye eklendi"}


@write("category_save", "catalog")
def category_save(s, user, p):
    cid = int(p["id"]) if p.get("id") else None
    c = catalog.save_category(s, cid, p.get("name", ""), catalog.parse_fields(p.get("fields", "")), p.get("prefix", ""))
    return {"id": c.id, "text": f"Kategori kaydedildi · {c.name}"}


@write("category_delete", "catalog")
def category_delete(s, user, p):
    catalog.delete_category(s, _i(p, "id"))
    return {"text": "Kategori silindi"}


@read("categories")
def category_list(s, user, p):
    return [{**c, "fields_text": catalog.fields_to_text(c["fields"])} for c in catalog.list_categories(s)]


@write("excel_setup", "catalog")
def excel_setup_action(s, user, p):
    """Products (without stock) / machines from Excel: check first, save with apply — the same service as the desktop."""
    from .. import i18n
    from . import excel_setup as xs
    try:
        raw = base64.b64decode(str(p.get("data", "")).split(",", 1)[-1], validate=True)
    except ValueError:
        raw = b""
    if not raw or len(raw) > 20 * 1024 * 1024:
        raise PageError("Excel dosyası boş veya 20 MB'tan büyük")
    kind = p.get("kind")
    if p.get("apply") is True:
        xs.backup_before(s.get_bind())
        res = xs.apply(s, kind, raw, user["username"])
    else:
        res = xs.check(s, kind, raw)
    return {**res, "issues": [{**r, "note": i18n.t(r["note"])} for r in res["issues"]]}


# ================================================================ stock rules
@read("rules")
def rule_list(s, user, p):
    from ..config import WARNING_FACTOR
    rules = stock.get_rules(s, include_disabled=True)
    avail = stock.available_map(s)
    from ..models import Warehouse
    whs = {w.code: w.id for w in s.scalars(select(Warehouse))}
    out = []
    t = (p.get("q") or "").strip()
    for x in catalog.list_products(s, t):
        row = {"id": x["id"], "sku": x["sku"], "name": x["name"], "unit": x["unit"], "category": x["category"]}
        has = False
        for wh in ("ANA", "KUCUK"):
            r = rules.get((x["id"], wh))
            q = avail.get((x["id"], whs[wh]), 0)
            row[wh] = {"qty": q, "min": r[0] if r else None, "max": r[1] if r else None,
                       "status": stock.status_for(q, r[0], WARNING_FACTOR) if r and r != (0, 0) else ""}
            has = has or bool(r)
        if has or p.get("all") == "1":
            out.append(row)
    return out


@write("rule_set", "rules")
def rule_set(s, user, p):
    if str(p.get("min", "")).strip() == "":
        stock.clear_rule(s, _i(p, "product_id"), p["wh"])
        return {"text": "Kural kaldırıldı"}
    mx = p.get("max")
    stock.set_rule(s, _i(p, "product_id"), p["wh"], _f(p, "min"), _f(p, "max") if str(mx or "").strip() else None)
    return {"text": "Kural kaydedildi"}


@read("rule_suggest", "rules")
def rule_suggest(s, user, p):
    from . import minmax
    return minmax.suggest(s, days=int(p.get("days", 180)))


@write("rule_apply", "rules")
def rule_apply(s, user, p):
    from . import minmax
    rows = [{"product_id": int(r["product_id"]), "min": _f(r, "min"), "max": _f(r, "max")} for r in p.get("rows", [])]
    minmax.apply(s, rows, user["username"])
    return {"text": f"{len(rows)} ürüne önerilen min / max uygulandı"}


# ================================================================ equipment (information only; edited on the desktop)
@read("equipment")
def equipment_list(s, user, p):
    from . import equipment
    rows = equipment.list_equipment(s)
    return {"rows": rows, "summary": equipment.summary(rows)}


@read("equipment_history")
def equipment_history(s, user, p):
    from . import equipment
    return equipment.history(s, _i(p, "id"))


# ================================================================ machines
@read("machines")
def machine_list(s, user, p):
    from . import nameplate
    return {"rows": maintenance.list_machines(s), "lines": maintenance.line_names(s),
            "can_edit": can(user["role"], "catalog"), "plate_props": nameplate.props_meta(s),
            "plate_default": list(nameplate.DEFAULT)}


@read("machine_parts")
def machine_part_list(s, user, p):
    return maintenance.machine_parts(s, _i(p, "id"))


@write("machine_save", "catalog")
def machine_save(s, user, p):
    info = {k: p.get(k, "") for k in maintenance.MACHINE_INFO}
    m = maintenance.save_machine(s, int(p["id"]) if p.get("id") else None, p.get("name", ""), p.get("line", ""),
                                 p.get("note", ""), bool(p.get("active", True)), user["username"],
                                 plate=p["plate"] if isinstance(p.get("plate"), dict) else None, **info)
    return {"id": m.id, "text": f"Makine kaydedildi · {m.name}"}


@write("machine_photo", "catalog")
def machine_photo(s, user, p):
    mid = _i(p, "id")
    if not p.get("data"):
        maintenance.set_machine_photo(s, mid, None)
        return {"text": "Etiket fotoğrafı kaldırıldı"}
    raw = base64.b64decode(str(p["data"]).split(",", 1)[-1], validate=False)
    if len(raw) > 10 * 1024 * 1024:
        raise PageError("Fotoğraf en fazla 10 MB olabilir")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "upload.img"
        f.write_bytes(raw)
        maintenance.set_machine_photo(s, mid, f)
    return {"text": "Etiket fotoğrafı kaydedildi"}


@write("machine_part_interval", "catalog")
def machine_part_interval(s, user, p):
    """Planned replacement interval of a part: '' = not set, 0 = not periodic, N = every N days."""
    raw = p.get("days")
    days = None if raw in (None, "") else int(raw)
    maintenance.set_part_interval(s, _i(p, "id"), _i(p, "product_id"), days, user["username"])
    return {"ok": True}


@write("machine_parts_set", "catalog")
def machine_parts_set(s, user, p):
    maintenance.set_machine_parts(s, _i(p, "id"), [int(x) for x in p.get("product_ids", [])], user["username"])
    return {"text": "Makine parçaları kaydedildi"}


# ================================================================ users
@read("users", "users")
def user_list(s, user, p):
    perms = sorted(PERMISSIONS)
    return {"rows": auth.list_users(s), "roles": [{"key": k, "label": v, "info": ROLE_INFO.get(k, "")} for k, v in ROLES.items()],
            "matrix": [{"perm": PERMISSION_LABELS.get(x, x), "roles": {r: can(r, x) for r in ROLES}} for x in perms]}


@read("user_activity", "users")
def user_activity(s, user, p):
    return auth.user_activity(s, p["username"])


@write("user_create", "users")
def user_create(s, user, p):
    pw = p.get("password") or auth.generate_password()
    u = auth.create_user(s, p.get("username", ""), p.get("full_name", ""), p.get("role", ""), pw,
                         actor=user["username"], must_change=True, web_access=bool(p.get("web_access")))
    return {"id": u.id, "password": pw, "text": f"Kullanıcı oluşturuldu · {u.username}"}


@write("user_update", "users")
def user_update(s, user, p):
    auth.update_user(s, _i(p, "id"), p.get("full_name", ""), p.get("role", ""), bool(p.get("active", True)),
                     user["username"], must_change=bool(p.get("must_change")), web_access=bool(p.get("web_access")))
    return {"text": "Kullanıcı kaydedildi"}


@write("user_reset", "users")
def user_reset(s, user, p):
    pw = p.get("password") or auth.generate_password()
    auth.reset_password(s, _i(p, "id"), pw, user["username"])
    return {"password": pw, "text": "Geçici parola verildi; kullanıcı ilk girişte değiştirir"}


@write("user_unlock", "users")
def user_unlock(s, user, p):
    auth.unlock_user(s, _i(p, "id"), user["username"])
    return {"text": "Hesabın kilidi açıldı"}


@write("user_delete", "users")
def user_delete(s, user, p):
    auth.delete_user(s, _i(p, "id"), user["username"])
    return {"text": "Kullanıcı silindi"}


# ================================================================ smart product lookup & enrichment
def _ai_input(p):
    return {
        "name": p.get("name", ""), "brand": p.get("brand", ""), "code": p.get("code", ""),
        "description": p.get("description", ""), "category_id": int(p["category_id"]) if p.get("category_id") else None,
        "unit": p.get("unit", "adet"), "specs": p.get("specs") or {},
    }


@write("ai_product_question", "catalog")
def ai_product_question(s, user, p):
    from . import product_ai as pai, product_guide

    product = _ai_input(p)
    categories = catalog.list_categories(s)
    field = str(p.get("field") or "")
    result = product_guide.explain(product, categories, field)
    result["prompt"] = product_guide.question_prompt(product, categories, field, p.get("question"))
    result["search_url"] = pai.GOOGLE_AI_SEARCH_URL
    result["chatgpt_url"] = pai.CHATGPT_SEARCH_URL
    return result


def _ai_result(result, categories):
    category = next((c for c in categories if c["id"] == result.get("category_id")), {})
    new_fields = [{**f, "key": catalog.slug(f["label"])} for f in result.get("new_category_fields", [])]
    return {**result, "new_category_fields": new_fields,
            "field_labels": {field["key"]: field["label"] for field in category.get("fields", [])}}


@write("ai_prompt", "catalog")
def ai_prompt(s, user, p):
    from . import product_ai as pai

    return {"prompt": pai.build_ai_prompt(_ai_input(p), catalog.list_categories(s)),
            "search_url": pai.GOOGLE_AI_SEARCH_URL, "chatgpt_url": pai.CHATGPT_SEARCH_URL}


@write("ai_parse", "catalog")
def ai_parse(s, user, p):
    from . import product_ai as pai
    cats = catalog.list_categories(s)
    inp = _ai_input(p)
    try:
        return _ai_result(pai.parse_ai_response(str(p.get("raw", "")), inp, cats), cats)
    except pai.ProductAIError as e:
        raise PageError(str(e)) from None


@read("ai_batch_candidates", "catalog")
def ai_batch_candidates(s, user, p):
    from . import product_ai as pai

    rows = pai.candidates_for_enrichment(s, p.get("scope", "missing_specs"), max(1, min(int(p.get("limit", 30)), 300)))
    return [{k: row[k] for k in ("id", "sku", "name", "brand", "model", "description", "category_id", "specs")}
            for row in rows]


@write("ai_batch_apply", "catalog")
def ai_batch_apply(s, user, p):
    from . import product_ai as pai
    items = p.get("items") or []
    if not isinstance(items, list) or len(items) > 300:
        raise PageError("En çok 300 ürün seçin")
    add_fields = bool(p.get("add_category_fields"))
    applied, added_fields = 0, 0
    for it in items:
        try:
            res = pai.apply_enrichment(s, int(it["id"]), it.get("changes") or {},
                                       add_category_fields=bool(it.get("add_category_fields", add_fields)), username=user["username"])
        except pai.ProductAIError as e:
            raise PageError(str(e)) from None
        applied += int(res["changed"])
        added_fields += res.get("added_fields", 0)
    return {"applied": applied, "added_fields": added_fields,
            "text": f"{applied} ürün iyileştirildi" + (f" · {added_fields} yeni kategori özelliği eklendi" if added_fields else "")}


# ================================================================ exports (Excel files)
def export_file(s, name: str, p: dict, user: dict | None = None) -> tuple[str, bytes]:
    """(file name, xlsx bytes) of a page's table — the same exporters as the desktop."""
    from . import importer
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "x.xlsx"
        if name == "access_log":
            rows = call(s, user or {"role": ""}, "access_log", "r", p)["rows"]
            columns = ("ts", "username", "ip", "device", "action_label", "status", "ms", "detail")
            # Keep log values as literal text, including values that begin with an equals sign.
            data = [[("'" + v if isinstance(v, str) and v.startswith("=") else v)
                     for v in (row[key] for key in columns)] for row in rows]
            importer._write(str(f), "Erişim kaydı", ["Zaman", "Kullanıcı", "IP adresi", "Cihaz", "İşlem", "Sonuç",
                                                    "Süre (ms)", "Ayrıntı"], data, [22, 22, 24, 24, 24, 12, 12, 56])
            fname = "erisim_kaydi.xlsx"
        elif name == "stock":
            importer.export_stock(s, str(f), text=p.get("q", ""), warehouse=p.get("wh", ""))
            fname = "stok.xlsx"
        elif name == "movements":
            from . import web_views
            importer.export_movements(web_views.movement_data(s, limit=None, **_movement_filters(p)), str(f))
            fname = "hareketler.xlsx"
        elif name == "products":
            tot = stock.product_totals(s)                   # no price column on the web (quantities only)
            rows = [[x["sku"], x["brand"], x["model"], x["name"], x["category"], x["unit"],
                     tot.get(x["id"], {}).get("available", 0), x["supplier"], x["description"]]
                    for x in catalog.list_products(s, p.get("q", ""), int(p["cat"]) if p.get("cat") else None,
                                                   inactive_only=p.get("inactive") == "1")]
            importer._write(str(f), "Ürünler", ["Stok Kodu", "Marka", "Ürün Kodu", "Ürün Adı", "Kategori", "Birim",
                                                "Kullanılabilir", "Tedarikçi", "Açıklama"], rows,
                            [12, 14, 30, 34, 18, 8, 12, 18, 36])
            fname = "urunler.xlsx"
        elif name.startswith("template_"):
            from . import excel_setup as xs
            kind = name.removeprefix("template_")
            if not can((user or {}).get("role", ""), "catalog"):
                raise PageError(f"Yetkiniz yok: {PERMISSION_LABELS['catalog']}")
            filled = kind == "filled"
            xs.template(s, xs.PRODUCTS if filled else kind, str(f), filled)
            fname = xs.FILLED_NAME if filled else xs.TEMPLATE_NAME[kind]
        else:
            raise KeyError(name)
        return fname, f.read_bytes()
