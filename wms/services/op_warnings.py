# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Warnings shown under an operation before it is saved ("⚠ … — Uyarılara rağmen kaydet").

One implementation for the desktop and the web UI, so both screens warn about exactly the same things (user
2026-11-21: "sayfalar senkron değil"). A warning never blocks: the operation can still be saved after a look."""
from datetime import date, datetime

from sqlalchemy.orm import Session

from .. import units
from ..units import fmt
from ..models import Product
from . import catalog, stock

PICK_WH = {"issue": None, "transfer": None, "area_out": "KUCUK"}       # = operations_defs.PICK_OPS


def warnings(s: Session, op: str, product_id: int, qty: float, frm: str = "", to: str = "", batch: str | None = None,
             expiry: date | None = None, new_address: bool = False, unit: str = "") -> list[str]:
    """The warning sentences for this operation (empty list = nothing to look at)."""
    product = s.get(Product, product_id)
    critical = catalog.ifs_warning(product) if product is not None else ""
    w: list[str] = [critical] if critical else []            # first: the order list needs an approved code
    kinds = {l["full"]: l for l in stock.list_locations(s)}
    lots = stock.lots_by_location(s, product_id)
    rules = {wh: r for (p_, wh), r in stock.get_rules(s).items() if p_ == product_id}
    if op in ("putaway", "transfer", "return_use") and new_address:
        w.append(f"{to} adresi yok; kayıtta yeni raf adresi olarak oluşturulacak. Yazımı kontrol edin.")
    if op in ("issue", "area_out") and kinds.get(frm, {}).get("kind") == "GIRIS":
        w.append("Ürün henüz rafa yerleştirilmemiş; doğrudan giriş alanından çıkıyor.")
    if op in PICK_WH and batch and qty > 0:
        pick = stock.suggest_pick(s, product_id, qty, PICK_WH[op])
        if pick and pick[0][1] and pick[0][1] != batch:
            w.append(f"Daha eski parti var: {pick[0][1]} ({pick[0][0]}). FIFO'ya göre önce o kullanılmalı.")
    same_wh = op == "transfer" and frm in kinds and to in kinds and kinds[frm]["wh"] == kinds[to]["wh"]

    def stock_in(wh):
        return sum(q for a, ls in lots.items() for _, q in ls
                   if kinds.get(a, {}).get("wh") == wh and kinds[a]["kind"] in ("NORMAL", "GIRIS"))
    if op in ("issue", "transfer", "area_out") and frm in kinds and not same_wh:
        wh = kinds[frm]["wh"]
        rule = rules.get(wh)
        if rule:
            after = units.norm(stock_in(wh) - qty)
            if after <= rule[0]:
                w.append(f"Bu işlemden sonra {'ana' if wh == 'ANA' else 'küçük'} depoda {fmt(after)} {unit} "
                         f"kalır; kritik seviye (min {fmt(rule[0])}) ve altı.")
    if op == "transfer" and kinds.get(to, {}).get("wh") == "KUCUK" and not same_wh:
        r = rules.get("KUCUK")
        have_k = stock_in("KUCUK")
        if r and r[1] and have_k + qty > r[1]:
            w.append(f"Küçük depo hedefi aşılır: {fmt(have_k)} + {fmt(qty)} > hedef {fmt(r[1])}.")
    if op in ("putaway", "transfer") and to and kinds.get(to, {}).get("kind") == "NORMAL":
        others = stock.other_products_at(s, to, product_id)
        if others:
            w.append(f"{to} rafında başka ürün var: {', '.join(others)}. Karışmaması için kontrol edin.")
    if op == "receive":
        recent = stock.recent_receipts(s, product_id)
        if recent:
            parts = [f"{int((datetime.now() - ts).total_seconds() // 60)} dk önce {fmt(q)} {unit} ({u})"
                     for ts, q, u in recent[:3]]
            w.append("Bu ürün yakın zamanda stoğa eklendi: " + ", ".join(parts) +
                     ". Aynı teslimatı ikinci kez girmediğinizden emin olun.")
        if expiry:
            left = (expiry - date.today()).days
            if left < 0:
                w.append(f"Girilen son kullanma tarihi geçmiş ({expiry:%d.%m.%Y}). Tarihi kontrol edin.")
            elif left <= 30:
                w.append(f"Son kullanma tarihine {left} gün kalmış ({expiry:%d.%m.%Y}).")
    if op in ("receive", "return_use"):
        avg = stock.avg_receipt(s, product_id)
        if avg and qty >= 10 and qty > 5 * avg:
            w.append(f"Olağandışı büyük miktar: bu ürünün ortalama girişi {fmt(avg)} {unit}. "
                     "Miktarı kontrol edin (fazladan sıfır?).")
    return w
