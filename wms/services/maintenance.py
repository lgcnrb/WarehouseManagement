# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Maintenance module: machines, machine–part links, equivalent parts, product photos and orders.

- Machine / line list: in usage records the machine is only chosen from this list; spelling differences
  ("Pres 3" / "pres3") do not split reports. Parts that fit a machine are defined by hand; a part is also learned as
  it is issued to a machine.
- Equivalent: two-way link; parts usable in place of an out-of-stock part are shown.
- Order: lines (product × quantity); the received quantity is not stored separately but computed from the 'Add stock'
  movements linked to the order (an undone receipt drops automatically; the two records cannot drift apart).
"""
from datetime import date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from sqlalchemy import Integer, cast, func, select
from sqlalchemy.orm import Session

from .. import log as applog, units
from ..config import DATA_DIR
from ..errors import DomainError
from ..models import Machine, MachinePart, Movement, Product, ProductAlt, PurchaseLine, PurchaseOrder
from . import stock
from .. import authz

_log = applog.get("bakim")
PHOTO_DIR = DATA_DIR / "foto"


class MaintenanceError(DomainError):
    pass


def _undone():
    return select(cast(func.substr(Movement.ref, 8), Integer)).where(Movement.type == "REVERSE")


# ---------------------------------------------------------------- machines
def norm_name(name: str) -> str:
    return " ".join((name or "").split())


def list_machines(s: Session, active_only: bool = False) -> list[dict]:
    q = select(Machine).order_by(Machine.line, Machine.name)
    if active_only:
        q = q.where(Machine.active.is_(True))
    counts = dict(s.execute(select(MachinePart.machine_id, func.count()).group_by(MachinePart.machine_id)).all())
    return [{"id": m.id, "name": m.name, "line": m.line, "note": m.note, "active": m.active,
             **{k: getattr(m, k) or "" for k in MACHINE_INFO}, "photo": m.photo if m.photo and machine_photo_path(m) else "", "plate": m.plate,
             "parts": counts.get(m.id, 0)} for m in s.scalars(q)]


def line_names(s: Session) -> list[str]:
    """Production lines in use (for the line list in the machine form and the line filter)."""
    return [x for x in s.scalars(select(Machine.line).distinct().order_by(Machine.line)) if x]


def report_machines(s: Session) -> list[dict]:
    """Offer the current machine name on every line where that machine recorded usage."""
    current = dict(s.execute(select(Machine.id, Machine.name)).all())
    choices = set(s.execute(select(Machine.name, Machine.line)))
    history = select(Movement.machine_id, Movement.ref, Movement.machine_line).where(
        Movement.type.in_(("ISSUE", "RETURN_USE")), Movement.ref != "").distinct()
    for mid, name, line in s.execute(history):
        choices.add((current.get(mid, name), line or ""))
    return [{"name": name, "line": line} for name, line in sorted(choices)]


def machine_names(s: Session) -> list[str]:
    return [m.name for m in s.scalars(select(Machine).where(Machine.active.is_(True)).order_by(Machine.name))]


def get_machine(s: Session, name: str) -> Machine | None:
    """Machine by name (ignoring case and whitespace differences)."""
    name = norm_name(name)
    if not name:
        return None
    exact = s.scalar(select(Machine).where(Machine.name == name))
    if exact is not None:
        return exact
    folded = name.casefold()
    return next((m for m in s.scalars(select(Machine)) if m.name.casefold() == folded), None)


MACHINE_INFO = ("station", "maker", "model", "serial")   # optional identity fields (information only)
# the nameplate is a flexible property list: services/nameplate, Machine.plate


@authz.needs("catalog", MaintenanceError)
def save_machine(s: Session, machine_id: int | None, name: str, line: str = "", note: str = "",
                 active: bool = True, user: str = "", plate: dict | None = None, **info) -> Machine:
    """info: station (place on the line), maker, model, serial — information only; omitted ones keep their value."""
    unknown = set(info) - set(MACHINE_INFO)
    if unknown:
        raise MaintenanceError(f"Bilinmeyen makine alanı: {', '.join(sorted(unknown))}")
    name = norm_name(name)
    if not name:
        raise MaintenanceError("Makine adı boş olamaz")
    other = get_machine(s, name)
    if other is not None and other.id != machine_id:
        raise MaintenanceError(f"'{other.name}' adında bir makine zaten var")
    m = s.get(Machine, machine_id) if machine_id else Machine()
    if machine_id and m is None:
        raise MaintenanceError("Makine bulunamadı")
    old, old_line = m.name, m.line
    line = norm_name(line)
    if line:
        line = next((existing for existing in line_names(s) if existing.casefold() == line.casefold()), line)
    m.name, m.line, m.note, m.active = name, line, (note or "").strip(), active
    for k, v in info.items():
        setattr(m, k, norm_name(v or ""))
    if plate is not None:                    # nameplate rows (None = keep)
        from . import nameplate
        try:
            m.plate = nameplate.clean(s, plate)
        except ValueError as e:
            raise MaintenanceError(str(e)) from e
    if not machine_id:
        s.add(m)
    s.flush()
    if machine_id and (old, old_line) != (m.name, m.line):
        from . import auth
        auth.audit(s, user, "MACHINE_SAVE", f"#{m.id} · {old} ({old_line or '—'}) → {m.name} ({m.line or '—'})")
    _log.info("MACHINE %s | %s%s | user=%s", "UPDATED" if machine_id else "NEW", name,
              f" (old: {old})" if machine_id and old != name else "", user or "-")
    return m


@authz.needs("catalog", MaintenanceError)
def archive_machine(s: Session, machine_id: int, user: str = ""):
    from . import auth
    machine = s.get(Machine, machine_id)
    if machine is None:
        raise MaintenanceError("Makine bulunamadı")
    if machine.active:
        machine.active = False
        auth.audit(s, user, "MACHINE_SAVE", f"#{machine.id} · {machine.name} · pasife alındı")


def machine_parts(s: Session, machine_id: int) -> list[dict]:
    """Parts that fit the machine: available stock, usage count, last replacement, average replacement interval."""
    m = s.get(Machine, machine_id)
    if m is None:
        return []
    avail = {}
    for (pid, _wh), q in stock.available_map(s).items():
        avail[pid] = avail.get(pid, 0) + q
    uses = {}
    q = (select(Movement.product_id, Movement.ts).where(Movement.type == "ISSUE", ((Movement.machine_id == m.id) |
            (Movement.machine_id.is_(None) & (Movement.ref == m.name))),
                                                        Movement.id.not_in(_undone())).order_by(Movement.ts))
    for pid, ts in s.execute(q):
        uses.setdefault(pid, []).append(ts)
    rows = []
    for mp, p in s.execute(select(MachinePart, Product).join(Product, Product.id == MachinePart.product_id)
                           .where(MachinePart.machine_id == machine_id)):
        ts = uses.get(p.id, [])
        gaps = [(b - a).days for a, b in zip(ts, ts[1:])]
        nxt, left, status = replacement_due(mp.interval_days, ts[-1] if ts else None, mp.created_at)
        rows.append({"product_id": p.id, "sku": p.sku or "", "name": p.title, "code": p.code, "unit": p.unit,
                     "available": units.norm(avail.get(p.id, 0)), "uses": len(ts), "last": ts[-1] if ts else None,
                     "avg_days": round(sum(gaps) / len(gaps)) if gaps else None, "source": mp.source,
                     "interval": mp.interval_days, "next": nxt, "days_left": left, "status": status})
    rows.sort(key=lambda r: (r["sku"]))
    return rows


def warn_days(interval: int) -> int:
    """How many days before the planned replacement it is 'approaching': a fifth of the interval, 3 – 14 days."""
    return max(3, min(14, interval // 5))


def replacement_due(interval: int | None, last: datetime | None, since: datetime | None,
                    today: date | None = None) -> tuple[date | None, int | None, str]:
    """(next replacement, days left, status) for a planned interval. The interval counts from the last replacement
    (issue to that machine) or, if never replaced, from when the part was linked to the machine.
    status: GECİKTİ (passed) | YAKLAŞIYOR (within the warning days) | NORMAL | PERİYODİK DEĞİL | '' (not set)."""
    if interval is None:
        return None, None, ""
    if interval <= 0:
        return None, None, "PERİYODİK DEĞİL"
    base = (last or since or datetime.now()).date()
    nxt = base + timedelta(days=interval)
    left = (nxt - (today or date.today())).days
    return nxt, left, ("GECİKTİ" if left < 0 else "YAKLAŞIYOR" if left <= warn_days(interval) else "NORMAL")


@authz.needs("catalog", MaintenanceError)
def set_part_interval(s: Session, machine_id: int, product_id: int, days: int | None, user: str = ""):
    """Planned replacement interval of a part on a machine: None = not set, 0 = not periodic, N = every N days."""
    mp = s.scalar(select(MachinePart).where(MachinePart.machine_id == machine_id, MachinePart.product_id == product_id))
    if mp is None:
        raise MaintenanceError("Parça bu makineye bağlı değil")
    if days is not None and (int(days) < 0 or int(days) > 3650):
        raise MaintenanceError("Değişim aralığı 0 – 3650 gün olmalı")
    mp.interval_days = None if days is None else int(days)
    m, p = s.get(Machine, machine_id), s.get(Product, product_id)
    from . import auth
    auth.audit(s, user, "MACHINE_SAVE", f"{m.name if m else machine_id} · {p.sku if p else product_id}: değişim aralığı "
               + ("belirtilmedi" if days is None else "periyodik değil" if int(days) == 0 else f"{int(days)} gün"))


def due_replacements(s: Session, today: date | None = None) -> list[dict]:
    """Planned replacements that are approaching or overdue, on all active machines (most urgent first)."""
    if s.scalar(select(MachinePart.id).where(MachinePart.interval_days > 0).limit(1)) is None:
        return []                                            # nothing is planned: the history need not be read
    last: dict[tuple[int | str, int], datetime] = {}
    q = (select(Movement.machine_id, Movement.ref, Movement.product_id, func.max(Movement.ts))
         .where(Movement.type == "ISSUE", Movement.ref != "", Movement.id.not_in(_undone()))
         .group_by(Movement.machine_id, Movement.ref, Movement.product_id))
    for mid, ref, pid, ts in s.execute(q):
        key = (mid or (ref or "").strip().casefold(), pid)
        last[key] = max(last.get(key, ts), ts)
    out = []
    for mp, m, p in s.execute(select(MachinePart, Machine, Product)
                              .join(Machine, Machine.id == MachinePart.machine_id)
                              .join(Product, Product.id == MachinePart.product_id)
                              .where(MachinePart.interval_days > 0, Machine.active.is_(True))):
        dates = [last[key] for key in ((m.id, p.id), (m.name.casefold(), p.id)) if key in last]
        nxt, left, status = replacement_due(mp.interval_days, max(dates, default=None), mp.created_at, today)
        if status in ("GECİKTİ", "YAKLAŞIYOR"):
            out.append({"machine_id": m.id, "machine": m.name, "product_id": p.id, "sku": p.sku or "", "name": p.title,
                        "interval": mp.interval_days, "next": nxt, "days_left": left, "status": status})
    out.sort(key=lambda r: r["days_left"])
    return out


@authz.needs("catalog", MaintenanceError)
def set_machine_parts(s: Session, machine_id: int, product_ids: list[int], user: str = ""):
    have = {mp.product_id: mp for mp in s.scalars(select(MachinePart).where(MachinePart.machine_id == machine_id))}
    want = set(product_ids)
    for pid, mp in have.items():
        if pid not in want:
            s.delete(mp)
    for pid in want - set(have):
        s.add(MachinePart(machine_id=machine_id, product_id=pid, source="elle"))
    s.flush()


def learn_part(s: Session, machine_name: str, product_id: int):
    """A part was issued to a machine: if there is no machine–part link, one is added with source 'usage'."""
    m = get_machine(s, machine_name)
    if m is None:
        return
    if not s.scalar(select(MachinePart.id).where(MachinePart.machine_id == m.id, MachinePart.product_id == product_id)):
        s.add(MachinePart(machine_id=m.id, product_id=product_id, source="kullanım"))
        s.flush()


def parts_of(s: Session, machine_name: str) -> set[int]:
    m = get_machine(s, machine_name)
    if m is None:
        return set()
    return set(s.scalars(select(MachinePart.product_id).where(MachinePart.machine_id == m.id)))


def machines_of(s: Session, product_id: int) -> list[str]:
    return list(s.scalars(select(Machine.name).join(MachinePart, MachinePart.machine_id == Machine.id)
                          .where(MachinePart.product_id == product_id).order_by(Machine.name)))


def machine_places(s: Session, product_id: int) -> list[dict]:
    """The machines a part is used on, with their line and station (in line order)."""
    q = (select(Machine.name, Machine.line, Machine.station).join(MachinePart, MachinePart.machine_id == Machine.id)
         .where(MachinePart.product_id == product_id).order_by(Machine.line, Machine.station, Machine.name))
    return [{"name": n, "line": line or "", "station": station or ""} for n, line, station in s.execute(q)]


def receivers(s: Session, limit: int = 200) -> list[str]:
    """People who received parts before + users' names (suggestion list)."""
    from ..models import User
    names = list(s.scalars(select(Movement.receiver).where(Movement.receiver != "").group_by(Movement.receiver)
                           .order_by(func.max(Movement.id).desc()).limit(limit)))
    for u in s.scalars(select(User.full_name).where(User.active.is_(True))):
        if u and u not in names:
            names.append(u)
    return names


