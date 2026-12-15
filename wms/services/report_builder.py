# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reports. Every report returns its result in the same shape (Report); the UI, Excel and PDF all draw it the same way.

Calculation principles
- Cancellation (undo) records in the period count towards the type of the operation they cancel and zero it out:
  10 issued + cancellation of that issue = 0 consumption. So operations entered wrongly and corrected do not inflate
  the report.
- "External flow" sign: coming in from outside (+), leaving the system (−), moves inside the warehouse (0).
- Aggregation is done in the database; as the ledger grows the report time scales with the number of products, not
  with the number of rows.
"""
from collections import defaultdict
from typing import NamedTuple
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from sqlalchemy import Integer, and_, case, cast, func, or_, select
from sqlalchemy.orm import Session, aliased, lazyload

from .. import units
from ..config import WARNING_FACTOR
from ..models import Category, Location, Movement, Product, StockRule, Warehouse
from . import stock

STATUS_TONES = {"KRİTİK": "danger", "UYARI": "warning", "A": "danger", "B": "warning", "C": "muted",
                "GEÇTİ": "danger", "YAKLAŞTI": "warning", "İYİ": "success", "GECİKTİ": "danger", "YAKLAŞIYOR": "warning"}


@dataclass
class Col:
    title: str
    kind: str = "text"        # text | qty | money | pct | int | date | days | status
    total: bool = False       # summed in the totals row?


@dataclass
class Report:
    key: str
    title: str
    subtitle: str = ""
    columns: list[Col] = field(default_factory=list)
    rows: list[list] = field(default_factory=list)
    kpis: list[tuple[str, str, str]] = field(default_factory=list)      # (title, value, tone)
    chart: tuple[str, list[tuple[str, float]]] | None = None
    notes: list[str] = field(default_factory=list)

    machine_groups: list[tuple] = field(default_factory=list)  # machine analysis row → recorded name, id and line

    def totals(self) -> list | None:
        if not any(c.total for c in self.columns):
            return None
        out = []
        for i, c in enumerate(self.columns):
            if c.total:
                out.append(units.norm(sum((r[i] or 0) for r in self.rows if isinstance(r[i], (int, float)))))
            else:
                out.append("TOPLAM" if i == 0 else "")
        return out


@dataclass
class Params:
    start: date
    end: date                      # dahil
    warehouse: str = ""            # "" = all, ANA (main), KUCUK (line-side)
    category_id: int | None = None
    idle_days: int = 60            # dead-stock threshold
    line: str = ""                 # usage reports: production line ("" = all)
    machine: str = ""              # usage reports: one machine ("" = all)
    product_id: int | None = None  # usage reports: one part
    cost: bool = False             # add cost / value columns (only for the 'cost' permission; never on the web)

    recorded_machine: tuple | None = None

    @property
    def since(self) -> datetime:
        return datetime.combine(self.start, datetime.min.time())

    @property
    def until(self) -> datetime:
        return datetime.combine(self.end + timedelta(days=1), datetime.min.time())

    @property
    def days(self) -> int:
        return max(1, (self.end - self.start).days + 1)

    def label(self, s: Session) -> str:
        parts = [f"{self.start:%d.%m.%Y} – {self.end:%d.%m.%Y}"]
        if self.warehouse:
            parts.append(s.scalar(select(Warehouse.name).where(Warehouse.code == self.warehouse)) or self.warehouse)
        if self.category_id:
            parts.append(s.scalar(select(Category.name).where(Category.id == self.category_id)) or "")
        if self.line:
            parts.append(self.line)
        if self.machine:
            parts.append(self.machine)
        if self.product_id:
            pr = s.get(Product, self.product_id)
            parts.append(pr.sku if pr else "")
        return " · ".join(p for p in parts if p)

    def machine_filter(self, s: Session):
        from .maintenance import get_machine
        machine = get_machine(s, self.machine) if self.machine else None
        wanted = self.machine.strip().casefold()
        if self.recorded_machine is not None:
            _, ident, line = self.recorded_machine
            conditions = [Movement.machine_id == ident, Movement.machine_line == line]
        else:
            conditions = [Movement.machine_line == self.line] if self.line else []
            if machine:
                # Preserve exact Unicode matching of historical references that lack a stored ID.
                conditions.append(or_(Movement.machine_id == machine.id, Movement.machine_id.is_(None)))

        def matches(name, machine_id, line):
            if self.recorded_machine is not None:
                return ((name or "").strip(), machine_id, line) == self.recorded_machine
            if self.line and self.line != line:
                return False
            if not wanted:
                return True
            if machine and machine_id is not None:
                return machine.id == machine_id
            return (name or "").strip().casefold() == wanted
        return conditions, matches


def money(v: float) -> str:
    """An amount in the currency of the setting (₺ / $ / €)."""
    from ..money import fmt
    return fmt(v, 2)


# ---------------- shared helpers ----------------
def _products(s: Session, p: Params, active_only=True) -> dict[int, Product]:
    q = select(Product)
    if active_only:
        q = q.where(Product.active.is_(True))
    if p.category_id:
        q = q.where(Product.category_id == p.category_id)
    return {x.id: x for x in s.scalars(q)}


def _wh_id(s: Session, p: Params) -> int | None:
    return s.scalar(select(Warehouse.id).where(Warehouse.code == p.warehouse)) if p.warehouse else None


def _available(s: Session, p: Params) -> dict[int, float]:
    """Available quantity per product (with the warehouse filter)."""
    wid = _wh_id(s, p)
    out: dict[int, float] = defaultdict(float)
    for (pid, w), q in stock.available_map(s).items():
        if wid is None or w == wid:
            out[pid] += q
    return {k: units.norm(v) for k, v in out.items()}


def _flows(s: Session, p: Params, *, split_corrections: bool = False) -> dict[tuple[int, str], dict]:
    """Movements in the period: {(product, effective type): {'qty': quantity with cancellations deducted, 'ext': signed
    external flow, 'n': operation count}}. Cancellations count towards the type of the operation they cancel (negative
    quantity)."""
    orig = aliased(Movement)
    eff_type = case((Movement.type == "REVERSE", orig.type), else_=Movement.type)
    is_rev = Movement.type == "REVERSE"
    if split_corrections:
        ref = case((is_rev, orig.ref), else_=Movement.ref)
        eff_type = case((and_(eff_type == "ADJUST", ref == stock.CORRECTION_REF), "STOCK_CORRECTION"),
                        else_=eff_type)
    ext = case((and_(Movement.from_loc_id.is_(None), Movement.to_loc_id.is_not(None)), Movement.qty),
               (and_(Movement.to_loc_id.is_(None), Movement.from_loc_id.is_not(None)), -Movement.qty), else_=0)
    signed_qty = case((is_rev, -Movement.qty), else_=Movement.qty)
    q = (select(Movement.product_id, eff_type, func.sum(signed_qty), func.sum(ext),
                func.sum(case((is_rev, 0), else_=1)))
         .outerjoin(orig, and_(is_rev, orig.id == cast(func.substr(Movement.ref, 8), Integer)))
         .where(Movement.ts >= p.since, Movement.ts < p.until, Movement.type.not_in(("TRANSIT_SPLIT", "BATCH_ASSIGN", "BATCH_SPLIT")))
         .group_by(Movement.product_id, eff_type))
    wid = _wh_id(s, p)
    if wid is not None:
        loc_ids = select(Location.id).where(Location.warehouse_id == wid)
        q = q.where(or_(Movement.from_loc_id.in_(loc_ids), Movement.to_loc_id.in_(loc_ids)))
    return {(pid, t): {"qty": units.norm(qq or 0), "ext": units.norm(e or 0), "n": n or 0}
            for pid, t, qq, e, n in s.execute(q) if t}


def _consumption(s: Session, p: Params) -> dict[int, float]:
    """Consumption in the period (Issue; including the used part of Usage & return), cancellations deducted."""
    return {pid: v["qty"] for (pid, t), v in _flows(s, p).items() if t == "ISSUE" and v["qty"] > 0}


def _last_moves(s: Session) -> dict[int, datetime]:
    return dict(s.execute(select(Movement.product_id, func.max(Movement.ts)).group_by(Movement.product_id)).all())


def _price(pr: Product) -> float:
    return pr.price or 0


# ---------------- reports ----------------
def stock_value(s: Session, p: Params) -> Report:
    prods = _products(s, p)
    avail = stock.available_map(s)
    whs = {w.code: w.id for w in s.scalars(select(Warehouse))}
    rows, by_cat, no_price = [], defaultdict(float), 0
    for pid, pr in prods.items():
        a, k = avail.get((pid, whs["ANA"]), 0), avail.get((pid, whs["KUCUK"]), 0)
        if p.warehouse == "ANA":
            k = 0
        elif p.warehouse == "KUCUK":
            a = 0
        tot = units.norm(a + k)
        if tot <= 0:
            continue
        val = tot * _price(pr)
        no_price += pr.price is None
        by_cat[pr.category.name if pr.category else "Kategorisiz"] += val
        rows.append([pr.sku, pr.title, pr.category.name if pr.category else "—", pr.unit, a, k, tot,
                     pr.price if pr.price is not None else None, round(val, 2)])
    rows.sort(key=lambda r: -r[8])
    total = sum(r[8] for r in rows)
    r = Report("stock_value", "Stok değeri", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Kategori"), Col("Birim"), Col("Ana depo", "qty"),
        Col("Küçük depo", "qty"), Col("Toplam", "qty"), Col("Birim fiyat", "money"), Col("Değer", "money", True)],
        rows=rows)
    r.kpis = [("Toplam stok değeri", money(total), "success"), ("Stoklu ürün", str(len(rows)), "primary"),
              ("Fiyatı girilmemiş", str(no_price), "warning" if no_price else "muted")]
    r.chart = ("Kategoriye göre değer", sorted(((k, round(v, 2)) for k, v in by_cat.items()), key=lambda x: -x[1])[:8])
    if no_price:
        r.notes.append(f"{no_price} üründe birim fiyat yok; bu ürünlerin değeri 0 sayıldı.")
    r.notes.append("Kullanılabilir stok: yoldaki, karantinadaki ve ekipman alanındaki miktar hariç (anlık durum).")
    return r


def movement_summary(s: Session, p: Params) -> Report:
    prods = _products(s, p, active_only=False)
    fl = _flows(s, p, split_corrections=True)
    agg: dict[int, dict] = defaultdict(lambda: defaultdict(float))
    for (pid, t), v in fl.items():
        if pid not in prods:
            continue
        a = agg[pid]
        a["n"] += v["n"]
        if t == "RECEIVE":
            a["in"] += v["qty"]
        elif t in ("RETURN_USE",):
            a["back"] += v["qty"]
        elif t == "ISSUE":
            a["use"] += v["qty"]
        elif t == "ADJUST":
            a["adj"] += v["ext"]
        elif t == "STOCK_CORRECTION":
            a["correction"] += v["ext"]
        elif t in ("TRANSFER_OUT",):
            a["tr"] += v["qty"]
        elif t in ("RETURN_OUT",):
            a["ret"] += v["qty"]
        a["net"] += v["ext"]
    rows = []
    for pid, a in agg.items():
        pr = prods[pid]
        rows.append([pr.sku, pr.title, pr.unit, units.norm(a["in"]), units.norm(a["back"]), units.norm(a["use"]),
                     units.norm(a["adj"]), units.norm(a["tr"]), units.norm(a["ret"]), units.norm(a["net"]), int(a["n"]),
                     units.norm(a["correction"])])
    rows.sort(key=lambda r: (-r[10], r[0]))
    r = Report("movement_summary", "Dönem hareket özeti", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Birim"), Col("Mal kabul", "qty"), Col("Kullanımdan dönüş", "qty"),
        Col("Tüketim (çıkış)", "qty"), Col("Sayım farkı", "qty"), Col("Transfer (ana→küçük)", "qty"),
        Col("İade (küçük→ana)", "qty"), Col("Net değişim", "qty"), Col("Hareket kaydı", "int", True),
        Col("Stok düzeltme", "qty")], rows=rows)
    r.kpis = [(title, units.fmt(sum(row[index] != 0 for row in rows)), tone) for title, index, tone in (
        ("Mal kabulü olan ürün", 3, "success"), ("Tüketimi olan ürün", 5, "primary"),
        ("Küçük depoya gönderilen ürün", 7, "primary"), ("Sayım farkı olan ürün", 6, "warning"),
        ("Stoğu düzeltilen ürün", 11, "warning"))]
    r.chart = ("En çok hareket kaydı olan ürünler", [(x[1], x[10]) for x in rows[:8] if x[10]])
    r.notes.append("Miktarlar iptaller düşüldükten sonra gösterilir. Net değişim depo dışına giriş ve çıkışları "
                   "içerir. Depolar arası hareket toplam stoğu değiştirmez.")
    return r


def consumption(s: Session, p: Params) -> Report:
    prods = _products(s, p)
    use = _consumption(s, p)
    avail = _available(s, p)
    last = _last_moves(s)
    rows, total_val = [], 0.0
    for pid, q in use.items():
        if pid not in prods:
            continue
        pr = prods[pid]
        daily = q / p.days
        have = avail.get(pid, 0)
        days_left = round(have / daily) if daily > 0 else None
        val = q * _price(pr)
        total_val += val
        rows.append([pr.sku, pr.title, pr.unit, q, round(daily, 3), have, days_left, round(val, 2),
                     last.get(pid)])
    rows.sort(key=lambda r: -r[3])
    short = sum(1 for r in rows if r[6] is not None and r[6] < 14)
    r = Report("consumption", "Tüketim ve yeterlilik", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Birim"), Col("Tüketim", "qty", True), Col("Günlük ort.", "qty"),
        Col("Mevcut", "qty"), Col("Kaç gün yeter", "days"), Col("Tüketim değeri", "money", True), Col("Son hareket", "date")],
        rows=rows)
    r.kpis = [("Tüketim değeri", money(total_val), "primary"), ("Tüketilen ürün", str(len(rows)), "muted"),
              ("14 günden az yetecek", str(short), "danger" if short else "success")]
    r.chart = ("En çok tüketilen", [(x[1], x[3]) for x in rows[:10]])
    r.notes.append(f"Günlük ortalama = dönem tüketimi / {p.days} gün. 'Kaç gün yeter' = mevcut kullanılabilir / günlük ort.")
    return r


def reorder(s: Session, p: Params) -> Report:
    prods = _products(s, p)
    avail = stock.available_map(s)
    whs = {w.id: w for w in s.scalars(select(Warehouse))}
    p90 = Params(date.today() - timedelta(days=89), date.today(), p.warehouse, p.category_id)
    use90 = _consumption(s, p90)
    rows, est = [], 0.0
    q = select(StockRule).where(stock.enabled_rule())
    if p.warehouse:
        q = q.where(StockRule.warehouse_id == _wh_id(s, p))
    for rule in s.scalars(q):
        pr = prods.get(rule.product_id)
        if pr is None:
            continue
        have = avail.get((pr.id, rule.warehouse_id), 0)
        st = stock.status_for(have, rule.min_qty, WARNING_FACTOR)
        if st == "YETERLİ":
            continue
        target = rule.max_qty if rule.max_qty else rule.min_qty * 2
        need = units.norm(max(0, target - have))
        if units.is_count_unit(pr.unit):
            need = int(-(-need // 1))
        daily = use90.get(pr.id, 0) / 90
        runout = (date.today() + timedelta(days=int(have / daily))) if daily > 0 else None
        cost = need * _price(pr)
        est += cost
        sup = pr.supplier
        rows.append([st, pr.sku, pr.title, whs[rule.warehouse_id].name, pr.unit, have, units.norm(rule.min_qty),
                     units.norm(target), need, sup.name if sup else "—", sup.lead_days if sup else None, runout,
                     round(cost, 2)])
    rows.sort(key=lambda r: (r[0] != "KRİTİK", r[11] or date.max))
    crit = sum(1 for r in rows if r[0] == "KRİTİK")
    r = Report("reorder", "Kritik stok ve sipariş önerisi", columns=[
        Col("Durum", "status"), Col("Stok kodu"), Col("Ürün"), Col("Depo"), Col("Birim"), Col("Mevcut", "qty"),
        Col("Min", "qty"), Col("Hedef", "qty"), Col("Önerilen sipariş", "qty"), Col("Tedarikçi"),
        Col("Tedarik (gün)", "days"), Col("Tahmini bitiş", "date"), Col("Tahmini tutar", "money", True)], rows=rows)
    r.kpis = [("Kritik", str(crit), "danger" if crit else "success"), ("Uyarıda", str(len(rows) - crit), "warning"),
              ("Tahmini sipariş tutarı", money(est), "primary")]
    r.notes.append("Önerilen sipariş = hedef (max; yoksa 2 × min) − mevcut. Tahmini bitiş son 90 günün tüketim "
                   "ortalamasıyla hesaplanır. Bu rapor tarih aralığından bağımsız, anlık durumdur.")
    return r


AGE_BUCKETS = [(30, "0–30 gün"), (90, "31–90 gün"), (180, "91–180 gün"), (10 ** 9, "180+ gün")]


def batch_aging(s: Session, p: Params) -> Report:
    prods = _products(s, p)
    locs = {l.id: l for l in s.scalars(select(Location))}
    first = {(pid, b): t for pid, b, t in s.execute(
        select(Movement.product_id, Movement.batch, func.min(Movement.ts)).group_by(Movement.product_id, Movement.batch))}
    wid = _wh_id(s, p)
    today = datetime.now()
    rows, buckets = [], defaultdict(float)
    for (lid, pid, b), q in stock.lots(s).items():
        loc = locs[lid]
        if pid not in prods or loc.kind in ("TRANSIT",) or (wid and loc.warehouse_id != wid):
            continue
        pr = prods[pid]
        since = first.get((pid, b))
        age = (today - since).days if since else 0
        bucket = next(lbl for lim, lbl in AGE_BUCKETS if age <= lim)
        val = q * _price(pr)
        buckets[bucket] += val
        rows.append([pr.sku, pr.title, stock.batch_label(b), loc.full_code, pr.unit, q, since, age, bucket, round(val, 2)])
    rows.sort(key=lambda r: -r[7])
    old = sum(r[9] for r in rows if r[7] > 180)
    r = Report("batch_aging", "Parti yaşlandırma", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Parti"), Col("Adres"), Col("Birim"), Col("Miktar", "qty"),
        Col("İlk giriş", "date"), Col("Yaş (gün)", "days"), Col("Yaş grubu"), Col("Değer", "money", True)], rows=rows)
    r.kpis = [(lbl, money(buckets.get(lbl, 0)), "danger" if lbl == "180+ gün" and buckets.get(lbl) else "muted")
              for _, lbl in AGE_BUCKETS]
    r.chart = ("Yaş grubuna göre değer", [(lbl, round(buckets.get(lbl, 0), 2)) for _, lbl in AGE_BUCKETS])
    if old:
        r.notes.append(f"180 günden eski partilerde {money(old)} değerinde stok var; önce bunların kullanılması önerilir.")
    r.notes.append("Partisiz stokta yaş, ürünün partisiz ilk girişinden hesaplanır. Yoldaki stok hariçtir.")
    return r


def dead_stock(s: Session, p: Params) -> Report:
    prods = _products(s, p)
    avail = _available(s, p)
    last = _last_moves(s)
    now = datetime.now()
    rows = []
    for pid, have in avail.items():
        if pid not in prods or have <= 0:
            continue
        lt = last.get(pid)
        idle = (now - lt).days if lt else 9999
        if idle < p.idle_days:
            continue
        pr = prods[pid]
        rows.append([pr.sku, pr.title, pr.category.name if pr.category else "—", pr.unit, have, lt, idle,
                     round(have * _price(pr), 2)])
    rows.sort(key=lambda r: -r[7])
    val = sum(r[7] for r in rows)
    r = Report("dead_stock", "Atıl stok", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Kategori"), Col("Birim"), Col("Miktar", "qty"), Col("Son hareket", "date"),
        Col("Hareketsiz (gün)", "days"), Col("Bağlı değer", "money", True)], rows=rows)
    r.kpis = [("Atıl ürün", str(len(rows)), "warning" if rows else "success"), ("Bağlı değer", money(val), "danger" if val else "muted"),
              ("Eşik", f"{p.idle_days} gün", "muted")]
    r.chart = ("En çok değer bağlayan", [(x[1], x[7]) for x in rows[:8]])
    return r


def adjustments(s: Session, p: Params) -> Report:
    prods = _products(s, p, active_only=False)
    rows, plus, minus = [], 0.0, 0.0
    for (pid, t), v in _flows(s, p, split_corrections=True).items():
        if t != "ADJUST" or pid not in prods or not v["ext"]:
            continue
        pr = prods[pid]
        val = v["ext"] * _price(pr)
        if v["ext"] > 0:
            plus += val
        else:
            minus += val
        rows.append([pr.sku, pr.title, pr.unit, v["ext"] if v["ext"] > 0 else 0, -v["ext"] if v["ext"] < 0 else 0,
                     v["ext"], v["n"], round(val, 2)])
    rows.sort(key=lambda r: r[7])
    r = Report("adjustments", "Sayım farkları", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Birim"), Col("Fazla çıkan", "qty", True), Col("Eksik çıkan", "qty", True),
        Col("Net", "qty", True), Col("Düzeltme sayısı", "int", True), Col("Değer etkisi", "money", True)], rows=rows)
    r.kpis = [("Fazla (değer)", money(plus), "success"), ("Eksik (değer)", money(-minus), "danger" if minus else "muted"),
              ("Net etki", money(plus + minus), "primary")]
    r.chart = ("En büyük eksikler", [(x[1], -x[7]) for x in rows if x[7] < 0][:8])
    r.notes.append("Eksik çıkan miktarlar kayıp, fire veya kayıt dışı çıkış olabilir; düzenli tekrarlayan ürünleri inceleyin.")
    return r


def user_activity(s: Session, p: Params) -> Report:
    q = (select(Movement.user, Movement.type, func.count(func.distinct(func.coalesce(func.nullif(Movement.op_id, ""),
                                                                                       cast(Movement.id, Integer)))),
                func.max(Movement.ts))
         .where(Movement.ts >= p.since, Movement.ts < p.until).group_by(Movement.user, Movement.type))
    data: dict[str, dict] = defaultdict(lambda: defaultdict(int))
    lastseen: dict[str, datetime] = {}
    for u, t, n, last in s.execute(q):
        u = u or "sistem"
        data[u][t] += n
        lastseen[u] = max(last, lastseen.get(u, last))
    groups = [("Kabul", {"RECEIVE"}), ("Yerleştirme", {"PUTAWAY"}), ("Çıkış", {"ISSUE"}),
              ("Transfer", {"TRANSFER_OUT", "TRANSFER_IN"}), ("İade", {"RETURN_OUT", "RETURN_IN", "RETURN_USE"}),
              ("Alan", {"AREA_OUT", "AREA_RETURN"}), ("Sayım", {"ADJUST"}), ("İptal", {"REVERSE"})]
    rows = []
    for u, d in data.items():
        vals = [sum(d[t] for t in ts) for _, ts in groups]
        total = sum(vals)
        rows.append([u, *vals, total, round(100 * vals[-1] / total, 1) if total else 0, lastseen[u]])
    rows.sort(key=lambda r: -r[9])
    r = Report("user_activity", "Kullanıcı işlem raporu", columns=[
        Col("Kullanıcı"), *[Col(g, "int", True) for g, _ in groups], Col("Toplam", "int", True), Col("İptal oranı %", "pct"),
        Col("Son işlem", "date")], rows=rows)
    tot = sum(r_[9] for r_ in rows)
    r.kpis = [("Toplam işlem", units.fmt(tot), "primary"), ("Aktif kullanıcı", str(len(rows)), "muted"),
              ("İptal", units.fmt(sum(r_[8] for r_ in rows)), "warning")]
    r.chart = ("Kullanıcıya göre işlem", [(x[0], x[9]) for x in rows[:10]])
    r.notes.append("Bir işlem birden fazla partiye bölündüyse tek işlem sayılır. Yüksek iptal oranı, eğitim ihtiyacına işaret edebilir.")
    return r


def abc(s: Session, p: Params) -> Report:
    prods = _products(s, p)
    use = _consumption(s, p)
    items = [(pid, q, q * _price(prods[pid])) for pid, q in use.items() if pid in prods]
    items.sort(key=lambda x: -x[2])
    total = sum(v for _, _, v in items) or 1
    rows, cum, counts = [], 0.0, defaultdict(int)
    for i, (pid, q, v) in enumerate(items):
        cum += v
        share, cum_share = 100 * v / total, 100 * cum / total
        # By the item's midpoint in the cumulative share: ≤80% A, ≤95% B, the rest C (the largest item is always A).
        # The midpoint keeps a large item that crosses a boundary from unfairly dropping to the lower class.
        mid = cum_share - share / 2
        cls = "A" if (mid <= 80 or i == 0) else "B" if mid <= 95 else "C"
        counts[cls] += 1
        pr = prods[pid]
        rows.append([cls, pr.sku, pr.title, pr.unit, q, round(v, 2), round(share, 1), round(cum_share, 1)])
    r = Report("abc", "ABC analizi", columns=[
        Col("Sınıf", "status"), Col("Stok kodu"), Col("Ürün"), Col("Birim"), Col("Tüketim", "qty"),
        Col("Tüketim değeri", "money", True), Col("Pay %", "pct"), Col("Kümülatif %", "pct")], rows=rows)
    r.kpis = [("A sınıfı", f"{counts['A']} ürün", "danger"), ("B sınıfı", f"{counts['B']} ürün", "warning"),
              ("C sınıfı", f"{counts['C']} ürün", "muted")]
    r.chart = ("Tüketim değerinin dağılımı", [("A", sum(x[5] for x in rows if x[0] == "A")),
                                             ("B", sum(x[5] for x in rows if x[0] == "B")),
                                             ("C", sum(x[5] for x in rows if x[0] == "C"))])
    r.notes.append("A: tüketim değerinin ilk %80'i (sıkı takip, sık sayım), B: sonraki %15, C: kalan %5 — kalemin "
                   "kümülatif paydaki orta noktasına göre. Fiyatı girilmemiş ürünler değer 0 olduğundan C'ye düşer.")
    return r


# ---------------- maintenance-oriented usage reports ----------------
class Usage(NamedTuple):
    ts: datetime
    product: Product
    qty: float
    machine: str
    reason: str
    user: str
    location: str
    batch: str
    receiver: str
    work_order: str
    cost: float | None
    line: str | None
    unit_price: float | None
    currency: str | None
    machine_id: int | None
    unit: str


def _usage(s: Session, p: Params) -> list[Usage]:
    """Usage in the period (Issue for consumption + the used part of Take back from area), excluding cancelled ones.
    Items returned unused come with a negative quantity: [(ts, product, qty, machine, what for, user, location, lot)]."""
    undone = select(cast(func.substr(Movement.ref, 8), Integer)).where(Movement.type == "REVERSE")
    conditions, ok = p.machine_filter(s)
    q = (select(Movement.ts, Movement.type, Movement.qty, Movement.ref, Movement.note, Movement.user,
                Movement.from_loc_id, Movement.to_loc_id, Movement.batch, Movement.receiver, Movement.work_order,
                Movement.unit_cost, Movement.cost_currency, Movement.usage_unit, Movement.machine_id,
                Movement.machine_line, Product)
         .join(Product, Product.id == Movement.product_id).options(lazyload(Product.supplier))
         .where(Movement.type.in_(("ISSUE", "RETURN_USE")), Movement.ts >= p.since, Movement.ts < p.until,
                Movement.id.not_in(undone), *conditions)
         .order_by(Movement.ts.desc()))
    if p.category_id:
        q = q.where(Product.category_id == p.category_id)
    if p.product_id:
        q = q.where(Product.id == p.product_id)
    from ..money import code
    currency = code()
    locs = {l.id: l.full_code for l in s.scalars(select(Location))}
    out = []
    for m in s.execute(q):
        pr = m.Product
        if not ok(m.ref, m.machine_id, m.machine_line):
            continue
        qty = units.norm(m.qty if m.type == "ISSUE" else -m.qty)
        uc = m.unit_cost
        # records written before 1.9.8 do not store the currency or unit: the app had one currency setting then, and the
        # unit of the product applied (the ledger is sealed and cannot be filled in afterwards)
        cur = m.cost_currency or (currency if m.machine_line is None and uc is not None else None)
        out.append(Usage(m.ts, pr, qty, (m.ref or "").strip(), (m.note or "").strip(), m.user,
                    locs.get(m.from_loc_id or m.to_loc_id, "—"), m.batch, m.receiver or "", m.work_order or "",
                    round(qty * uc, 2) if uc is not None and cur == currency else None,
                    m.machine_line, uc, cur, m.machine_id, m.usage_unit or pr.unit or "—"))
    return out


COST_RULE = ("Maliyet = kullanılan miktar × parçanın kullanıldığı gündeki birim fiyatı. Fiyat sonradan değişse de "
             "geçmiş maliyet değişmez. Kullanılmadan geri dönen parçalar maliyetten düşülür, iptal edilen işlemler sayılmaz.")


def _cost_kpis(r: Report, data: list[Usage], total: float, title: str = "Kullanım maliyeti"):
    missing = any(u.cost is None for u in data)
    r.kpis.insert(0, (f"{title} (eksik)" if missing else title, money(total), "warning" if missing else "primary"))
    used = [u for u in data if u.qty > 0]
    known = sum(u.unit_price is not None for u in used)
    if known < len(used):
        r.kpis.insert(1, ("Fiyatı bilinen kullanım", f"%{round(100 * known / len(used))}", "warning"))
    _cost_note(r, data)


def _cost_note(r: Report, data: list[Usage]):
    other = defaultdict(float)
    for u in data:
        if u.cost is None and u.unit_price is not None:
            other[u.currency or "Para birimi kaydedilmemiş"] += round(u.qty * u.unit_price, 2)
    if other:
        r.notes.append("Ayrı tutarlar: " + " · ".join(f"{key}: {units.fmt(value)}" for key, value in sorted(other.items())))
    missing = [u for u in data if u.unit_price is None]
    if missing:
        products = len({u.product.id for u in missing})
        r.notes.append(f"{products} parçanın birim fiyatı girilmemiş: {len(missing)} hareketin tutarı bilinmiyor.")
    r.notes.append(COST_RULE)


def _add(a: dict, cost: float | None):
    """Sums a usage's cost; None (no price) is remembered instead of being counted as 0."""
    if cost is None:
        a["unpriced"] = True
    else:
        a["cost"] += cost


