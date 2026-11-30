# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Excel import (flexible header matching) and export."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Category, Movement, Product
from .. import units
from ..errors import DomainError
from . import catalog, stock


def _xl():
    """Loads openpyxl (and the styles built from it) only when an Excel file is written or read: the
    library takes a third of a second to import, and most screens never need it."""
    global Workbook, load_workbook, Alignment, Border, Font, PatternFill, Side, _HEAD, _thin
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    _HEAD = PatternFill("solid", fgColor="1E3A8A")
    _thin = Side(style="thin", color="D0D7E2")


# header (lower case) -> field
HEADER_MAP = {
    "marka": "brand", "brand": "brand",
    "ürün kodu": "code", "urun kodu": "code", "kod": "code", "code": "code", "parça kodu": "code",
    "ürün adı": "name", "ad": "name", "adı": "name", "name": "name", "ürün": "name",
    "kategori": "category", "category": "category",
    "birim": "unit", "unit": "unit",
    "mevcut stok": "qty", "stok": "qty", "adet": "qty", "miktar": "qty", "qty": "qty",
    "açıklama": "description", "aciklama": "description", "not": "description",
    "fiyat": "price", "birim fiyat": "price", "price": "price",
    "tedarikçi": "supplier", "tedarikci": "supplier",
    "stok kodu": "sku", "sku": "sku", "ifs kodu": "ifs", "ifs": "ifs", "ifs kod": "ifs",
    "tanım": "name", "tanim": "name", "model": "code", "üretici kodu": "code", "uretici kodu": "code",
    "parti": "batch", "parti no": "batch", "parti kodu": "batch", "lot": "batch", "batch": "batch",
}
IGNORED = {"no", "sıra", "durum", "kritik seviye", "ısı dayanımı", "isi dayanimi", "toplam", "talep miktarı",
           "talep miktari", "talep"}


class ImportError_(DomainError):
    pass


def _find_header(ws):
    for i, row in enumerate(ws.iter_rows(min_row=1, max_row=30, values_only=True), start=1):
        cells = [str(c).strip().lower() if c is not None else "" for c in row]
        fields = {HEADER_MAP[c] for c in cells if c in HEADER_MAP}
        if "code" in fields:
            return i, cells
    raise ImportError_("Başlık satırı bulunamadı: 'Ürün Kodu' sütunu gerekli")


def import_excel(s: Session, path: str, warehouse: str = "ANA", default_category: str = "Genel",
                 actor: str = "import", sheet: str | None = None) -> dict:
    """Imports products and opening stock. Stock enters the GIRIS (receiving) area as a RECEIVE movement.
    Unrecognised columns are stored as product specs; those containing (mm) are treated as numbers.

    For existing products only fields filled in Excel are updated; empty / missing columns do not erase the current
    value, specs are merged, an inactive product stays inactive. Opening stock is only entered for a product with
    no movements at all (no double entry on re-import). Non-integer quantities are not truncated; they are skipped
    and reported as warnings."""
    _xl()
    wb = load_workbook(path, data_only=True)
    from . import excel_setup
    if sheet is None and excel_setup.is_setup_file(wb):      # it would store "Özellik 1", "Değer 1"… as properties
        raise ImportError_("Bu dosya ürün tanımı veya şablon dosyası. Bunun için Excel'den ürün aktar veya Excel'den makine "
                           "aktar düğmesini kullanın; hiçbir şey kaydedilmedi.")
    ws = wb[sheet] if sheet else (wb["Stok Takip"] if "Stok Takip" in wb.sheetnames else wb.active)
    hdr_row, headers = _find_header(ws)
    col_field = {i: HEADER_MAP[h] for i, h in enumerate(headers) if h in HEADER_MAP}
    raw_headers = next(ws.iter_rows(min_row=hdr_row, max_row=hdr_row, values_only=True))
    extra = {i: raw_headers[i] for i, h in enumerate(headers) if h and h not in HEADER_MAP and h not in IGNORED}
    stats = {"products": 0, "created": 0, "received": 0, "skipped": 0, "categories": set(), "warnings": []}
    cats = {c.name: c for c in s.scalars(select(Category))}

    def text(v) -> str:
        return str(v).strip() if v not in (None, "") else ""

    for row in ws.iter_rows(min_row=hdr_row + 1, values_only=True):
        rec = {f: row[i] for i, f in col_field.items() if i < len(row)}
        code = text(rec.get("code"))
        if not code:
            continue
        from . import picklists
        brand = picklists.find(s, picklists.BRAND, text(rec.get("brand"))) or text(rec.get("brand"))   # "skf" = "SKF"
        existed = s.scalar(select(Product).where(Product.brand == brand, Product.code == code))
        if existed is None and text(rec.get("sku")):          # match by stock code (if brand / code changed)
            existed = catalog.by_code(s, text(rec.get("sku")))
        ifs = catalog.norm_code(text(rec.get("ifs")))
        if existed is None and ifs:                           # the purchasing list knows the product by its IFS code
            existed = s.scalar(select(Product).where(Product.ifs == ifs))
        cat_name = text(rec.get("category")) or (existed.category.name if existed and existed.category else default_category)
        if cat_name not in cats:
            cats[cat_name] = catalog.save_category(s, None, cat_name, [])
        cat = cats[cat_name]
        specs = {}
        for i, raw in extra.items():
            v = row[i] if i < len(row) else None
            if v in (None, ""):
                continue
            key = catalog.slug(str(raw))
            is_num = isinstance(v, (int, float))
            specs[key] = v
            if key not in {f["key"] for f in cat.fields}:
                unit = "mm" if "(mm)" in str(raw).lower() else ""
                label = str(raw).replace("(mm)", "").replace("(MM)", "").strip()
                cat.fields = cat.fields + [{"key": key, "label": label, "type": "number" if is_num else "text", "unit": unit}]
        data = catalog.product_dict(existed) if existed else {
            "name": "", "unit": "adet", "description": "", "specs": {}, "price": None, "supplier": ""}
        data = {k: data[k] for k in ("name", "unit", "description", "specs", "price", "supplier")}
        data.update(brand=brand, code=code, category_id=cat.id, specs={**data["specs"], **specs})
        for f in ("name", "unit", "description", "supplier"):
            if text(rec.get(f)):
                data[f] = text(rec.get(f))
        if isinstance(rec.get("price"), (int, float)):
            data["price"] = float(rec["price"])
        if ifs:                                               # waits for approval unless the administrator imports
            data["ifs"] = ifs
        if existed is None and text(rec.get("sku")):
            data["sku"] = text(rec.get("sku"))
        p = catalog.save_product(s, existed.id if existed else None, data, actor=actor)
        stats["products"] += 1
        stats["created"] += 0 if existed else 1
        stats["categories"].add(cat_name)
        qty = rec.get("qty")
        if isinstance(qty, (int, float)) and qty > 0:
            if s.scalar(select(Movement.id).where(Movement.product_id == p.id).limit(1)):
                stats["skipped"] += 1
            elif units.is_count_unit(p.unit) and not units.is_whole(qty):
                stats["warnings"].append(f"{brand} {code}: '{p.unit}' tam sayı olmalı ({units.fmt(qty)}), stok girilmedi")
            else:
                # into the receiving area, with a system lot code (package = lot; the file's "Lot" column is ignored)
                stock.receive(s, p.id, qty, warehouse, ref="EXCEL-AKTARIM",
                              user=actor, note="Excel başlangıç stoğu")
                stats["received"] = units.norm(stats["received"] + qty)
    if "batch" in col_field.values():
        stats["warnings"].append("Dosyadaki 'Parti' sütunu kullanılmadı: parti kodlarını sistem otomatik verir.")
    stats["categories"] = sorted(stats["categories"])
    return stats