# ---------------------------------------------------------------- muadil
def alternatives(s: Session, product_id: int) -> list[dict]:
    avail = {}
    for (pid, _wh), q in stock.available_map(s).items():
        avail[pid] = avail.get(pid, 0) + q
    q = (select(Product).join(ProductAlt, ProductAlt.alt_id == Product.id)
         .where(ProductAlt.product_id == product_id).order_by(Product.sku))
    return [{"id": p.id, "sku": p.sku or "", "name": p.title, "code": p.code, "unit": p.unit,
             "available": units.norm(avail.get(p.id, 0))} for p in s.scalars(q)]


@authz.needs("catalog", MaintenanceError)
def set_alternatives(s: Session, product_id: int, skus: list[str]) -> list[str]:
    """Sets the equivalents by stock code (two-way). An unknown code raises an error."""
    want = set()
    for code in skus:
        code = code.strip().upper()
        if not code:
            continue
        p = s.scalar(select(Product).where(Product.sku == code))
        if p is None:
            raise MaintenanceError(f"Muadil stok kodu bulunamadı: {code}")
        if p.id != product_id:
            want.add(p.id)
    have = set(s.scalars(select(ProductAlt.alt_id).where(ProductAlt.product_id == product_id)))
    for alt in have - want:
        s.execute(ProductAlt.__table__.delete().where(
            ((ProductAlt.product_id == product_id) & (ProductAlt.alt_id == alt)) |
            ((ProductAlt.product_id == alt) & (ProductAlt.alt_id == product_id))))
    for alt in want - have:
        for a, b in ((product_id, alt), (alt, product_id)):
            if not s.scalar(select(ProductAlt.id).where(ProductAlt.product_id == a, ProductAlt.alt_id == b)):
                s.add(ProductAlt(product_id=a, alt_id=b))
    s.flush()
    return [a["sku"] for a in alternatives(s, product_id)]


