# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Excel exports (stock, movements, products) and the shared openpyxl styles."""
from sqlalchemy.orm import Session

from . import stock


def _xl():
    """Loads openpyxl (and the styles built from it) only when an Excel file is written or read: the
    library takes a third of a second to import, and most screens never need it."""
    global Workbook, load_workbook, Alignment, Border, Font, PatternFill, Side, _HEAD, _thin
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    _HEAD = PatternFill("solid", fgColor="1E3A8A")
    _thin = Side(style="thin", color="D0D7E2")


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


def export_stock(s: Session, path: str, *, text: str = "", warehouse: str = "",
                 balances: list[dict] | None = None) -> str:
    if balances is None:
        balances = (stock.search_stock(s, text, warehouse, limit=None)[0] if text or warehouse
                    else stock.stock_rows(s, by_batch=True))
    rows = [[r["location"], r["sku"], r.get("ifs", ""), r["batch"], r["brand"], r["code"], r["name"], r["category"], r["qty"], r["unit"]]
            for r in balances]
    return _write(path, "Stok", ["Adres", "Stok Kodu", "IFS Kodu", "Parti", "Marka", "Üretici Kodu", "Ürün Adı", "Kategori",
                                 "Miktar", "Birim"], rows, [16, 12, 24, 14, 14, 30, 34, 18, 10, 10])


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
