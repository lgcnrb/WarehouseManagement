# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""The first load: shelves, products (with photos), the products' shelves, opening stock, stock limits and machines from
ONE workbook, ONCE. The same workbook can be downloaded at any time with everything that is stored (`workbook`).

Order of `run`: password → rehearsal on a temporary copy → full backup in two places → photos → one transaction.
Rules:
- The stock is loaded once, while there is no movement. The load's record is an audit row that cannot be deleted, and
  the database refuses a second one as well (db.GUARDS). After it stock changes only by operations and counts.
- A workbook without any quantity saves the shelves and the product data only. That does not use up the load.
- One error anywhere in the file: nothing is loaded. Nothing is guessed and nothing is dropped silently.
- An empty quantity is "not known": no stock is entered and the product is listed. It is never read as 0.
- If there is no product yet, the file's stock codes are kept: printed labels keep pointing to the same product.
- A shelf named in a product row is created. The same shelf written in two ways (Z-1-2 and Z1-2) is an error.
- Stock is a normal goods receipt straight to the shelf (the receiving area if no shelf is given).
- Lot codes: different products never share one. One product has one code; on its other shelves the stock gets sub-lots
  of that code (…01, …02), because a lot code can only be in one place. Another expiry date needs a code of its own.
- After writing, every row is compared: file = balance = ledger, and both seal chains are verified. Any difference
  rolls everything back."""
import re
import tempfile
import uuid
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import authz, seal, units
from .. import log as applog
from ..config import EMPTY_LOAD, LOAD_ACTION, LOAD_INFO_ACTION, LOAD_REF
from ..db import DATA_REV, backup_database, get_setting, make_engine, session_scope
from ..errors import DomainError
from ..models import AuditLog, Location, Movement, Product, StockBalance, Warehouse
from . import auth, catalog, importer, maintenance, picklists, snapshot, stock
from . import excel_setup as xs

FILE_NAME = "yukleme.xlsx"
SHELVES, EXTRA, OUTSIDE = "Adresler", "Ek stok", "Aktarılmayan stok"
MAIN, SMALL = "ANA", "KUCUK"
WAREHOUSES = {MAIN: "Ana depo", SMALL: "Küçük depo"}
# columns of the product sheet after the stock code: key → title
COLUMNS = {(MAIN, "shelf"): "Ana depo rafı", (MAIN, "qty"): "Ana depo miktarı",
           (SMALL, "qty"): "Küçük depo miktarı",
           (MAIN, "min"): "Ana depo min", (MAIN, "max"): "Ana depo hedef",
           (SMALL, "min"): "Küçük depo min", (SMALL, "max"): "Küçük depo hedef"}
LEGACY_SMALL_SHELF = "Küçük depo rafı"
EXTRA_HEADS = {"product": "Ürün", "wh": "Depo", "shelf": "Raf", "qty": "Miktar", "expiry": "SKT"}
MAX_LOTS, MAX_SUB = 9999, 99                   # a lot code has a 4-digit number per day, a sub-lot two digits
SHELF_CODE = re.compile(r"[^\W_]+(?:[-./_][^\W_]+)*")
ERROR, WARNING = "error", "warning"
INFO_MARK = "(bilgi"                          # a column whose title has this is for people only
_log = applog.get("full_load")


class FullLoadError(DomainError):
    pass


# ================================================================ may it run?
def status(s: Session) -> dict:
    """{open, reason, done (date of the load or None)}"""
    row = s.execute(select(AuditLog.ts).where(AuditLog.action == LOAD_ACTION,
                                              AuditLog.detail.not_like(EMPTY_LOAD + "%"))).first()
    if row:
        return {"open": False, "done": row[0], "reason": f"İlk yükleme {row[0]:%d.%m.%Y %H:%M} tarihinde yapıldı"}
    if s.scalar(select(Movement.id).limit(1)) is not None:
        return {"open": False, "done": None, "reason": "Stok hareketi olduğu için ilk yükleme kapalı"}
    return {"open": True, "done": None, "reason": "Stok henüz yüklenmedi; toplu yükleme açık"}


def record(s: Session) -> dict | None:
    """The last load, with or without stock: {ts, name, sha} of the backup taken just before it."""
    row = s.execute(select(AuditLog.ts, AuditLog.detail).where(AuditLog.action.in_((LOAD_ACTION, LOAD_INFO_ACTION)))
                    .order_by(AuditLog.id.desc())).first()
    m = re.search(r"yedek=(\S+) sha=([0-9a-f]{64})", row[1]) if row else None
    return {"ts": row[0], "name": m[1], "sha": m[2]} if m else None


def _require_open(s: Session):
    st = status(s)
    if not st["open"]:
        raise FullLoadError(st["reason"])


# ================================================================ reading
def shelf_key(code: str) -> tuple:
    """Z-1-2, Z1-2 and Z-01-2 are the same place; Z-1-12 and Z-11-2 are not."""
    return tuple(int(x) if x.isdigit() else x for x in re.findall(r"\d+|[^\W\d_]+", code))


def _shelf(v, wh: str) -> str:
    """A shelf cell → its code; "" = no shelf (the receiving area)."""
    t = "".join(xs._text(v).split()).upper()
    if ":" in t:
        prefix, t = t.split(":", 1)
        if prefix != wh:
            raise xs._RowError(f"Raf başka depoya ait: {prefix}:{t} ({WAREHOUSES[wh]} bekleniyor)")
    if t in ("", "GIRIS", "GİRİŞ", "GIRIŞ"):
        return ""
    if len(t) > 30 or not SHELF_CODE.fullmatch(t):
        raise xs._RowError(f"Raf kodu hatalı: {t} (ör. A1-1)")
    return t


def _quantity(v, title: str, unit: str):
    """None = empty (not known)."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    q = xs._number(v, title)
    if q < 0:
        raise xs._RowError(f"{title}: eksi olamaz ({q})")
    if units.norm(q) != q and abs(units.norm(q) - q) > 1e-9:
        raise xs._RowError(f"{title}: en çok 3 ondalık basamak olabilir ({q})")
    if units.is_count_unit(unit) and not units.is_whole(q):
        raise xs._RowError(f"{title}: '{unit}' ile sayılan üründe tam sayı olmalı ({units.fmt(q)})")
    return units.norm(q)


