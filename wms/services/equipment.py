# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Equipment register — information only. What we have (tools, measuring instruments, trucks, sets…), who has it,
where it is used, its label code, dates, calibration and photos. It never touches stock or the movement ledger.

- Type, brand, person and place are picked from shared lists (`picklists`); people = the app's users + added names,
  places = built-in places + lines / machines + added ones. Every save stores the list's spelling (`canonical`).
- Every change of who / where / status / calibration is written to the record's history (EquipmentLog).
- Calibration: the next date is notified when it is close (30 days) and when it has passed."""
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import authz, log as applog
from ..errors import DomainError
from ..models import Equipment, EquipmentLog
from . import picklists

_log = applog.get("ekipman")
STATUS = {"KULLANIMDA": "Kullanımda", "ARIZALI": "Arızalı", "BAKIMDA": "Bakımda", "HURDA": "Hurda"}
CAL_WARN_DAYS = 30                       # calibration is 'approaching' this many days before the date
MAX_PHOTOS = 4
TRACKED = {"name": "Ad", "type": "Tür", "brand": "Marka", "model": "Model", "serial": "Seri no", "qty": "Adet",
           "person": "Kimde", "place": "Nerede", "status": "Durum", "acquired": "Alış / teslim",
           "cal_last": "Son kalibrasyon", "cal_next": "Sonraki kalibrasyon", "cal_cert": "Sertifika no", "code": "Kod",
           "note": "Not"}
FIELDS = tuple(k for k in TRACKED if k != "code")


class EquipmentError(DomainError):
    pass


def norm_code(code: str) -> str:
    return "".join((code or "").split()).upper()


def cal_state(e: Equipment | dict, today: date | None = None) -> tuple[int | None, str]:
    """(days left to the next calibration, 'GECİKTİ' | 'YAKLAŞIYOR' | ''); scrapped ones are not followed."""
    nxt = e["cal_next"] if isinstance(e, dict) else e.cal_next
    status = e["status"] if isinstance(e, dict) else e.status
    if not nxt or status == "HURDA":
        return None, ""
    left = (nxt - (today or date.today())).days
    return left, "GECİKTİ" if left < 0 else "YAKLAŞIYOR" if left <= CAL_WARN_DAYS else ""


def as_dict(e: Equipment, today: date | None = None) -> dict:
    left, cal = cal_state(e, today)
    return {"id": e.id, "code": e.code, "name": e.name, "type": e.type, "brand": e.brand, "model": e.model,
            "serial": e.serial, "qty": e.qty, "person": e.person, "place": e.place, "status": e.status,
            "status_text": STATUS.get(e.status, e.status), "acquired": e.acquired, "cal_last": e.cal_last,
            "cal_next": e.cal_next, "cal_cert": e.cal_cert, "cal_days_left": left, "cal_status": cal,
            "photos": [p for p in e.photos if photo_path(p)], "note": e.note, "updated_at": e.updated_at}


def list_equipment(s: Session, with_scrapped: bool = True) -> list[dict]:
    q = select(Equipment).order_by(Equipment.code)
    if not with_scrapped:
        q = q.where(Equipment.status != "HURDA")
    today = date.today()
    return [as_dict(e, today) for e in s.scalars(q)]


def get(s: Session, equipment_id: int) -> dict | None:
    e = s.get(Equipment, equipment_id)
    return as_dict(e) if e else None


def find_code(s: Session, code: str) -> dict | None:
    """A scanned / typed label code → the record (spaces and letter case do not matter)."""
    c = norm_code(code)
    if not c:
        return None
    e = s.scalar(select(Equipment).where(Equipment.code == c))
    return as_dict(e) if e else None


def next_code(s: Session) -> str:
    nums = [int(c[4:]) for c in s.scalars(select(Equipment.code).where(Equipment.code.like("EKP-%"))) if c[4:].isdigit()]
    return f"EKP-{(max(nums) + 1 if nums else 1):04d}"


def summary(rows: list[dict]) -> dict:
    live = [r for r in rows if r["status"] != "HURDA"]
    return {"total": len(live), "pieces": sum(r["qty"] for r in live), "person": sum(1 for r in live if r["person"]),
            "broken": sum(1 for r in live if r["status"] in ("ARIZALI", "BAKIMDA")),
            "cal_late": sum(1 for r in live if r["cal_status"] == "GECİKTİ"),
            "cal_soon": sum(1 for r in live if r["cal_status"] == "YAKLAŞIYOR")}


def calibration_due(s: Session) -> list[dict]:
    """Equipment whose calibration is close or has passed (the bell and Today's work)."""
    return sorted((r for r in list_equipment(s, with_scrapped=False) if r["cal_status"]),
                  key=lambda r: r["cal_days_left"])


def _text(v) -> str:
    if isinstance(v, date):
        return f"{v:%d.%m.%Y}"
    if v is None:
        return ""
    return str(v)


@authz.needs("catalog", EquipmentError)
def save(s: Session, equipment_id: int | None, data: dict, user: str = "") -> Equipment:
    """data: code, name, type, brand, model, serial, qty, person, place, status, acquired, cal_last, cal_next, cal_cert,
    note (omitted keys keep their value). List fields are stored in the list's spelling."""
    e = s.get(Equipment, equipment_id) if equipment_id else Equipment()
    if equipment_id and e is None:
        raise EquipmentError("Ekipman bulunamadı")
    unknown = set(data) - set(TRACKED)
    if unknown:
        raise EquipmentError(f"Bilinmeyen ekipman alanı: {', '.join(sorted(unknown))}")
    d = dict(data)
    if "code" in d or not equipment_id:
        d["code"] = norm_code(d.get("code", "")) or next_code(s)
        other = s.scalar(select(Equipment).where(Equipment.code == d["code"]))
        if other is not None and other.id != equipment_id:
            raise EquipmentError(f"'{d['code']}' kodu başka bir ekipmanda ({other.name})")
    if "name" in d or not equipment_id:
        d["name"] = " ".join((d.get("name") or "").split())
        if not d["name"]:
            raise EquipmentError("Ekipman adı boş olamaz")
    for k in ("model", "serial", "cal_cert", "note"):
        if k in d:
            d[k] = " ".join((d[k] or "").split())
    for k, kind in (("type", picklists.EQ_TYPE), ("brand", picklists.BRAND), ("person", picklists.PERSON),
                    ("place", picklists.EQ_PLACE)):
        if k in d:
            d[k] = picklists.canonical(s, kind, d[k] or "")
    if "qty" in d:
        try:
            d["qty"] = int(d["qty"])
        except (TypeError, ValueError):
            raise EquipmentError("Adet bir sayı olmalı") from None
        if d["qty"] < 1:
            raise EquipmentError("Adet en az 1 olmalı")
    if "status" in d and d["status"] not in STATUS:
        raise EquipmentError("Geçersiz durum")
    for k in ("acquired", "cal_last", "cal_next"):
        if k in d and isinstance(d[k], str):
            d[k] = date.fromisoformat(d[k]) if d[k] else None
    last = d.get("cal_last", e.cal_last)
    nxt = d.get("cal_next", e.cal_next)
    if last and nxt and nxt < last:
        raise EquipmentError("Sonraki kalibrasyon tarihi son kalibrasyondan önce olamaz")
    changes = []
    for k, v in d.items():
        old = getattr(e, k) if equipment_id else None
        if equipment_id and old != v and _text(old) != _text(v):
            changes.append((k, _text(old), _text(v)))
        setattr(e, k, v)
    e.updated_at = datetime.now()
    if not equipment_id:
        e.qty = e.qty or 1
        e.status = e.status or "KULLANIMDA"
        s.add(e)
        s.flush()
        s.add(EquipmentLog(equipment_id=e.id, user=user, field="new", new=e.code))
    for k, a, b in changes:
        s.add(EquipmentLog(equipment_id=e.id, user=user, field=k, old=a[:120], new=b[:120]))
    s.flush()
    _log.info("EQUIPMENT %s | %s %s | %s | user=%s", "UPDATED" if equipment_id else "NEW", e.code, e.name,
              ", ".join(k for k, _a, _b in changes) or "-", user or "-")
    return e


def history(s: Session, equipment_id: int) -> list[dict]:
    """Newest first: {ts, user, text}."""
    out = []
    for r in s.scalars(select(EquipmentLog).where(EquipmentLog.equipment_id == equipment_id)
                       .order_by(EquipmentLog.ts.desc(), EquipmentLog.id.desc())):
        if r.field == "new":
            text = "Kayıt oluşturuldu"
        elif r.field == "status":
            text = f"Durum: {STATUS.get(r.old, r.old) or '—'} → {STATUS.get(r.new, r.new) or '—'}"
        elif r.field == "photo":
            text = "Fotoğraflar güncellendi"
        else:
            text = f"{TRACKED.get(r.field, r.field)}: {r.old or '—'} → {r.new or '—'}"
        out.append({"ts": r.ts, "user": r.user, "field": r.field, "text": text})
    return out


# ---------------------------------------------------------------- photos
def photo_path(name: str) -> Path | None:
    from .maintenance import PHOTO_DIR
    f = PHOTO_DIR / name if name else None
    return f if f and f.exists() else None


@authz.needs("catalog", EquipmentError)
def set_photos(s: Session, equipment_id: int, keep: list[str], add: list, user: str = "") -> list[str]:
    """keep: the current photo names to keep (in order); add: new image files. At most MAX_PHOTOS; removed files are
    deleted."""
    from .maintenance import MaintenanceError, _store_photo
    e = s.get(Equipment, equipment_id)
    if e is None:
        raise EquipmentError("Ekipman bulunamadı")
    old = e.photos
    kept = [n for n in keep if n in old]
    if len(kept) + len(add) > MAX_PHOTOS:
        raise EquipmentError(f"En fazla {MAX_PHOTOS} fotoğraf eklenebilir")
    new = []
    try:
        for src in add:
            new.append(_store_photo(src, f"equipment_{e.id}", 1600))
    except MaintenanceError as exc:
        for n in new:                                   # no half-saved photos
            f = photo_path(n)
            if f:
                f.unlink(missing_ok=True)
        raise EquipmentError(str(exc)) from exc
    e.photos = kept + new
    for n in old:
        if n not in kept and photo_path(n):
            photo_path(n).unlink(missing_ok=True)
    if new or len(kept) != len(old):
        s.add(EquipmentLog(equipment_id=e.id, user=user, field="photo", new=str(len(e.photos))))
    s.flush()
    return e.photos
