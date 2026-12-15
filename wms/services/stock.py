# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Stock services. Every change is a Movement record; stock = receipts − issues.

Stock is kept per location + product + lot. Lot "" = unlotted (old records, unlotted receipt).
On the issue side, if no lot is given the oldest lot is deducted first (FIFO); one operation may be split over several
lots. All movements of the same operation carry the same `op_id` and are cancelled together.
"""
import math
import re
import unicodedata
import uuid
import weakref
from collections import defaultdict
from datetime import date, datetime
from sqlalchemy import Integer, cast, func, or_, select
from sqlalchemy.orm import Session

from .. import log as applog, units
from ..config import LOAD_REF, MOVEMENT_LABELS
from ..db import SMALL_STOCK
from ..errors import DomainError

_log = applog.get("stok")
from ..models import (Category, Location, Movement, Product, ProductLocation, StockBalance, StockCount, StockRule, Warehouse)
from .. import authz

CORRECTION_REF = "STOK-DUZELTME"
NOT_AVAILABLE = {"TRANSIT", "KARANTINA", "ALAN"}   # does not count as available stock
AREA_WAREHOUSE = "EKIPMAN"                        # every location in this warehouse is an equipment area (type ALAN)
DEFAULT_AREA = "EKIPMAN:ALAN"
AREA_SOURCE_WH = "KUCUK"                          # flow: receiving → main → line-side store → area (user, 2026-11-18)
TRANSFER_TRANSIT = "YOLDA:TRANSIT"                # main → line-side store shipment
RETURN_TRANSIT = "YOLDA:IADE"                     # line-side → main warehouse return


SMALL_RELOCATION = "KUCUK_DEPO_BIRLESTIRME"


def consolidate_small_warehouse(s: Session):
    """Post transfers for existing lots and retain old locations for movement history."""
    from .counting import cancel

    wh_code, code = SMALL_STOCK.split(":")
    wh_id = s.scalar(select(Warehouse.id).where(Warehouse.code == wh_code))
    target = s.scalar(select(Location).where(Location.warehouse_id == wh_id, Location.code == code))
    if target is None:
        target = Location(warehouse_id=wh_id, code=code)
        s.add(target)
    target.active, target.kind = True, "NORMAL"
    s.flush()
    small_ids = select(Location.id).where(Location.warehouse_id == target.warehouse_id)
    old_ids = small_ids.where(Location.id != target.id)
    for count_id in s.scalars(select(StockCount.id).where(
            StockCount.location_id.in_(small_ids), StockCount.status.in_(("OPEN", "COUNTED")))).all():
        cancel(s, count_id, "SYSTEM", "Küçük depo ortak stok alanına geçti")
    balances = s.execute(select(StockBalance.location_id, StockBalance.product_id, StockBalance.batch, StockBalance.qty)
                         .where(StockBalance.location_id.in_(old_ids), StockBalance.qty > 0)
                         .order_by(StockBalance.location_id, StockBalance.product_id, StockBalance.batch)).all()
    for lid, pid, batch, qty in balances:
        movement = Movement(type="PUTAWAY", product_id=pid, qty=qty, batch=batch,
                            from_loc_id=lid, to_loc_id=target.id, ref=SMALL_RELOCATION, user="SYSTEM",
                            note="Küçük depo ortak stok alanına taşındı")
        s.add(movement)
        _record(s, movement)
    s.execute(ProductLocation.__table__.delete().where(ProductLocation.location_id.in_(small_ids)))
    s.execute(Location.__table__.update().where(Location.id.in_(old_ids)).values(active=False))
    _invalidate(s)


def _kind_for(wh_code: str, kind: str = "NORMAL") -> str:
    return "ALAN" if wh_code == AREA_WAREHOUSE else kind


def norm_batch(batch: str | None) -> str:
    return (batch or "").strip().upper()


# Lot code format (no dashes): YYMMDDHHMM + the day's sequence number (4 digits) = 14 digits, e.g. 26111012320001
# (2026-11-10 12:32, the day's 1st record). Sub-lot: its number appended to the code (2611101232000101, …01 → …0102).
# The old format (261110-1232-01, sub-lot -1) is still read / traced.
# A part of a lot adds its number to the code: 01 … 99, after that "00" and six digits (00000100 … 00999999). "00" is
# never a number itself, so the code can always be split again and every code printed so far keeps its meaning.
PART = r"(?:00\d{6}|(?!00)\d{2})"
MAX_SHORT, MAX_PARTS, MAX_LOTS_A_DAY = 99, 999_999, 9999
NEW_LOT = re.compile(rf"^\d{{14}}{PART}*$")
OLD_LOT = re.compile(r"^\d{6}-\d{4}-\d{2}(-\d+)*$")


def _valid_stamp(code: str) -> bool:
    """In the new format, are the first 10 digits a valid date-time (so it is not confused with a supplier's 14-digit barcode)."""
    try:
        datetime.strptime(code[:10], "%y%m%d%H%M")
        return True
    except ValueError:
        return False


def is_lot_code(code: str) -> bool:
    """Is it a lot code assigned by the system (new or old format)."""
    c = (code or "").strip().upper()
    return bool(OLD_LOT.match(c) or (NEW_LOT.match(c) and _valid_stamp(c)))


def parent_batch(b: str) -> str | None:
    """The parent of a sub-lot (None for a root lot)."""
    if NEW_LOT.match(b or ""):
        parts = re.findall(PART, b[14:])
        return b[:-len(parts[-1])] if parts else None
    return b.rsplit("-", 1)[0] if b and "-" in b else None


def root_batch(b: str) -> str:
    """Root lot code (sub-lots take the root's expiry and age)."""
    if not b:
        return ""
    if NEW_LOT.match(b):
        return b[:14]
    return "-".join(b.split("-")[:3])


def lot_order(b: str) -> tuple:
    """Sorting key of a lot code: parts by their number (…99 before …00000100), not by their letters."""
    if NEW_LOT.match(b or ""):
        return b[:14], tuple(int(x) for x in re.findall(PART, b[14:]))
    return b or "", ()


def next_batch(s: Session, day: datetime | None = None) -> str:
    """System lot code (cannot be given / changed by the user): YYMMDDHHMM + the day's sequence number (0001, 0002…).
    The last 4 digits show how many packages (lots) have been issued that day; since it is computed under the write
    lock, two computers cannot get the same code."""
    now = day or datetime.now()
    d = f"{now:%y%m%d}"
    nums = [int(b[10:14]) for b in _codes_after(s, d, 14) if b.isdigit()]
    n = max(nums) + 1 if nums else 1
    if n > MAX_LOTS_A_DAY:
        raise StockError(f"Bugün verilebilecek parti kodu sayısı doldu ({MAX_LOTS_A_DAY}). Yarın devam edin")
    return f"{now:%y%m%d%H%M}{n:04d}"


def _codes_after(s: Session, prefix: str, *lengths: int) -> list[str]:
    """Lot codes of these lengths that start with prefix (digits, "-"). A range, not LIKE: SQLite cannot use the index
    for LIKE and would read the whole ledger at every save."""
    end = prefix[:-1] + chr(ord(prefix[-1]) + 1)
    q = select(Movement.batch).where(Movement.batch >= prefix, Movement.batch < end)
    if lengths:
        q = q.where(func.length(Movement.batch).in_(lengths))
    return list(s.scalars(q.distinct()))


def child_batch(s: Session, parent: str) -> str:
    """Sub-lot code given when part of a lot goes to another location: in the new format its number (PART) is appended, in
    the old format LOT-1, LOT-2… (a lot code is in only one location at a time; the root stays traceable)."""
    if NEW_LOT.match(parent):
        size = len(parent)
        nums = [int(b[size:]) for b in _codes_after(s, parent, size + 2, size + 8) if re.fullmatch(PART, b[size:])]
        n = max(nums) + 1 if nums else 1
        if n > MAX_PARTS:
            raise StockError(f"{parent} partisi en çok {MAX_PARTS} kez bölünebilir")
        return f"{parent}{n:02d}" if n <= MAX_SHORT else f"{parent}00{n:06d}"
    pat = re.compile(rf"^{re.escape(parent)}-(\d+)$")
    nums = [int(m.group(1)) for b in _codes_after(s, f"{parent}-")
            if (m := pat.match(b or ""))]
    return f"{parent}-{(max(nums) + 1 if nums else 1)}"


def lot_locations(s: Session, product_id: int, batch: str) -> dict[int, float]:
    """Locations currently holding the lot {location_id: qty} (by rule at most one)."""
    s.flush()
    q = select(StockBalance.location_id, StockBalance.qty).where(
        StockBalance.product_id == product_id, StockBalance.batch == batch, StockBalance.qty > 0)
    return {l: units.norm(v) for l, v in s.execute(q)}


def batch_label(batch: str) -> str:
    return batch or "partisiz"


class StockError(DomainError):
    pass


class InsufficientStock(StockError):
    pass


# ---------------- locations ----------------
def receiving_address(warehouse: str) -> str:
    warehouse = warehouse.upper()
    return SMALL_STOCK if warehouse == "KUCUK" else f"{warehouse}:GIRIS"


def get_location(s: Session, full_code: str) -> Location:
    try:
        wh_code, loc_code = full_code.strip().upper().split(":", 1)
    except ValueError:
        raise StockError(f"Adres 'DEPO:ADRES' biçiminde olmalı (örn. ANA:A1-1): {full_code}")
    if (wh_code, loc_code) == ("KUCUK", "GIRIS"):
        loc_code = "STOK"  # compatibility for callers selecting the receiving area
    loc = s.scalar(select(Location).join(Warehouse).where(Warehouse.code == wh_code, Location.code == loc_code))
    if not loc:
        raise StockError(f"Adres bulunamadı: {full_code}")
    if not loc.active:
        raise StockError(f"{loc.full_code} adresi kullanımdan kaldırılmış")
    return loc


@authz.needs("catalog", StockError)
def add_location(s: Session, full_code: str, kind: str = "NORMAL") -> Location:
    wh_code, _, loc_code = full_code.strip().upper().partition(":")
    if f"{wh_code}:{loc_code}" == SMALL_STOCK:
        return get_location(s, SMALL_STOCK)
    if wh_code == "KUCUK":
        raise StockError("Küçük depo ortak stok alanı kullanır. Raflar ana depoda tanımlanır.")
    wh = s.scalar(select(Warehouse).where(Warehouse.code == wh_code))
    if not wh or not loc_code:
        raise StockError(f"Geçersiz adres: {full_code}")
    loc = s.scalar(select(Location).where(Location.warehouse_id == wh.id, Location.code == loc_code))
    if loc:
        if not loc.active:                           # the same shelf is used again, with its history
            loc.active = True
            s.flush()
        return loc
    loc = Location(warehouse_id=wh.id, code=loc_code, kind=_kind_for(wh.code, kind))
    s.add(loc)
    s.flush()
    return loc


@authz.needs("catalog", StockError)
def generate_locations(s: Session, wh_code: str, rows: list[str], bays: int, levels: int) -> int:
    """rows=['A','B'], bays=6, levels=3 → A1-1 … B6-3. Returns the number of new locations created."""
    wh = s.scalar(select(Warehouse).where(Warehouse.code == wh_code.strip().upper()))
    if wh is None or wh.code not in ("ANA", AREA_WAREHOUSE):
        raise StockError("Raflar ana depoda tanımlanır.")
    known = {x.code: x for x in s.scalars(select(Location).where(Location.warehouse_id == wh.id))}
    existing = {code for code, x in known.items() if x.active}
    kind = _kind_for(wh.code)
    created = 0
    for r in rows:
        for b in range(1, bays + 1):
            for lv in range(1, levels + 1):
                code = f"{r.strip().upper()}{b}-{lv}"
                if code in existing:
                    continue
                existing.add(code)
                if code in known:                    # out of use → used again
                    known[code].active = True
                else:
                    s.add(Location(warehouse_id=wh.id, code=code, kind=kind))
                created += 1
    s.flush()
    return created


def list_locations(s: Session, wh_code: str | None = None, kinds: set[str] | None = None) -> list[dict]:
    q = select(Location).join(Warehouse).where(Location.active.is_(True)).order_by(Warehouse.code, Location.code)
    if wh_code:
        q = q.where(Warehouse.code == wh_code.upper())
    out = []
    for loc in s.scalars(q):
        if kinds and loc.kind not in kinds:
            continue
        out.append({"id": loc.id, "full": loc.full_code, "wh": loc.warehouse.code, "code": loc.code, "kind": loc.kind})
    return sorted(out, key=lambda d: (d["wh"], _natural(d["code"])))


# ---------------- changing and deleting a shelf ----------------
SHELF_CODE = re.compile(r"[A-Z0-9]+(?:-[A-Z0-9]+)*")


def _shelf(s: Session, full_code: str) -> Location:
    loc = get_location(s, full_code)
    if loc.kind != "NORMAL" or loc.warehouse.code != "ANA":
        raise StockError(f"{loc.full_code} sistem adresidir; değiştirilemez ve silinemez")
    return loc


def location_usage(s: Session, full_code: str) -> dict:
    """What depends on the shelf: stock rows, products assigned to it, open counts, history."""
    from ..models import StockCount
    loc = get_location(s, full_code)
    held = {pid: q for (lid, pid), q in totals(s).items() if lid == loc.id and q > 0}
    prods = s.scalars(select(Product).join(ProductLocation, ProductLocation.product_id == Product.id)
                      .where(ProductLocation.location_id == loc.id).order_by(Product.sku))
    counts = list(s.scalars(select(StockCount.status).where(StockCount.location_id == loc.id)))
    moved = s.scalar(select(Movement.id).where((Movement.from_loc_id == loc.id) | (Movement.to_loc_id == loc.id)).limit(1))
    return {"full": loc.full_code, "kind": loc.kind, "stock": len(held),
            "products": [{"id": p.id, "sku": p.sku or "", "name": p.title, "qty": units.norm(held.get(p.id, 0)),
                          "unit": p.unit} for p in prods],
            "open_counts": sum(c in ("OPEN", "COUNTED") for c in counts), "history": bool(moved or counts)}


@authz.needs("catalog", StockError)
def rename_location(s: Session, full_code: str, new_code: str, user: str = "") -> str:
    """Gives the shelf another code (in the same warehouse). The shelf stays the same record: its stock, products,
    counts and movements stay with it. Its printed label must be renewed."""
    loc = _shelf(s, full_code)
    code = "".join((new_code or "").split()).upper()
    if ":" in code:
        wh, code = code.split(":", 1)
        if wh != loc.warehouse.code:
            raise StockError("Raf başka depoya alınamaz; stoğu taşıyıp yeni raf ekleyin")
    if not SHELF_CODE.fullmatch(code) or len(code) > 30:
        raise StockError("Raf kodu yalnız harf, rakam ve tireden oluşabilir (ör. A3-2)")
    old = loc.full_code
    if code == loc.code:
        return old
    if s.scalar(select(Location.id).where(Location.warehouse_id == loc.warehouse_id, Location.code == code)):
        raise StockError(f"{loc.warehouse.code}:{code} adresi zaten kayıtlı")
    from ..models import StockCount
    if s.scalar(select(StockCount.id).where(StockCount.location_id == loc.id, StockCount.status.in_(("OPEN", "COUNTED"))).limit(1)):
        raise StockError(f"{old} adresinin açık sayımı var; önce sayımı bitirin veya iptal edin")
    loc.code = code
    s.flush()
    _invalidate(s)
    _log.info("LOCATION RENAMED | %s → %s | user=%s", old, loc.full_code, user or "-")
    return loc.full_code


@authz.needs("catalog", StockError)
def delete_location(s: Session, full_code: str, user: str = "") -> str:
    """An empty shelf without assigned products or open counts. 'deleted' if it was never used, otherwise 'inactive':
    the ledger and the counts still point to it."""
    loc = _shelf(s, full_code)
    use = location_usage(s, loc.full_code)
    if use["stock"]:
        raise StockError(f"{loc.full_code} adresinde stok var ({use['stock']} ürün). Önce stoğu başka rafa taşıyın")
    if use["open_counts"]:
        raise StockError(f"{loc.full_code} adresinin açık sayımı var; önce sayımı bitirin veya iptal edin")
    if use["products"]:
        raise StockError(f"{loc.full_code} adresi {len(use['products'])} ürüne tanımlı. Önce ürünleri bu raftan kaldırın")
    full = loc.full_code
    if use["history"] or s.scalar(select(StockBalance.location_id).where(StockBalance.location_id == loc.id).limit(1)):
        loc.active, done = False, "inactive"
    else:
        s.delete(loc)
        done = "deleted"
    s.flush()
    _invalidate(s)
    _log.info("LOCATION %s | %s | user=%s", done.upper(), full, user or "-")
    return done


@authz.needs("catalog", StockError)
def assign_product(s: Session, full_code: str, product_id: int, on: bool, user: str = "") -> list[str]:
    """Adds the shelf to the product's assigned shelves or takes it out (not while its stock is there)."""
    loc = _shelf(s, full_code)
    if s.get(Product, product_id) is None:
        raise StockError("Ürün bulunamadı")
    addrs = [a for a in product_addresses(s, product_id) if a != loc.full_code]
    return set_product_addresses(s, product_id, addrs + [loc.full_code] if on else addrs, user=user)


def _natural(text: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", text)]


# ---------------- stock calculation ----------------
# Per-session stock ledger cache. Since `move()` is the only way to change the ledger it is
# cleared on write; a new session (new Session) starts empty anyway.
_LOTS: "weakref.WeakKeyDictionary[Session, dict[tuple[int, int, str], float]]" = weakref.WeakKeyDictionary()


def _invalidate(s: Session):
    for cache in (_LOTS, _TOT, _AGG):
        cache.pop(s, None)


def _ledger_lots(s: Session) -> dict[tuple[int, int, str], float]:
    """Balance computed from the movement ledger (for verification / rebuilding; slow, scans the whole ledger)."""
    res: dict[tuple[int, int, str], float] = defaultdict(float)
    for col, sign in ((Movement.to_loc_id, 1), (Movement.from_loc_id, -1)):
        q = (select(col, Movement.product_id, Movement.batch, func.sum(Movement.qty)).where(col.is_not(None))
             .group_by(col, Movement.product_id, Movement.batch))
        for loc_id, prod_id, batch, qty in s.execute(q):
            res[(loc_id, prod_id, batch or "")] += sign * qty
    return {k: units.norm(v) for k, v in res.items() if units.norm(v) != 0}


def rebuild_balances(s: Session) -> int:
    """Rebuilds the balance table from the movement ledger from scratch. Returns the number of rows built.

    The table mirrors the ledger: a history left over from old versions may have negative balances per lot. So the
    negative-stock guard is suspended only for the duration of this operation (in the same database transaction) and
    this is logged."""
    from ..models import Setting
    s.query(StockBalance).delete()
    rows = _ledger_lots(s)
    neg = sum(1 for q in rows.values() if q < 0)
    if neg:
        _log.warning("REBUILD FROM LEDGER | negative balance in %s rows (old records)", neg)
    # The table mirrors the ledger: negative balances / a lot in two locations in old records are reflected as they are. Guards
    # are suspended only inside this transaction (opened and closed in the same transaction; the key never exists in live operations).
    s.merge(Setting(key=GUARD_BYPASS, value="1"))
    s.flush()
    s.add_all(StockBalance(location_id=l, product_id=p, batch=b, qty=q) for (l, p, b), q in rows.items())
    s.flush()
    s.query(Setting).filter(Setting.key == GUARD_BYPASS).delete()
    s.flush()
    _invalidate(s)
    return len(rows)


GUARD_BYPASS = "_guard_rebuild"          # the db.GUARDS negative-balance trigger does not fire while this key exists


def verify_balances(s: Session) -> list[dict]:
    """Compares the ledger with the balance table; returns the differences (empty list = consistent)."""
    ledger = _ledger_lots(s)
    table = {(b.location_id, b.product_id, b.batch): units.norm(b.qty) for b in s.scalars(select(StockBalance))
             if units.norm(b.qty) != 0}
    return [{"key": k, "ledger": ledger.get(k, 0), "table": table.get(k, 0)}
            for k in set(ledger) | set(table) if ledger.get(k, 0) != table.get(k, 0)]


def _bump(s: Session, location_id: int | None, product_id: int, batch: str, delta: float):
    if location_id is None:
        return
    row = s.get(StockBalance, (location_id, product_id, batch))
    if row is None:
        s.add(StockBalance(location_id=location_id, product_id=product_id, batch=batch, qty=units.norm(delta)))
    else:
        row.qty = units.norm(row.qty + delta)
        if row.qty == 0:
            s.delete(row)


def _record(s: Session, m: Movement):
    """Applies a movement to the balance table (used by move and by migrations that write directly)."""
    _bump(s, m.from_loc_id, m.product_id, m.batch or "", -m.qty)
    s.flush()
    _bump(s, m.to_loc_id, m.product_id, m.batch or "", m.qty)
    s.flush()


def lots(s: Session, product_id: int | None = None) -> dict[tuple[int, int, str], float]:
    """{(location_id, product_id, lot): qty} — only those greater than 0 (from the balance table)."""
    cols = select(StockBalance.location_id, StockBalance.product_id, StockBalance.batch, StockBalance.qty) \
        .where(StockBalance.qty > 0)          # plain columns: ~10× faster than building ORM objects
    if product_id:
        return {(l, p, b): units.norm(q) for l, p, b, q in s.execute(cols.where(StockBalance.product_id == product_id))}
    cached = _LOTS.get(s)
    if cached is None:
        s.flush()
        cached = {(l, p, b): units.norm(q) for l, p, b, q in s.execute(cols)}
        _LOTS[s] = cached
    return dict(cached)


_TOT: "weakref.WeakKeyDictionary[Session, dict]" = weakref.WeakKeyDictionary()
_AGG: "weakref.WeakKeyDictionary[Session, dict]" = weakref.WeakKeyDictionary()


def totals(s: Session, product_id: int | None = None) -> dict[tuple[int, int], float]:
    """{(location_id, product_id): qty} — lots summed up (the aggregation is done in the database)."""
    q = (select(StockBalance.location_id, StockBalance.product_id, func.sum(StockBalance.qty))
         .group_by(StockBalance.location_id, StockBalance.product_id))
    if product_id:
        s.flush()
        return {(l, p): units.norm(v) for l, p, v in s.execute(q.where(StockBalance.product_id == product_id))
                if units.norm(v) > 0}
    cached = _TOT.get(s)
    if cached is None:
        s.flush()
        cached = {(l, p): units.norm(v) for l, p, v in s.execute(q) if units.norm(v) > 0}
        _TOT[s] = cached
    return dict(cached)


def _agg(s: Session) -> dict[tuple[int, int, str], float]:
    """{(product_id, warehouse_id, location type): qty} — product × warehouse × type summary; feeds the dashboard and the
    Products page (a few thousand rows, independent of the ledger size)."""
    cached = _AGG.get(s)
    if cached is None:
        s.flush()
        q = (select(StockBalance.product_id, Location.warehouse_id, Location.kind, func.sum(StockBalance.qty))
             .join(Location, Location.id == StockBalance.location_id)
             .group_by(StockBalance.product_id, Location.warehouse_id, Location.kind))
        cached = {(p, w, k): units.norm(v) for p, w, k, v in s.execute(q) if units.norm(v) > 0}
        _AGG[s] = cached
    return cached


def balance(s: Session, product_id: int, location_id: int, batch: str | None = None) -> float:
    """Quantity in the location. batch=None: all lots; batch="": unlotted only."""
    conds = [StockBalance.product_id == product_id, StockBalance.location_id == location_id]
    if batch is not None:
        conds.append(StockBalance.batch == norm_batch(batch))
    s.flush()
    return units.norm(s.scalar(select(func.coalesce(func.sum(StockBalance.qty), 0)).where(*conds)))


def _batch_age(s: Session, product_id: int, batches) -> dict[str, datetime]:
    """First movement of each requested lot and its ancestors for FIFO ordering."""
    keys = set(batches)
    for batch in tuple(keys):
        while (batch := parent_batch(batch)) and batch not in keys:
            keys.add(batch)
    ordered = sorted(keys)
    q = (select(Movement.batch, func.min(Movement.ts)).where(Movement.product_id == product_id)
         .group_by(Movement.batch))
    return {batch: ts for start in range(0, len(ordered), 500)
            for batch, ts in s.execute(q.where(Movement.batch.in_(ordered[start:start + 500])))}


def _fifo_key(age: dict[str, datetime]):
    # unlotted stock (old records) first, then by first receipt date (a sub-lot takes the root lot's age),
    # then by lot code if equal
    def first(b: str) -> datetime:
        t = age.get(b) or datetime.max
        while (parent := parent_batch(b)) and parent in age:
            b, t = parent, min(t, age[parent] or datetime.max)
        return t
    return lambda b: (b != "", first(b), lot_order(b))


def batches_at(s: Session, product_id: int, location_id: int) -> list[tuple[str, float]]:
    """Lots in the location in FIFO order: [(lot, qty)]."""
    here = list(s.execute(select(StockBalance.batch, StockBalance.qty).where(
        StockBalance.location_id == location_id, StockBalance.product_id == product_id, StockBalance.qty > 0)))
    key = _fifo_key(_batch_age(s, product_id, (batch for batch, _ in here)))
    return sorted(((batch, units.norm(qty)) for batch, qty in here), key=lambda row: key(row[0]))


def fifo_lots(s: Session, product_id: int) -> list[tuple[str, str, float]]:
    """(address, lot, balance), oldest receipt first across all locations."""
    query = (select(Warehouse.code, Location.code, StockBalance.batch, StockBalance.qty)
             .join(Location, Location.id == StockBalance.location_id).join(Location.warehouse)
             .where(StockBalance.product_id == product_id, StockBalance.qty > 0))
    s.flush()
    rows = [(f"{warehouse}:{location}", batch, units.norm(qty))
            for warehouse, location, batch, qty in s.execute(query)]
    key = _fifo_key(_batch_age(s, product_id, (batch for _, batch, _ in rows)))
    return sorted(rows, key=lambda row: (key(row[1]), row[0]))


def lots_by_location(s: Session, product_id: int) -> dict[str, list[tuple[str, float]]]:
    """{'ANA:A1-1': [(lot, qty), …]} — in FIFO order for each location."""
    out: dict[str, list] = defaultdict(list)
    for addr, batch, qty in fifo_lots(s, product_id):
        out[addr].append((batch, qty))
    return dict(out)


def _rows(s: Session, items, by_batch: bool, wh_code: str | None) -> list[dict]:
    items = list(items)
    if not items:
        return []

    def by_id(query, column, ids):
        keys = sorted(ids)
        return {row.id: row for start in range(0, len(keys), 900)
                for row in s.execute(query.where(column.in_(keys[start:start + 900])))}

    locations = select(Location.id, Location.code, Location.kind, Warehouse.code.label("warehouse")).join(Location.warehouse)
    if wh_code:
        locations = locations.where(Warehouse.code == wh_code.upper())
    locs = by_id(locations, Location.id, {key[0] for key, _ in items})
    products = (select(Product.id, Product.sku, Product.ifs, Product.brand, Product.code, Product.name, Product.unit,
                       Category.name.label("category")).outerjoin(Product.category))
    prods = by_id(products, Product.id, {key[1] for key, _ in items if key[0] in locs})
    rows = []
    for key, qty in items:
        loc_id, prod_id = key[0], key[1]
        if loc_id not in locs:
            continue
        loc, p = locs[loc_id], prods[prod_id]
        r = {"location_id": loc_id, "location": f"{loc.warehouse}:{loc.code}", "wh": loc.warehouse, "kind": loc.kind,
             "product_id": p.id, "sku": p.sku or "", "ifs": p.ifs or "", "code": p.code, "brand": p.brand, "name": p.name or p.code,
             "category": p.category or "", "unit": p.unit, "qty": qty}
        if by_batch:
            r["batch"] = key[2]
        rows.append(r)
    return sorted(rows, key=lambda r: (r["location"], r["sku"], r.get("batch", "")))


def stock_rows(s: Session, product_id: int | None = None, wh_code: str | None = None,
               by_batch: bool = False) -> list[dict]:
    """Stock rows per location; with by_batch=True every lot is a separate row (with a 'batch' field)."""
    items = lots(s, product_id).items() if by_batch else totals(s, product_id).items()
    return _rows(s, items, by_batch, wh_code)


def search_stock(s: Session, text: str = "", wh_code: str = "", limit: int | None = 1500, *,
                 exclude_kinds: tuple[str, ...] = ()) -> tuple[list[dict], int, float]:
    """Stock page: rows per lot; filtering is done in the database, at most `limit` rows are returned.
    (rows, total matching rows, total quantity)"""
    from .reports import tr_lower
    q = select(StockBalance.location_id, StockBalance.product_id, StockBalance.batch, StockBalance.qty) \
        .where(StockBalance.qty > 0)
    if wh_code or exclude_kinds:
        q = q.join(Location, Location.id == StockBalance.location_id)
    if wh_code:
        q = q.join(Warehouse).where(Warehouse.code == wh_code.upper())
    if exclude_kinds:
        q = q.where(Location.kind.not_in(exclude_kinds))
    t = tr_lower(text.strip())
    if t:
        products = select(Product.id, Product.sku, Product.ifs, Product.code, Product.name, Product.brand, Category.name) \
            .outerjoin(Product.category)
        pids = [pid for pid, sku, ifs, code, name, brand, category in s.execute(products)
                if t in tr_lower(f"{sku or ''} {ifs or ''} {code} {name} {brand} {category or ''}")]
        locations = select(Location.id, Warehouse.code, Location.code).join(Location.warehouse)
        lids = [lid for lid, wh, code in s.execute(locations) if t in tr_lower(f"{wh}:{code}")]
        conds = [StockBalance.batch.like(f"%{text.strip()}%")]
        if pids:
            conds.append(StockBalance.product_id.in_(pids))
        if lids:
            conds.append(StockBalance.location_id.in_(lids))
        from sqlalchemy import or_
        q = q.where(or_(*conds))
    s.flush()
    sub = q.subquery()
    n, total = s.execute(select(func.count(), func.coalesce(func.sum(sub.c.qty), 0)).select_from(sub)).one()
    found = [((l, p, b), units.norm(qty)) for l, p, b, qty in s.execute(q.limit(limit))]
    return _rows(s, found, True, None), n, units.norm(total)


def available_map(s: Session, *, on_shelves: bool = False) -> dict[tuple[int, int], float]:
    """Available quantities by product and warehouse. Transfers only use normal storage locations."""
    res: dict[tuple[int, int], float] = defaultdict(float)
    for (pid, wid, kind), qty in _agg(s).items():
        if kind == "NORMAL" or (not on_shelves and kind not in NOT_AVAILABLE):
            res[(pid, wid)] += qty
    return {k: units.norm(v) for k, v in res.items()}


def pending_stock_counts(s: Session) -> tuple[int, int]:
    """Number of distinct products waiting in receiving and in the equipment area."""
    counts = {kind: set() for kind in ("GIRIS", "ALAN")}
    for (pid, _, kind), qty in _agg(s).items():
        if kind in counts and qty > 0:
            counts[kind].add(pid)
    return len(counts["GIRIS"]), len(counts["ALAN"])


def product_totals(s: Session) -> dict[int, dict]:
    """{product_id: {'available':…, 'transit':…, 'quarantine':…, 'area':…}}"""
    keys = {"TRANSIT": "transit", "KARANTINA": "quarantine", "ALAN": "area"}
    res: dict[int, dict] = defaultdict(lambda: {"available": 0, "transit": 0, "quarantine": 0, "area": 0})
    for (pid, _, kind), qty in _agg(s).items():
        res[pid][keys.get(kind, "available")] += qty
    return {pid: {k: units.norm(v) for k, v in d.items()} for pid, d in res.items()}


PART_STOCK_PAGE_SIZE = 40
PART_STOCK_WAREHOUSES = (("all", "Tüm parçalar"), ("main", "Ana depoda stok var"), ("small", "Küçük depoda stok var"),
                         ("both", "İki depoda da stok var"), ("empty", "İki depoda da stok yok"))
PART_STOCK_SORTS = (("name", "Parça adına göre"), ("main", "Ana depo: çoktan aza"), ("small", "Küçük depo: çoktan aza"))
PART_STOCK_PHOTOS = (("", "Tümü"), ("yes", "Fotoğraf kaydı var"), ("no", "Fotoğraf kaydı yok"))


def _part_stock_rows(s: Session) -> list[dict]:
    from .catalog import real_model
    from .reports import tr_lower

    warehouses = dict(s.execute(select(Warehouse.code, Warehouse.id)).all())
    main, small = warehouses["ANA"], warehouses["KUCUK"]
    quantities = available_map(s)
    products = (select(Product.id, Product.name, Product.sku, Product.code, Product.photo, Product.photo2, Product.photo3,
                       Product.category_id, Category.name, Product.brand, Product.ifs, Product.ifs_request)
                .outerjoin(Category, Product.category_id == Category.id)
                .where(Product.active.is_(True)).order_by(Product.id))
    rows = [{"id": pid, "name": name, "sku": sku or code, "main_qty": quantities.get((pid, main), 0),
             "small_qty": quantities.get((pid, small), 0), "photos": (photo, photo2, photo3),
             "category_id": cid, "category": category, "brand": brand, "model": real_model(code, sku),
             "ifs_code": pending or ifs or "", "ifs_state": "pending" if pending else "approved" if ifs else "none"}
            for pid, name, sku, code, photo, photo2, photo3, cid, category, brand, ifs, pending in s.execute(products)]
    return sorted(rows, key=lambda row: tr_lower(row["name"]))


def part_quantities(s: Session, text: str = "") -> list[dict]:
    """One row per active part. The legacy search matches the part name."""
    from .reports import tr_lower

    query = tr_lower(text.strip())
    return [{key: row[key] for key in ("id", "name", "sku", "main_qty", "small_qty", "photos")}
            for row in _part_stock_rows(s) if not query or query in tr_lower(row["name"])]


def part_stock_catalog(s: Session, *, text="", warehouse="all", sort="name", category=None, brand="", photo="",
                       min_main=0.0, min_small=0.0, page=0) -> dict:
    """Read-only filters and paging shared by the desktop and web part stock grids."""
    from .reports import tr_lower

    if (warehouse not in dict(PART_STOCK_WAREHOUSES) or sort not in dict(PART_STOCK_SORTS)
            or photo not in dict(PART_STOCK_PHOTOS)):
        raise ValueError("Invalid part stock filter")
    if any(not math.isfinite(value) or value < 0 for value in (min_main, min_small)):
        raise ValueError("Invalid minimum stock quantity")

    def fold(value):
        return "".join(c for c in unicodedata.normalize("NFD", tr_lower(value)).replace("ı", "i")
                       if not unicodedata.combining(c))

    query = fold(text.strip())
    rows = _part_stock_rows(s)
    categories = {row["category_id"]: row["category"] for row in rows if row["category_id"] and row["category"]}
    brands = {row["brand"] for row in rows if row["brand"]}

    def matches(row):
        main, small = row["main_qty"], row["small_qty"]
        if not ({"all": True, "main": main > 0, "small": small > 0, "both": main > 0 and small > 0,
                 "empty": main <= 0 and small <= 0}[warehouse]):
            return False
        return (main >= min_main and small >= min_small
                and (category is None or category == row["category_id"])
                and (not brand or row["brand"] == brand)
                and (not photo or any(row["photos"]) == (photo == "yes"))
                and (not query or any(query in fold(row[key]) for key in ("name", "sku", "ifs_code"))))

    results = [row for row in rows if matches(row)]
    if sort != "name":
        results.sort(key=lambda row: -row[f"{sort}_qty"])
    page = max(0, min(page, (len(results) - 1) // PART_STOCK_PAGE_SIZE))
    start = page * PART_STOCK_PAGE_SIZE
    return {"rows": results[start:start + PART_STOCK_PAGE_SIZE], "total": len(results), "page": page,
            "page_size": PART_STOCK_PAGE_SIZE, "categories": sorted(categories.items(), key=lambda item: (tr_lower(item[1]), item[0])),
            "brands": sorted(brands, key=lambda name: (tr_lower(name), name))}


def in_transit(s: Session, product_id: int, which: str = "all") -> float:
    """Quantity in transit. which: 'transfer', 'return' or 'all'."""
    addrs = {"transfer": [TRANSFER_TRANSIT], "return": [RETURN_TRANSIT]}.get(which, [TRANSFER_TRANSIT, RETURN_TRANSIT])
    return units.norm(sum(balance(s, product_id, get_location(s, a).id) for a in addrs))


def transit_totals(s: Session) -> dict[str, float]:
    """{'transfer': qty, 'return': qty} for all products."""
    ids = {get_location(s, TRANSFER_TRANSIT).id: "transfer", get_location(s, RETURN_TRANSIT).id: "return"}
    out = {"transfer": 0, "return": 0}
    for (loc_id, _), q in totals(s).items():
        if loc_id in ids:
            out[ids[loc_id]] += q
    return {k: units.norm(v) for k, v in out.items()}


def migrate_transit_split(s: Session) -> float:
    """One-off migration: returns used to be written to YOLDA:TRANSIT too. Computes the return quantities still in transit
    from the movement ledger and moves them to YOLDA:IADE (TRANSIT_SPLIT movement). Inactive products are moved too,
    so a record is written directly instead of move(). Returns the total moved."""
    old, new = get_location(s, TRANSFER_TRANSIT), get_location(s, RETURN_TRANSIT)
    moves = list(s.scalars(select(Movement).where(
        (Movement.from_loc_id == old.id) | (Movement.to_loc_id == old.id))))
    by_id = {m.id: m for m in moves}
    pending: dict[tuple[int, str], float] = defaultdict(float)
    for m in moves:
        kind = m.type
        if kind == "REVERSE" and m.ref.startswith("STORNO-"):
            orig = by_id.get(int(m.ref.split("-", 1)[1])) if m.ref.split("-", 1)[1].isdigit() else None
            kind = f"REV_{orig.type}" if orig else ""
        if kind in ("RETURN_OUT", "REV_RETURN_IN"):     # return left for the road
            pending[(m.product_id, m.batch or "")] += m.qty
        elif kind in ("RETURN_IN", "REV_RETURN_OUT", "TRANSIT_SPLIT"):   # return arrived / already moved
            pending[(m.product_id, m.batch or "")] -= m.qty
    moved = 0
    for (pid, batch), q in pending.items():
        q = units.norm(min(q, balance(s, pid, old.id, batch)))
        if q > 0:
            m = Movement(type="TRANSIT_SPLIT", product_id=pid, qty=q, batch=batch, from_loc_id=old.id,
                         to_loc_id=new.id, user="sistem", note="Yoldaki iadeler ayrı iade yoluna taşındı")
            s.add(m)
            _record(s, m)
            moved += q
    s.flush()
    _invalidate(s)
    return moved


def counting_at(s: Session) -> dict[int, int]:
    """Shelves with a count that is open or waiting for approval: {location id: count id}. Nothing goes in or out."""
    s.flush()
    return dict(s.execute(select(StockCount.location_id, StockCount.id)
                          .where(StockCount.status.in_(("OPEN", "COUNTED")))).all())


def suggest_pick(s: Session, product_id: int, qty: float, wh_code: str | None = None) -> list[tuple[str, str, float]]:
    """Issue suggestion: [(location, lot, qty)]. Oldest lot first (FIFO); within the same lot the receiving area first,
    then the least-filled shelf (to empty the shelf)."""
    busy = {s.get(Location, lid).full_code for lid in counting_at(s)}
    cand = [r for r in stock_rows(s, product_id, wh_code, by_batch=True)
            if r["kind"] in ("NORMAL", "GIRIS") and r["location"] not in busy]
    key = _fifo_key(_batch_age(s, product_id, (row["batch"] for row in cand)))
    cand.sort(key=lambda r: (key(r["batch"]), 0 if r["kind"] == "GIRIS" else 1, r["qty"]))
    out, need = [], units.norm(qty)
    for r in cand:
        take = min(need, r["qty"])
        out.append((r["location"], r["batch"], units.norm(take)))
        need = units.norm(need - take)
        if need <= 0:
            break
    return out


# ---------------- temel hareket ----------------
def move(s: Session, type_: str, product_id: int, qty: float, from_loc: Location | None, to_loc: Location | None,
         ref: str = "", user: str = "", note: str = "", ts: datetime | None = None, batch: str | None = "",
         op_id: str = "", receiver: str = "", work_order: str = "", order_no: str = "",
         expiry: date | None = None) -> Movement:
    """Single lot, single movement. InsufficientStock if the source lacks enough stock of that lot."""
    qty = units.norm(qty)
    batch = norm_batch(batch)
    if qty <= 0:
        raise StockError("Miktar 0'dan büyük olmalı")
    if from_loc is None and to_loc is None:
        raise StockError("Kaynak veya hedef adres gerekli")
    for loc in (from_loc, to_loc):                   # also for an undo; the database refuses it as well
        if loc is not None and not loc.active:
            raise StockError(f"{loc.full_code} adresi kullanımdan kaldırılmış. Önce Adresler sayfasından aynı kodla "
                             "yeniden ekleyin")
    for loc in (from_loc, to_loc):                   # a shelf being counted: only that count's own approval may change it
        cid = loc is not None and counting_at(s).get(loc.id)
        if cid and not (type_ == "ADJUST" and ref == f"SAYIM-{cid}"):
            raise StockError(f"{loc.full_code} rafında açık sayım var (#{cid}). Sayım bitene ya da kapatılana kadar bu "
                             "rafa stok girmez, bu raftan stok çıkmaz")
    p = s.get(Product, product_id)
    if p is None or not p.active:
        raise StockError("Ürün bulunamadı veya pasif")
    if units.is_count_unit(p.unit) and not units.is_whole(qty):
        raise StockError(f"{p.sku or p.code} '{p.unit}' ile sayılıyor; miktar tam sayı olmalı ({units.fmt(qty)} girildi)")
    where = lot_locations(s, product_id, batch) if batch else {}
    if from_loc is not None:
        have = balance(s, product_id, from_loc.id, batch)
        if have < qty:
            elsewhere = [lid for lid in where if lid != from_loc.id]
            if batch and elsewhere:          # the lot is elsewhere: e.g. already put away on a shelf
                loc = s.get(Location, elsewhere[0])
                raise InsufficientStock(f"{p.sku or p.code} · {batch} partisi {from_loc.full_code} adresinde değil; "
                                        f"şu an {loc.full_code} adresinde ({units.fmt(where[elsewhere[0]])} {p.unit}). "
                                        "Bu parti zaten oraya adreslenmiş.")
            raise InsufficientStock(f"{from_loc.full_code} adresinde {p.sku or p.code} ({batch_label(batch)}): "
                                    f"{units.fmt(have)} {p.unit} var, {units.fmt(qty)} isteniyor")
    # Single-location rule: a lot code is in only one location at a time.
    if batch and to_loc is not None and (from_loc is None or to_loc.id != from_loc.id):
        if from_loc is not None and units.norm(balance(s, product_id, from_loc.id, batch) - qty) > 0:
            raise StockError(f"{batch} partisi bölünemez: {from_loc.full_code} adresinde kalan olur, aynı parti iki yerde "
                             "bulunamaz. (Kısmi taşımada sistem otomatik alt parti verir.)")
        other = [lid for lid in where if lid not in (to_loc.id, from_loc.id if from_loc else None)]
        if other:
            loc = s.get(Location, other[0])
            raise StockError(f"{p.sku or p.code} · {batch} partisi zaten {loc.full_code} adresinde; "
                             f"aynı parti {to_loc.full_code} adresine ayrıca adreslenemez.")
    # Assigned-location rule: a product goes on a shelf only at its own assigned location (except undo and a lot split in place)
    if (to_loc is not None and to_loc.kind == "NORMAL" and type_ not in FREE_TYPES
            and (from_loc is None or from_loc.id != to_loc.id)):
        _check_address(s, p, to_loc)
    from ..db import get_setting
    machine = None
    if ref and type_ in ("ISSUE", "RETURN_USE"):
        from .maintenance import get_machine
        machine = get_machine(s, ref)
    m = Movement(type=type_, product_id=product_id, qty=qty, batch=batch, op_id=op_id,
                 from_loc_id=from_loc.id if from_loc else None, to_loc_id=to_loc.id if to_loc else None,
                 ref=ref, user=user, note=note, ts=ts or datetime.now(), receiver=(receiver or "").strip(),
                 work_order=(work_order or "").strip(), order_no=(order_no or "").strip(), expiry=expiry,
                 machine_id=machine.id if machine else None, machine_line=machine.line if machine else "",
                 cost_currency=get_setting(s, "currency", "TRY") if p.price is not None else None,
                 usage_unit=p.unit, unit_cost=p.price)
    s.add(m)
    _record(s, m)    # balance table in the same transaction: if one is not written neither is the other
    s.flush()
    _invalidate(s)   # the ledger changed: invalidate the stock cache
    _log.info("#%s %s | %s | %s %s | lot=%s | %s → %s | user=%s | ref=%s | operation=%s", m.id, type_, p.sku or p.code,
              units.fmt(qty), p.unit, batch or "-", from_loc.full_code if from_loc else "outside",
              to_loc.full_code if to_loc else "outside", user or "-", ref or "-", op_id[:8] if op_id else "-")
    return m


# ---------------- product assigned locations ----------------
FREE_TYPES = {"REVERSE", "BATCH_SPLIT", "BATCH_ASSIGN", "TRANSIT_SPLIT"}   # records not subject to the location rule


def _defined(s: Session, product_id: int, warehouse_id: int | None = None) -> list[Location]:
    q = (select(Location).join(ProductLocation, ProductLocation.location_id == Location.id)
         .join(Warehouse).where(ProductLocation.product_id == product_id, Warehouse.code == "ANA"))
    if warehouse_id is not None:
        q = q.where(Location.warehouse_id == warehouse_id)
    return list(s.scalars(q.order_by(Location.code)))


def _check_address(s: Session, p: Product, loc: Location):
    """May the product go on this shelf? With no assignment in the warehouse this first putaway creates it."""
    if loc.warehouse.code != "ANA":
        return
    defined = _defined(s, p.id, loc.warehouse_id)
    if not defined:
        s.add(ProductLocation(product_id=p.id, location_id=loc.id))
        s.flush()
        _log.info("LOCATION ASSIGNMENT (first putaway) | %s → %s", p.sku or p.code, loc.full_code)
        return
    if loc.id not in {l.id for l in defined}:
        raise StockError(f"{p.sku or p.code} yalnız tanımlı adresine konabilir: "
                         f"{', '.join(l.full_code for l in defined)}. {loc.full_code} bu ürüne tanımlı değil "
                         "(gerekirse Ürünler → ürün kartı → Tanımlı adresler).")


def all_definitions(s: Session) -> dict[int, dict[str, set[str]]]:
    """All assignments in one query: {product: {warehouse: {shelf, …}}}."""
    out: dict[int, dict[str, set[str]]] = {}
    q = (select(ProductLocation.product_id, Warehouse.code, Location.code)
         .join(Location, Location.id == ProductLocation.location_id).join(Warehouse))
    for pid, wh, code in s.execute(q):
        out.setdefault(pid, {}).setdefault(wh, set()).add(f"{wh}:{code}")
    return out


def can_place(defs: dict[int, dict[str, set[str]]], product_id: int, addr: str, kind: str = "NORMAL") -> bool:
    """May the product go to this location (using the all_definitions result, no query)."""
    if kind != "NORMAL":
        return True
    wh_defs = defs.get(product_id, {}).get(addr.split(":")[0])
    return not wh_defs or addr in wh_defs


def product_addresses(s: Session, product_id: int) -> list[str]:
    return [l.full_code for l in _defined(s, product_id)]


def allowed_targets(s: Session, product_id: int, wh_code: str) -> list[str] | None:
    """The product's assigned shelves in this warehouse; None = no assignment in the warehouse (the first putaway assigns)."""
    if wh_code.upper() == "KUCUK":
        return [SMALL_STOCK]
    wh = s.scalar(select(Warehouse).where(Warehouse.code == wh_code.upper()))
    if wh is None:
        return []
    d = _defined(s, product_id, wh.id)
    return [l.full_code for l in d] if d else None


def free_shelves(s: Session, wh_code: str) -> list[str]:
    """Main warehouse shelves that hold no stock and are assigned to no product."""
    if wh_code.upper() != "ANA":
        return []
    wh = s.scalar(select(Warehouse).where(Warehouse.code == wh_code.upper()))
    if wh is None:
        return []
    used = set(s.scalars(select(ProductLocation.location_id)))
    used |= {lid for (lid, _pid), q in totals(s).items() if q > 0}
    locs = s.scalars(select(Location).where(Location.warehouse_id == wh.id, Location.kind == "NORMAL",
                                            Location.active.is_(True)).order_by(Location.code))
    return [l.full_code for l in locs if l.id not in used]


def suggest_address(s: Session, product_id: int, wh_code: str) -> str | None:
    """A shelf for a product that has none in the warehouse yet: a free shelf in the rack row where products of the
    same category already are (parts kept together), otherwise the first free shelf. None if there is no free shelf."""
    free = free_shelves(s, wh_code)
    if not free:
        return None
    p = s.get(Product, product_id)
    if p is not None and p.category_id:
        q = (select(Location.code).join(ProductLocation, ProductLocation.location_id == Location.id)
             .join(Product, Product.id == ProductLocation.product_id).join(Warehouse)
             .where(Product.category_id == p.category_id, Warehouse.code == wh_code.upper()))
        rows = {re.match(r"[A-Z]+", c).group(0) for c in s.scalars(q) if re.match(r"[A-Z]+", c)}
        for a in free:
            m = re.match(r"[A-Z]+", a.split(":", 1)[1])
            if m and m.group(0) in rows:
                return a
    return free[0]


def assign_first_address(s: Session, product_id: int, addr: str, user: str = "") -> str:
    """Goods receipt: the product has no shelf in that warehouse yet → this shelf becomes its assigned location (the
    same rule as the first putaway, so no catalog permission is needed). Changing an existing assignment stays in
    Products → product card → Assigned locations."""
    loc = get_location(s, addr.strip().upper())
    if loc.kind != "NORMAL" or loc.warehouse.code != "ANA":
        raise StockError(f"Tanımlı adres yalnız raf olabilir: {loc.full_code}")
    defined = _defined(s, product_id, loc.warehouse_id)
    if defined:
        if loc.id in {l.id for l in defined}:
            return loc.full_code
        raise StockError(f"Bu ürünün {loc.warehouse.code} deposunda tanımlı rafı var: "
                         f"{', '.join(l.full_code for l in defined)}. Değiştirmek için Ürünler → ürün kartı → "
                         "Tanımlı adresler.")
    s.add(ProductLocation(product_id=product_id, location_id=loc.id))
    s.flush()
    p = s.get(Product, product_id)
    _log.info("LOCATION ASSIGNMENT (goods receipt) | %s → %s | user=%s", p.sku or p.code, loc.full_code, user or "-")
    return loc.full_code


@authz.needs("catalog", StockError)
def set_product_addresses(s: Session, product_id: int, addrs: list[str], user: str = "") -> list[str]:
    """Sets the assigned locations. Only shelf locations qualify; a location still holding stock cannot be removed."""
    want = {}
    for a in addrs:
        a = a.strip().upper()
        if not a or a == SMALL_STOCK:
            continue
        loc = get_location(s, a)
        if loc.kind != "NORMAL" or loc.warehouse.code != "ANA":
            raise StockError(f"Tanımlı adres yalnız raf olabilir: {loc.full_code}")
        want[loc.id] = loc
    current = {l.id: l for l in _defined(s, product_id)}
    p = s.get(Product, product_id)
    for lid, loc in current.items():
        if lid not in want and balance(s, product_id, lid) > 0:
            raise StockError(f"{loc.full_code} adresinde {p.sku or p.code} stoğu var; tanımdan çıkarmadan önce "
                             "stoğu tanımlı başka bir adrese taşıyın.")
    for lid in set(current) - set(want):
        s.execute(ProductLocation.__table__.delete().where(ProductLocation.product_id == product_id,
                                                           ProductLocation.location_id == lid))
    for lid in set(want) - set(current):
        s.add(ProductLocation(product_id=product_id, location_id=lid))
    s.flush()
    if set(want) != set(current):
        _log.info("LOCATION ASSIGNMENT | %s | %s | user=%s", p.sku or p.code,
                  ", ".join(l.full_code for l in want.values()) or "—", user or "-")
    return product_addresses(s, product_id)


# ---------------- finding by lot code ----------------
LOT_CODE = re.compile(rf"^(\d{{14}}{PART}*|\d{{6}}-\d{{4}}-\d{{2}}(-\d+)*)$")


def find_lot(s: Session, code: str) -> dict | None:
    """A lot code is unique and in one location: returns its product, location and quantity (None if not in stock)."""
    code = norm_batch(code)
    if not code:
        return None
    row = s.execute(select(StockBalance.product_id, StockBalance.location_id, StockBalance.qty)
                    .where(StockBalance.batch == code, StockBalance.qty > 0)).first()
    if row is None:
        return None
    p, loc = s.get(Product, row[0]), s.get(Location, row[1])
    return {"product_id": p.id, "sku": p.sku or "", "batch": code, "location": loc.full_code, "kind": loc.kind,
            "qty": units.norm(row[2]), "unit": p.unit}


def _new_op(kw: dict) -> dict:
    """Operation id and shared timestamp (all movements of an operation have the same)."""
    kw = dict(kw)
    kw["op_id"] = kw.get("op_id") or uuid.uuid4().hex
    kw["ts"] = kw.get("ts") or datetime.now()
    return kw


def allocate(s: Session, product_id: int, loc: Location, qty: float, batch: str | None = None) -> list[tuple[str, float]]:
    """Lots to deduct from the source: only the given batch if specified, otherwise FIFO. [(lot, qty)]"""
    qty = units.norm(qty)
    if batch is not None:
        return [(norm_batch(batch), qty)]
    lots_here = batches_at(s, product_id, loc.id)
    have = units.norm(sum(q for _, q in lots_here))
    if have < qty:
        p = s.get(Product, product_id)
        raise InsufficientStock(f"{loc.full_code} adresinde {p.sku or p.code}: {units.fmt(have)} {p.unit} var, "
                                f"{units.fmt(qty)} isteniyor")
    out, need = [], qty
    for b, q in lots_here:
        take = units.norm(min(need, q))
        if take > 0:
            out.append((b, take))
            need = units.norm(need - take)
        if need <= 0:
            break
    return out


def _check_fifo(s: Session, product_id: int, loc: Location, batch: str | None):
    if batch is None:
        return
    lots_here = batches_at(s, product_id, loc.id)
    chosen = norm_batch(batch)
    if lots_here and chosen != lots_here[0][0] and any(b == chosen for b, _ in lots_here):
        raise StockError(f"FIFO: önce {loc.full_code} adresindeki {batch_label(lots_here[0][0])} partisini taşıyın")


def _split(s, product_id, loc: Location, batch: str, qty: float, kw: dict) -> str:
    """Splits `qty` of the lot into a new sub-lot in the same location (BATCH_SPLIT); returns the sub-lot code."""
    child = child_batch(s, batch)
    note = {**kw, "note": f"{batch} partisinden ayrıldı" + (f" · {kw['note']}" if kw.get("note") else "")}
    move(s, "BATCH_SPLIT", product_id, qty, loc, None, batch=batch, **note)
    move(s, "BATCH_SPLIT", product_id, qty, None, loc, batch=child, **note)
    return child


def _out(s, type_, product_id, qty, from_loc, to_loc, batch=None, **kw) -> Movement:
    """An operation leaving a source: split over lots, all written with the same op_id. If part of a lot goes to another
    location, that part is first split into a sub-lot (a lot code must not be in two places). Returns the first movement."""
    kw = _new_op(kw)
    moves = []
    allocations = allocate(s, product_id, from_loc, qty, batch)
    if (from_loc.full_code == SMALL_STOCK and to_loc is not None and to_loc.kind == "NORMAL"
            and to_loc.warehouse.code == "ANA" and any(not b for b, _ in allocations)):
        raise StockError("Partisiz stok adreslenemez: önce 'Parti kodu ver' ile kod verip etiketini basın")
    for b, q in allocations:
        if b and to_loc is not None and to_loc.id != from_loc.id and q < balance(s, product_id, from_loc.id, b):
            b = _split(s, product_id, from_loc, b, q, kw)
        moves.append(move(s, type_, product_id, q, from_loc, to_loc, batch=b, **kw))
    return moves[0]


# ---------------- workflow steps ----------------
# batch: at goods receipt None = automatic code, "" = unlotted, value = the lot on the label;
#        on issues None = FIFO, value = only that lot.
@authz.needs("operate", StockError)
def receive(s, product_id, qty, warehouse="ANA", batch=None, to_addr: str | None = None, **kw):
    """Goods receipt. With to_addr the product goes straight to that location (shelf or receiving area), otherwise to the
    warehouse's receiving area. Without a lot the system assigns a code (returned in Movement.batch)."""
    if kw.get("expiry") is not None:
        product = s.get(Product, product_id)
        if product is not None and product.has_expiry is False:
            raise StockError("Bu ürün SKT'siz olarak kayıtlı; tarih girmek için ürün kartında SKT var seçin")
    if to_addr:
        dest = get_location(s, to_addr)
        if dest.warehouse.code != warehouse.upper() or dest.kind not in ("NORMAL", "GIRIS"):
            raise StockError(f"Mal kabul adresi {warehouse} deposunda bir raf veya giriş alanı olmalı: {to_addr}")
    else:
        dest = get_location(s, receiving_address(warehouse))
    if batch is None:
        batch = next_batch(s, kw.get("ts"))
    return move(s, "RECEIVE", product_id, qty, None, dest, batch=batch, **_new_op(kw))


def receiving_lots(s: Session) -> list[dict]:
    """Packages waiting in receiving areas (per lot): [{pid, loc, batch ('' = unlotted), qty}].
    Queries only receiving stock — without building the whole stock table (called after every save)."""
    s.flush()
    q = (select(StockBalance.product_id, StockBalance.batch, StockBalance.qty, Location)
         .join(Location, Location.id == StockBalance.location_id)
         .where(Location.kind == "GIRIS", StockBalance.qty > 0))
    return [{"pid": p, "loc": loc.full_code, "batch": b or "", "qty": units.norm(qty)} for p, b, qty, loc in s.execute(q)]


@authz.needs("operate", StockError)
def relocate(s, product_id, qty, from_addr, to_addr, batch=None, *, warehouse_fifo=False, **kw):
    """Direct move (no waiting place): a location change in the same warehouse or a transfer between warehouses.
    Main → line-side is written as 'TRANSFER_OUT', line-side → main as 'RETURN_OUT', within a warehouse as 'PUTAWAY'."""
    src, dst = get_location(s, from_addr), get_location(s, to_addr)
    for loc in (src, dst):
        if loc.kind not in ("NORMAL", "GIRIS"):
            raise StockError(f"Taşıma yalnız raf / giriş alanı arasında yapılır: {loc.full_code}")
    if src.id == dst.id:
        raise StockError("Nereden ve nereye aynı adres")
    if dst.kind == "NORMAL":
        _check_address(s, s.get(Product, product_id), dst)    # before the split / lot writing
    a, b = src.warehouse.code, dst.warehouse.code
    if a == b and src.kind == "GIRIS" and dst.kind == "NORMAL":     # from the receiving area to a shelf = putaway
        return putaway(s, product_id, qty, from_addr, to_addr, batch, **kw)
    if src.kind == "NORMAL":
        _check_fifo(s, product_id, src, batch)
        if warehouse_fifo and a != b:
            busy = {s.get(Location, lid).full_code for lid in counting_at(s)}       # cannot be moved now: skipped
            shelves = {r["location"] for r in stock_rows(s, product_id, a)
                       if r["kind"] == "NORMAL" and r["location"] not in busy}
            need = units.norm(qty)
            for address, lot, available in fifo_lots(s, product_id):
                if need <= 0:
                    break
                if address not in shelves:
                    continue
                if address != src.full_code:
                    raise StockError(f"FIFO: önce {address} adresindeki {batch_label(lot)} partisini taşıyın")
                if batch is not None:
                    break
                need = units.norm(need - available)
    type_ = "PUTAWAY" if a == b else "TRANSFER_OUT" if (a, b) == ("ANA", "KUCUK") else "RETURN_OUT"
    if src.kind == "GIRIS" and dst.kind == "NORMAL":                # from receiving to a shelf of another warehouse: the same rule
        batch, have = _receiving_lot(s, product_id, src, dst, qty, batch, type_, kw)
        return move(s, type_, product_id, have, src, dst, batch=batch, **_new_op(kw))
    return _out(s, type_, product_id, qty, src, dst, batch, **kw)


def receiving_expiry(s, product_id, loc: Location, qty: float):
    """Manufacturer expiry date (the soonest) for `qty` of the unlotted stock in the receiving area. Receipts are
    considered consumed in FIFO order: the quantity left in receiving belongs to the latest receipts. None if no date
    was entered."""
    rows = list(s.execute(select(Movement.qty, Movement.expiry).where(
        Movement.type == "RECEIVE", Movement.product_id == product_id, Movement.to_loc_id == loc.id,
        Movement.batch == "").order_by(Movement.ts, Movement.id)))
    if not rows:
        return None
    left = balance(s, product_id, loc.id, "")
    skip = units.norm(sum(q for q, _ in rows) - left)      # the earliest receipts have already gone
    found, need = [], units.norm(qty)
    for q, exp in rows:
        if skip >= q:
            skip = units.norm(skip - q)
            continue
        avail = units.norm(q - skip)
        skip = 0
        if exp is not None:
            found.append(exp)
        need = units.norm(need - avail)
        if need <= 0:
            break
    return min(found) if found else None


def lot_expiry(s, batch: str):
    """The lot's manufacturer expiry date (from the root lot; sub-lots take the root's). None otherwise."""
    if not batch:
        return None
    root = root_batch(batch)
    return s.scalar(select(func.min(Movement.expiry)).where(Movement.batch == root, Movement.expiry.is_not(None)))


@authz.needs("operate", StockError)
def assign_lot(s, product_id, receiving_addr, qty=None, **kw) -> str:
    """Assigns a lot code to UNLOTTED stock (old receipts) in the receiving area: `qty` of it (None = all) is split into a
    new system code (BATCH_SPLIT pair, in the same location). The manufacturer expiry entered at goods receipt goes to
    the lot. Its label is printed and stuck on the package; only then can it be put away. Returns the lot code."""
    loc = get_location(s, receiving_addr)
    if loc.kind != "GIRIS" and loc.full_code != SMALL_STOCK:
        raise StockError(f"Bu adreste parti kodu verilemez: {receiving_addr}")
    have = balance(s, product_id, loc.id, "")
    qty = have if qty is None else units.norm(qty)
    if have <= 0:
        raise StockError(f"{receiving_addr} adresinde bu ürünün partisiz stoğu yok")
    if qty <= 0 or qty > have:
        p = s.get(Product, product_id)
        raise InsufficientStock(f"{receiving_addr}: partisiz {units.fmt(have)} {p.unit} var, {units.fmt(qty)} istendi")
    kw = _new_op(kw)
    code = next_batch(s, kw.get("ts"))
    note = {**kw, "note": "Giriş stoğuna parti kodu verildi" + (f" · {kw['note']}" if kw.get("note") else "")}
    note.pop("batch", None)
    exp = receiving_expiry(s, product_id, loc, qty)
    move(s, "BATCH_SPLIT", product_id, qty, loc, None, batch="", **note)
    move(s, "BATCH_SPLIT", product_id, qty, None, loc, batch=code, expiry=exp, **note)
    return code


@authz.needs("operate", StockError)
def putaway(s, product_id, qty, from_addr, to_addr, batch=None, **kw):
    """Putaway (placing on a shelf). The target must be a shelf location; the quantity is deducted from the source.

    From the receiving area to a shelf only WITH A LOT and the WHOLE lot goes (lot = package = label): if no lot code
    is given, the stock is unlotted or the quantity differs from the lot's quantity, nothing is done. So no stock of
    unknown origin ("out of thin air") can appear on a shelf. Unlotted receiving stock first gets a code via assign_lot."""
    to_loc = get_location(s, to_addr)
    if to_loc.kind != "NORMAL":
        raise StockError(f"Yerleştirme hedefi raf adresi olmalı: {to_addr}")
    from_loc = get_location(s, from_addr)
    if from_loc.id == to_loc.id:
        raise StockError("Kaynak ve hedef adres aynı")
    _check_address(s, s.get(Product, product_id), to_loc)     # before writing anything: is it an assigned location
    if from_loc.kind != "GIRIS":
        return _out(s, "PUTAWAY", product_id, qty, from_loc, to_loc, batch, **kw)
    batch, have = _receiving_lot(s, product_id, from_loc, to_loc, qty, batch, "PUTAWAY", kw)
    return move(s, "PUTAWAY", product_id, have, from_loc, to_loc, batch=batch, **_new_op(kw))


def _receiving_lot(s, product_id, from_loc: Location, to_loc: Location, qty, batch, type_: str, kw) -> tuple[str, float]:
    """The rule for every movement from the receiving area TO A SHELF (putaway, address transfer, move between
    warehouses): there must be a lot code, unlotted stock cannot go, the WHOLE lot goes. Returns (lot, qty); otherwise
    StockError. Kept in one place: whichever path is taken, no stock of unknown origin appears on a shelf."""
    if batch is None:                  # no lot given: only if there is a single exactly matching lot (no ambiguity)
        lots = [(b, q) for b, q in batches_at(s, product_id, from_loc.id) if b]
        match = [b for b, q in lots if q == units.norm(qty)]
        if len(lots) == 1 and match:
            batch = match[0]
        else:
            raise StockError("Adresleme parti koduyla yapılır: önce parti etiketini okutun veya partiyi seçin")
    batch = norm_batch(batch)
    if not batch:
        raise StockError("Partisiz stok adreslenemez: önce 'Parti kodu ver' ile kod verip etiketini basın")
    have = balance(s, product_id, from_loc.id, batch)
    if have <= 0:                      # the lot is not in receiving: move() raises the error saying where it is
        move(s, type_, product_id, qty, from_loc, to_loc, batch=batch, **_new_op(kw))
        raise StockError(f"{batch} partisi {from_loc.full_code} adresinde yok")
    if units.norm(qty) != have:
        p = s.get(Product, product_id)
        raise StockError(f"{batch} partisi bütün olarak adreslenir: {units.fmt(have)} {p.unit} "
                         f"({units.fmt(qty)} girildi)")
    return batch, have


@authz.needs("operate", StockError)
def issue(s, product_id, qty, from_addr, batch=None, **kw):
    """Issue out of the warehouse (production / consumption)."""
    from_loc = get_location(s, from_addr)
    if from_loc.kind == "TRANSIT":
        raise StockError("Yoldaki stoktan çıkış yapılamaz")
    return _out(s, "ISSUE", product_id, qty, from_loc, None, batch, **kw)


@authz.needs("operate", StockError)
def transfer_ship(s, product_id, qty, from_addr, batch=None, **kw):
    """Send transfer: stock moves to the transfer path."""
    from_loc = get_location(s, from_addr)
    if from_loc.kind in ("TRANSIT", "ALAN"):
        raise StockError(f"Transfer yalnızca depo adresinden gönderilebilir: {from_addr}")
    _check_fifo(s, product_id, from_loc, batch)
    return _out(s, "TRANSFER_OUT", product_id, qty, from_loc, get_location(s, TRANSFER_TRANSIT), batch, **kw)


@authz.needs("operate", StockError)
def transfer_receive(s, product_id, qty, to_addr, batch=None, **kw):
    """Receive transfer: from the transfer path to the target location."""
    to_loc = get_location(s, to_addr)
    if to_loc.kind in ("TRANSIT", "ALAN"):
        raise StockError("Hedef adres geçerli değil")
    source = get_location(s, TRANSFER_TRANSIT)
    _check_fifo(s, product_id, source, batch)
    return _out(s, "TRANSFER_IN", product_id, qty, source, to_loc, batch, **kw)


@authz.needs("operate", StockError)
def return_ship(s, product_id, qty, from_addr, batch=None, **kw):
    """Send return: stock moves to the return path (separate from the transfer path)."""
    from_loc = get_location(s, from_addr)
    if from_loc.kind in ("TRANSIT", "ALAN"):
        raise StockError(f"İade yalnızca depo adresinden gönderilebilir: {from_addr}")
    return _out(s, "RETURN_OUT", product_id, qty, from_loc, get_location(s, RETURN_TRANSIT), batch, **kw)


@authz.needs("operate", StockError)
def return_receive(s, product_id, qty, warehouse="ANA", damaged=False, batch=None, **kw):
    dest = get_location(s, f"{warehouse}:{'KARANTINA' if damaged else 'GIRIS'}")
    return _out(s, "RETURN_IN", product_id, qty, get_location(s, RETURN_TRANSIT), dest, batch, **kw)


def new_lots_of_op(s: Session, op_id: str) -> list[dict]:
    """New lots created by an operation (to be labelled): receipt, return from use, count surplus, sub-lot.
    Quantity = the lot's quantity where it is after the operation (a single place by the single-location rule)."""
    from . import catalog
    if not op_id:
        return []
    moves = list(s.scalars(select(Movement).where(Movement.op_id == op_id).order_by(Movement.id)))
    out, seen = [], set()
    for m in moves:
        if m.type == "RECEIVE" and not m.batch and m.to_loc_id is not None:
            # unlotted receipt into the receiving area: receiving label (STOCKCODE&MAKER&&QTY), quantity = received quantity
            p = s.get(Product, m.product_id)
            out.append({"sku": p.sku, "name": p.title, "maker": f"{p.brand} {catalog.model_of(p)}".strip(), "code": catalog.model_of(p),
                        "unit": p.unit, "batch": "", "qty": units.norm(m.qty)})
            continue
        if m.to_loc_id is None or not m.batch or m.batch in seen:
            continue
        if m.type not in ("RECEIVE", "RETURN_USE", "ADJUST", "BATCH_SPLIT"):
            continue
        first = s.scalar(select(func.min(Movement.id)).where(Movement.product_id == m.product_id,
                                                              Movement.batch == m.batch))
        if first != m.id:            # the lot was not born in this operation (e.g. a count addition to an existing lot)
            continue
        seen.add(m.batch)
        p = s.get(Product, m.product_id)
        qty = units.norm(sum(lot_locations(s, m.product_id, m.batch).values()))
        if qty > 0:
            loc, exp = lot_label_info(s, m.product_id, m.batch)
            out.append({"sku": p.sku, "name": p.title, "maker": f"{p.brand} {catalog.model_of(p)}".strip(), "code": catalog.model_of(p),
                        "unit": p.unit, "batch": m.batch, "qty": qty, "location": loc, "expiry": exp})
    return out


def lot_label_info(s: Session, product_id: int, batch: str) -> tuple[str, date | None]:
    """For the label: the lot's shelf (WAREHOUSE:LOCATION) and expiry date: manufacturer expiry, otherwise from shelf life."""
    where = lot_locations(s, product_id, batch) if batch else {}
    loc = s.get(Location, next(iter(where))).full_code if where else ""
    return loc, effective_lot_expiry(s, product_id, batch)


def effective_lot_expiry(s: Session, product_id: int, batch: str) -> date | None:
    """Manufacturer date or the expiry calculated from the product's configured shelf life."""
    exp = lot_expiry(s, batch)
    if exp is None and batch:
        p = s.get(Product, product_id)
        if p is not None and p.shelf_life_months:
            from .shelf_life import add_months, root
            born = s.scalar(select(func.min(Movement.ts)).where(Movement.batch == root(batch)))
            exp = add_months(born.date(), p.shelf_life_months) if born else None
    return exp


def avg_receipt(s: Session, product_id: int) -> float:
    """Average goods-receipt quantity of the product (for the unusually-large-receipt warning)."""
    v = s.scalar(select(func.avg(Movement.qty)).where(Movement.product_id == product_id, Movement.type == "RECEIVE",
                                                     Movement.ref != LOAD_REF))
    return units.norm(v or 0)


def last_move(s: Session, product_id: int) -> datetime | None:
    return s.scalar(select(func.max(Movement.ts)).where(Movement.product_id == product_id))


def other_products_at(s: Session, addr: str, product_id: int) -> list[str]:
    """Which other products are in the location (stock codes) — for the mixed-shelf warning."""
    try:
        loc = get_location(s, addr)
    except StockError:
        return []
    q = (select(Product.sku).join(StockBalance, StockBalance.product_id == Product.id)
         .where(StockBalance.location_id == loc.id, StockBalance.product_id != product_id, StockBalance.qty > 0)
         .distinct().limit(4))
    return [x or "?" for x in s.scalars(q)]


def returnable(s: Session, product_id: int) -> float:
    """The most that can come back from use = issues made − earlier returns (excluding cancelled ones).
    So no more than what went out can enter the warehouse as 'returned'."""
    from sqlalchemy import Integer, cast
    undone = select(cast(func.substr(Movement.ref, 8), Integer)).where(Movement.type == "REVERSE")

    def total(t):
        return s.scalar(select(func.coalesce(func.sum(Movement.qty), 0)).where(
            Movement.product_id == product_id, Movement.type == t, Movement.id.not_in(undone))) or 0
    return units.norm(max(0.0, total("ISSUE") - total("RETURN_USE")))


def returnable_all(s: Session) -> dict[int, float]:
    """`returnable` for all products (one query): {product: returnable qty > 0}."""
    from sqlalchemy import Integer, case, cast
    undone = select(cast(func.substr(Movement.ref, 8), Integer)).where(Movement.type == "REVERSE")
    sign = case((Movement.type == "ISSUE", Movement.qty), else_=-Movement.qty)
    q = (select(Movement.product_id, func.sum(sign)).where(Movement.type.in_(("ISSUE", "RETURN_USE")),
                                                           Movement.id.not_in(undone))
         .group_by(Movement.product_id))
    return {pid: units.norm(v) for pid, v in s.execute(q) if units.norm(v or 0) > 0}


@authz.needs("operate", StockError)
def return_from_use(s, product_id, qty, to_addr, batch=None, **kw):
    """A product returning unused from the point of use (without a lot the system assigns a new code).
    No more than the issued quantity can return."""
    limit = returnable(s, product_id)
    if units.norm(qty) > limit:
        p = s.get(Product, product_id)
        raise StockError(f"Kullanımdan dönüş, çıkış yapılmış miktarı aşamaz: {p.sku or p.code} için en çok "
                         f"{units.fmt(limit)} {p.unit} dönebilir ({units.fmt(qty)} girildi).")
    if batch is None:
        batch = next_batch(s, kw.get("ts"))
    return move(s, "RETURN_USE", product_id, qty, None, get_location(s, to_addr), batch=batch, **_new_op(kw))


def machines(s: Session, limit: int = 300) -> list[str]:
    """Machines / lines written in usage operations (most recently used first) — for the suggestion list."""
    q = (select(Movement.ref).where(Movement.type.in_(("ISSUE", "AREA_OUT")), Movement.ref.is_not(None),
                                    Movement.ref != "", ~Movement.ref.like("STORNO-%"))
         .group_by(Movement.ref).order_by(func.max(Movement.id).desc()).limit(limit))
    return [r for r in s.scalars(q)]


def recent_receipts(s: Session, product_id: int, minutes: int = 30) -> list[tuple[datetime, float, str]]:
    """Add-stock records (by anyone) for this product in the last `minutes` minutes that were not undone — to prevent the
    same delivery being entered twice by two people. [(time, qty, user)]"""
    from datetime import timedelta
    q = (select(Movement).where(Movement.type == "RECEIVE", Movement.product_id == product_id,
                                Movement.ts >= datetime.now() - timedelta(minutes=minutes))
         .order_by(Movement.id.desc()).limit(5))
    ms = list(s.scalars(q))
    done = reversed_ids(s, [m.id for m in ms])
    return [(m.ts, units.norm(m.qty), m.user) for m in ms if m.id not in done]


def recent_duplicate(s: Session, user: str, type_: str, product_id: int, qty: float, from_addr: str = "",
                     to_addr: str = "", seconds: int = 30) -> Movement | None:
    """Did the same user save the same operation (type, product, quantity, from, to) in the last `seconds` seconds?
    To catch back-to-back records such as a double click / submitting the same form twice."""
    from datetime import timedelta
    conds = [Movement.user == user, Movement.type == type_, Movement.product_id == product_id,
             Movement.qty == units.norm(qty), Movement.ts >= datetime.now() - timedelta(seconds=seconds)]
    for col, addr in ((Movement.from_loc_id, from_addr), (Movement.to_loc_id, to_addr)):
        if addr:
            try:
                conds.append(col == get_location(s, addr).id)
            except StockError:
                return None
    for m in s.scalars(select(Movement).where(*conds).order_by(Movement.id.desc()).limit(3)):
        if not reversed_ids(s, [m.id]):
            return m
    return None


@authz.needs("operate", StockError)
def to_area(s, product_id, qty, from_addr, area_addr=DEFAULT_AREA, batch=None, **kw):
    """Issue to area: the product in the line-side store moves to the equipment area (directly, without transit).
    Only from the line-side store (KUCUK): the flow is receiving → main → line-side → area."""
    area = get_location(s, area_addr)
    if area.kind != "ALAN":
        raise StockError(f"Hedef bir ekipman alanı olmalı: {area_addr}")
    from_loc = get_location(s, from_addr)
    if from_loc.kind in ("TRANSIT", "ALAN"):
        raise StockError(f"Alana yalnızca depo adresinden verilebilir: {from_addr}")
    if from_loc.warehouse.code != AREA_SOURCE_WH:
        raise StockError(f"Alana yalnızca küçük depodan verilir; önce Taşı ile küçük depoya gönderin: {from_addr}")
    return _out(s, "AREA_OUT", product_id, qty, from_loc, area, batch, **kw)


def area_origin(s: Session, product_id: int, area_addr: str) -> str | None:
    """From which warehouse the product was last issued to this area (an Issue-to-area record not undone). This is the
    default return warehouse for leftovers: a part from the main warehouse must not go back to the line-side store by mistake."""
    try:
        area = get_location(s, area_addr)
    except StockError:
        return None
    undone = select(cast(func.substr(Movement.ref, 8), Integer)).where(Movement.type == "REVERSE")
    src = s.scalar(select(Movement.from_loc_id).where(
        Movement.type == "AREA_OUT", Movement.product_id == product_id, Movement.to_loc_id == area.id,
        Movement.id.not_in(undone)).order_by(Movement.id.desc()).limit(1))
    loc = s.get(Location, src) if src else None
    return loc.warehouse.code if loc is not None else None


@authz.needs("operate", StockError)
def close_area(s, product_id, area_addr, used: float, return_wh="KUCUK", batch=None, **kw) -> tuple[float, float]:
    """Usage & return: `used` of the quantity in the area is consumed (ISSUE, oldest lot first), the rest returns to the
    warehouse receiving area per lot (AREA_RETURN). With batch only that lot is closed.

    All movements are written with the same operation id and cancelled together. Returns (used, returned).
    """
    area = get_location(s, area_addr)
    if area.kind != "ALAN":
        raise StockError(f"Kaynak bir ekipman alanı olmalı: {area_addr}")
    here = batches_at(s, product_id, area.id)
    if batch is not None:
        here = [(b, q) for b, q in here if b == norm_batch(batch)]
    have = units.norm(sum(q for _, q in here))
    if have <= 0:
        raise StockError(f"{area.full_code} alanında bu üründen stok yok"
                         + (f" ({batch_label(norm_batch(batch))})" if batch is not None else ""))
    if used < 0 or units.norm(used) > have:
        raise InsufficientStock(f"{area.full_code} alanında {units.fmt(have)} var; kullanılan 0 ile "
                                f"{units.fmt(have)} arasında olmalı")
    used = units.norm(used)
    kw = _new_op(kw)
    if not (kw.get("ref") or "").strip():          # if no machine was given, use the one written when issuing to the area
        kw["ref"] = s.scalar(select(Movement.ref).where(
            Movement.type == "AREA_OUT", Movement.product_id == product_id, Movement.to_loc_id == area.id,
            Movement.ref.is_not(None), Movement.ref != "").order_by(Movement.id.desc()).limit(1))
    dest = get_location(s, receiving_address(return_wh))
    need = used
    for b, q in here:
        take = units.norm(min(need, q))
        if take > 0:
            move(s, "ISSUE", product_id, take, area, None, batch=b, **kw)
            need = units.norm(need - take)
        rest = units.norm(q - take)
        if rest > 0:
            move(s, "AREA_RETURN", product_id, rest, area, dest, batch=b, **kw)
    return used, units.norm(have - used)


@authz.needs("operate", StockError)
def area_take(s, product_id, area_addr, qty: float, consume: bool, return_wh="KUCUK", batch=None, **kw) -> float:
    """One operation for part of an item in the area: consume=True → consumed (ISSUE, deducted from stock);
    consume=False → returned to the warehouse (AREA_RETURN, to the receiving area). The rest stays in the area. Oldest lot first."""
    area = get_location(s, area_addr)
    if area.kind != "ALAN":
        raise StockError(f"Kaynak bir ekipman alanı olmalı: {area_addr}")
    here = batches_at(s, product_id, area.id)
    if batch is not None:
        here = [(b, q) for b, q in here if b == norm_batch(batch)]
    have, qty = units.norm(sum(q for _, q in here)), units.norm(qty)
    if have <= 0:
        raise StockError(f"{area.full_code} alanında bu üründen stok yok")
    if qty <= 0 or qty > have:
        raise InsufficientStock(f"{area.full_code} alanında {units.fmt(have)} var; miktar 0'dan büyük ve en çok "
                                f"{units.fmt(have)} olmalı")
    kw = _new_op(kw)
    if consume and not (kw.get("ref") or "").strip():     # if no machine was given, use the one written when issuing to the area
        kw["ref"] = s.scalar(select(Movement.ref).where(
            Movement.type == "AREA_OUT", Movement.product_id == product_id, Movement.to_loc_id == area.id,
            Movement.ref.is_not(None), Movement.ref != "").order_by(Movement.id.desc()).limit(1))
    dest = None if consume else get_location(s, receiving_address(return_wh))
    need = qty
    for b, q in here:
        take = units.norm(min(need, q))
        if take > 0:
            if not consume and b and take < q:               # partial return: the lot must not be in two places → sub-lot
                b = _split(s, product_id, area, b, take, kw)
            move(s, "ISSUE" if consume else "AREA_RETURN", product_id, take, area, dest, batch=b, **kw)
            need = units.norm(need - take)
        if need <= 0:
            break
    return qty


@authz.needs("operate", StockError)
def assign_batches(s: Session, user: str = "", product_ids: list[int] | None = None) -> list[tuple[str, str, str, float]]:
    """Assigns lot codes to unlotted stock: a separate automatic code per product (YYMMDD-NN), staying in the same location.
    Quantity unchanged; a 'Lot assignment' movement is written (can be undone). Returns [(stock code, location, lot, qty)]."""
    locs = {l.id: l for l in s.scalars(select(Location))}
    prods = {p.id: p for p in s.scalars(select(Product).where(Product.active.is_(True)))}
    todo = sorted(((pid, lid, q) for (lid, pid, b), q in lots(s).items()
                   if b == "" and pid in prods and locs[lid].kind != "TRANSIT"
                   and (product_ids is None or pid in product_ids)),
                  key=lambda x: (prods[x[0]].sku or "", locs[x[1]].full_code))
    out, codes = [], {}
    for pid, lid, q in todo:
        if pid not in codes:
            codes[pid] = next_batch(s)
        loc = locs[lid]
        kw = _new_op({"user": user, "note": "Partisiz stoğa parti kodu verildi"})
        move(s, "BATCH_ASSIGN", pid, q, loc, None, batch="", **kw)                 # deduct from unlotted
        move(s, "BATCH_ASSIGN", pid, q, None, loc, batch=codes[pid], **kw)          # add with a code to the same location
        out.append((prods[pid].sku, loc.full_code, codes[pid], q))
    return out


@authz.needs("adjust", StockError)
def adjust_to(s, product_id, addr, counted: float, batch: str | None = None, **kw):
    """Count adjustment: writes a difference movement according to the counted quantity. Returns None if there is no
    difference.

    With batch only that lot's quantity is adjusted. Without it the location total is the basis:
    a surplus is added unlotted, a shortage is deducted from the oldest lot.
    """
    loc = get_location(s, addr)
    if counted < 0:
        raise StockError("Sayılan miktar negatif olamaz")
    delta = units.norm(counted - balance(s, product_id, loc.id, None if batch is None else norm_batch(batch)))
    if delta == 0:
        return None
    if delta > 0:     # surplus: added to the given lot; without a lot the system assigns a new code
        code = norm_batch(batch) if batch is not None else next_batch(s, kw.get("ts"))
        return move(s, "ADJUST", product_id, delta, None, loc, batch=code, **_new_op(kw))
    return _out(s, "ADJUST", product_id, -delta, loc, None, batch, **kw)


@authz.needs("stock_correct", StockError)
def correction_locations(s: Session, product_id: int) -> list[dict]:
    """Eligible correction destinations with their positive lot balances."""
    product = s.get(Product, product_id)
    if product is None or not product.active:
        raise StockError("Ürün bulunamadı veya pasif")
    by_address = defaultdict(list)
    for row in stock_rows(s, product_id, by_batch=True):
        if row["qty"] > 0:
            by_address[row["location"]].append({"batch": row["batch"], "label": batch_label(row["batch"]),
                                                "qty": row["qty"]})
    shelves = allowed_targets(s, product_id, "ANA")
    locations = [{"address": loc["full"], "wh": "ANA", "lots": by_address.get(loc["full"], [])}
                 for loc in list_locations(s, "ANA", {"NORMAL", "GIRIS"})
                 if loc["kind"] == "GIRIS" or shelves is None or loc["full"] in shelves or loc["full"] in by_address]
    locations.append({"address": SMALL_STOCK, "wh": "KUCUK", "lots": by_address.get(SMALL_STOCK, [])})
    return locations


@authz.needs("stock_correct", StockError)
def correct_stock(s, product_id: int, addr: str, batch: str | None, quantity: float, expected: float,
                  reason: str, expiry: date | None = None) -> Movement | None:
    """Correct one lot, or add a new lot, with a checked starting balance."""
    actor = authz.actor()
    if actor is None or not actor[1]:
        raise StockError("Stok düzeltmek için yönetici olarak giriş yapın.")
    reason = " ".join(reason.split())
    if not reason or len(reason) > 200:
        raise StockError("Düzeltme gerekçesini yazın (en çok 200 karakter).")
    if not math.isfinite(quantity) or quantity < 0:
        raise StockError("Geçerli bir stok miktarı girin.")
    loc = get_location(s, addr)
    if not (loc.full_code == SMALL_STOCK or loc.warehouse.code == "ANA" and loc.kind in {"NORMAL", "GIRIS"}):
        raise StockError("Ana depo rafını, ana depo girişini veya küçük depo stok alanını seçin.")
    if batch is not None:
        current = balance(s, product_id, loc.id, norm_batch(batch))
        if current <= 0 or units.norm(expected) != units.norm(current):
            raise StockError("Bu partinin stoğu değişti. Pencereyi yeniden açıp miktarı kontrol edin.")
        if expiry is not None:
            raise StockError("Mevcut partinin son kullanım tarihi stok düzeltmesinde değiştirilemez.")
    else:
        if units.norm(expected) != 0:
            raise StockError("Yeni partinin mevcut miktarı sıfır olmalı.")
        if quantity == 0:
            return None
        product = s.get(Product, product_id)
        if expiry is not None and product and product.has_expiry is False:
            raise StockError("Bu ürün SKT takibi olmadan kayıtlı.")
        batch = next_batch(s)
    return adjust_to(s, product_id, loc.full_code, quantity, batch, ref=CORRECTION_REF,
                     user=actor[1], note=reason, expiry=expiry)


def movement_label(movement: Movement) -> str:
    if movement.type == "ADJUST" and movement.ref == CORRECTION_REF:
        return "Stok düzeltme"
    return MOVEMENT_LABELS.get(movement.type, movement.type)


@authz.needs("operate", StockError)
def reverse_movement(s: Session, movement_id: int, user: str = "", note: str = "", op_id: str = "") -> Movement:
    """Undoes a movement: writes a new REVERSE record with source and target swapped (same lot).

    The record is not deleted (ledger principle). The undo's trace is kept in `ref = STORNO-<id>`,
    so the same movement cannot be undone twice. If there is not enough stock at the target it raises
    `InsufficientStock` — undo is blocked if the stock has already been consumed.
    """
    m = s.get(Movement, movement_id)
    if m is None:
        raise StockError("Hareket bulunamadı")
    if m.ref == CORRECTION_REF:
        authz.require("stock_correct", StockError)
    if m.ref == SMALL_RELOCATION:
        raise StockError("Küçük depo birleştirmesi geri alınamaz. Stok düzeltmesi için sayım kullanın.")
    if m.type == "RECEIVE" and m.ref == LOAD_REF:
        raise StockError("İlk yükleme kaydı geri alınamaz; miktarı sayımla düzeltin")
    marker = f"STORNO-{m.id}"
    if s.scalar(select(Movement.id).where(Movement.type == "REVERSE", Movement.ref == marker).limit(1)):
        raise StockError(f"#{m.id} no'lu hareket zaten geri alındı")
    from_loc = s.get(Location, m.to_loc_id) if m.to_loc_id else None
    to_loc = s.get(Location, m.from_loc_id) if m.from_loc_id else None
    if m.type in ("RETURN_OUT", "RETURN_IN"):
        # Returns before the separation were written to the shared path; that stock is now on the return path.
        old, new = get_location(s, TRANSFER_TRANSIT), get_location(s, RETURN_TRANSIT)
        from_loc = new if from_loc is not None and from_loc.id == old.id else from_loc
        to_loc = new if to_loc is not None and to_loc.id == old.id else to_loc
    if from_loc is not None and not from_loc.active and from_loc.warehouse.code == "KUCUK":
        from_loc = get_location(s, SMALL_STOCK)
    if to_loc is not None and not to_loc.active and to_loc.warehouse.code == "KUCUK":
        to_loc = get_location(s, SMALL_STOCK)
    if (from_loc is None and to_loc is None) or (from_loc is not None and to_loc is not None and from_loc.id == to_loc.id):
        raise StockError("Geri alınacak hareketin iki ucu aynı stok alanında veya adresi geçersiz")
    detail = f"#{m.id} no'lu {movement_label(m)} hareketi geri alındı"
    try:
        return move(s, "REVERSE", m.product_id, m.qty, from_loc, to_loc, batch=m.batch, op_id=op_id,
                    ref=marker, user=user, note=f"{note} · {detail}" if note else detail)
    except InsufficientStock as e:
        raise InsufficientStock(f"#{m.id} geri alınamıyor: {e}. Ürün o adresten sonraki bir işlemle çıkmış; "
                                f"önce o işlemi geri alın") from None


def movement_group(s: Session, m: Movement) -> list[Movement]:
    """Movements written together in one operation (same op_id): an issue split over lots, the Issue + Return-from-area
    records of Usage & return etc. They are all cancelled together."""
    if m.op_id:
        return list(s.scalars(select(Movement).where(Movement.op_id == m.op_id).order_by(Movement.id)))
    if m.type in ("ISSUE", "AREA_RETURN") and m.from_loc_id:   # Usage & return records from before op_id (old)
        loc = s.get(Location, m.from_loc_id)
        if loc is not None and loc.kind == "ALAN":
            # Heuristic matching only for old data; kept narrow so it never includes another operation by mistake:
            # same product, same area, same moment (ts), same user and an EMPTY operation id.
            return list(s.scalars(select(Movement).where(
                Movement.product_id == m.product_id, Movement.from_loc_id == m.from_loc_id, Movement.ts == m.ts,
                Movement.user == m.user, Movement.op_id == "",
                Movement.type.in_(("ISSUE", "AREA_RETURN"))).order_by(Movement.id)))
    return [m]


def reversed_ids(s: Session, ids) -> set[int]:
    """Those of the given movements that have been undone."""
    markers = {f"STORNO-{i}": i for i in ids}
    if not markers:
        return set()
    keys = list(markers)
    out = set()
    for offset in range(0, len(keys), 900):
        batch = keys[offset:offset + 900]
        refs = s.scalars(select(Movement.ref).where(Movement.type == "REVERSE", Movement.ref.in_(batch)))
        out.update(markers[ref] for ref in refs)
    return out


# Undo reasons (standard list: a per-reason report cannot be built from free text). Written to the movement's note.
CANCEL_REASONS = ["Yanlış ürün", "Yanlış miktar", "Yanlış adres / raf", "Yanlış parti", "Mükerrer kayıt",
                  "İşlem yapılmadı (vazgeçildi)", "Diğer"]
QUICK_UNDO = "Hemen geri alındı (yanlış giriş)"      # "Undo" in the notification right after saving


@authz.needs("operate", StockError)
def cancel_operation(s: Session, movement_id: int, user: str, any_user: bool = False, note: str = "") -> list[Movement]:
    """Cancels (undoes) an operation: closes the movement and the other movements of the same operation with counter-entries.

    With any_user=False (store clerk) only one's own operations from today can be undone.
    Undo records and system records cannot be cancelled. If one fails none is written
    (the caller's session is rolled back).
    """
    if any_user:                                   # the "anyone's operation" flag comes from the UI: its permission is checked in the service
        authz.require("cancel_any", StockError)
    m = s.get(Movement, movement_id)
    if m is None:
        raise StockError("Hareket bulunamadı")
    if m.type == "REVERSE":
        raise StockError("Geri alma kaydı tekrar geri alınamaz. Yanlışlıkla geri aldıysanız işlemi aynı ürün, adres ve "
                         "miktarla yeniden girin; Hareketler'de iki kayıt da iz olarak kalır.")
    if m.type == "TRANSIT_SPLIT":
        raise StockError("Sistem kaydı geri alınamaz")
    if not any_user:
        if m.user != user:
            raise StockError("Yalnızca kendi yaptığınız işlemleri geri alabilirsiniz")
        if m.ts.date() != datetime.now().date():
            raise StockError("Önceki günlerin işlemlerini yalnızca yönetici veya depo sorumlusu geri alabilir")
    group = movement_group(s, m)
    done = reversed_ids(s, [x.id for x in group])
    if len(done) == len(group):
        raise StockError(f"#{m.id} no'lu işlem zaten geri alınmış")
    op = uuid.uuid4().hex
    _log.info("CANCEL #%s (%s, %d movements) | user=%s", m.id, m.type, len(group), user)
    return [reverse_movement(s, x.id, user=user, note=note, op_id=op) for x in reversed(group) if x.id not in done]


# ---------------- critical stock rules ----------------
@authz.needs("rules", StockError)
def set_rule(s: Session, product_id: int, wh_code: str, min_qty: float, max_qty: float | None):
    wh = s.scalar(select(Warehouse).where(Warehouse.code == wh_code.upper()))
    rule = s.scalar(select(StockRule).where(StockRule.product_id == product_id, StockRule.warehouse_id == wh.id))
    if min_qty < 0 or (max_qty is not None and max_qty < min_qty):
        raise StockError("Min değer 0 veya üstü, max değer min değerden küçük olamaz")
    if rule:
        rule.min_qty, rule.max_qty = min_qty, max_qty
    else:
        s.add(StockRule(product_id=product_id, warehouse_id=wh.id, min_qty=min_qty, max_qty=max_qty))
    s.flush()


def enabled_rule():
    """An explicit zero minimum and zero target marks a depot where this item is not planned."""
    return or_(StockRule.min_qty != 0, StockRule.max_qty.is_(None), StockRule.max_qty != 0)


def get_rules(s: Session, *, include_disabled: bool = False) -> dict[tuple[int, str], tuple[float, float | None]]:
    whs = {w.id: w.code for w in s.scalars(select(Warehouse))}
    query = select(StockRule)
    if not include_disabled:
        query = query.where(enabled_rule())
    return {(r.product_id, whs[r.warehouse_id]): (units.norm(r.min_qty), None if r.max_qty is None else units.norm(r.max_qty))
            for r in s.scalars(query)}


def status_for(qty: float, min_qty: float, factor: float) -> str:
    return "KRİTİK" if qty <= min_qty else "UYARI" if qty <= min_qty * factor else "YETERLİ"


def clear_rule(s: Session, product_id: int, wh_code: str):
    wh = s.scalar(select(Warehouse).where(Warehouse.code == wh_code.upper()))
    rule = s.scalar(select(StockRule).where(StockRule.product_id == product_id, StockRule.warehouse_id == wh.id))
    if rule:
        s.delete(rule)


# ---------------- location-based operations (Address transfer / Stock adjustment pages) ----------------
def location_contents(s: Session, addr: str) -> list[dict]:
    """Every product × lot row in the location (by stock code, then oldest lot first)."""
    loc = get_location(s, addr)
    q = (select(StockBalance.product_id, StockBalance.batch, StockBalance.qty, Product)
         .join(Product, Product.id == StockBalance.product_id)
         .where(StockBalance.location_id == loc.id, StockBalance.qty > 0))
    rows = []
    for pid, batch, qty, p in s.execute(q):
        rows.append({"product_id": pid, "sku": p.sku or "", "code": p.code, "brand": p.brand, "name": p.title,
                     "unit": p.unit, "batch": batch, "qty": units.norm(qty)})
    batches_by_product = defaultdict(set)
    for r in rows:
        batches_by_product[r["product_id"]].add(r["batch"])
    keys = {pid: _fifo_key(_batch_age(s, pid, batches)) for pid, batches in batches_by_product.items()}
    rows.sort(key=lambda r: (r["sku"], keys[r["product_id"]](r["batch"])))
    return rows


@authz.needs("operate", StockError)
def move_address(s: Session, from_addr: str, to_addr: str, items: list[tuple[int, str, float]], **kw) -> list[Movement]:
    """Address transfer: moves the selected product × lot quantities to another location in one operation (one op_id,
    undone together). If the whole lot moves the code goes along; if only part, a sub-lot is created (single-location
    rule for lots). Source = target is not allowed: the stock is already in that location and cannot be put away twice."""
    if not items:
        raise StockError("Taşınacak satır seçilmedi")
    src, dst = get_location(s, from_addr), get_location(s, to_addr)
    if src.id == dst.id:
        raise StockError(f"Stok zaten {src.full_code} adresinde; aynı adrese ikinci kez adreslenemez")
    kw = _new_op(kw)
    out = []
    fifo = {pid: {b: i for i, (b, _) in enumerate(batches_at(s, pid, src.id))} for pid in {row[0] for row in items}}
    for pid, batch, qty in sorted(items, key=lambda row: (row[0], fifo[row[0]].get(norm_batch(row[1]), float("inf")))):
        if units.norm(qty) <= 0:
            continue
        out.append(relocate(s, pid, qty, src.full_code, dst.full_code, batch=norm_batch(batch), **kw))
    if not out:
        raise StockError("Taşınacak miktar girilmedi")
    _log.info("ADDRESS TRANSFER | %s → %s | %s rows | operation=%s", src.full_code, dst.full_code, len(out),
              kw["op_id"][:8])
    return out


@authz.needs("adjust", StockError)
def count_address(s: Session, addr: str, counts: list[tuple[int, str | None, float]], **kw) -> list[Movement]:
    """Stock adjustment (location count): the counted quantity is written for each row, only rows with a difference become
    ADJUST movements; all in one operation (one op_id). batch None = a product not in the location was found → a new lot
    code is assigned."""
    kw = _new_op(kw)
    loc = get_location(s, addr)
    out = []
    for pid, batch, counted in counts:
        counted = units.norm(counted)
        if counted < 0:
            raise StockError("Sayılan miktar negatif olamaz")
        if batch is None:            # stock not in the system but found in the location: a new lot for the counted quantity
            if counted > 0:
                out.append(move(s, "ADJUST", pid, counted, None, loc, batch=next_batch(s, kw.get("ts")), **kw))
            continue
        m = adjust_to(s, pid, addr, counted, batch, **kw)
        if m is not None:
            out.append(m)
    if out:
        _log.info("LOCATION COUNT | %s | %s rows adjusted | operation=%s", addr, len(out), kw["op_id"][:8])
    return out