def _cost_cell(a: dict) -> float | None:
    return None if a.get("unpriced") and not a["cost"] else round(a["cost"], 2)


NO_MACHINE = "(makine belirtilmemiş)"


def usage_summary(s: Session, p: Params) -> Report:
    data = _usage(s, p)
    avail = _available(s, Params(p.start, p.end, "", p.category_id))
    agg: dict[int, dict] = {}
    for usage in data:
        ts, pr, q, mach = usage[:4]
        a = agg.setdefault((pr.id, usage.unit), {"p": pr, "qty": 0.0, "n": 0, "mach": set(), "last": None, "cost": 0.0})
        a["qty"] += q
        _add(a, usage.cost)
        if q > 0:
            a["n"] += 1
            a["mach"].add(usage.machine_id or mach or NO_MACHINE)
            a["last"] = max(a["last"] or ts, ts)
    rows = []
    for (pid, unit), a in agg.items():
        pr, qty = a["p"], units.norm(a["qty"])
        daily = qty / p.days
        have = avail.get(pid, 0) if pr.unit == unit else None
        rows.append([pr.sku, pr.title, unit, qty, a["n"], len(a["mach"]), round(daily, 3), have,
                     round(have / daily) if daily > 0 and have is not None else None, a["last"]] + ([_cost_cell(a)] if p.cost else []))
    rows.sort(key=lambda r: -r[4])
    short = sum(1 for r in rows if r[8] is not None and r[8] < 14)
    r = Report("usage_summary", "Kullanım özeti", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Birim"), Col("Kullanılan", "qty"), Col("Kullanım sayısı", "int", True),
        Col("Makine sayısı", "int"), Col("Günlük ort.", "qty"), Col("Depoda", "qty"), Col("Kaç gün yeter", "days"),
        Col("Son kullanım", "date")] + ([Col("Maliyet", "money", True)] if p.cost else []), rows=rows)
    r.kpis = [("Kullanım işlemi", str(sum(x[4] for x in rows)), "primary"),
              ("Kullanılan parça çeşidi", str(len({u.product.id for u in data if u.qty > 0})), "muted"),
              ("14 günden az yetecek", str(short), "danger" if short else "success")]
    if p.cost:
        _cost_kpis(r, data, sum(x[10] or 0 for x in rows))
    top = rows[:10]
    dup = {t for t in (x[1] for x in top) if sum(1 for y in top if y[1] == t) > 1}
    r.chart = ("En sık kullanılan (işlem sayısı)",       # products with the same name are told apart by stock code
               [(f"{x[1]} ({x[0]})" if x[1] in dup else x[1], x[4]) for x in top])
    r.notes.append(f"Kullanılan = Tüketime ver + Alandan geri al'da kullanılan − kullanılmadan dönen; iptal edilen "
                   f"işlemler hariç. "
                   f"'Kaç gün yeter' = depodaki miktar / günlük ortalama ({p.days} gün).")
    return r


