# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Shared by the tests of the first load and the reset."""
from collections import defaultdict
from io import BytesIO

from openpyxl import load_workbook
from PIL import Image
from sqlalchemy import func, select

from wms import seal
from wms.db import init_db, make_engine, session_scope
from wms.models import AuditLog, Location, Movement, Product, StockBalance
from wms.services import auth, catalog, full_load, maintenance, snapshot, stock
from wms.services import excel_setup as xs

PASSWORD = "Yonetici1234"
NAMES = {"main": "Ana depo rafı", "main_qty": "Ana depo miktarı", "small": "Küçük depo rafı", "small_qty": "Küçük depo miktarı",
         "low": "Ana depo min", "high": "Ana depo hedef", "code": "Ürün kodu", "ifs": "IFS kodu", "name": "Ürün adı *", "brand": "Marka",
         "cat": "Kategori *", "unit": "Birim", "sku": "Stok kodu"}


def database(tmp_path, monkeypatch):
    """A database in a temporary folder; backups and photos are kept there too (the body of the tests' fixture)."""
    places = [tmp_path / "a", tmp_path / "b"]
    monkeypatch.setattr(snapshot, "folders", lambda: places)
    monkeypatch.setattr(maintenance, "PHOTO_DIR", tmp_path / "foto")
    monkeypatch.setattr(xs, "ROWS", 30)                                # fewer prepared rows: the tests are faster
    engine = new_db(tmp_path / "t.db")
    yield engine
    engine.dispose()


def new_db(path):
    engine = make_engine(f"sqlite:///{path}")
    init_db(engine)
    with session_scope(engine) as s:
        auth.create_user(s, "yonetici", "Yönetici", "ADMIN", PASSWORD)
        auth.create_user(s, "operator", "Operatör", "OPERATOR", PASSWORD)
        catalog.save_category(s, None, "Kayış", [{"key": "uzunluk", "label": "Uzunluk", "type": "number", "unit": "mm"}])
    return engine


def form(engine, tmp_path, rows=(), extra=(), shelves=(), machines=(), change=None) -> bytes:
    """The application's own workbook, filled in the way a person does it."""
    path = tmp_path / "form.xlsx"
    with session_scope(engine) as s:
        full_load.workbook(s, str(path))
    wb = load_workbook(path)
    ws = wb["Veri Girişi"]
    heads = {c.value: c.column for c in ws[xs.HEADER_ROW] if c.value}
    for i, r in enumerate(rows):
        r = {"name": f"Örnek kayış {i + 1}", "code": f"K-{i + 1}", "brand": "Örnek Marka", "cat": "Kayış", "unit": "adet", **r}
        for k, v in r.items():
            ws.cell(4 + i, heads[NAMES[k]]).value = v
    for name, data in (("Ek stok", extra), ("Adresler", shelves), ("Makineler", machines)):
        for i, r in enumerate(data):
            for c, v in enumerate(r, 1):
                wb[name].cell(4 + i, c).value = v
    if change:
        change(wb)
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def run(engine, data, **kw):
    return full_load.run(engine, "yonetici", PASSWORD, data, **kw)


def check(engine, data):
    with session_scope(engine) as s:
        return full_load.check(s, data)


def errors(engine, data):
    return [i["note"] for i in check(engine, data)["issues"] if i["state"] == full_load.ERROR]


def counts(engine):
    with session_scope(engine) as s:
        return [s.scalar(select(func.count()).select_from(m)) for m in (Product, Location, Movement, StockBalance, AuditLog)]


def content(engine):
    """(stock code, name, place, quantity, expiry) without lot codes."""
    with session_scope(engine) as s:
        got = defaultdict(float)
        for b in s.scalars(select(StockBalance)):
            p = s.get(Product, b.product_id)
            got[p.sku, p.name, s.get(Location, b.location_id).full_code, stock.lot_expiry(s, b.batch)] += b.qty
        return dict(got)


def sound(engine):
    with session_scope(engine) as s:
        assert stock.verify_balances(s) == []
        assert seal.verify(s)["ok"] and seal.verify(s, seal.AUDIT)["ok"]
        assert all(b.qty > 0 for b in s.scalars(select(StockBalance)))


def picture_file(folder, name):
    folder.mkdir(exist_ok=True)
    Image.new("RGB", (40, 40), "red").save(folder / name)
