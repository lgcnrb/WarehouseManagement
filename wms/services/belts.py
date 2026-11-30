# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Belt / conveyor-belt sample for the demo databases (37 INVENTED items) and the structure of the technical specs.

No real customer data may be added here: the file ships with the application and is in the repository.
- Brands, codes, sizes and quantities are made up (see _items).
- Timing-belt profile dimensions (pitch, tooth height, total thickness) are general profile values.
- Tooth count = length / pitch (only written if it is a whole number).
- "Same size" field: other items with the same length × width (whether they are equivalent depends on the type code).
"""
import re
from collections import defaultdict

CONVEYOR, TIMING = "Konveyör bandı", "Senkron kayış"

# Category fields (Label | type | unit) — shown in this order in the product window and the list
CATEGORY_FIELDS = {
    CONVEYOR: "Uzunluk|sayı|mm\nGenişlik|sayı|mm\nTip kodu|metin|\nDayanım|metin|\nKullanım|metin|\nAynı ölçü|metin|",
    TIMING: ("Profil|metin|\nHatve|sayı|mm\nUzunluk|sayı|mm\nGenişlik|sayı|mm\nDiş sayısı|sayı|\n"
             "Diş yüksekliği|sayı|mm\nToplam kalınlık|sayı|mm\nYapı|metin|\nKaplama|metin|\nAynı ölçü|metin|"),
}



def _items() -> list[tuple]:
    """(brand, product code, product name, category, unit, qty, length mm, width mm, strength, profile, description)"""
    out = []
    for n in range(29):
        length, width = 410 + 70 * (n // 2), (12, 18)[n // 2 % 2]           # every size twice: two types of the same size
        kind = ("ORN1", "ORN2", "ORN3")[n % 3]
        out.append((("Örnek Bant", "Demo Bant")[n % 2], f"{kind}-L{length}-W{width}", f"Konveyör bandı {length}x{width}",
                    CONVEYOR, "adet", 12 + 5 * n % 37, length, width, ("Dayanıklı", "Dayanıksız")[n % 2], None, None))
    for n, (profile, length) in enumerate((("S5M", 600), ("S5M", 905), ("HTD 5M", 1200), ("HTD 5M", 1500), ("S5M", 2105),
                                           ("HTD 5M", 2500), (None, 3001.5))):
        shown = str(length).replace(".", ",")
        out.append(("Örnek Kayış", f"ORNK-{n + 1:02d}-{length:g}", f"Senkron kayış {profile or ''} {shown}x20".replace("  ", " "),
                    TIMING, "adet", 3 + n, length, 20, None, profile, None))
    out.append(("", "ORNK-RULO-20", "Senkron kayış HTD 5M 20 mm", TIMING, "rulo", 1, None, 20, None, "HTD 5M",
                "Rulo (metre ile kesilir)"))
    return out


BELTS = _items()

# profile → (pitch, tooth height, total thickness) mm
PROFILES = {"S5M": (5, 1.91, 3.4), "HTD 5M": (5, 2.06, 3.8)}


def type_code(brand: str, code: str) -> str:
    """Belt type from the maker code: ORN1-L480-W12 → ORN1."""
    return re.split(r"-L\d", code, maxsplit=1)[0] if re.search(r"-L\d", code) else ""


def _num(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


def specs_for(row: tuple, same: dict) -> dict:
    brand, code, name, cat, unit, qty, length, width, dur, profile, desc = row
    sp = {"uzunluk": _num(length), "genislik": _num(width)}
    key = (length, width)
    others = [c for c in same.get(key, []) if c != code] if length and width else []
    if others:
        sp["ayni_olcu"] = ", ".join(others)
    if cat == CONVEYOR:
        sp.update(tip_kodu=type_code(brand, code), dayanim=dur or "", kullanim=desc or "")
    else:
        sp["profil"] = profile or ""
        if profile in PROFILES:
            pitch, tooth, height = PROFILES[profile]
            sp.update(hatve=pitch, dis_yuksekligi=tooth, toplam_kalinlik=height)
            if length and float(length / pitch).is_integer():
                sp["dis_sayisi"] = int(length / pitch)
        sp["yapi"] = "Açık uçlu (rulo)" if unit == "rulo" else "Sonsuz (kapalı)"
    return {k: v for k, v in sp.items() if v not in (None, "")}


def catalog_rows() -> list[dict]:
    """Product data + technical specs + opening quantity for each item."""
    same = defaultdict(list)
    for r in BELTS:
        if r[6] and r[7]:
            same[(r[6], r[7])].append(r[1])
    out = []
    for r in BELTS:
        brand, code, name, cat, unit, qty, *_ = r
        desc = r[10] or ""
        out.append({"brand": brand, "code": code, "name": name, "category": cat, "unit": unit, "qty": qty,
                    "description": desc, "specs": specs_for(r, same)})
    return out


def seed_catalog(s, with_stock: bool = False, user: str = "import") -> dict:
    """Adds / updates the categories (with their technical fields) and the 37 items. With with_stock=True the listed
    quantity of an item without any movement is received into the MAIN warehouse receiving area."""
    from sqlalchemy import select
    from ..models import Category, Movement, Product
    from . import catalog, picklists, stock
    cats = {}
    for name, fields in CATEGORY_FIELDS.items():
        c = s.scalar(select(Category).where(Category.name == name))
        cats[name] = catalog.save_category(s, c.id if c else None, name, catalog.parse_fields(fields),
                                           c.prefix if c else "")
    ids = []
    for d in catalog_rows():
        brand = picklists.find(s, picklists.BRAND, d["brand"]) or d["brand"]
        ex = s.scalar(select(Product).where(Product.brand == brand, Product.code == d["code"]))
        base = catalog.product_dict(ex) if ex else {"price": None, "supplier": ""}
        p = catalog.save_product(s, ex.id if ex else None, {
            "brand": d["brand"], "code": d["code"], "name": d["name"], "category_id": cats[d["category"]].id,
            "unit": d["unit"], "description": d["description"] or (base.get("description") or ""),
            "specs": {**(base.get("specs") or {}), **d["specs"]}, "price": base.get("price"),
            "supplier": base.get("supplier") or ""})
        ids.append((p.id, d))
        if with_stock and not s.scalar(select(Movement.id).where(Movement.product_id == p.id).limit(1)):
            # into the receiving area with a system lot code (package = lot); put away later with the lot label
            stock.receive(s, p.id, d["qty"], "ANA", ref="ILK-SAYIM", user=user, note="Başlangıç stoğu")
    return {"products": len(ids), "ids": ids}