def _expiry(v) -> date | None:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(v).strip(), fmt).date()
        except ValueError:
            pass
    raise xs._RowError(f"SKT: tarih olmalı, ör. 31.12.2027 ({v})")


def _warehouse(v) -> str:
    k = picklists.key(xs._text(v))
    for code, name in WAREHOUSES.items():
        if k in (picklists.key(code), picklists.key(name)):
            return code
    raise xs._RowError("Depo: 'Ana depo' veya 'Küçük depo' olmalı")


def _rows(wb, sheet: str, heads: dict[str, str]):
    """(row number, {key: cell}) of a sheet. A changed or missing title is an error, not an empty column."""
    cols = None
    for n, cells in enumerate(wb[sheet].iter_rows(values_only=True), 1):
        if cols is None:
            keys = [xs._head(c) for c in cells]
            found = {k: keys.index(picklists.key(t)) for k, t in heads.items() if picklists.key(t) in keys}
            cols = found if len(found) == len(heads) else None
            if cols is None and n >= 30:
                break
            continue
        rec = {k: cells[i] if i < len(cells) else None for k, i in cols.items()}
        if any(v not in (None, "") for v in rec.values()):
            yield n, rec
    if cols is None:
        raise FullLoadError(f"'{sheet}' sayfasının başlıkları bulunamadı: {', '.join(heads.values())}")


# ================================================================ plan
def _plan(s: Session, source: bytes, folder: Path | None = None) -> dict:
    wb = xs._open(source)
    try:
        return _read(s, wb, source, folder)
    finally:
        wb.close()