def usage_by_machine(s: Session, p: Params) -> Report:
    data = _usage(s, p)
    agg: dict[tuple, dict] = {}
    per_machine: dict[str, int] = defaultdict(int)
    cost_m: dict[str, float] = defaultdict(float)
    for usage in data:
        ts, pr, q, mach, why = usage[:5]
        m = mach or NO_MACHINE
        a = agg.setdefault((m, usage.machine_id, pr.id, usage.unit), {"p": pr, "qty": 0.0, "n": 0, "last": None, "why": set(), "cost": 0.0})
        a["qty"] += q
        _add(a, usage.cost)
        cost_m[m] += usage.cost or 0
        if q <= 0:
            continue
        a["n"] += 1
        a["last"] = max(a["last"] or ts, ts)
        if why:
            a["why"].add(why)
        per_machine[m] += 1
    rows = [[m, a["p"].sku, a["p"].title, unit, units.norm(a["qty"]), a["n"], a["last"],
             " · ".join(sorted(a["why"]))[:120]] + ([_cost_cell(a)] if p.cost else [])
            for (m, _mid, _pid, unit), a in agg.items()]
    rows.sort(key=lambda r: (r[0] == NO_MACHINE, r[0], -r[5]))
    missing = per_machine.get(NO_MACHINE, 0)
    r = Report("usage_by_machine", "Makineye göre kullanım", columns=[
        Col("Makine / hat"), Col("Stok kodu"), Col("Ürün"), Col("Birim"), Col("Kullanılan", "qty"),
        Col("Kullanım sayısı", "int", True), Col("Son kullanım", "date"), Col("Ne için")]
        + ([Col("Maliyet", "money", True)] if p.cost else []), rows=rows)
    r.kpis = [("Makine / hat", str(len([m for m in per_machine if m != NO_MACHINE])), "primary"),
              ("Kullanım işlemi", str(sum(per_machine.values())), "muted"),
              ("Makinesi yazılmamış", str(missing), "warning" if missing else "success")]
    r.chart = ("Makineye göre kullanım sayısı", sorted(per_machine.items(), key=lambda x: -x[1])[:10])
    if p.cost:
        _cost_kpis(r, data, sum(cost_m.values()))
        r.chart = ("Makineye göre maliyet", [(k, round(v, 2)) for k, v in
                                             sorted(cost_m.items(), key=lambda x: -x[1])[:10] if v > 0])
    if missing:
        r.notes.append(f"{missing} kullanımda makine / hat yazılmamış; bu kayıtlar '{NO_MACHINE}' altında toplandı.")
    return r


