# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Field operations for the web UI (phone / tablet / browser): Move, Issue to area, Consume, Return from area, stock
lookup and blind counting. No screen code here — the web server only turns HTTP into these calls, so the web follows
exactly the desktop rules (the stock services check permissions, addresses, the flow and the ledger seal themselves).

Flow (user, 2026-11-18): receiving → main → line-side store → area; issue to area only from the line-side store."""
import hashlib
import json
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import authz, i18n, units
from ..config import USE_REASONS, can
from ..models import FieldOperationReceipt, Movement, Product
from . import catalog, counting, maintenance, stock

OPS = ("transfer", "area_out", "issue", "area_close")
# source location kinds per operation (in priority order); area_out additionally only from the line-side store
SOURCE_KINDS = {"transfer": ("NORMAL",), "area_out": ("NORMAL", "GIRIS"), "issue": ("ALAN", "NORMAL", "GIRIS"),
                "area_close": ("ALAN",)}


class FieldError(Exception):
    pass


# ---------------------------------------------------------------- lookup
def search_products(s: Session, text: str = "", limit: int = 40, operation: str = "") -> list[dict]:
    """Product list with the quantities per warehouse (for the search box)."""
    from .reports import tr_lower
    t = tr_lower(text.strip())
    tot = _wh_totals(s)
    out = []
    if operation and operation not in (*OPS, "receive"):
        raise FieldError("Bilinmeyen işlem")
    for p in catalog.list_products(s):
        if t and t not in tr_lower(f"{p['sku']} {p['brand']} {p['code']} {p['name']} {p['category']}"):
            continue
        q = tot.get(p["id"], {})
        ana, kucuk, area = (q.get(wh, 0) for wh in ("ANA", "KUCUK", "ALAN"))
        if operation and not {
            "receive": True, "transfer": ana + kucuk > 0, "area_out": kucuk > 0,
            "issue": ana + kucuk + area > 0, "area_close": area > 0,
        }[operation]:
            continue
        out.append({"id": p["id"], "sku": p["sku"], "name": p["name"], "brand": p["brand"], "code": p["model"], "model": p["model"],
                    "unit": p["unit"], "ana": ana, "kucuk": kucuk, "area": area})
        if len(out) >= limit:
            break
    return out


def _wh_totals(s: Session) -> dict[int, dict[str, float]]:
    out: dict[int, dict[str, float]] = {}
    for r in stock.stock_rows(s):
        if r["qty"] <= 0 or r["kind"] in ("TRANSIT", "KARANTINA"):
            continue
        k = "ALAN" if r["kind"] == "ALAN" else r["wh"]
        d = out.setdefault(r["product_id"], {})
        d[k] = units.norm(d.get(k, 0) + r["qty"])
    return out


def sources(s: Session, product_id: int, op: str) -> list[dict]:
    """Where the operation may take the product from: [(location, kind, lot, qty)] — only valid places, oldest lot
    first (FIFO) within the priority of SOURCE_KINDS."""
    if op not in OPS:
        raise FieldError("Bilinmeyen işlem")
    kinds = {l["full"]: l["kind"] for l in stock.list_locations(s)}
    order = SOURCE_KINDS[op]
    out = []
    for rank, (addr, batch, qty) in enumerate(stock.fifo_lots(s, product_id)):
        kind = kinds.get(addr)
        if kind not in order:
            continue
        if op == "area_out" and not addr.startswith(stock.AREA_SOURCE_WH + ":"):
            continue                                       # never from the main warehouse to an area
        if qty > 0:
            out.append({"location": addr, "kind": kind, "batch": batch, "qty": units.norm(qty), "fifo": rank})
    out.sort(key=lambda r: order.index(r["kind"]))  # stable: preserves receipt age within each kind
    return out


def targets(s: Session, product_id: int, op: str, src: str = "") -> list[str]:
    """Valid targets: Move → the product's assigned shelves (any shelf if it has none), never the source; Issue to
    area → equipment areas; Return → warehouses (origin first)."""
    if op == "transfer":
        out = []
        whs = ("ANA", "KUCUK") if src.startswith("KUCUK:") else ("KUCUK", "ANA")   # the flow's direction first
        for wh in whs:
            allowed = stock.allowed_targets(s, product_id, wh)
            if allowed is None:                           # no shelf there yet: free shelves only, suggested first
                best = stock.suggest_address(s, product_id, wh)
                allowed = ([best] if best else []) + [a for a in stock.free_shelves(s, wh) if a != best]
            out += [a for a in allowed if a != src]
        return out
    if op == "area_out":
        areas = [l["full"] for l in stock.list_locations(s, kinds={"ALAN"})]
        return sorted(areas, key=lambda a: a != stock.DEFAULT_AREA)
    if op == "area_close":
        origin = stock.area_origin(s, product_id, src) if src else None
        return sorted(["KUCUK", "ANA"], key=lambda w: w != (origin or "KUCUK"))
    return []


def pick_transfer_shelf(s: Session, product_id: int, location: str, batch: str) -> dict:
    """Resolve a shelf row against current stock before populating the transfer form."""
    product = s.get(Product, product_id)
    src = sources(s, product_id, "transfer") if product else []
    if not any(row["location"] == location and row["batch"] == batch for row in src):
        raise FieldError("Bu raf satırındaki stok artık mevcut değil")
    return {"product": _brief(product), "sources": src, "lot": batch, "location": location}


# ---- scan first: which step fits a lot where it is now
STEP_NAMES = {"putaway": "2 · Rafa koy", "transfer": "3 · Küçük depoya gönder", "area_out": "Alana ver",
              "issue": "Kullanıldı", "area_close": "Kullanılmayanı geri getir"}


def lot_fits(op: str, kind: str, wh: str) -> bool:
    """May this operation take a lot from a location of this kind / warehouse (the flow's rules)?"""
    return {"putaway": kind == "GIRIS", "transfer": kind == "NORMAL",
            "area_out": kind == "NORMAL" and wh == stock.AREA_SOURCE_WH, "issue": kind in ("ALAN", "NORMAL", "GIRIS"),
            "area_close": kind == "ALAN"}.get(op, False)


def lot_best(kind: str, wh: str) -> str | None:
    """The next step of the flow for a lot at this place."""
    if kind == "GIRIS":
        return "putaway"
    if kind == "NORMAL":
        return "area_out" if wh == stock.AREA_SOURCE_WH else "transfer"
    if kind == "ALAN":
        return "issue"
    return None


def lot_step(s: Session, code: str, op: str = "") -> dict:
    """A scanned label → {lot, op (the step to open), fits (the current step can use it), where}; op None if it is
    not a lot in stock (product label, supplier barcode, address…)."""
    from .labels import normalize_scan, parse_scan
    text = normalize_scan(code or "")
    try:
        kind, val = parse_scan(text)
    except ValueError:
        return {"op": None}
    lot = val if kind == "lot" else val.get("batch") if kind == "item" else None
    found = stock.find_lot(s, lot) if lot else None
    if not found:
        return {"op": None}
    loc = stock.get_location(s, found["location"])
    wh = found["location"].split(":")[0]
    return {"lot": lot, "op": lot_best(loc.kind, wh), "fits": lot_fits(op, loc.kind, wh), "where": found["location"]}


def scan(s: Session, code: str, op: str) -> dict:
    """A scanned / typed label for an operation → product + the valid sources (the scanned lot first)."""
    from .labels import normalize_scan, parse_scan
    text = normalize_scan(code or "")
    if not text:
        raise FieldError("Etiket boş")
    try:
        kind, val = parse_scan(text)
    except ValueError:
        kind, val = None, None
    p, lot = None, None
    if kind == "lot" or (kind == "item" and val.get("batch")):
        lot = val if kind == "lot" else val["batch"]
        found = stock.find_lot(s, lot)
        if found is None:
            p = catalog.by_barcode(s, text) if kind == "lot" else None
            if p is None:
                raise FieldError(f"{lot} partisi stokta yok (tükenmiş veya çıkmış)")
            lot = None
        else:
            p = s.get(Product, found["product_id"])
    elif kind == "item":
        p = catalog.by_code(s, val["sku"])
    elif kind == "product":
        p = s.scalar(select(Product).where(Product.brand == (_pl.find(s, _pl.BRAND, val[0]) or val[0]), Product.code == val[1]))
    elif kind == "location":
        raise FieldError("Bu bir raf etiketi; parçanın etiketini okutun")
    if p is None:
        p = catalog.by_ifs(s, text) or catalog.by_barcode(s, text) or catalog.resolve_product(s, text)
    if p is None:
        raise FieldError("Ürün bulunamadı")
    src = sources(s, p.id, op) if op in OPS else []
    if lot:
        mine = [r for r in src if r["batch"] == stock.norm_batch(lot)]
        if op in OPS and not mine:
            where = stock.find_lot(s, lot)["location"]
            raise FieldError(_not_here(op, p.sku, where))
        src = mine + [r for r in src if r not in mine]
    elif op in OPS and not src:
        raise FieldError(_not_here(op, p.sku, ""))
    return {"product": _brief(p), "sources": src, "lot": stock.norm_batch(lot) if lot else "",
            "label_qty": val.get("qty") if kind == "item" else None}


def _not_here(op: str, sku: str, where: str) -> str:
    at = f" (şu an {where})" if where else ""
    return {"transfer": f"{sku} rafta değil{at} — taşıma raftan yapılır",
            "area_out": f"{sku} küçük depoda değil{at} — alana yalnızca küçük depodan verilir; önce Taşı ile gönderin",
            "issue": f"{sku} alanda da depoda da yok{at}",
            "area_close": f"{sku} ekipman alanında değil{at}"}[op]


def _brief(p: Product) -> dict:
    from .maintenance import photo_path
    return {"id": p.id, "sku": p.sku or "", "ifs": p.ifs or "", "name": p.title, "brand": p.brand, "code": p.code, "unit": p.unit,
            "photo": bool(photo_path(p)), "whole": units.is_count_unit(p.unit), "ifs_warning": i18n.t(catalog.ifs_warning(p))}


def options(s: Session) -> dict:
    """Machines and reasons for Consume."""
    return {"machines": maintenance.machine_names(s), "reasons": list(USE_REASONS)}


# ---------------------------------------------------------------- operations
def execute_once(s: Session, user: dict, request_id: str | None, **operation) -> dict:
    authz.require("operate", stock.StockError)
    return record_once(s, user, request_id, operation, lambda: execute(s, user, **operation))


def record_once(s: Session, user: dict, request_id: str | None, payload: dict, run) -> dict:
    """Record a web stock operation and its response in the same write transaction."""
    if request_id is None:  # Older web clients did not send a request ID.
        return run()
    try:
        token = uuid.UUID(str(request_id)).hex
    except ValueError as e:
        raise FieldError("Geçersiz işlem kimliği") from e
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    receipt = s.get(FieldOperationReceipt, (user["id"], token))
    if receipt:
        if digest != receipt.payload_hash:
            raise FieldError("Bu işlem kimliği farklı bir kayıt için kullanılmış")
        return json.loads(receipt.result_json)
    result = run()
    s.add(FieldOperationReceipt(user_id=user["id"], request_id=token, payload_hash=digest,
                                result_json=json.dumps(result, ensure_ascii=False)))
    return result


def execute(s: Session, user: dict, op: str, product_id: int, qty: float, src: str, dst: str = "",
            batch: str = "", machine: str = "", reason: str = "") -> dict:
    """Writes one field operation in the caller's transaction (an error rolls everything back). Returns
    {'movement_id', 'text'}. The stock services check the permission (authz), the flow and the addresses."""
    if op not in OPS:
        raise FieldError("Bilinmeyen işlem")
    qty = units.norm(float(qty))
    if qty <= 0:
        raise FieldError("Miktar 0'dan büyük olmalı")
    p = s.get(Product, product_id)
    if p is None:
        raise FieldError("Ürün bulunamadı")
    if units.is_count_unit(p.unit) and not units.is_whole(qty):
        raise FieldError(f"{p.sku} '{p.unit}' ile sayılıyor; tam sayı girin")
    valid = {(r["location"], r["batch"]) for r in sources(s, product_id, op)}
    if not any(loc == src and (not batch or b == stock.norm_batch(batch)) for loc, b in valid):
        raise FieldError(_not_here(op, p.sku, src))
    op_id = uuid.uuid4().hex
    kw = dict(user=user["username"], batch=stock.norm_batch(batch) or None, op_id=op_id,
              receiver=user.get("full_name") or user["username"])
    src_kind = next((r["kind"] for r in sources(s, product_id, op) if r["location"] == src), "")
    u = p.unit
    if op == "transfer":
        if not dst:
            raise FieldError("Hedef rafı seçin")
        stock.relocate(s, product_id, qty, src, dst, warehouse_fifo=True, **kw)
        text = f"{units.fmt(qty)} {u} {p.sku}: {src} → {dst}"
    elif op == "area_out":
        stock.to_area(s, product_id, qty, src, dst or stock.DEFAULT_AREA, **kw)
        from . import reservations
        reservations.fulfill(s, product_id, qty, "")
        text = f"{units.fmt(qty)} {u} {p.sku} → {dst or stock.DEFAULT_AREA}"
    elif op == "issue":
        names = {n.casefold(): n for n in maintenance.machine_names(s)}
        name = names.get(" ".join((machine or "").split()).casefold())
        if not name:
            raise FieldError("Makineyi listeden seçin")
        kw.update(ref=name, note=reason if reason in USE_REASONS else "")
        if src_kind == "ALAN":
            stock.area_take(s, product_id, src, qty, consume=True, **kw)
        else:
            stock.issue(s, product_id, qty, src, **kw)
            from . import reservations
            reservations.fulfill(s, product_id, qty, "")
        maintenance.learn_part(s, name, product_id)
        text = f"{units.fmt(qty)} {u} {p.sku} tüketildi · {name}"
    else:
        wh = dst if dst in ("ANA", "KUCUK") else "KUCUK"
        stock.area_take(s, product_id, src, qty, consume=False, return_wh=wh, **kw)
        text = f"{units.fmt(qty)} {u} {p.sku} → {stock.receiving_address(wh)} (iade)"
    mid = s.scalar(select(func.min(Movement.id)).where(Movement.op_id == op_id))
    return {"movement_id": mid, "text": text, "new_lots": stock.new_lots_of_op(s, op_id)}


def undo(s: Session, user: dict, movement_id: int) -> str:
    """Quick undo of the user's own operation (an engineer / admin may undo anyone's)."""
    stock.cancel_operation(s, movement_id, user["username"], any_user=can(user["role"], "cancel_any"),
                           note=stock.QUICK_UNDO)
    return "Geri alındı"


# ---------------------------------------------------------------- blind count
def counts(s: Session) -> list[dict]:
    return [{k: v for k, v in c.items() if k != "ts"} | {"ts": c["ts"].isoformat(timespec="minutes")}
            for c in counting.open_list(s)]


def count_rows(s: Session, count_id: int) -> list[dict]:
    """Rows of a count WITHOUT the system quantity (blind count)."""
    return [{"pid": r["pid"], "batch": r["batch"], "sku": r["sku"], "ifs": r["ifs"], "name": r["name"], "unit": r["unit"],
             "whole": units.is_count_unit(r["unit"])} for r in counting.rows_to_count(s, count_id)]


def submit_count(s: Session, user: dict, count_id: int, lines: list[dict]) -> dict:
    out = [(int(ln["pid"]), ln.get("batch", ""), float(ln["counted"])) for ln in lines]
    return counting.submit(s, count_id, out, user["username"])


def submit_count_once(s: Session, user: dict, count_id: int, lines: list[dict], request_id: str | None) -> dict:
    authz.require("count", counting.CountError)
    return record_once(s, user, request_id, {"action": "count", "id": count_id, "lines": lines},
                       lambda: submit_count(s, user, count_id, lines))


from . import picklists as _pl  # noqa: E402  (brand spelling of old P|brand|code labels)