# ---------------------------------------------------------------- photo
PHOTO_FIELDS = {1: "photo", 2: "photo2", 3: "photo3"}            # product: main photo, label, supplier's label
PHOTO_SIZE = {1: 1000, 2: 1600, 3: 1600}                         # px: the text on a label must stay readable


def photo_path(p: Product | dict | None, slot: int = 1) -> Path | None:
    """The product's photo file (slot 1 = main photo, 2 and 3 = the others); None if there is none."""
    field = PHOTO_FIELDS[slot]
    name = (p.get(field) if isinstance(p, dict) else getattr(p, field, "")) if p else ""
    if not name:
        return None
    f = PHOTO_DIR / name
    return f if f.exists() else None


@authz.needs("catalog", MaintenanceError)
def set_photo(s: Session, product_id: int, src: str | Path | None, slot: int = 1) -> str:
    """Copies the photo into the data folder, scaled down (PHOTO_SIZE, JPEG); None = remove. Returns the file name."""
    p = s.get(Product, product_id)
    if p is None:
        raise MaintenanceError("Ürün bulunamadı")
    field = PHOTO_FIELDS[slot]
    old = photo_path(p, slot)
    if src is None:
        setattr(p, field, "")
        if old:
            old.unlink(missing_ok=True)
        return ""
    name = _store_photo(src, f"product_{p.id}_{slot}", PHOTO_SIZE[slot])
    setattr(p, field, name)
    if old:
        old.unlink(missing_ok=True)
    return name