def usage_history(s: Session, p: Params) -> Report:
    data = _usage(s, p)
    from ..money import code
    same_currency = all(u.currency == code() for u in data if u.unit_price is not None)
    amount_kind = "money" if same_currency else "qty"
    rows = []
    for u in data:
        row = [u.ts, u.product.sku, u.product.title, u.qty, u.unit, u.machine or "—",
               u.reason or ("Kullanılmadan döndü" if u.qty < 0 else "—"), u.receiver or "—", u.work_order or "—",
               u.user or "—", u.location, u.batch or "—", u.line or "—"]
        if p.cost:
            amount = round(u.qty * u.unit_price, 2) if u.unit_price is not None else None
            row.extend([u.currency or "—", u.unit_price, amount])
        rows.append(row)
    r = Report("usage_history", "Kullanım geçmişi", columns=[
        Col("Tarih", "datetime"), Col("Stok kodu"), Col("Ürün"), Col("Miktar", "qty"), Col("Birim"), Col("Makine / hat"),
        Col("Ne için"), Col("Teslim alan"), Col("İş emri"), Col("Kaydeden"), Col("Nereden / nereye"), Col("Parti"), Col("Hat")]
        + ([Col("Para birimi"), Col("Birim fiyat", amount_kind), Col("Tutar", amount_kind, same_currency)] if p.cost else []), rows=rows)
    r.kpis = [("Kullanım işlemi", str(sum(1 for x in rows if x[3] > 0)), "primary"),
              ("Farklı makine", str(len({u.machine_id or u.machine for u in data if u.machine})), "muted")]
    if p.cost:
        _cost_kpis(r, data, sum(x[10] or 0 for x in data), "Toplam tutar")
    if any(x[3] < 0 for x in rows):
        r.notes.append("Eksi miktarlar kullanılmadan depoya dönen parçalardır.")
    return r