def _read(s: Session, wb, source: bytes, folder: Path | None) -> dict:
    need = (xs.SHEET[xs.PRODUCTS], SHELVES, EXTRA, xs.CATEGORY_SHEET, xs.SHEET[xs.MACHINES])
    missing = [x for x in need if x not in wb.sheetnames]    # a renamed sheet must not be left out silently
    if missing:
        raise FullLoadError(f"Bu dosya yükleme Excel'i değil ya da sayfa adı değişmiş. Eksik sayfa: {', '.join(missing)}")
    empty = s.scalar(select(Product.id).limit(1)) is None
    prod = xs._plan_products(s, wb, source, xs.PhotoFolder(folder) if folder else None, keep_codes=empty)
    mach = xs._plan_machines(s, wb)
    raw, heads, table = xs._table(wb, xs.PRODUCTS)
    cols = {k: heads.index(picklists.key(t)) for k, t in COLUMNS.items() if picklists.key(t) in heads}
    if len(cols) != len(COLUMNS) or any(heads.count(picklists.key(t)) > 1 for t in COLUMNS.values()):
        raise FullLoadError("Bu dosya yükleme Excel'i değil: raf ve miktar sütunları eksik ya da iki kez var. "
                            "'Yükleme Excel'ini indir' ile alın, sütun başlıklarını değiştirmeyin.")
    legacy_column = heads.index(picklists.key(LEGACY_SMALL_SHELF)) if picklists.key(LEGACY_SMALL_SHELF) in heads else None
    issues: list[dict] = []

    def issue(state, sheet, row, title, note):
        issues.append({"state": state, "sheet": sheet, "row": row, "title": title, "note": note})

    by_row = {r["row"]: r for r in prod["rows"]}
    for sheet, rows in ((xs.SHEET[xs.PRODUCTS], prod["rows"]), (xs.SHEET[xs.MACHINES], mach["rows"])):
        for r in rows:
            if r["note"]:
                issue(ERROR if r["state"] == xs.ERROR else WARNING, sheet, r["row"], r["title"], r["note"])
    for sheet, part in ((xs.SHEET[xs.PRODUCTS], prod), (xs.SHEET[xs.MACHINES], mach)):
        for head in part["ignored"]:
            if xs._head(head) not in {picklists.key(t) for t in (*COLUMNS.values(), LEGACY_SMALL_SHELF)} and INFO_MARK not in head.lower():
                issue(WARNING, sheet, xs.HEADER_ROW, head, "Bu sütun tanınmadı, yüklenmez")

    # --- products by id (stored) or by row (new)
    stored = {p.id: p for p in s.scalars(select(Product))}
    info: dict[tuple, dict] = {}
    names: dict[str, set[tuple]] = defaultdict(set)          # what "Ek stok" may call a product

    def add(key, sku, code, name, unit, has_expiry):
        info[key] = {"title": " · ".join(x for x in (sku, name) if x), "unit": unit, "has_expiry": has_expiry}
        for x in (sku, code, name):
            if x:
                names[xs._same_text(str(x))].add(key)
    for r in prod["rows"]:
        if r["state"] != xs.ERROR:
            p = stored.get(r["id"])
            add(("id", p.id) if p else ("row", r["row"]), p.sku if p else r["data"].get("sku", ""), r["data"]["code"], r["data"]["name"],
                r["data"]["unit"], p.has_expiry if p else None)
    for p in stored.values():
        if ("id", p.id) not in info:
            add(("id", p.id), p.sku, catalog.model_of(p), p.title, p.unit, p.has_expiry)

    # --- shelves: every way a shelf is written in the file and in the database
    known = {(wh, code): (kind, active) for wh, code, kind, active in s.execute(
        select(Warehouse.code, Location.code, Location.kind, Location.active).join(Location, Location.warehouse_id == Warehouse.id))}
    spelled: dict[tuple, str] = {}
    for (wh, code), (kind, _active) in known.items():
        if kind == "NORMAL":
            spelled.setdefault((wh, shelf_key(code)), code)
    shelves: dict[str, tuple[str, int]] = {}                 # full code → first place in the file

    def shelf(v, wh, sheet, row) -> str:
        if wh == SMALL:
            return ""  # older spreadsheets may still contain small-depot shelf cells
        code = _shelf(v, wh)
        if not code:
            return ""
        if known.get((wh, code), ("NORMAL",))[0] != "NORMAL":
            raise xs._RowError(f"{wh}:{code} bir raf değil, sistem adresidir")
        first = spelled.setdefault((wh, shelf_key(code)), code)
        if first != code:
            raise xs._RowError(f"Aynı raf iki türlü yazılmış: {first} ve {code}")
        shelves.setdefault(f"{wh}:{code}", (sheet, row))
        return f"{wh}:{code}"

    for n, rec in _rows(wb, SHELVES, {"wh": "Depo", "shelf": "Raf"}):
        try:
            wh = _warehouse(rec["wh"])
            if wh == SMALL:
                continue  # old workbooks listed individual small-depot shelves
            if not shelf(rec["shelf"], wh, SHELVES, n):
                raise xs._RowError("Raf boş")
        except xs._RowError as e:
            issue(ERROR, SHELVES, n, str(rec["shelf"] or ""), str(e))

    entries, rules, assigned = [], [], defaultdict(set)
    places: dict[tuple, tuple[str, int]] = {}
    asked: set[tuple] = set()                                # products that have a quantity cell (0 is a quantity)

    def put(key, wh, full, qty, expiry, sheet, row, legacy_shelf=""):
        if full:
            assigned[key].add(full)
        if qty is None:
            if expiry:
                raise xs._RowError("SKT var ama miktar boş")
            return
        asked.add(key)
        if expiry and info[key]["has_expiry"] is False:
            raise xs._RowError("Bu ürün SKT'siz kayıtlı; önce ürün kartında 'SKT var' seçin ya da tarihi silin")
        if qty == 0:
            if expiry:
                raise xs._RowError("SKT var ama miktar 0")
            return
        place = (key, full or (wh, shelf_key(legacy_shelf)), expiry)
        if place in places:
            sh, r = places[place]
            raise xs._RowError(f"Bu ürün aynı rafta ikinci kez yazılmış ({sh}, {r}. satır). Toplam miktarı tek satıra yazın")
        places[place] = (sheet, row)
        entries.append({"key": key, "wh": wh, "shelf": full, "qty": qty, "expiry": expiry, "sheet": sheet, "row": row})
        if not full and wh == MAIN:
            issue(WARNING, sheet, row, info[key]["title"], f"Raf boş: {units.fmt(qty)} {info[key]['unit']} giriş alanına konur")
        if not expiry and info[key]["has_expiry"]:
            issue(WARNING, sheet, row, info[key]["title"], "SKT'li ürün ama SKT yazılmamış; yüklemeden sonra eklenemez")
        if expiry and expiry < date.today():
            issue(WARNING, sheet, row, info[key]["title"], f"SKT geçmiş: {expiry:%d.%m.%Y}")

    sheet = xs.SHEET[xs.PRODUCTS]
    for n, cells in table:
        cell = {k: cells[i] if i < len(cells) else None for k, i in cols.items()}
        r = by_row.get(n)
        if r is None or r["state"] == xs.ERROR:
            if r is None and any(str(v).strip() for v in cell.values() if v is not None):
                issue(ERROR, sheet, n, "", "Raf veya miktar yazılmış ama ürün yok")
            continue
        key = ("id", r["id"]) if r["id"] else ("row", n)
        title, unit = info[key]["title"], info[key]["unit"]
        for wh, name in WAREHOUSES.items():
            if cell[wh, "qty"] not in (None, ""):
                asked.add(key)                               # also a wrong quantity: it is an error, not "empty"
            try:
                legacy_shelf = (_shelf(cells[legacy_column], wh)
                                if wh == SMALL and legacy_column is not None and legacy_column < len(cells) else "")
                put(key, wh, shelf(cell.get((wh, "shelf")), wh, sheet, n),
                    _quantity(cell[wh, "qty"], COLUMNS[wh, "qty"], unit), None, sheet, n, legacy_shelf)
            except xs._RowError as e:
                issue(ERROR, sheet, n, title, f"{name}: {e}" if name not in str(e) else str(e))
            try:
                low, high = (_quantity(cell[wh, k], COLUMNS[wh, k], unit) for k in ("min", "max"))
                if high is not None and low is None:
                    raise xs._RowError(f"{name}: hedef var ama min boş")
                if high is not None and high < low:
                    raise xs._RowError(f"{name}: hedef ({units.fmt(high)}) min'den ({units.fmt(low)}) küçük olamaz")
                if low is not None:
                    rules.append((key, wh, low, high))
            except xs._RowError as e:
                issue(ERROR, sheet, n, title, str(e))
    for n, rec in _rows(wb, EXTRA, EXTRA_HEADS):
        text = ""
        try:
            text = xs._text(rec["product"])
            hits = names.get(xs._same_text(text), set()) if text else set()
            if not text:
                raise xs._RowError("Ürün boş: stok kodunu yazın")
            if not hits:
                raise xs._RowError("Ürün bulunamadı: stok kodunu, ürün kodunu veya adını tam yazın")
            if len(hits) > 1:
                raise xs._RowError("Birden çok ürüne uyuyor: stok kodunu yazın (yeni ürüne farklı bir ürün kodu verin)")
            key, wh = next(iter(hits)), _warehouse(rec["wh"])
            if rec["qty"] not in (None, ""):
                asked.add(key)
            full = shelf(rec["shelf"], wh, EXTRA, n)
            qty = _quantity(rec["qty"], "Miktar", info[key]["unit"])
            if not full and qty is None:
                raise xs._RowError("Raf ve miktar boş")
            legacy_shelf = _shelf(rec["shelf"], wh) if wh == SMALL else ""
            put(key, wh, full, qty, _expiry(rec["expiry"]), EXTRA, n, legacy_shelf)
        except xs._RowError as e:
            issue(ERROR, EXTRA, n, text, str(e))
    for key in sorted({*assigned, *(e["key"] for e in entries)}):
        if key[0] == "id" and not stored[key[1]].active:
            issue(ERROR, sheet, 0, info[key]["title"], "Pasif ürüne raf veya stok yazılamaz")

    # --- lots
    groups: dict[tuple, int] = defaultdict(int)
    for e in entries:
        groups[e["key"], e["expiry"]] += 1
    if len(groups) > MAX_LOTS or max(groups.values(), default=0) > MAX_SUB + 1:
        raise FullLoadError(f"Çok fazla parti var (en çok {MAX_LOTS} parti, parti başına {MAX_SUB + 1} raf)")
    unknown = []
    for r in prod["rows"]:
        if r["state"] != xs.ERROR:
            key = ("id", r["id"]) if r["id"] else ("row", r["row"])
            if key not in asked:
                unknown.append({"row": r["row"], "title": info[key]["title"]})
    return {"prod": prod, "mach": mach, "issues": issues, "entries": entries, "rules": rules, "assigned": assigned,
            "new_shelves": sorted(f for f in shelves if known.get(tuple(f.split(":", 1)), (0, False))[1] is not True),
            "info": info, "unknown": unknown, "lots": len(groups)}