def _store_photo(src, stem: str, size: int) -> str:
    """Copies an image into the data folder as JPEG (at most `size` px); returns the file name."""
    from PIL import Image, ImageOps
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    try:
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    except Exception as e:  # noqa: BLE001 — a corrupt / unsupported file is explained to the user
        raise MaintenanceError(f"Fotoğraf açılamadı: {e}") from e
    im.thumbnail((size, size))
    name = f"{stem}_{uuid4().hex}.jpg"
    im.save(PHOTO_DIR / name, "JPEG", quality=85)
    return name


def machine_photo_path(m: Machine | dict | None) -> Path | None:
    """The machine's nameplate photo; None if there is none."""
    name = (m.get("photo") if isinstance(m, dict) else getattr(m, "photo", "")) if m else ""
    f = PHOTO_DIR / name if name else None
    return f if f and f.exists() else None


@authz.needs("catalog", MaintenanceError)
def set_machine_photo(s: Session, machine_id: int, src: str | Path | None) -> str:
    """Nameplate photo of a machine (kept larger so the plate stays readable); None = remove."""
    m = s.get(Machine, machine_id)
    if m is None:
        raise MaintenanceError("Makine bulunamadı")
    old = machine_photo_path(m)
    m.photo = _store_photo(src, f"machine_{m.id}", 1600) if src is not None else ""
    if old:
        old.unlink(missing_ok=True)
    return m.photo