def machine_analysis(s: Session, p: Params) -> Report:
    """Per machine: how many uses, which parts and how many, breakdown vs planned maintenance, the part it uses most.
    With the 'cost' permission the cost of the parts used is added."""
    agg: dict[tuple, dict] = {}
    data = _usage(s, p)
    for usage in data:
        ts, pr, q, mach, why = usage[:5]
        m = mach or NO_MACHINE
        a = agg.setdefault((m, usage.line, usage.machine_id), {"n": 0, "qty": 0.0, "parts": {}, "units": set(), "fail": 0, "plan": 0, "last": None,
                               "cost": 0.0})
        if usage.unit == "adet":
            a["qty"] += q
        _add(a, usage.cost)
        if q <= 0:
            continue
        a["n"] += 1
        a["units"].add(usage.unit)
        part = a["parts"].setdefault(pr.id, [pr.title, 0, 0.0])
        part[1] += 1
        part[2] += q
        a["fail"] += why == "Arıza"
        a["plan"] += why in ("Periyodik bakım", "Planlı değişim")
        a["last"] = max(a["last"] or ts, ts)
    grouped = []
    for (m, line, _mid), a in agg.items():
        metric = 2 if len(a["units"]) == 1 else 1
        top = max(a["parts"].values(), key=lambda part: (part[metric], part[0]))[0] if a["parts"] else "—"
        row = [m, line or "—", a["n"], len(a["parts"]), units.norm(a["qty"]),
                     a["fail"], a["plan"], top, a["last"]] + ([_cost_cell(a)] if p.cost else [])
        grouped.append((row, ("" if m == NO_MACHINE else m, _mid, line)))
    grouped.sort(key=lambda item: (-item[0][2], item[0][0]))
    rows = [row for row, _ in grouped]
    fails = sum(r[5] for r in rows)
    uses = sum(r[2] for r in rows)
    r = Report("machine_analysis", "Makine kullanım analizi", columns=[
        Col("Makine"), Col("Hat"), Col("Kullanım sayısı", "int", True), Col("Parça çeşidi", "int"),
        Col("Kullanılan adet", "qty", True), Col("Arıza", "int", True), Col("Periyodik bakım", "int", True),
        Col("En çok kullanılan parça"), Col("Son kullanım", "date")]
        + ([Col("Maliyet", "money", True)] if p.cost else []), rows=rows)
    r.machine_groups = [group for _, group in grouped]
    by_line: dict[str, int] = defaultdict(int)
    for x in rows:
        by_line[x[1]] += x[2]
    r.kpis = [("Kullanım sayısı", str(uses), "primary"),
              ("En çok parça kullanan", rows[0][0] if rows else "—", "warning" if rows else "muted"),
              ("Arıza kaynaklı kullanım", f"{fails} / {uses}", "danger" if fails else "success"),
              ("Hat sayısı", str(len([k for k in by_line if k != "—"])), "muted")]
    r.chart = ("Makineye göre kullanım sayısı", [(x[0], x[2]) for x in rows[:10]])
    if p.cost:
        _cost_kpis(r, data, sum(x[9] or 0 for x in rows))
    r.notes.append("Arıza / periyodik bakım, tüketim kaydındaki 'ne için' seçimine göre sayılır. Hat, makine ve parça "
                   "süzgeçleri uygulanır.")
    if any(a["units"] - {"adet"} for a in agg.values()):
        r.notes.append("Kullanılan adet sütununa yalnızca adet birimli parçalar girer. Birimler farklıysa en çok "
                       "kullanılan parça işlem sayısına göre belirlenir.")
    if len(by_line) > 1:
        r.notes.append("Hatlara göre kullanım sayısı: " + " · ".join(f"{k}: {v}" for k, v in
                                                                   sorted(by_line.items(), key=lambda x: -x[1])))
    return r


def price_history(s: Session, p: Params) -> Report:
    from ..models import PriceChange
    from .. import authz
    changes = (select(PriceChange, Product).join(Product, Product.id == PriceChange.product_id)
               .where(PriceChange.ts >= p.since, PriceChange.ts < p.until)
               .order_by(PriceChange.ts.desc(), PriceChange.id.desc()))
    if p.category_id:
        changes = changes.where(Product.category_id == p.category_id)
    if p.product_id:
        changes = changes.where(Product.id == p.product_id)
    rows = [[c.ts, pr.sku, pr.title, c.old_price, c.new_price, c.currency, c.username or "—"]
            for c, pr in s.execute(changes)] if p.cost and authz.allowed("cost") else []
    return Report("price_history", "Fiyat geçmişi", columns=[
        Col("Tarih", "datetime"), Col("Stok kodu"), Col("Ürün"), Col("Önceki fiyat", "qty"),
        Col("Yeni fiyat", "qty"), Col("Para birimi"), Col("Kaydeden")], rows=rows)