def _summary(plan: dict) -> dict:
    """What the window shows; also compared between the rehearsal and the real load."""
    total: dict[str, float] = defaultdict(float)
    for e in plan["entries"]:
        u = plan["info"][e["key"]]["unit"]
        total[u] = units.norm(total[u] + e["qty"])
    count = lambda rows, st: sum(r["state"] == st for r in rows)
    prod, mach = plan["prod"]["rows"], plan["mach"]["rows"]
    return {"new": count(prod, xs.NEW), "update": count(prod, xs.UPDATE), "same": count(prod, xs.SAME),
            "shelves": plan["new_shelves"], "assigned": sum(map(len, plan["assigned"].values())),
            "lots": plan["lots"], "records": len(plan["entries"]), "total": dict(sorted(total.items())),
            "no_shelf": sum(not e["shelf"] for e in plan["entries"]), "unknown": plan["unknown"],
            "rules": len(plan["rules"]), "machines": count(mach, xs.NEW) + count(mach, xs.UPDATE),
            "photos": len(xs._photo_jobs(plan["prod"])), "unused_files": plan["prod"]["unused_files"],
            "errors": sum(i["state"] == ERROR for i in plan["issues"]),
            "warnings": sum(i["state"] == WARNING for i in plan["issues"]), "issues": plan["issues"]}


