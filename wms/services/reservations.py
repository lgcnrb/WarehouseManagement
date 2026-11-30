# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reserving parts for a work order (reservation).

A reservation does NOT MOVE stock (ledger and balance unchanged); it only shows the "reserved" quantity:
available = in the warehouse (shelf + receiving) − open reservations. A warning is shown when an issue to another work
order touches the reserved quantity. An issue to the same work order automatically marks the reservation as used.
"""
from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import log as applog, units
from ..errors import DomainError
from ..models import Location, Product, Reservation, StockBalance
from .. import authz

_log = applog.get("rezervasyon")
STATUS_TEXT = {"ACIK": "Açık", "KULLANILDI": "Kullanıldı", "IPTAL": "İptal"}


class ReservationError(DomainError):
    pass


def on_hand(s: Session, product_id: int | None = None) -> dict[int, float]:
    """Available physical stock in the warehouse (shelf + receiving area; excluding in transit and the equipment area)."""
    q = (select(StockBalance.product_id, StockBalance.qty).join(Location, Location.id == StockBalance.location_id)
         .where(StockBalance.qty > 0, Location.kind.in_(("NORMAL", "GIRIS"))))
    if product_id is not None:
        q = q.where(StockBalance.product_id == product_id)
    out: dict[int, float] = defaultdict(float)
    for pid, qty in s.execute(q):
        out[pid] += qty
    return {k: units.norm(v) for k, v in out.items()}


def reserved(s: Session, product_id: int | None = None, exclude_wo: str = "") -> dict[int, float]:
    q = select(Reservation.product_id, Reservation.qty, Reservation.work_order).where(Reservation.status == "ACIK")
    if product_id is not None:
        q = q.where(Reservation.product_id == product_id)
    out: dict[int, float] = defaultdict(float)
    for pid, qty, wo in s.execute(q):
        if exclude_wo and wo.strip().upper() == exclude_wo.strip().upper():
            continue
        out[pid] += qty
    return {k: units.norm(v) for k, v in out.items()}


def available(s: Session, product_id: int) -> float:
    return units.norm(on_hand(s, product_id).get(product_id, 0) - reserved(s, product_id).get(product_id, 0))


@authz.needs("plan", ReservationError)
def create(s: Session, product_id: int, qty: float, work_order: str, user: str, machine: str = "",
           needed: datetime | None = None, note: str = "") -> Reservation:
    qty = units.norm(qty)
    wo = " ".join((work_order or "").split()).upper()
    p = s.get(Product, product_id)
    if p is None:
        raise ReservationError("Ürün bulunamadı")
    if qty <= 0:
        raise ReservationError("Miktar 0'dan büyük olmalı")
    if units.is_count_unit(p.unit) and not units.is_whole(qty):
        raise ReservationError(f"{p.sku} '{p.unit}' ile sayılıyor; tam sayı girin")
    if not wo:
        raise ReservationError("İş emri no zorunlu")
    free = available(s, product_id)
    if qty > free:
        raise ReservationError(f"Ayrılabilir miktar {units.fmt(free)} {p.unit} (depodaki − başka işlere ayrılmış); "
                               f"{units.fmt(qty)} ayrılamaz. Eksik için sipariş açın.")
    r = Reservation(product_id=product_id, qty=qty, work_order=wo, machine=(machine or "").strip(), needed=needed,
                    user=user, note=(note or "").strip())
    s.add(r)
    s.flush()
    _log.info("RESERVATION | %s | %s %s | work order=%s | user=%s", r.id, units.fmt(qty), p.sku, wo, user)
    return r


@authz.needs("plan", ReservationError)
def set_status(s: Session, rid: int, status: str, user: str):
    r = s.get(Reservation, rid)
    if r is None or r.status != "ACIK":
        raise ReservationError("Bu rezervasyon açık değil")
    if status not in ("KULLANILDI", "IPTAL"):
        raise ReservationError("Geçersiz durum")
    r.status = status
    r.note = (r.note + f" · {STATUS_TEXT[status].lower()}: {user} {datetime.now():%d.%m.%Y %H:%M}").strip(" ·")


def issue_warning(s: Session, product_id: int, qty: float, work_order: str = "") -> str:
    """Warning text if the issue touches quantity reserved for other jobs (empty otherwise)."""
    other = reserved(s, product_id, exclude_wo=work_order).get(product_id, 0)
    if not other:
        return ""
    have = on_hand(s, product_id).get(product_id, 0)
    if units.norm(have - qty) >= other:
        return ""
    wos = sorted({r.work_order for r in s.scalars(select(Reservation).where(
        Reservation.product_id == product_id, Reservation.status == "ACIK"))
        if r.work_order.upper() != (work_order or "").strip().upper()})
    return (f"{units.fmt(other)} adet başka iş emirlerine ayrılmış ({', '.join(wos)}); bu çıkıştan sonra onlara "
            f"{units.fmt(max(0, have - qty))} kalır")


def fulfill(s: Session, product_id: int, qty: float, work_order: str):
    """An issue was made to the same work order: open reservations become used by the issued quantity (the rest is split)."""
    wo = " ".join((work_order or "").split()).upper()
    if not wo:
        return
    left = units.norm(qty)
    for r in s.scalars(select(Reservation).where(Reservation.product_id == product_id, Reservation.status == "ACIK",
                                                 Reservation.work_order == wo).order_by(Reservation.id)):
        if left <= 0:
            break
        if r.qty <= left:
            left = units.norm(left - r.qty)
            r.status = "KULLANILDI"
        else:
            r.qty = units.norm(r.qty - left)
            left = 0


def rows(s: Session, open_only: bool = True) -> list[dict]:
    q = select(Reservation, Product).join(Product, Product.id == Reservation.product_id).order_by(Reservation.id.desc())
    if open_only:
        q = q.where(Reservation.status == "ACIK")
    hand = on_hand(s)
    res = reserved(s)
    return [{"id": r.id, "product_id": p.id, "sku": p.sku, "name": p.title, "unit": p.unit, "qty": units.norm(r.qty),
             "work_order": r.work_order, "machine": r.machine, "needed": r.needed, "status": r.status,
             "status_text": STATUS_TEXT[r.status], "user": r.user, "note": r.note, "created": r.created_at,
             "on_hand": hand.get(p.id, 0), "reserved": res.get(p.id, 0),
             "short": r.status == "ACIK" and hand.get(p.id, 0) < res.get(p.id, 0),
             "late": bool(r.status == "ACIK" and r.needed and r.needed.date() < datetime.now().date())}
            for r, p in s.execute(q)]