def cost_summary(s: Session, p: Params) -> Report:
    """Where the money went in the period, per category, against the previous period of the same length."""
    data = _usage(s, p)
    before = Params(p.start - timedelta(days=p.days), p.start - timedelta(days=1), p.warehouse, p.category_id,
                    p.idle_days, p.line, p.machine, p.product_id, True)
    old = _usage(s, before)

    def per_category(rows):
        out: dict[str, dict] = defaultdict(lambda: {"cost": 0.0, "n": 0, "parts": set()})
        for x in rows:
            cat = x[1].category.name if x[1].category else "Kategorisiz"
            out[cat]["cost"] += x[10] or 0
            if x[2] > 0:
                out[cat]["n"] += 1
                out[cat]["parts"].add(x[1].id)
        return out

    now_c, old_c = per_category(data), per_category(old)
    total, total_old = sum(v["cost"] for v in now_c.values()), sum(v["cost"] for v in old_c.values())

    def change(a: float, b: float) -> float | None:
        return round(100 * (a - b) / b, 1) if b > 0 else None

    rows = []
    for cat in sorted(set(now_c) | set(old_c), key=lambda c: -now_c[c]["cost"] if c in now_c else 0):
        a, b = now_c.get(cat, {"cost": 0.0, "n": 0, "parts": set()}), old_c.get(cat, {"cost": 0.0})
        rows.append([cat, a["n"], len(a["parts"]), round(a["cost"], 2),
                     round(100 * a["cost"] / total, 1) if total > 0 else None, round(b["cost"], 2),
                     change(a["cost"], b["cost"])])
    r = Report("cost_summary", "Maliyet özeti", columns=[
        Col("Kategori"), Col("Kullanım sayısı", "int", True), Col("Parça çeşidi", "int"), Col("Maliyet", "money", True),
        Col("Payı", "pct"), Col("Önceki dönem", "money", True), Col("Değişim", "pct")], rows=rows)
    diff = change(total, total_old)
    r.kpis = [("Günlük ortalama", money(total / p.days), "muted"),
              ("Önceki dönem", money(total_old), "muted"),
              ("Değişim", "—" if diff is None else f"{'+' if diff > 0 else '−' if diff < 0 else ''}%{units.fmt(abs(diff))}",
               "muted" if diff is None else "danger" if diff > 0 else "success")]
    _cost_kpis(r, data, total, "Dönem maliyeti")
    by_machine: dict[str, float] = defaultdict(float)
    for x in data:
        by_machine[x[3] or NO_MACHINE] += x[10] or 0
    r.chart = ("Makineye göre maliyet", [(k, round(v, 2)) for k, v in
                                         sorted(by_machine.items(), key=lambda x: -x[1])[:10] if v > 0])
    r.notes.insert(0, f"Önceki dönem: {before.start:%d.%m.%Y} – {before.end:%d.%m.%Y} (aynı uzunlukta, {p.days} gün). "
                      "Değişim = bu dönem ile önceki dönem arasındaki fark.")
    return r


def usage_trend(s: Session, p: Params) -> Report:
    """Usage over time (weekly up to 120 days, monthly beyond): number of uses and quantity; the previous period of the
    same length for comparison. With a part / machine filter it shows that part's / machine's trend."""
    data = _usage(s, p)
    weekly = p.days <= 120

    def bucket(ts: datetime) -> date:
        d = ts.date()
        return d - timedelta(days=d.weekday()) if weekly else d.replace(day=1)
    agg: dict[tuple[date, str], dict] = {}
    for usage in data:
        ts, pr, q = usage[:3]
        a = agg.setdefault((bucket(ts), usage.unit), {"n": 0, "qty": 0.0, "parts": set()})
        a["qty"] += q
        if q > 0:
            a["n"] += 1
            a["parts"].add(pr.id)
    rows = [[datetime.combine(k, datetime.min.time()), a["n"], units.norm(a["qty"]), len(a["parts"]), unit]
            for (k, unit), a in sorted(agg.items())]
    prev = Params(p.start - timedelta(days=p.days), p.start - timedelta(days=1), p.warehouse, p.category_id,
                  p.idle_days, p.line, p.machine, p.product_id)
    before = _usage(s, prev)
    now_n, prev_n = sum(1 for x in data if x[2] > 0), sum(1 for x in before if x[2] > 0)
    now_q, prev_q = units.norm(sum(x[2] for x in data)), units.norm(sum(x[2] for x in before))

    def change(a, b):
        return "—" if not b else f"{(a - b) / b * 100:+.0f}%"
    r = Report("usage_trend", "Kullanım trendi", columns=[
        Col("Hafta başı" if weekly else "Ay", "date"), Col("Kullanım sayısı", "int", True),
        Col("Kullanılan", "qty", len({u.unit for u in data}) <= 1), Col("Parça çeşidi", "int"), Col("Birim")], rows=rows)
    r.kpis = [("Kullanım sayısı", f"{now_n} ({change(now_n, prev_n)})", "primary"),
              ("Kullanılan adet", f"{units.fmt(now_q)} ({change(now_q, prev_q)})", "muted"),
              ("Önceki döneme göre", change(now_n, prev_n),
               "warning" if prev_n and now_n > prev_n * 1.15 else "success")]
    unit_names = {u.unit for u in data} | {u.unit for u in before}
    if len(unit_names) == 1 and "adet" not in unit_names:
        r.kpis[1] = ("Kullanılan", f"{units.fmt(now_q)} {next(iter(unit_names))} ({change(now_q, prev_q)})", "muted")
    if len(unit_names) > 1:
        amounts = defaultdict(float)
        for u in data:
            amounts[u.unit] += u.qty
        r.kpis[1] = ("Kullanılan", " · ".join(f"{units.fmt(q)} {unit}" for unit, q in sorted(amounts.items())), "muted")
    counts = defaultdict(int)
    for period, n, *_ in rows:
        counts[period] += n
    r.chart = (("Haftalık" if weekly else "Aylık") + " kullanım sayısı",
               [(f"{period:%d.%m}" if weekly else f"{period:%m.%Y}", n) for period, n in counts.items()])
    r.notes.append(f"Karşılaştırma: aynı uzunluktaki önceki dönem ({prev.start:%d.%m.%Y} – {prev.end:%d.%m.%Y}). "
                   "Bir parçanın ya da makinenin eğilimini görmek için Parça / Makine süzgecini seçin.")
    return r


def shortage(s: Session, p: Params) -> Report:
    """Shortage / order list (no costs): items at critical and warning level, suggested quantity, estimated run-out."""
    r = reorder(s, p)
    keep = [i for i, c in enumerate(r.columns) if c.kind != "money" or p.cost]   # amount only for the cost permission
    r.key, r.title = "shortage", "Eksik / sipariş listesi"
    r.columns = [r.columns[i] for i in keep]
    r.rows = [[row[i] for i in keep] for row in r.rows]
    r.kpis = [k for k in r.kpis if p.cost or "tutar" not in k[0].lower()]
    from . import maintenance
    pending = maintenance.on_order(s)
    by_sku = {pr.sku: pr.id for pr in s.scalars(select(Product))}
    r.columns.append(Col("Siparişte (açık)", "qty"))
    sku_col = next(i for i, c in enumerate(r.columns) if c.title == "Stok kodu")
    for row in r.rows:
        row.append(pending.get(by_sku.get(row[sku_col]), 0) or None)
    no_order = sum(1 for row in r.rows if not row[-1])
    r.kpis.append(("Siparişi verilmemiş", str(no_order), "danger" if no_order else "success"))
    r.notes = ["Önerilen miktar = hedef (yoksa 2 × min) − mevcut. Tahmini bitiş, son 90 günün kullanım ortalamasıyla "
               "hesaplanır. 'Siparişte' = açık siparişlerde gelmeyi bekleyen miktar; dolu olanı tekrar sipariş "
               "etmeyin. Anlık durumdur."]
    return r


def count_diffs(s: Session, p: Params) -> Report:
    r = adjustments(s, p)
    r.key = "count_diffs"
    keep = [i for i, c in enumerate(r.columns) if c.kind != "money"]
    r.columns = [r.columns[i] for i in keep]
    r.rows = [[row[i] for i in keep] for row in r.rows]
    for col in r.columns:
        if col.kind == "qty":
            col.total = False
    high = sum(x[3] > 0 for x in r.rows)
    low = sum(x[4] > 0 for x in r.rows)
    r.kpis = [("Fazla çıkan ürün", units.fmt(high), "success"),
              ("Eksik çıkan ürün", units.fmt(low), "danger" if low else "muted")]
    r.chart = None
    r.notes = ["Onaylanıp stoğa işlenen farklar ürün bazında netleştirilir. Yönetici stok düzeltmeleri Dönem hareket özetindedir."]
    return r


def quantity_summary(r: Report) -> list[tuple[str, str]]:
    """Period movement and count totals, grouped by the row's unit."""
    columns = {"movement_summary": (3, 4, 5, 6, 7, 8, 11, 9), "count_diffs": (3, 4, 5)}.get(r.key, ())
    if not columns:
        return []
    from ..i18n import t
    totals = defaultdict(lambda: defaultdict(float))
    for row in r.rows:
        for index in columns:
            totals[index][row[2]] += row[index] or 0
    return [(r.columns[index].title, " · ".join(f"{units.fmt(qty)} {t(unit)}" for unit, qty in sorted(values.items())
                                                if units.norm(qty)))
            for index, values in totals.items() if any(units.norm(qty) for qty in values.values())]