@authz.needs("settings", FullLoadError)
def check(s: Session, source: bytes, folder: Path | None = None) -> dict:
    """What the file would do; nothing is written."""
    _require_open(s)
    return _summary(_plan(s, source, folder))


# ================================================================ writing
def _apply(s: Session, plan: dict, actor: str, staged: dict, backup: dict) -> dict:
    """Writes everything in the caller's transaction and compares the result with the file."""
    _require_open(s)
    out = _summary(plan)
    if out["errors"]:
        raise FullLoadError(f"Dosyada {out['errors']} hata var; hiçbir şey yüklenmedi")
    if not (out["records"] or out["shelves"] or out["assigned"]):
        raise FullLoadError("Dosyada raf veya miktar yok. Yalnız ürün bilgisi için 'Excel'den ürün aktar' kullanın")
    changed = [r for r in plan["prod"]["rows"] if r["state"] in (xs.NEW, xs.UPDATE)]
    for full in plan["new_shelves"]:
        stock.add_location(s, full)
    ids = {("row", r["row"]): r for r in changed}
    xs._save_products(s, changed, actor, staged, extra_categories=plan["prod"].get("categories", ()))
    xs._save_machines(s, [r for r in plan["mach"]["rows"] if r["state"] in (xs.NEW, xs.UPDATE)], actor)
    pid = lambda key: key[1] if key[0] == "id" else ids[key]["id"]
    for key, fulls in plan["assigned"].items():
        stock.set_product_addresses(s, pid(key), sorted({*stock.product_addresses(s, pid(key)), *fulls}), user=actor)
    for key, wh, low, high in plan["rules"]:
        stock.set_rule(s, pid(key), wh, low, high)
    groups = defaultdict(list)
    for e in plan["entries"]:
        groups[pid(e["key"]), e["expiry"]].append(e)
    op, now, expected = uuid.uuid4().hex, datetime.now(), {}
    for (product, expiry), rows in groups.items():
        rows.sort(key=lambda e: (e["wh"] != MAIN, not e["shelf"], e["shelf"]))
        root = stock.next_batch(s, now)
        for n, e in enumerate(rows):
            lot = root if n == 0 else stock.child_batch(s, root)
            m = stock.receive(s, product, e["qty"], e["wh"], batch=lot, to_addr=e["shelf"] or None, expiry=expiry,
                              ref=LOAD_REF, note="Excel ile ilk yükleme", user=actor, ts=now, op_id=op)
            expected[m.to_loc_id, product, lot] = (e["qty"], expiry)
    s.flush()
    _verify(s, expected)
    auth.audit(s, actor, LOAD_ACTION if out["records"] else LOAD_INFO_ACTION, f"{out['records']} stok kaydı, {len(out['shelves'])} yeni raf, "
               f"{out['new']} yeni ürün · yedek={backup['name']} sha={backup['sha']}")
    s.flush()
    if not seal.verify(s, seal.AUDIT)["ok"]:
        raise FullLoadError("Denetim mührü doğrulanamadı; hiçbir şey yüklenmedi")
    return out


