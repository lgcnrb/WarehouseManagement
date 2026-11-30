# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Label content (Qt-free): QR matrix and the lines printed on the label. The screen / PDF / driver drawing
(ui.label_render) and the ZPL output (services.zpl) all take the same content from here."""
from datetime import date

import qrcode

from .label_templates import CONTENT, LabelTemplate

# invented values only: the previews must not show anyone's real products
SAMPLE = {"kind": "item", "payload": "KNV-0002&ORNEK-480X15&26110401010001&20", "sku": "KNV-0002",
          "name": "Konveyör bandı 480x15", "batch": "26110401010001", "qty_text": "20 adet",
          "maker": "Örnek Marka ORNEK-480X15", "location": "ANA:A1-3", "expiry": "15.03.2027",
          "category": "Konveyör bandı", "specs": "Uzunluk: 480 mm · Genişlik: 15 mm", "shelf": "ANA:A1-3"}
SAMPLES = {"lot": SAMPLE,
           "product": {**SAMPLE, "payload": "KNV-0002&ORNEK-480X15&&20", "batch": None, "expiry": ""},
           "location": {"kind": "location", "payload": "L|ANA:A1-1", "title": "ANA:A1-1", "warehouse": "Ana depo",
                        "products": "KNV-0002 Konveyör bandı 480x15"},
           "equipment": {"kind": "equipment", "payload": "EKP-0001", "title": "EKP-0001", "name": "Dijital kumpas",
                         "cal": "15.03.2027"}}


CARD_KINDS = ("product", "lot")                       # the card layout; the others: QR + text (simple_layout)


def label_kind(d: dict) -> str:
    """product (no lot) · lot (batch "" = unlotted stock) · location · equipment · test"""
    if d.get("kind") in SIMPLE_KINDS:
        return d["kind"]
    return "product" if d.get("batch") is None else "lot"


def enrich(s, items: list[dict]) -> list[dict]:
    """Adds what the chosen fields may need (category, properties, shelves, the shelf's products). Already filled
    values stay (a reprint shows what was printed)."""
    from sqlalchemy import select

    from ..models import Product
    from . import catalog, stock
    skus = {d["sku"] for d in items if d.get("sku") and "category" not in d}
    prods = {p.sku: p for p in s.scalars(select(Product).where(Product.sku.in_(skus)))} if skus else {}
    fields = {c["id"]: c["fields"] for c in catalog.list_categories(s)} if prods else {}
    out, cache = [], {}
    for d in items:
        d = dict(d)
        p = prods.get(d.get("sku")) if "category" not in d else None
        if p is not None:
            if p.id not in cache:
                cache[p.id] = {"category": p.category.name if p.category else "",
                               "specs": catalog.specs_summary(catalog.product_dict(p), fields),
                               "shelf": ", ".join(stock.product_addresses(s, p.id)),
                               "maker": f"{p.brand} {catalog.model_of(p)}".strip()}
            d.update(cache[p.id])
        elif d.get("kind") == "location" and "products" not in d:
            try:
                use = stock.location_usage(s, d["title"])
                wh = stock.get_location(s, d["title"]).warehouse.name
            except stock.StockError:                           # deleted since: the label is printed as it was
                use, wh = {"products": []}, ""
            d["warehouse"] = wh
            d["products"] = ", ".join(f"{x['sku']} {x['name']}" for x in use["products"])
        out.append(d)
    return out


def calibration_items(t: LabelTemplate) -> list[dict]:
    return [{"kind": "test", "payload": f"L|TEST:{t.w_mm:g}x{t.h_mm:g}",
             "title": f"TEST {t.w_mm:g}×{t.h_mm:g} mm"}]


def qr_matrix(payload: str) -> list[list[bool]]:
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(payload)
    q.make(fit=True)
    return q.get_matrix()


# Code 128 pattern table (value → bar/space widths). 103 = Start A, 104 = Start B, 105 = Start C, 106 = Stop.
_C128 = ("212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 221312 231212 112232 122132 122231 "
         "113222 123122 123221 223211 221132 221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 "
         "212123 212321 232121 111323 131123 131321 112313 132113 132311 211313 231113 231311 112133 112331 132131 "
         "113123 113321 133121 313121 211331 231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 "
         "314111 221411 431111 111224 111422 121124 121421 141122 141221 112214 112412 122114 122411 142112 142211 "
         "241211 221114 413111 241112 134111 111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 "
         "214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 114131 311141 411131 211412 211214 "
         "211232 2331112").split()


def code128(text: str) -> list[int]:
    """Code 128: bar / space widths (modules), the first element is a bar. Digit runs (≥4) are compressed in pairs with
    code C (lot code 26110817190001 stays short and readable on small labels too); everything else uses code B
    (ASCII 32–126)."""
    if any(ord(ch) < 32 or ord(ch) > 126 for ch in text):
        raise ValueError(f"Barkoda yazılamayan karakter: {text!r}")

    def digits(i):
        j = i
        while j < len(text) and text[j].isdigit():
            j += 1
        return j - i
    vals, i = [], 0
    mode = "C" if digits(0) >= 4 else "B"
    vals.append(105 if mode == "C" else 104)
    while i < len(text):
        if mode == "C":
            if digits(i) >= 2:
                vals.append(int(text[i:i + 2]))
                i += 2
            else:
                vals.append(100)                       # switch to code B
                mode = "B"
        else:
            r = digits(i)
            if r >= 4:
                if r % 2:
                    vals.append(ord(text[i]) - 32)
                    i += 1
                vals.append(99)                        # switch to code C
                mode = "C"
            else:
                vals.append(ord(text[i]) - 32)
                i += 1
    check = (vals[0] + sum(k * v for k, v in enumerate(vals[1:], 1))) % 103
    return [int(w) for v in [*vals, check, 106] for w in _C128[v]]


def card_fields(t: LabelTemplate, d: dict) -> dict:
    """Card-label content (fields enabled in the template): sku, company, name, maker, cols [(title, value)], date."""
    kind = label_kind(d)
    shown = t.fields(kind)
    on = lambda k: k in shown
    more = [d.get(k, "") for k in ("maker", "location", "category", "specs", "shelf") if on(k)] + [t.text_of(kind)]
    cols = []
    if on("batch") and d.get("batch") is not None:
        cols.append(("PARTİ NO", d.get("batch") or "partisiz"))
    if on("qty") and d.get("qty_text"):
        cols.append(("MİKTAR", d["qty_text"]))
    if on("expiry") and d.get("expiry"):
        cols.append(("SKT", d["expiry"]))
    return {"sku": d.get("sku", "") if on("sku") else "",
            "company": t.company if on("company") else "",
            "name": d.get("name", "") if on("name") else "",
            "maker": " · ".join(x for x in more if x),
            "cols": cols,
            "date": f"{date.today():%d.%m.%Y}" if on("date") else ""}


def card_layout(W: float, H: float, mm: float, modules: int, ncols: int, thermal: bool = False) -> dict:
    """Card-label layout (in device units; screen / PDF / printer and ZPL use the same calculation):

        ┌▌SKU (large)              ┌──QR──┐
        │▌PRODUCT CODE             │      │
        │ PRODUCT                  └──────┘
        │ Product name (large)
        │──────────────────────────────────
        │ LOT NO          QTY         EXP
        │ 26110921150001  2 pcs       15.03.2027
        │ ║║│║║║│║║│║  (lot barcode)
        └ 26110921150001

    Every box is (x, y, w, h). The barcode is printed left-aligned at its natural size with a module width scanners
    read comfortably (≈0.30 mm, at least 0.25 mm; whole dots on thermal printers); if it does not fit it is narrowed
    to the available width."""
    px, py = max(1.4 * mm, W * 0.055), max(1.0 * mm, H * 0.065)
    L = {"px": px, "radius": min(W, H) * 0.055, "line": max(1.0, 0.25 * mm)}
    L["tab"] = (0.0, 0.0, max(1.2 * mm, W * 0.055), H * 0.19)
    qr = min(H * 0.42, W * 0.30)
    L["qr"] = (W - px - qr, py, qr)
    right = W - px - qr - px * 0.6                            # left of the QR
    hx = L["tab"][2] + px * 0.7
    L["sku"] = (hx, py * 0.8, right - hx, H * 0.135)
    L["sku_cap"] = (hx, py * 0.8 + H * 0.135, right - hx, H * 0.06)
    L["name_cap"] = (px, H * 0.305, right - px, H * 0.06)
    L["name"] = (px, H * 0.365, right - px, H * 0.115)
    L["maker"] = (px, H * 0.48, right - px, H * 0.05)
    rule_y = max(py + qr, H * 0.53) + H * 0.015
    L["rule"] = (px, rule_y, W - 2 * px, L["line"])
    cy = rule_y + H * 0.035
    xs = [px, W * 0.58] if ncols <= 2 else [px, W * 0.50, W * 0.72]
    L["cols"] = [(x, cy, (xs[i + 1] if i + 1 < len(xs) else W - px) - x - px * 0.4, H * 0.06, H * 0.105)
                 for i, x in enumerate(xs[:max(ncols, 1)])]      # (x, y, w, title h, value h)
    top = cy + H * 0.06 + H * 0.105 + H * 0.03
    txt_h = H * 0.055
    bh = max(2 * mm, H - py * 0.6 - txt_h - top)
    L["bc"] = None
    if modules:
        avail = W - 2 * px
        tgt, low = max(1, round(0.30 * mm)), max(1, round(0.25 * mm))
        if modules * low <= avail:
            mod = max(low, min(tgt, int(avail // modules)))
        else:
            mod = max(1, int(avail // modules)) if thermal else avail / modules
        bars = mod * (modules - 20)                           # bar width excluding quiet zones
        L["bc"] = (px - 10 * mod, top, modules * mod, bh, mod)  # the box includes the quiet zone: bars start at px
        L["bc_text"] = (px, top + bh, max(bars, W * 0.3), txt_h)
    L["date"] = (W * 0.6, H - py * 0.6 - txt_h, W * 0.4 - px, txt_h)
    return L


SIMPLE_KINDS = ("test", "location", "equipment")      # QR + text + barcode (not the product / lot card)


def equipment_label(e: dict) -> dict:
    """An equipment record → a simple label: QR and barcode of its code, the code, name and next calibration."""
    return {"kind": "equipment", "payload": e["code"], "title": e["code"], "name": e["name"],
            "cal": f"{e['cal_next']:%d.%m.%Y}" if e.get("cal_next") else ""}


def equipment_items(s, text: str = "") -> list[dict]:
    """The equipment in use (not scrapped) as labels, for the Labels page; text: part of the code or the name."""
    from .equipment import list_equipment
    q = text.strip().lower()
    return [equipment_label(e) for e in list_equipment(s, with_scrapped=False)
            if q in f"{e['code']} {e['name']}".lower()]


def label_barcode(t: LabelTemplate, d: dict) -> str:
    """The barcode to print: "" unless it is switched on for this kind of label."""
    kind = label_kind(d)
    return barcode_text(d) if kind != "test" and "barcode" in t.fields(kind) else ""


def barcode_text(d: dict) -> str:
    """Label barcode: the lot code (operations run on it); the stock code on a product label without lot; the location
    on a location label."""
    if d.get("kind") == "test":
        return ""
    if d.get("barcode"):
        return d["barcode"]
    if d.get("kind") in ("location", "equipment"):
        return d.get("payload", "")
    return (d.get("batch") or d.get("sku") or "").upper()


def label_lines(t: LabelTemplate, d: dict) -> list[tuple[str, float, bool, str]]:
    """Lines of (text, point size, bold, colour); the fields enabled in the template."""
    if d.get("kind") == "test":
        return [(d["title"], t.title_pt, True, "#000000"),
                ("Çerçeve 4 kenarda da tam görünmeli", t.text_pt, False, "#000000"),
                (f"{t.dpi} dpi · döndürme {t.rotate}° · ofset {t.offset_x_mm:g}/{t.offset_y_mm:g} mm", t.text_pt * 0.9,
                 False, "#000000")]
    kind = label_kind(d)
    shown = t.fields(kind)
    today = f"{date.today():%d.%m.%Y}"
    values = {"name": d.get("name"), "sku": d.get("sku"), "maker": d.get("maker"), "category": d.get("category"),
              "specs": d.get("specs"), "shelf": d.get("shelf"), "qty": d.get("qty_text"), "batch": d.get("batch"),
              "expiry": d.get("expiry"), "location": d.get("location"), "address": d.get("title"), "code": d.get("title"),
              "warehouse": d.get("warehouse"), "products": d.get("products"), "company": t.company,
              "cal": f"Kalibrasyon {d['cal']}" if d.get("cal") else "", "date": today}
    lines = [values.get(k) for k in CONTENT[kind] if k in shown and k != "barcode"] + [t.text_of(kind)]
    lines = [str(x) for x in lines if x]
    big = {"location": 1.6, "equipment": 1.1}.get(kind, 1.2)
    return [(x, t.title_pt * big if n == 0 else t.text_pt, n == 0, "#000000" if n == 0 else "#222222")
            for n, x in enumerate(lines)]


def simple_layout(t: LabelTemplate, W: float, H: float, mm: float, barcode: bool) -> dict:
    """QR on the left (as large as fits), text on the right, optional barcode band at the bottom (device units; the
    screen, PDF, printer and ZPL use the same numbers)."""
    pad = 1.6 * mm
    bh = H * 0.28 if barcode else 0.0
    top = H - bh - (pad * 0.5 if barcode else 0)
    side = min(top - 2 * pad, top * t.qr_pct / 100, W * (0.32 if barcode else 0.45))
    return {"pad": pad, "bar": bh, "top": top, "qr": side}