# ---------------- export ----------------


def _write(path: str, title: str, headers: list[str], rows: list[list], widths: list[int] | None = None):
    _xl()
    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    ws.append(headers)
    for c in ws[1]:
        c.font, c.fill = Font(name="Arial", bold=True, color="FFFFFF"), _HEAD
        c.alignment = Alignment(horizontal="center", vertical="center")
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = Font(name="Arial", size=10)
            c.border = Border(bottom=_thin)
    for i, h in enumerate(headers):
        ws.column_dimensions[chr(65 + i)].width = (widths[i] if widths else max(12, len(h) + 4))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)
    return path


def export_stock(s: Session, path: str, *, text: str = "", warehouse: str = "") -> str:
    balances = (stock.search_stock(s, text, warehouse, limit=None)[0] if text or warehouse
                else stock.stock_rows(s, by_batch=True))
    rows = [[r["location"], r["sku"], r["batch"], r["brand"], r["code"], r["name"], r["category"], r["qty"], r["unit"]]
            for r in balances]
    return _write(path, "Stok", ["Adres", "Stok Kodu", "Parti", "Marka", "Üretici Kodu", "Ürün Adı", "Kategori",
                                 "Miktar", "Birim"], rows, [16, 12, 14, 14, 30, 34, 18, 10, 10])


def export_movements(rows: list[dict], path: str) -> str:
    data = [[r["ts"].strftime("%Y-%m-%d %H:%M"), r["type_label"], r["sku"], r["batch"], r["code"], r["name"], r["qty"],
             r["unit"], r["from"], r["to"], r["user"], r["ref"], r["note"]] for r in rows]
    return _write(path, "Hareketler", ["Zaman", "İşlem", "Stok Kodu", "Parti", "Üretici Kodu", "Ürün Adı", "Miktar",
                                       "Birim", "Nereden", "Nereye", "Kullanıcı", "Referans", "Not"], data,
                  [17, 22, 12, 14, 28, 32, 8, 8, 16, 16, 14, 16, 30])


def export_products(products: list[dict], totals: dict, path: str, *, include_price: bool = True) -> str:
    data = [[p["sku"], p["brand"], p["code"], p["name"], p["category"], p["unit"],
             totals.get(p["id"], {}).get("available", 0)] +
            ([p["price"] if p["price"] is not None else ""] if include_price else []) +
            [p["supplier"], p["description"]] for p in products]
    return _write(path, "Ürünler", ["Stok Kodu", "Marka", "Ürün Kodu", "Ürün Adı", "Kategori", "Birim",
                                    "Kullanılabilir"] + (["Fiyat"] if include_price else []) + ["Tedarikçi", "Açıklama"], data,
                  [12, 14, 30, 34, 18, 8, 12] + ([10] if include_price else []) + [18, 36])