def _verify(s: Session, expected: dict[tuple, float]):
    """File = balance = ledger, record by record; the ledger holds these records and nothing else."""
    s.expire_all()
    balance = {(b.location_id, b.product_id, b.batch): units.norm(b.qty) for b in s.scalars(select(StockBalance))
               if units.norm(b.qty)}
    ledger = {(m.to_loc_id, m.product_id, m.batch): (units.norm(m.qty), m.expiry) for m in s.scalars(select(Movement))}
    n = s.scalar(select(func.count(Movement.id)))
    if not (ledger == expected and balance == {k: q for k, (q, _e) in expected.items()} and n == len(expected)) or stock.verify_balances(s):
        raise FullLoadError("Yüklenen stok Excel ile aynı değil; hiçbir şey yüklenmedi")
    if not seal.verify(s)["ok"]:
        raise FullLoadError("Hareket mührü doğrulanamadı; hiçbir şey yüklenmedi")


def rehearse(engine, source: bytes, folder: Path | None, actor: str) -> dict:
    """The whole load, through the same code, on a temporary copy of the database (photos are not written)."""
    with tempfile.TemporaryDirectory(prefix="wms_rehearsal_", ignore_cleanup_errors=True) as tmp:
        copy = make_engine(f"sqlite:///{backup_database(engine, tmp).as_posix()}")
        try:
            with session_scope(copy) as s:
                out = _apply(s, _plan(s, source, folder), actor, {}, {"name": "prova", "sha": "0" * 64})
            with session_scope(copy) as s:
                if status(s)["open"] == bool(out["records"]) or stock.verify_balances(s):
                    raise FullLoadError("Prova doğrulanamadı; hiçbir şey yüklenmedi")
        finally:
            copy.dispose()
    return out


def run(engine, username: str, password: str, source: bytes, folder: Path | None = None, progress=None) -> dict:
    """The real load. progress(text, done, total) → False cancels while nothing has been written yet."""
    def step(text, done=0, total=0):
        if progress is not None and progress(text, done, total) is False:
            raise FullLoadError("Yükleme iptal edildi, hiçbir şey değişmedi")

    with session_scope(engine) as s:
        user = auth.confirm_admin(s, username, password)
    staged: dict = {}
    with authz.acting(user["role"], user["username"]):
        authz.require("settings", FullLoadError)
        with session_scope(engine) as s:
            _require_open(s)
            revision = get_setting(s, DATA_REV)
            jobs = xs._photo_jobs(_plan(s, source, folder)["prod"])
        step("Prova yapılıyor…")
        expected = rehearse(engine, source, folder, user["username"])
        step("Yedek alınıyor…")
        backup = snapshot.create(engine, "yukleme_oncesi")
        try:
            staged = xs.stage_photos(source, jobs, lambda n, total: step("Resimler hazırlanıyor…", n, total))
            step("Yükleniyor…")
            with session_scope(engine) as s:
                if get_setting(s, DATA_REV) != revision:     # the backup would not have that change
                    raise FullLoadError("Yedekten sonra başka bir kayıt yapıldı; hiçbir şey yüklenmedi. Yeniden deneyin")
                out = _apply(s, _plan(s, source, folder), user["username"], staged, backup)
                if {**out, "issues": 0} != {**expected, "issues": 0}:
                    raise FullLoadError("Veriler provadan sonra değişti; hiçbir şey yüklenmedi. Yeniden deneyin")
        except BaseException:
            with session_scope(engine) as s:                 # committed although an error came after it: keep the photos
                loaded = record(s) is not None and record(s)["name"] == backup["name"]
            if not loaded:
                xs.discard_photos(staged)
            raise
    out["photo_errors"] = sorted({row for (row, _slot), name in staged.items() if not name})
    out["photos_saved"] = sum(bool(x) for x in staged.values())
    out["backup"] = backup
    _log.info("FIRST LOAD | %s | %s stock records, %s lots, %s shelves | backup=%s", user["username"], out["records"],
              out["lots"], len(out["shelves"]), backup["name"])
    return out


