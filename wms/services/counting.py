# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Counting: count order → blind count → single approval.

Flow
1. An engineer / administrator OPENS A COUNT for shelf / shelves (status OPEN). A shelf without an open count cannot
   be counted.
2. The operator picks an open count (Counting screen or field terminal), enters what is on the shelf (blind: the
   system quantity is not shown) and submits (COUNTED). With no difference the count closes by itself (CLOSED).
3. The opening side (engineer / administrator) sees the differences: 'Approve and apply to stock' or 'Recount'.

Stock accuracy rules
- Stock does NOT CHANGE until submitted and approved. An uncounted row cannot be submitted ("not counted" is never 0).
- Every row stores the system quantity at the time of counting; the difference is computed from it.
- The approver cannot be the counter (two-person rule).
- If stock changed after the count by the time of approval, that row is NOT APPLIED (STALE) and a new count is opened
  for the shelf automatically — an old count can never corrupt current stock.
"""
from collections import defaultdict
from datetime import datetime, timedelta
from math import isfinite

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import log as applog, units
from ..errors import DomainError
from ..models import Location, Product, StockCount, StockCountLine
from . import stock
from .. import authz

_log = applog.get("sayim")
STATUS_TEXT = {"OK": "Fark yok", "POSTED": "İşlendi", "PENDING": "Onay bekliyor", "APPROVED": "İşlendi",
               "REJECTED": "Yeniden sayıldı", "STALE": "Yeniden sayılmalı", "UNDONE": "Geri alındı"}
COUNT_TEXT = {"OPEN": "Sayılacak", "COUNTED": "Onay bekliyor", "CLOSED": "Kapandı", "CANCELLED": "İptal"}
COUNTABLE = ("NORMAL", "GIRIS")


class CountError(DomainError):
    pass


def _get(s: Session, count_id: int) -> StockCount:
    cnt = s.get(StockCount, count_id)
    if cnt is None:
        raise CountError("Sayım bulunamadı")
    return cnt


# ---------------------------------------------------------------- 1. open count
@authz.needs("adjust", CountError)
def open_counts(s: Session, addrs: list[str], user: str, note: str = "") -> list[int]:
    """Opens a count order for shelves. A shelf with an open / pending-approval count is skipped. Returns the opened count ids."""
    out = []
    busy = {c.location_id for c in s.scalars(select(StockCount).where(StockCount.status.in_(("OPEN", "COUNTED"))))}
    for addr in dict.fromkeys(a.strip().upper() for a in addrs if a and a.strip()):
        loc = stock.get_location(s, addr)
        if loc.kind not in COUNTABLE:
            raise CountError(f"{addr}: yalnız raf veya giriş alanı sayılır")
        if loc.id in busy:
            continue
        cnt = StockCount(location_id=loc.id, status="OPEN", opened_by=user, user="", note=(note or "").strip())
        s.add(cnt)
        s.flush()
        busy.add(loc.id)
        out.append(cnt.id)
    if out:
        _log.info("COUNT OPENED | %s shelves | opened by=%s", len(out), user)
    return out


@authz.needs("adjust", CountError)
def cancel(s: Session, count_id: int, user: str, note: str = "") -> str:
    """Closes a count that is not needed; stock never changes. A count waiting for approval is closed without its
    differences (the approver's right). The shelf is free for operations again. Returns the status it had."""
    cnt = _get(s, count_id)
    if cnt.status not in ("OPEN", "COUNTED"):
        raise CountError("Bu sayım zaten kapanmış")
    was, now, note = cnt.status, datetime.now(), " ".join((note or "").split())
    if was == "COUNTED":
        authz.require("approve", CountError)
        for ln in s.scalars(select(StockCountLine).where(StockCountLine.count_id == cnt.id,
                                                         StockCountLine.status == "PENDING")):
            ln.status, ln.decided_by, ln.decided_at, ln.decision_note = "REJECTED", user, now, note or "İşlenmeden kapatıldı"
    cnt.status, cnt.closed_by, cnt.closed_at = "CANCELLED", user, now
    loc = s.get(Location, cnt.location_id)
    from .auth import audit
    audit(s, user, "COUNT_CANCEL", f"Sayım #{cnt.id} {loc.full_code} kapatıldı"
                                   + (", farklar işlenmedi" if was == "COUNTED" else "") + (f": {note}" if note else ""))
    return was


def open_list(s: Session) -> list[dict]:
    """Counts waiting to be counted (the operator's work list)."""
    q = (select(StockCount, Location).join(Location, Location.id == StockCount.location_id)
         .where(StockCount.status == "OPEN").order_by(StockCount.id))
    items = defaultdict(int)
    for (lid, _p, _b), qty in stock.lots(s).items():
        if qty > 0:
            items[lid] += 1
    return [{"id": c.id, "location": l.full_code, "opened_by": c.opened_by, "ts": c.created_at, "note": c.note,
             "items": items.get(l.id, 0)} for c, l in s.execute(q)]


def open_for(s: Session, addr: str) -> int | None:
    """Open count id for this shelf (None if there is none)."""
    loc = stock.get_location(s, addr)
    return s.scalar(select(StockCount.id).where(StockCount.location_id == loc.id, StockCount.status == "OPEN"))


def rows_to_count(s: Session, count_id: int) -> list[dict]:
    """Product × lot rows on the shelf (including the system quantity — the UI hides it in a blind count)."""
    cnt = _get(s, count_id)
    out = []
    for (lid, pid, b), q in stock.lots(s).items():
        if lid == cnt.location_id and q > 0:
            p = s.get(Product, pid)
            out.append({"pid": pid, "batch": b, "sku": p.sku, "ifs": p.ifs or "", "name": p.title, "unit": p.unit,
                        "system": units.norm(q)})
    out.sort(key=lambda r: (r["sku"], r["batch"]))
    return out


# ---------------------------------------------------------------- 2. count and submit
@authz.needs("count", CountError)
def submit(s: Session, count_id: int, lines: list[tuple[int, str | None, float]], user: str, note: str = "") -> dict:
    """lines: (product, lot | None = newly found product, counted). Stock does not change; differences go to approval.
    Returns {count_id, ok, diff}. With no difference the count closes."""
    cnt = _get(s, count_id)
    if cnt.status != "OPEN":
        raise CountError("Bu sayım zaten gönderilmiş veya kapanmış")
    if not lines:
        raise CountError("Sayılacak satır yok")
    loc = s.get(Location, cnt.location_id)
    expected = {(pid, batch) for lid, pid, batch in stock.lots(s) if lid == loc.id}
    keys = [(pid, stock.norm_batch(batch) if batch is not None else None) for pid, batch, _ in lines]
    if len(set(keys)) != len(keys):
        raise CountError("Aynı sayım satırı birden fazla kez gönderildi")
    if {(pid, batch) for pid, batch in keys if batch is not None} != expected:
        raise CountError("Raftaki bütün satırları sayın. Raf içeriği değiştiyse sayımı yenileyin.")
    definitions = stock.all_definitions(s) if any(batch is None for _, batch in keys) else {}
    res = {"count_id": cnt.id, "ok": 0, "diff": 0}
    entries = []
    for pid, batch, counted in lines:
        if not isfinite(counted):
            raise CountError("Geçerli bir miktar girin")
        counted = units.norm(counted)
        if counted < 0:
            raise CountError("Sayılan miktar negatif olamaz (sayılmayan satır gönderilemez)")
        p = s.get(Product, pid)
        if p is None:
            raise CountError("Ürün bulunamadı")
        if units.is_count_unit(p.unit) and not units.is_whole(counted):
            raise CountError(f"{p.sku} '{p.unit}' ile sayılıyor; tam sayı girin")
        is_new = batch is None
        if is_new and (not p.active or not stock.can_place(definitions, pid, loc.full_code, loc.kind)):
            raise CountError("Bulunan ürün bu rafa eklenemez")
        b = "" if is_new else stock.norm_batch(batch)
        system = 0.0 if is_new else stock.balance(s, pid, loc.id, b)
        line = StockCountLine(count_id=cnt.id, product_id=pid, batch=b, is_new=is_new, system_qty=system,
                              loc_total=stock.balance(s, pid, loc.id), counted_qty=counted)
        if units.norm(counted - system) == 0:
            line.status = "OK"
            res["ok"] += 1
        else:
            line.status = "PENDING"
            res["diff"] += 1
        entries.append(line)
    s.add_all(entries)
    cnt.user, cnt.counted_at = user, datetime.now()
    if note:
        cnt.note = ((cnt.note + " · ") if cnt.note else "") + note.strip()
    if res["diff"]:
        cnt.status = "COUNTED"
    else:
        cnt.status, cnt.closed_by, cnt.closed_at = "CLOSED", user, datetime.now()
    s.flush()
    _log.info("COUNT #%s SUBMITTED | %s | %s lines · %s differences | counted by=%s", cnt.id, loc.full_code, len(lines),
              res["diff"], user)
    return res


@authz.needs("count", CountError)
def open_and_submit(s: Session, addr: str, lines, counter: str, opener: str, note: str = "") -> dict | None:
    """Open + submit in one step (for sample data and tests). If the shelf has an open count it is used; if the shelf
    has a count pending approval, returns None."""
    cid = open_for(s, addr) or (open_counts(s, [addr], opener, note) or [None])[0]
    return submit(s, cid, lines, counter, note) if cid else None


# ---------------------------------------------------------------- 3. onay
def review_list(s: Session) -> list[dict]:
    """Counts pending approval and their difference rows."""
    q = (select(StockCount, Location).join(Location, Location.id == StockCount.location_id)
         .where(StockCount.status == "COUNTED").order_by(StockCount.id))
    out = []
    for c, l in s.execute(q):
        diffs = []
        for ln in s.scalars(select(StockCountLine).where(StockCountLine.count_id == c.id,
                                                         StockCountLine.status == "PENDING")):
            p = s.get(Product, ln.product_id)
            diffs.append({"id": ln.id, "sku": p.sku, "name": p.title, "unit": p.unit,
                          "batch": "" if ln.is_new else ln.batch, "is_new": ln.is_new,
                          "system": units.norm(ln.system_qty), "counted": units.norm(ln.counted_qty),
                          "diff": units.norm(ln.counted_qty - ln.system_qty)})
        out.append({"id": c.id, "location": l.full_code, "user": c.user, "opened_by": c.opened_by,
                    "ts": c.counted_at or c.created_at, "note": c.note, "lines": diffs})
    return out


def pending(s: Session) -> list[dict]:
    """Difference rows pending approval (email summary, dashboard)."""
    out = []
    for c in review_list(s):
        for ln in c["lines"]:
            out.append({**ln, "count_id": c["id"], "location": c["location"], "user": c["user"], "ts": c["ts"]})
    return out


def _stale(s: Session, ln: StockCountLine, loc_id: int) -> bool:
    if ln.is_new:
        return stock.balance(s, ln.product_id, loc_id) != units.norm(ln.loc_total)
    return stock.balance(s, ln.product_id, loc_id, ln.batch) != units.norm(ln.system_qty)


@authz.needs("approve", CountError)
def approve(s: Session, count_id: int, user: str, note: str = "") -> dict:
    """Applies the differences to stock and closes the count. A row that changed after the count is not applied; a new
    count is opened for that shelf. Returns {applied, stale, reopened}."""
    cnt = _get(s, count_id)
    if cnt.status != "COUNTED":
        raise CountError("Bu sayım onay beklemiyor")
    if cnt.user == user:
        raise CountError("Kendi sayımınızı onaylayamazsınız (iki kişi kuralı) — başka bir mühendis / yönetici onaylamalı")
    loc = s.get(Location, cnt.location_id)
    now, note = datetime.now(), (note or "").strip()
    lines = list(s.scalars(select(StockCountLine).where(StockCountLine.count_id == cnt.id,
                                                        StockCountLine.status == "PENDING")))
    fresh, stale = [], []
    for ln in lines:
        ln.decided_by, ln.decided_at, ln.decision_note = user, now, note
        (stale if _stale(s, ln, loc.id) else fresh).append(ln)
    if fresh:
        kw = stock._new_op({"user": user, "ref": f"SAYIM-{cnt.id}",
                            "note": f"Sayım #{cnt.id} onayı (sayan: {cnt.user})" + (f" · {note}" if note else "")})
        stock.count_address(s, loc.full_code, [(ln.product_id, None if ln.is_new else ln.batch, ln.counted_qty)
                                               for ln in fresh], **kw)
        for ln in fresh:
            ln.status, ln.op_id = "APPROVED", kw["op_id"]
    for ln in stale:
        ln.status = "STALE"
    cnt.status, cnt.closed_by, cnt.closed_at = "CLOSED", user, now
    reopened = None
    if stale:
        _log.warning("COUNT #%s | %s lines not applied (stock changed) | %s", cnt.id, len(stale), loc.full_code)
        reopened = (open_counts(s, [loc.full_code], user, f"Sayım #{cnt.id} sonrası stok değişti") or [None])[0]
    from .auth import audit
    audit(s, user, "COUNT_APPROVE", f"Sayım #{cnt.id} {loc.full_code}: {len(fresh)} fark işlendi"
                                    + (f", {len(stale)} satır stok değiştiği için işlenmedi" if stale else "")
                                    + f" (sayan {cnt.user})")
    return {"applied": len(fresh), "stale": len(stale), "reopened": reopened}


@authz.needs("approve", CountError)
def recount(s: Session, count_id: int, user: str, note: str = "") -> int:
    """Closes without applying the differences and opens a new count for the same shelf. Returns the new count id."""
    cnt = _get(s, count_id)
    if cnt.status != "COUNTED":
        raise CountError("Bu sayım onay beklemiyor")
    now = datetime.now()
    for ln in s.scalars(select(StockCountLine).where(StockCountLine.count_id == cnt.id,
                                                     StockCountLine.status == "PENDING")):
        ln.status, ln.decided_by, ln.decided_at, ln.decision_note = "REJECTED", user, now, (note or "").strip()
    cnt.status, cnt.closed_by, cnt.closed_at = "CLOSED", user, now
    loc = s.get(Location, cnt.location_id)
    from .auth import audit
    audit(s, user, "COUNT_REJECT", f"Sayım #{cnt.id} {loc.full_code} yeniden saydırıldı" + (f": {note}" if note else ""))
    return open_counts(s, [loc.full_code], user, f"Yeniden sayım (#{cnt.id})" + (f" · {note}" if note else ""))[0]


# ---------------------------------------------------------------- history and accuracy
def history(s: Session, days: int = 90) -> list[dict]:
    since = datetime.now() - timedelta(days=days)
    q = (select(StockCount, Location).join(Location, Location.id == StockCount.location_id)
         .where(StockCount.created_at >= since, StockCount.status.in_(("CLOSED", "CANCELLED")))
         .order_by(StockCount.id.desc()))
    lines = defaultdict(list)
    for ln in s.scalars(select(StockCountLine).join(StockCount, StockCount.id == StockCountLine.count_id)
                        .where(StockCount.created_at >= since)):
        lines[ln.count_id].append(ln)
    out = []
    for c, l in s.execute(q):
        st = defaultdict(int)
        for ln in lines.get(c.id, []):
            st[ln.status] += 1
        out.append({"id": c.id, "ts": c.closed_at or c.created_at, "location": l.full_code, "user": c.user,
                    "opened_by": c.opened_by, "status": c.status, "lines": len(lines.get(c.id, [])), "ok": st["OK"],
                    "applied": st["APPROVED"] + st["POSTED"], "rejected": st["REJECTED"], "stale": st["STALE"]})
    return out


def accuracy(s: Session, days: int = 90) -> dict:
    """Count accuracy: share of rows without difference (of all rows counted in the period)."""
    since = datetime.now() - timedelta(days=days)
    rows = list(s.execute(select(StockCountLine.status).join(StockCount, StockCount.id == StockCountLine.count_id)
                          .where(StockCount.created_at >= since)).scalars())
    n = len(rows)
    ok = sum(1 for r in rows if r == "OK")
    return {"lines": n, "ok": ok, "pct": round(100 * ok / n, 1) if n else None,
            "pending": sum(1 for r in rows if r == "PENDING")}


def shelf_overview(s: Session) -> list[dict]:
    """Shelves for opening a count: item count, last count date, open count status. Shelves with stock + receiving areas."""
    last = dict(s.execute(select(StockCount.location_id, func.max(StockCount.counted_at))
                          .where(StockCount.status == "CLOSED").group_by(StockCount.location_id)).all())
    counts = list(s.scalars(select(StockCount).where(StockCount.status.in_(("OPEN", "COUNTED")))))
    busy = {c.location_id: c.status for c in counts}
    ids = {c.location_id: c.id for c in counts}
    items = defaultdict(int)
    for (lid, _p, _b), q in stock.lots(s).items():
        if q > 0:
            items[lid] += 1
    out = []
    for l in s.scalars(select(Location)):
        if l.kind in COUNTABLE and (items.get(l.id) or l.id in busy):
            out.append({"location": l.full_code, "items": items.get(l.id, 0), "last": last.get(l.id),
                        "state": busy.get(l.id, ""), "count_id": ids.get(l.id)})
    out.sort(key=lambda r: (r["last"] is not None, r["last"] or datetime.min, r["location"]))   # never counted first
    return out


def counts_summary(s: Session) -> dict:
    """For the dashboard: number of counts to do and pending approval."""
    rows = dict(s.execute(select(StockCount.status, func.count()).group_by(StockCount.status)).all())
    return {"open": rows.get("OPEN", 0), "review": rows.get("COUNTED", 0)}