# ---------------------------------------------------------------- orders
STATUS_TEXT = {"ACIK": "Açık", "KISMI": "Kısmen geldi", "TAMAM": "Tamamlandı", "KAPALI": "Kapatıldı",
               "IPTAL": "İptal"}


def next_order_no(s: Session) -> str:
    y = datetime.now().year
    nums = [int(n.rsplit("-", 1)[1]) for n in s.scalars(select(PurchaseOrder.no).where(PurchaseOrder.no.like(f"SIP-{y}-%")))
            if n.rsplit("-", 1)[1].isdigit()]
    return f"SIP-{y}-{(max(nums) + 1 if nums else 1):04d}"


def create_order(s: Session, lines: list[tuple[int, float]], supplier: str = "", expected: datetime | None = None,
                 note: str = "", user: str = "") -> PurchaseOrder:
    merged: dict[int, float] = {}
    for pid, q in lines:
        q = units.norm(q)
        if q > 0:
            merged[pid] = units.norm(merged.get(pid, 0) + q)
    if not merged:
        raise MaintenanceError("Siparişte en az bir ürün ve miktar olmalı")
    for pid, q in merged.items():
        p = s.get(Product, pid)
        if p is None:
            raise MaintenanceError("Ürün bulunamadı")
        if units.is_count_unit(p.unit) and not units.is_whole(q):
            raise MaintenanceError(f"{p.sku} '{p.unit}' ile sayılıyor; miktar tam sayı olmalı")
    o = PurchaseOrder(no=next_order_no(s), supplier=(supplier or "").strip(), expected=expected,
                      note=(note or "").strip(), user=user)
    s.add(o)
    s.flush()
    for pid, q in merged.items():
        s.add(PurchaseLine(order_id=o.id, product_id=pid, qty=q))
    s.flush()
    _log.info("ORDER | %s | %s lines | %s | user=%s", o.no, len(merged), o.supplier or "-", user or "-")
    return o


def _received(s: Session, order_nos: list[str] | None = None) -> dict[tuple[str, int], float]:
    q = (select(Movement.order_no, Movement.product_id, func.sum(Movement.qty))
         .where(Movement.type == "RECEIVE", Movement.order_no != "", Movement.id.not_in(_undone()))
         .group_by(Movement.order_no, Movement.product_id))
    if order_nos is not None:
        q = q.where(Movement.order_no.in_(order_nos))
    return {(no, pid): units.norm(v or 0) for no, pid, v in s.execute(q)}


def _status(o: PurchaseOrder, lines: list[dict]) -> str:
    if o.status in ("IPTAL", "KAPALI"):
        return o.status
    if lines and all(l["received"] >= l["qty"] for l in lines):
        return "TAMAM"
    if any(l["received"] > 0 for l in lines):
        return "KISMI"
    return "ACIK"