def replacement_interval(s: Session, p: Params) -> Report:
    """Replacement frequency: for machine × part how many times replaced, on average every how many days, days since the
    last replacement, estimated next replacement. The whole history is used (for the interval); cancelled ones excluded."""
    undone = select(cast(func.substr(Movement.ref, 8), Integer)).where(Movement.type == "REVERSE")
    q = (select(Movement.ref, Movement.product_id, Movement.ts, Movement.machine_id, Movement.machine_line)
         .where(Movement.type == "ISSUE", Movement.ref != "", Movement.id.not_in(undone), Movement.ts < p.until)
         .order_by(Movement.ts))
    prods = _products(s, p, active_only=False)
    conditions, ok = p.machine_filter(s)
    q = q.where(*conditions)
    if p.product_id:
        q = q.where(Movement.product_id == p.product_id)
    if p.category_id:
        q = q.where(Movement.product_id.in_(select(Product.id).where(Product.category_id == p.category_id)))
    from ..models import Machine, MachinePart
    names = dict(s.execute(select(Machine.id, Machine.name)).all())
    seen: dict[tuple, list] = defaultdict(list)
    for ref, pid, ts, machine_id, line in s.execute(q):
        if pid in prods and (not p.product_id or pid == p.product_id) and ok(ref, machine_id, line):
            seen[(names.get(machine_id, ref.strip()), pid)].append(ts)
    now = datetime.now()
    from . import maintenance
    plans = {}                                                  # (machine, part) → planned interval / link date
    for mp, m in s.execute(select(MachinePart, Machine).join(Machine, Machine.id == MachinePart.machine_id)):
        if mp.product_id in prods and (not p.product_id or mp.product_id == p.product_id) and ok(m.name, m.id, m.line):
            plans[(m.name.strip().casefold(), mp.product_id)] = (m.name, mp.interval_days, mp.created_at)
    rows = []
    for (mach, pid), ts in seen.items():
        pr = prods[pid]
        days = sorted({t.date() for t in ts})                    # several issues on the same day = one replacement
        gaps = [(b - a).days for a, b in zip(days, days[1:])]
        avg = round(sum(gaps) / len(gaps)) if gaps else None
        since = (now.date() - days[-1]).days
        plan = plans.pop((mach.casefold(), pid), (mach, None, None))[1]
        if plan:                                                 # planned interval: it decides (not the average)
            nxt, _, status = maintenance.replacement_due(plan, datetime.combine(days[-1], datetime.min.time()), None)
        else:
            nxt = days[-1] + timedelta(days=avg) if avg else None
            status = ("—" if avg is None else "GECİKTİ" if since > avg * 1.2 else
                      "YAKLAŞIYOR" if since >= avg * 0.8 else "NORMAL")
        rows.append([mach, pr.sku, pr.title, len(days), datetime.combine(days[0], datetime.min.time()),
                     datetime.combine(days[-1], datetime.min.time()), avg, since,
                     datetime.combine(nxt, datetime.min.time()) if nxt else None, status, plan or None])
    for (_k, pid), (mach, plan, linked) in plans.items():      # planned but never replaced yet: counts from the link
        if plan and plan > 0:
            pr = prods[pid]
            nxt, _, status = maintenance.replacement_due(plan, None, linked)
            rows.append([mach, pr.sku, pr.title, 0, None, None, None, (now.date() - linked.date()).days if linked else None,
                         datetime.combine(nxt, datetime.min.time()), status, plan])
    order = {"GECİKTİ": 0, "YAKLAŞIYOR": 1, "NORMAL": 2, "—": 3}
    rows.sort(key=lambda r: (order[r[9]], r[0], r[1]))
    late = sum(1 for r in rows if r[9] == "GECİKTİ")
    soon = sum(1 for r in rows if r[9] == "YAKLAŞIYOR")
    r = Report("replacement_interval", "Değişim sıklığı", columns=[
        Col("Makine / hat"), Col("Stok kodu"), Col("Ürün"), Col("Değişim sayısı", "int", True), Col("İlk", "date"),
        Col("Son", "date"), Col("Ort. aralık (gün)", "int"), Col("Son değişimden beri", "days"),
        Col("Tahmini sonraki", "date"), Col("Durum", "status"), Col("Planlı aralık (gün)", "int")], rows=rows)
    r.kpis = [("Makine × parça", str(len(rows)), "primary"),
              ("Değişimi gecikmiş", str(late), "danger" if late else "success"),
              ("Değişimi yaklaşan", str(soon), "warning" if soon else "muted")]
    r.chart = ("En sık değişenler (ort. gün, az = sık)",
               [(f"{x[0]} · {x[1]}", x[6]) for x in sorted([x for x in rows if x[6]], key=lambda x: x[6])[:10]])
    r.notes.append("Aynı gün yapılan birden çok çıkış tek değişim sayılır. Makineler sayfasında planlı değişim "
                   "aralığı girilen parçada durum o aralığa göredir (geçtiyse GECİKTİ, son 3 – 14 günde YAKLAŞIYOR); "
                   "girilmeyenlerde son değişimden beri geçen süre ortalamanın %120'sini aştıysa GECİKTİ, %80'ine "
                   "ulaştıysa YAKLAŞIYOR. Ortalama için en az iki değişim gerekir.")
    return r


def lot_aging(s: Session, p: Params) -> Report:
    """Ageing stock: lots in the warehouse (shelf / receiving), days since first receipt (threshold: dead-stock days)."""
    locs = {l.id: l for l in s.scalars(select(Location))}
    prods = _products(s, p, active_only=False)
    wid = _wh_id(s, p)
    first = dict(s.execute(select(Movement.batch, func.min(Movement.ts)).where(Movement.batch != "")
                           .group_by(Movement.batch)).all())

    def born(b: str):
        t = first.get(b)
        while (parent := stock.parent_batch(b)) and parent in first:   # a sub-lot takes the root's age (both formats)
            b = parent
            t = min(t or first[b], first[b])
        return t
    now = datetime.now()
    rows = []
    for (lid, pid, b), q in stock.lots(s).items():
        loc = locs.get(lid)
        if not b or loc is None or loc.kind not in ("NORMAL", "GIRIS") or pid not in prods:
            continue
        if wid is not None and loc.warehouse_id != wid:
            continue
        t = born(b)
        if t is None:
            continue
        age = (now - t).days
        if age >= p.idle_days:
            pr = prods[pid]
            rows.append([pr.sku, pr.title, b, loc.full_code, q, pr.unit, t, age])
    rows.sort(key=lambda r: -r[7])
    r = Report("lot_aging", "Yaşlanan stok", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Parti"), Col("Adres"), Col("Miktar", "qty", True), Col("Birim"),
        Col("İlk giriş", "date"), Col("Yaş (gün)", "days")], rows=rows)
    old = sum(1 for x in rows if x[7] >= 365)
    r.kpis = [("Eşiği aşan parti", str(len(rows)), "warning" if rows else "success"),
              ("1 yılı geçen", str(old), "danger" if old else "muted")]
    r.chart = ("En yaşlı partiler (gün)", [(f"{x[0]} · {x[2]}", x[7]) for x in rows[:10]])
    r.notes.append(f"Eşik: {p.idle_days} gün ('Atıl gün' alanından değiştirilir). Kauçuk kayış / bant, conta, "
                   "yağ gibi zamanla bozulan parçalarda eski partiyi önce kullanın (FIFO) veya kontrol edin.")
    return r


def expiry(s: Session, p: Params) -> Report:
    """Expiry: lots of products with a defined shelf life, by expiry date."""
    from . import shelf_life
    wh = p.warehouse
    skus = {product.sku for product in _products(s, p, active_only=False).values()} if p.category_id else None
    rows = [[r["sku"], r["name"], r["batch"] or "partisiz", r["location"], r["qty"], r["unit"], r["born"], r["expiry"],
             r["days_left"], "GEÇTİ" if r["days_left"] < 0 else "YAKLAŞTI" if r["days_left"] <= shelf_life.warn_days(s)
             else "İYİ"] for r in shelf_life.lots(s)
            if (not wh or r["location"].startswith(wh + ":")) and (skus is None or r["sku"] in skus)]
    r = Report("expiry", "Son kullanma", columns=[
        Col("Stok kodu"), Col("Ürün"), Col("Parti"), Col("Adres"), Col("Miktar", "qty", True), Col("Birim"),
        Col("İlk giriş", "date"), Col("Son kullanma", "date"), Col("Kalan gün", "int"), Col("Durum", "status")], rows=rows)
    gone = sum(1 for x in rows if x[9] == "GEÇTİ")
    near = sum(1 for x in rows if x[9] == "YAKLAŞTI")
    r.kpis = [("Süresi geçmiş parti", str(gone), "danger" if gone else "success"),
              ("Yaklaşan", str(near), "warning" if near else "muted"), ("İzlenen parti", str(len(rows)), "primary")]
    r.notes.append("Raf ömrü ürün kartında (ay) tanımlanır. Süresi yaklaşan partiyi önce kullanın; geçmiş olanı "
                   "kontrol edip gerekirse Sayım / düzeltme ile hurdaya ayırın.")
    return r