def save_report(res: dict, path: str) -> str:
    """The check result as an Excel list: errors, warnings, then the products without a quantity."""
    rows = [["Hatalı" if i["state"] == ERROR else "Uyarı", i["sheet"], i["row"] or "", i["title"], i["note"]]
            for i in sorted(res["issues"], key=lambda i: (i["state"] != ERROR, i["sheet"], i["row"]))]
    rows += [["Miktar boş", xs.SHEET[xs.PRODUCTS], u["row"], u["title"], "Stok girilmeyecek"] for u in res["unknown"]]
    rows = [[("'" + v if isinstance(v, str) and v.startswith(("=", "+", "@")) else v) for v in r] for r in rows]
    importer._write(path, "Kontrol", ["Durum", "Sayfa", "Satır no", "Kayıt", "Açıklama"], rows, [14, 16, 10, 44, 90])
    return path


# ================================================================ the workbook (download)
def _stored_stock(s: Session) -> tuple[dict, list[list]]:
    """product id → warehouse → [(shelf or "", quantity or "", expiry)]; and the stock this workbook cannot carry."""
    items: dict[int, dict[str, dict]] = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    left, seen = [], defaultdict(set)
    for b, loc in s.execute(select(StockBalance, Location).join(Location, Location.id == StockBalance.location_id)
                            .where(StockBalance.qty > 0)):
        wh = loc.warehouse.code
        if wh in WAREHOUSES and loc.kind in ("NORMAL", "GIRIS"):
            shelf = loc.code if wh == MAIN and loc.kind == "NORMAL" else ""
            items[b.product_id][wh][shelf, stock.lot_expiry(s, b.batch)] += b.qty
            seen[b.product_id, wh].add(shelf)
        else:
            p = s.get(Product, b.product_id)
            left.append([p.sku, p.title, loc.full_code, b.batch, units.norm(b.qty), p.unit])
    out = {p: {wh: [(sh, units.norm(q), exp) for (sh, exp), q in sorted(x.items(), key=lambda kv: (kv[0][1] is not None, not kv[0][0], kv[0][0]))]
               for wh, x in whs.items()} for p, whs in items.items()}
    moved = set(s.scalars(select(Movement.product_id).distinct()))
    for p, whs in stock.all_definitions(s).items():          # assigned shelves without stock
        for wh, fulls in whs.items():
            if wh in WAREHOUSES:
                rest = sorted(f.split(":", 1)[1] for f in fulls if f.split(":", 1)[1] not in seen[p, wh])
                out.setdefault(p, {}).setdefault(wh, []).extend((sh, "", None) for sh in rest)
    for p in moved:                                          # known to be empty: 0, not "not known"
        if not any(q != "" for whs in out.get(p, {}).values() for _sh, q, _e in whs):
            main = out.setdefault(p, {}).setdefault(MAIN, [])
            main[:1] = [(main[0][0], 0, None)] if main else [("", 0, None)]
    return out, left