def orders(s: Session, open_only: bool = False) -> list[dict]:
    """Orders with their lines: received / remaining computed, status, delay."""
    os_ = list(s.scalars(select(PurchaseOrder).order_by(PurchaseOrder.id.desc())))
    rec = _received(s, [o.no for o in os_])
    prods = {p.id: p for p in s.scalars(select(Product))}
    by_order: dict[int, list] = {}
    for l in s.scalars(select(PurchaseLine)):
        p = prods.get(l.product_id)
        by_order.setdefault(l.order_id, []).append(
            {"product_id": l.product_id, "sku": p.sku if p else "", "name": p.title if p else "", "unit": p.unit if p else "",
             "qty": units.norm(l.qty), "received": 0.0})
    out = []
    now = datetime.now()
    for o in os_:
        lines = by_order.get(o.id, [])
        for l in lines:
            l["received"] = rec.get((o.no, l["product_id"]), 0.0)
            l["remaining"] = units.norm(max(0.0, l["qty"] - l["received"]))
        st = _status(o, lines)
        late = bool(o.expected and st in ("ACIK", "KISMI") and o.expected.date() < now.date())
        d = {"id": o.id, "no": o.no, "supplier": o.supplier, "status": st, "status_text": STATUS_TEXT[st],
             "expected": o.expected, "late": late, "note": o.note, "user": o.user, "created": o.created_at,
             "lines": lines, "qty": units.norm(sum(l["qty"] for l in lines)),
             "received": units.norm(sum(min(l["received"], l["qty"]) for l in lines))}
        if not open_only or st in ("ACIK", "KISMI"):
            out.append(d)
    return out


def on_order(s: Session) -> dict[int, float]:
    """Quantity per product still expected on open orders."""
    out: dict[int, float] = {}
    for o in orders(s, open_only=True):
        for l in o["lines"]:
            if l["remaining"] > 0:
                out[l["product_id"]] = units.norm(out.get(l["product_id"], 0) + l["remaining"])
    return out


def open_orders_for(s: Session, product_id: int) -> list[dict]:
    """Open orders waiting for this product (chosen in Add stock)."""
    out = []
    for o in orders(s, open_only=True):
        for l in o["lines"]:
            if l["product_id"] == product_id and l["remaining"] > 0:
                out.append({"no": o["no"], "supplier": o["supplier"], "remaining": l["remaining"], "late": o["late"]})
    return out


def suggested_lines(s: Session) -> list[dict]:
    """Suggestions to add to an order: items at warning / critical level in the main warehouse; suggestion = target
    (otherwise 2 × min) − current − waiting on open orders. Shortages in the line-side store are covered by transfer
    and are not part of the purchase suggestion."""
    from ..config import WARNING_FACTOR
    from ..db import get_setting
    from . import reports
    factor = float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
    pending = on_order(s)
    prods = {p.id: p for p in s.scalars(select(Product))}
    out = []
    for c in reports.critical_items(s, factor):
        if c["wh"] != "ANA" or c["status"] == "YETERLİ":
            continue
        target = c["max"] or c["min"] * 2
        need = units.norm(target - c["qty"] - pending.get(c["product_id"], 0))
        p = prods[c["product_id"]]
        if units.is_count_unit(p.unit):
            need = float(-(-need // 1))
        if need > 0:
            out.append({"product_id": p.id, "sku": p.sku or "", "name": p.title, "unit": p.unit, "qty": need,
                        "status": c["status"], "have": c["qty"], "on_order": pending.get(p.id, 0)})
    return out


def set_order_status(s: Session, order_id: int, status: str, user: str = ""):
    if status not in ("ACIK", "KAPALI", "IPTAL"):
        raise MaintenanceError("Geçersiz durum")
    o = s.get(PurchaseOrder, order_id)
    if o is None:
        raise MaintenanceError("Sipariş bulunamadı")
    if status == "IPTAL" and any(v > 0 for (no, _), v in _received(s, [o.no]).items()):
        raise MaintenanceError(f"{o.no} için mal gelmiş; iptal edilemez, 'Kapat' kullanın")
    o.status = status
    _log.info("ORDER STATUS | %s → %s | user=%s", o.no, status, user or "-")


def check_receipt_order(s: Session, order_no: str, product_id: int, qty: float):
    """When Add stock is linked to an order: is the order open, is the product on the order, is it not over-received."""
    o = s.scalar(select(PurchaseOrder).where(PurchaseOrder.no == order_no))
    if o is None:
        raise MaintenanceError(f"Sipariş bulunamadı: {order_no}")
    d = next(x for x in orders(s) if x["id"] == o.id)
    if d["status"] not in ("ACIK", "KISMI"):
        raise MaintenanceError(f"{order_no} siparişi {d['status_text'].lower()}; mal bağlanamaz")
    line = next((l for l in d["lines"] if l["product_id"] == product_id), None)
    if line is None:
        raise MaintenanceError(f"Bu ürün {order_no} siparişinde yok")
    return line