def cancel_reasons(s: Session, p: Params) -> Report:
    """Undos: for which reason, on which operation type, by whom (within the period). The reason is stored in the undo
    record's note from the standard list (stock.CANCEL_REASONS / QUICK_UNDO); old records count as 'Not specified'."""
    from ..config import MOVEMENT_LABELS
    lo = datetime.combine(p.start, datetime.min.time())
    hi = datetime.combine(p.end + timedelta(days=1), datetime.min.time())
    orig = aliased(Movement)
    q = (select(Movement.op_id, Movement.id, Movement.note, orig.type, Movement.user)
         .join(orig, cast(func.substr(Movement.ref, 8), Integer) == orig.id)
         .where(Movement.type == "REVERSE", Movement.ts >= lo, Movement.ts < hi)
         .order_by(Movement.id))
    if p.category_id:
        q = q.where(orig.product_id.in_(select(Product.id).where(Product.category_id == p.category_id)))
    known = set(stock.CANCEL_REASONS) | {stock.QUICK_UNDO}
    agg: dict[tuple[str, str, str], int] = defaultdict(int)
    seen: set[str] = set()
    for op_id, mid, note, typ, user in s.execute(q):
        key = op_id or f"#{mid}"                               # one undo operation (several movements) counted once
        if key in seen:
            continue
        seen.add(key)
        note = (note or "").strip()                            # format: "reason · operation #N … undone" (Turkish text)
        reason = note.split(" · ", 1)[0] if " · " in note else ""
        reason = reason if reason in known else ("Belirtilmemiş" if not reason else "Diğer")
        agg[(reason, MOVEMENT_LABELS.get(typ, typ), user or "-")] += 1
    rows = [[r, t, u, n] for (r, t, u), n in sorted(agg.items(), key=lambda x: (-x[1], x[0]))]
    by_reason: dict[str, int] = defaultdict(int)
    for r_, _t, _u, n in rows:
        by_reason[r_] += n
    total = sum(by_reason.values())
    r = Report("cancel_reasons", "Geri alma nedenleri", columns=[
        Col("Neden"), Col("İşlem türü"), Col("Kullanıcı"), Col("Geri alma", "int", True)], rows=rows)
    quick = by_reason.get(stock.QUICK_UNDO, 0)
    r.kpis = [("Geri alınan işlem", str(total), "warning" if total else "success"),
              ("Hemen düzeltilen", str(quick), "muted"),
              ("En sık neden", max(by_reason, key=by_reason.get) if by_reason else "—", "primary")]
    r.chart = ("Nedene göre", sorted(by_reason.items(), key=lambda x: -x[1])[:8])
    r.notes.append("Sık tekrar eden neden (yanlış ürün, yanlış raf…) eğitim veya etiket / raf düzeni gerektiren yeri "
                   "gösterir. 'Hemen düzeltilen': kaydın hemen ardından bildirimdeki Geri al ile yapılanlar.")
    return r


# usage reports: the line / machine / part filters apply to these
USAGE_FILTERED = {"usage_summary", "usage_by_machine", "usage_history", "machine_analysis",
                  "usage_trend", "replacement_interval"}

# Reports used by maintenance staff (listed in the UI).
# key → (title, description, function, uses date range?, uses dead-stock days?, uses warehouse filter?)
REPORTS = {
    "movement_summary": ("Dönem hareket özeti", "Mal kabul, tüketim, transfer, iade, sayım farkı ve stok düzeltmesi",
                         movement_summary, True, False, False),
    "usage_summary": ("Kullanım özeti", "Hangi parçadan ne kadar kullanıldı, ne kadar süre yeter", usage_summary,
                      True, False, False),
    "usage_by_machine": ("Makineye göre kullanım", "Hangi makine / hat için hangi parça, ne kadar ve ne için",
                         usage_by_machine, True, False, False),
    "usage_history": ("Kullanım geçmişi", "Her kullanım tek tek: tarih, parça, miktar, makine, ne için, kim",
                      usage_history, True, False, False),
    "machine_analysis": ("Makine kullanım analizi", "Makine başına kullanım, parça çeşidi, arıza / bakım dağılımı",
                         machine_analysis, True, False, False),
    "usage_trend": ("Kullanım trendi", "Haftalık / aylık kullanım, önceki dönemle karşılaştırma",
                    usage_trend, True, False, False),
    "shortage": ("Eksik / sipariş listesi", "Kritik ve uyarı seviyesindeki parçalar, önerilen miktar", shortage,
                 False, False, True),
    "count_diffs": ("Sayım farkları", "Sayımda fazla / eksik çıkan parçalar", count_diffs, True, False, True),
    "replacement_interval": ("Değişim sıklığı", "Makine × parça: ortalama kaç günde bir değişiyor, sonraki ne zaman",
                             replacement_interval, False, False, False),
    "lot_aging": ("Yaşlanan stok", "Eşikten uzun süredir depoda duran partiler (kayış, conta… yaşlanır)",
                  lot_aging, False, True, True),
    "expiry": ("Son kullanma", "Raf ömrü tanımlı parçalarda süresi geçen / yaklaşan partiler", expiry,
               False, False, True),
    "cancel_reasons": ("Geri alma nedenleri", "Hangi işlemler, hangi nedenle, kim tarafından geri alındı",
                       cancel_reasons, True, False, False),
}

REPORT_GROUPS = (
    ("Depo hareketleri", ("movement_summary",)),
    ("Kullanım", ("usage_summary", "usage_by_machine", "usage_history", "machine_analysis", "usage_trend", "replacement_interval")),
    ("Stok ve sipariş", ("shortage", "lot_aging", "expiry")),
    ("Kontrol", ("count_diffs", "cancel_reasons")),
    ("Maliyet", ("cost_summary", "price_history", "stock_value")),
)

# Earlier (cost-oriented) reports: not shown in the UI; kept for code and tests.
_LEGACY = {
    "stock_value": ("Stok değeri", "Ürün ve depo bazında kullanılabilir miktar × fiyat", stock_value, False, False),
    "consumption": ("Tüketim ve yeterlilik", "Ortalama günlük tüketim ve stokun kaç gün yeteceği", consumption, True, False),
    "reorder": ("Kritik stok ve sipariş önerisi", "Min seviyenin altındakiler, önerilen sipariş ve tahmini bitiş",
                reorder, False, False),
    "batch_aging": ("Parti yaşlandırma", "Partilerin depoda bekleme süresi ve bağlı değer", batch_aging, False, False),
    "dead_stock": ("Atıl stok", "Uzun süredir hareket görmeyen stok ve bağlı değer", dead_stock, False, True),
    "adjustments": ("Sayım farkları", "Sayımda fazla / eksik çıkanlar ve değer etkisi", adjustments, True, False),
    "user_activity": ("Kullanıcı işlem raporu", "Kim, ne kadar ve hangi işlemi yaptı; iptal oranı", user_activity, True, False),
    "abc": ("ABC analizi", "Tüketim değerine göre ürün sınıflaması (A/B/C)", abc, True, False),
}


ALL = {**{k: v + (True,) for k, v in _LEGACY.items()}, **REPORTS}
# Shown only to users with the 'cost' permission (desktop); the web list never contains them.
ALL["cost_summary"] = ("Maliyet özeti", "Dönemde nereye ne kadar harcandı; önceki dönemle karşılaştırma", cost_summary,
                       True, False, False)
ALL["price_history"] = ("Fiyat geçmişi", "Ürün kartındaki birim fiyat değişiklikleri", price_history, True, False, False)
COST_REPORTS = {"price_history": ALL["price_history"], "cost_summary": ALL["cost_summary"], "stock_value": ALL["stock_value"]}


def reports_for(cost: bool) -> dict:
    return {**REPORTS, **COST_REPORTS} if cost else REPORTS


def build(s: Session, key: str, p: Params) -> Report:
    title, _, fn, uses_dates, _, _ = ALL[key]
    r = fn(s, p)
    r.subtitle = p.label(s) if uses_dates else ("Anlık durum · " + p.label(s).split(" · ", 1)[-1]
                                                if " · " in p.label(s) else "Anlık durum")
    return localize(r)


def localize(r: Report) -> Report:
    """Translates into the selected UI language (screen, Excel, CSV, PDF are produced from the same object). Untouched in Turkish."""
    from .. import i18n
    if i18n.LANG == "tr":
        return r
    t, tc = i18n.t, i18n.tc
    r.title, r.subtitle = t(r.title), t(r.subtitle)
    # the status column (CRITICAL, OVERDUE…) is a colour key: the value stays, it is translated for display (cell_text / Excel)
    keep = {i for i, c in enumerate(r.columns) if c.kind == "status"}
    for c in r.columns:
        c.title = t(c.title)
    r.rows = [[tc(v) if isinstance(v, str) and i not in keep else v for i, v in enumerate(row)] for row in r.rows]
    r.kpis = [(t(a), t(b) if isinstance(b, str) else b, tone) for a, b, tone in r.kpis]
    if r.chart:
        r.chart = (t(r.chart[0]), [(tc(k), v) for k, v in r.chart[1]])
    r.notes = [t(n) for n in r.notes]
    return r
