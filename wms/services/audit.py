# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Possible-error audit: scans the movement ledger and current stock for suspected misuse / inconsistencies.

Database guards and tests protect against code bugs; this audit looks for USER errors:
  - a new "goods receipt" straight to a shelf while stock of the same product is waiting in receiving (receipt
    instead of putaway → stock counted twice)
  - the same record entered again within a short time (duplicate)
  - receiving stock not put away for a long time, equipment area not closed, stock stuck in transit
  - unlotted shelf stock, stock of an inactive product
  - ledger ↔ current stock difference, negative balance, the same lot in two locations, database health
Cancelled (undone) movements are not suspicious. Changes nothing; read only.
"""
from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import units
from ..config import MOVEMENT_LABELS
from ..models import Location, Movement, Product, StockBalance, Warehouse

SEVERITY = {"error": "Hata", "warning": "Uyarı", "info": "Bilgi"}
ORDER = {"error": 0, "warning": 1, "info": 2}
DUP_WINDOW = timedelta(minutes=15)
ENTRY_DAYS = 7
AREA_DAYS = 14


def _f(sev, code, title, detail, sku="", ids=(), hint=""):
    return {"severity": sev, "severity_text": SEVERITY[sev], "code": code, "title": title, "detail": detail,
            "sku": sku, "ids": list(ids), "hint": hint}


def audit_database(engine, now: datetime | None = None) -> list[dict]:
    """Full audit. The health check runs BEFORE the session is opened: while a write session is open a second connection
    cannot get 'BEGIN IMMEDIATE' (deadlock)."""
    from ..db import health_check, session_scope
    health = health_check(engine)
    with session_scope(engine) as s:
        return run(s, health, now)


def run(s: Session, health: list[str] | None = None, now: datetime | None = None) -> list[dict]:
    from . import stock
    now = now or datetime.now()
    out: list[dict] = []
    locs = {l.id: (l.full_code, l.kind, wh) for l, wh in s.execute(select(Location, Warehouse.code).join(Warehouse))}
    prods = {p.id: p for p in s.scalars(select(Product))}
    sku = lambda pid: (prods[pid].sku or prods[pid].code) if pid in prods else f"#{pid}"
    # only the columns the scan reads, as light rows (same attribute names): loading ~30 000 full ORM objects took
    # most of the audit's time on a year of data
    moves = list(s.execute(select(Movement.id, Movement.type, Movement.ref, Movement.op_id, Movement.product_id,
                                  Movement.qty, Movement.from_loc_id, Movement.to_loc_id, Movement.user, Movement.ts)
                           .order_by(Movement.id)))
    cancelled = {int(m.ref.split("-", 1)[1]) for m in moves if m.type == "REVERSE" and m.ref.startswith("STORNO-")
                 and m.ref.split("-", 1)[1].isdigit()}
    cancelled_ops = {m.op_id for m in moves if m.id in cancelled and m.op_id}
    live = lambda m: m.id not in cancelled and not (m.op_id and m.op_id in cancelled_ops) and m.type != "REVERSE"

    # ---- structural consistency ----
    for p in health or []:
        out.append(_f("error", "HEALTH", "Veritabanı sağlığı", p,
                      hint="Ayarlar → Stok tutarlılığını kontrol et; sürerse son sağlam yedeğe dönün"))
    from .. import seal
    sv = seal.verify(s)
    if not sv["ok"]:
        out.append(_f("error", "SEAL", "Hareket defteri mührü bozuk",
                      f"#{sv['first_bad']} numaralı hareketten itibaren defter uygulama dışından değiştirilmiş "
                      "(kayıt değiştirilmiş, silinmiş veya araya eklenmiş)",
                      hint="Veritabanına uygulama dışından erişimi kapatın; değişiklikten önceki son sağlam yedeğe "
                           "dönün (Ayarlar → Veri ve yedek)"))
    av = seal.verify(s, seal.AUDIT)
    if not av["ok"]:
        out.append(_f("error", "AUDIT_SEAL", "Denetim kaydı mührü bozuk",
                      f"#{av['first_bad']} numaralı denetim kaydından itibaren kayıt uygulama dışından değiştirilmiş "
                      "(giriş / yetki / ayar kaydı değiştirilmiş, silinmiş veya araya eklenmiş)",
                      hint="Veritabanına uygulama dışından erişimi kapatın; değişiklikten önceki son sağlam yedeğe "
                           "dönün (Ayarlar → Veri ve yedek)"))
    diffs = stock.verify_balances(s)
    if diffs:
        out.append(_f("error", "LEDGER", "Anlık stok tablosu defterden farklı", f"{len(diffs)} adres / ürün / partide fark",
                      hint="Ayarlar → Stok tutarlılığını kontrol et → yeniden kur"))
    bal = list(s.execute(select(StockBalance.location_id, StockBalance.product_id, StockBalance.batch,
                                StockBalance.qty).where(StockBalance.qty != 0)))
    places = defaultdict(set)
    for l, p, b, q in bal:
        if q < 0:
            out.append(_f("error", "NEGATIVE", "Eksi stok", f"{locs[l][0]} · {sku(p)} · {b or 'partisiz'}: {units.fmt(q)}",
                          sku(p), hint="Sayım yapıp Stok düzeltme ile düzeltin"))
        elif b:
            places[(p, b)].add(l)
    for (p, b), ls in places.items():
        if len(ls) > 1:
            out.append(_f("error", "MULTI_LOC", "Aynı parti birden çok adreste",
                          f"{sku(p)} · {b}: " + ", ".join(locs[l][0] for l in ls), sku(p),
                          hint="Partinin gerçekte nerede olduğunu sayın; fazlayı Stok düzeltme ile düzeltin"))

    # ---- relabelling balance: assigning / splitting lot codes does not change quantity (out = in, per operation) ----
    relabel: dict[tuple, float] = defaultdict(float)
    for m in moves:
        if m.type in ("BATCH_SPLIT", "BATCH_ASSIGN") and m.op_id:
            relabel[(m.op_id, m.product_id)] += (m.qty if m.to_loc_id else -m.qty)
    for (op, pid), d in relabel.items():
        if abs(units.norm(d)) > 0:
            out.append(_f("error", "RELABEL", "Parti bölme / kod verme dengesiz",
                          f"işlem {op[:8]} · {sku(pid)}: fark {units.fmt(d)} (yeniden etiketleme miktarı değiştirmemeli)",
                          sku(pid), hint="Destek isteyin; Ayarlar → Destek paketi oluştur"))

    # ---- movement ledger scan ----
    entry = defaultdict(float)                   # (product, warehouse) → quantity in the receiving area (up to that point)
    last_same: dict[tuple, object] = {}
    for m in moves:
        fl, tl = locs.get(m.from_loc_id), locs.get(m.to_loc_id)
        if live(m) and m.type == "RECEIVE" and tl and tl[1] == "NORMAL":
            waiting = units.norm(entry[(m.product_id, tl[2])])
            if waiting > 0:
                out.append(_f("warning", "RECEIVE_WHILE_ENTRY", "Girişte stok beklerken rafa yeni mal kabul",
                              f"#{m.id} {m.ts:%d.%m.%Y %H:%M} · {sku(m.product_id)} {units.fmt(m.qty)} → {tl[0]} "
                              f"(o an {tl[2]}:GIRIS'te {units.fmt(waiting)} bekliyordu) · {m.user}",
                              sku(m.product_id), [m.id],
                              hint="Rafa koymak için Adresleme kullanılmalıydı. Bu kabul yanlışsa Hareketler'den geri "
                                   "alın (sonradan o partiden çıkış yapıldıysa geri alınamaz: rafı sayıp fazlayı Stok "
                                   "düzeltme ile düşün), sonra giriş stoğunu Adresleme ile rafa yerleştirin."))
        if live(m) and m.type not in ("REVERSE", "BATCH_SPLIT", "BATCH_ASSIGN", "TRANSIT_SPLIT"):
            key = (m.type, m.product_id, units.norm(m.qty), m.from_loc_id, m.to_loc_id, m.user, m.ref or "")
            prev = last_same.get(key)
            if prev is not None and m.op_id != prev.op_id and m.ts - prev.ts <= DUP_WINDOW:
                out.append(_f("warning", "DUPLICATE", "Mükerrer kayıt şüphesi",
                              f"#{prev.id} ve #{m.id}: {MOVEMENT_LABELS.get(m.type, m.type)} · {sku(m.product_id)} "
                              f"{units.fmt(m.qty)} · {(fl or tl or ('',))[0]} · {int((m.ts - prev.ts).total_seconds() // 60)} "
                              f"dk arayla · {m.user}", sku(m.product_id), [prev.id, m.id],
                              hint="İki kez kaydedildiyse fazlasını Hareketler'den geri alın"))
            last_same[key] = m
        if fl and fl[1] == "GIRIS":
            entry[(m.product_id, fl[2])] -= m.qty
        if tl and tl[1] == "GIRIS":
            entry[(m.product_id, tl[2])] += m.qty

    # ---- waiting / legacy stock ----
    last_in = {}
    for m in moves:
        if m.to_loc_id:
            last_in[(m.to_loc_id, m.product_id)] = m.ts
    seen = set()
    for l, p, b, q in bal:
        if q <= 0:
            continue
        code, kind, wh = locs[l]
        ts = last_in.get((l, p))
        if kind == "GIRIS" and ts and now - ts > timedelta(days=ENTRY_DAYS) and (l, p) not in seen:
            seen.add((l, p))
            out.append(_f("info", "ENTRY_WAITING", "Uzun süredir adreslenmemiş giriş stoğu",
                          f"{code} · {sku(p)}: {units.fmt(q)} · {(now - ts).days} gündür girişte", sku(p),
                          hint="İşlemler → Mal kabul → Adresleme ile rafa yerleştirin"))
        elif kind == "ALAN" and ts and now - ts > timedelta(days=AREA_DAYS):
            out.append(_f("info", "AREA_OPEN", "Kapatılmamış ekipman alanı",
                          f"{code} · {sku(p)}: {units.fmt(q)} · {(now - ts).days} gündür alanda", sku(p),
                          hint="İşlemler → Kullanım → Alandan geri al"))
        elif kind == "TRANSIT":
            out.append(_f("warning", "TRANSIT", "Yolda kalmış stok (eski akış)", f"{code} · {sku(p)}: {units.fmt(q)}",
                          sku(p), hint="Teslim alınması gereken adrese Stok düzeltme / taşıma ile işleyin"))
        elif kind == "NORMAL" and not b:
            out.append(_f("info", "SHELF_NO_BATCH", "Rafta partisiz stok", f"{code} · {sku(p)}: {units.fmt(q)}",
                          sku(p), hint="Eski kayıt; çıkışta sorun değildir. Etiketlemek için Etiketler → Stoktaki partiler"))
        if p in prods and not prods[p].active:
            out.append(_f("warning", "INACTIVE_STOCK", "Pasif ürünün stoğu var", f"{code} · {sku(p)}: {units.fmt(q)}",
                          sku(p), hint="Ürünü yeniden etkinleştirin veya stoğu çıkış / düzeltme ile kapatın"))
    out.sort(key=lambda f: (ORDER[f["severity"]], f["code"], f["sku"]))
    return out


def summary(findings: list[dict]) -> str:
    if not findings:
        return "Sorun bulunmadı"
    c = defaultdict(int)
    for f in findings:
        c[f["severity"]] += 1
    return " · ".join(f"{c[k]} {SEVERITY[k].lower()}" for k in ("error", "warning", "info") if c[k])