@authz.needs("settings", FullLoadError)
def workbook(s: Session, path: str, pictures: bool = False) -> str:
    """Everything that is stored, in the form that `run` reads. An empty application gives the empty form."""
    importer._xl()
    items, left = _stored_stock(s)
    rules = stock.get_rules(s, include_disabled=True)
    prods = catalog.list_products(s, "", active_only=True)
    cells, more = {}, []
    for p in prods:
        row = []
        for wh in WAREHOUSES:
            rows = list(items.get(p["id"], {}).get(wh, []))
            first = next((r for r in rows if r[2] is None), None)
            if first is not None:
                rows.remove(first)
            if wh == MAIN:
                row.append(first[0] if first else "")
            row.append(first[1] if first else "")
            more += [[p["sku"], WAREHOUSES[wh], sh, q, f"{exp:%d.%m.%Y}" if exp else "", p["name"]] for sh, q, exp in rows]
        for wh in WAREHOUSES:
            low, high = rules.get((p["id"], wh), ("", None))
            row += [low, "" if high is None else high]
        cells[p["id"]] = row
    inactive = {p.id: p for p in s.scalars(select(Product).where(Product.active.is_(False)))}
    for pid, whs in items.items():
        if pid in inactive:
            left += [[inactive[pid].sku, inactive[pid].title + " (pasif)", f"{wh}:{sh or 'GIRIS'}", "", q, inactive[pid].unit]
                     for wh, rows in whs.items() for sh, q, _e in rows if q]
    wb = importer.Workbook()
    wb.remove(wb.active)
    xs._product_template(s, wb, True, tuple((t, 17, False) for t in COLUMNS.values()), cells,
                         "Her satır bir ürün. Raf ve miktarı aynı satıra yazın; yazdığınız raf kendiliğinden açılır. "
                         "Boş miktar = bilinmiyor (stok girilmez), 0 = stok yok. Başka raf veya SKT için 'Ek stok' sayfası.")
    depots = f'"{",".join(WAREHOUSES.values())}"'
    total = xs.ROWS
    ws = xs._sheet(wb, SHELVES, "İsteğe bağlı: henüz ürünü olmayan raflar. Ürün satırında yazılan raf burada gerekmez.",
                   [("Depo", 18, True), ("Raf", 18, True)])
    rows = [[WAREHOUSES[wh], code] for wh, code in s.execute(
        select(Warehouse.code, Location.code).join(Location, Location.warehouse_id == Warehouse.id)
        .where(Location.kind == "NORMAL", Location.active.is_(True), Warehouse.code == MAIN)
        .order_by(Warehouse.code, Location.code))]
    xs._fill_sheet(ws, 2, rows, total)
    xs._dropdown(ws, 1, depots, len(rows) + total, True)
    ex = xs._sheet(wb, EXTRA, "Yalnız aynı ürün başka rafta da varsa veya SKT'si varsa. Ürün: stok kodu, ürün kodu veya tam adı. "
                   "Aynı ürün ve raf iki kez yazılamaz.",
                   [("Ürün", 26, True), ("Depo", 18, True), ("Raf", 18, False), ("Miktar", 12, False), ("SKT", 16, False),
                    ("Ürün adı (bilgi)", 44, False)])
    xs._fill_sheet(ex, 6, more, total)
    xs._dropdown(ex, 2, depots, len(more) + total, True)
    xs.machine_sheet(s, wb)
    if left:                                                 # area, quarantine, in transit: said, not dropped silently
        ws = xs._sheet(wb, OUTSIDE, "Yalnız bilgi: raf ve giriş alanı dışındaki veya pasif ürünlerdeki stok. Bu sayfa yüklenmez.",
                       [("Stok kodu", 16, False), ("Ürün", 44, False), ("Yer", 22, False), ("Parti", 22, False),
                        ("Miktar", 12, False), ("Birim", 10, False)])
        xs._fill_sheet(ws, 6, left)
    ws = wb[xs.SHEET[xs.PRODUCTS]]
    if pictures:
        _add_pictures(s, ws)
    for sheet in wb.worksheets:
        if sheet.title in (SHELVES, EXTRA):
            sheet.freeze_panes = f"A{xs.HEADER_ROW + 1}"
    order = [xs.SHEET[xs.PRODUCTS], SHELVES, EXTRA, xs.CATEGORY_SHEET, xs.SHEET[xs.MACHINES]]
    wb._sheets.sort(key=lambda w: order.index(w.title) if w.title in order else len(order))
    wb.active = 0
    wb.save(path)
    return path


def _add_pictures(s: Session, ws):
    from openpyxl.drawing.image import Image
    from openpyxl.utils import get_column_letter as col
    heads = {str(c.value): c.column for c in ws[xs.HEADER_ROW] if c.value}
    places = {1: heads["Ürün görseli"], 2: heads["Ürün etiketi"], 3: heads["Tedarikçi etiket görseli"]}
    prods = {p.sku: p for p in s.scalars(select(Product))}
    for n in range(xs.HEADER_ROW + 1, ws.max_row + 1):
        p = prods.get(ws.cell(n, heads["Stok kodu"]).value)
        for slot, column in places.items() if p is not None else ():
            f = maintenance.photo_path(p, slot)
            if f:
                img = Image(str(f))
                k = min(78 / img.width, 78 / img.height)
                img.width, img.height = img.width * k, img.height * k
                ws.add_image(img, f"{col(column)}{n}")
                ws.row_dimensions[n].height = 62
