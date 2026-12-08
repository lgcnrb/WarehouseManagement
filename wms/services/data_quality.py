# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product data quality.

Every active product is checked against a fixed list (IFS code, brand, name, category, supplier, defined shelf, stock
rule, photo, duplicate maker code, price for the cost permission). The Lists page shows the counts and the products
per check; the product form shows the missing items of the product being edited."""
import re
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Product, ProductLocation, StockRule, Warehouse

# (key, title, severity, hint) — severity: danger = must be fixed, warning = should be completed
CHECKS = [
    ("ifs_pending", "IFS kodu onay bekliyor", "danger", "Onaylanmayan kod sipariş listesine girmez; yönetici onaylamalı"),
    ("ifs", "IFS kodu yok", "warning", "Ürün kaydedilebilir, ama sipariş için onaylı IFS kodu gerekir"),
    ("dup_code", "Aynı üretici kodu başka üründe", "danger", "Aynı parça iki kez tanımlanmış olabilir: birini pasife alın"),
    ("brand", "Marka yok", "warning", "Markayı listeden seçin"),
    ("name", "Ürün adı yok / çok kısa", "danger", "Satın almanın anlayacağı tanımı yazın (ör. ÖRNEK BURÇ)"),
    ("category", "Kategori yok", "warning", "Kategori raporlarda ve teknik alanlarda kullanılır"),
    ("shelf", "Tanımlı raf yok", "warning", "Ürünün konacağı rafları işaretleyin"),
    ("rule", "Kritik stok kuralı yok", "warning", "Ana depo min / hedef girilmezse eksik listesinde çıkmaz"),
    ("supplier", "Tedarikçi yok", "warning", "Tedarikçiyi listeden seçin"),
    ("photo", "Fotoğraf yok", "muted", "Sahada doğru parçayı tanımak için fotoğraf ekleyin"),
    ("price", "Birim fiyat yok", "muted", "Kullanım maliyeti ve stok değeri için birim fiyat girin"),
]
TITLE = {k: t for k, t, _, _ in CHECKS}
SEVERITY = {k: sv for k, _, sv, _ in CHECKS}
HINT = {k: h for k, _, _, h in CHECKS}


def _code_key(code: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", (code or "").upper())


def scan(s: Session, with_price: bool = False) -> dict[str, list[dict]]:
    """{check key: [product dict, …]} for the active products (only checks with findings are filled)."""
    prods = list(s.scalars(select(Product).where(Product.active.is_(True)).order_by(Product.sku)))
    shelves = {pid for pid in s.scalars(select(ProductLocation.product_id).distinct())}
    ana = s.scalar(select(Warehouse.id).where(Warehouse.code == "ANA"))
    rules = {pid for pid in s.scalars(select(StockRule.product_id).where(StockRule.warehouse_id == ana).distinct())}
    by_code = defaultdict(list)
    for p in prods:
        if _code_key(p.code):
            by_code[_code_key(p.code)].append(p.id)
    out: dict[str, list[dict]] = {k: [] for k, *_ in CHECKS}
    for p in prods:
        d = {"id": p.id, "sku": p.sku or "", "brand": p.brand, "code": p.code, "name": p.title,
             "category": p.category.name if p.category else ""}
        for key in issues(p, shelves, rules, by_code, with_price):
            out[key].append(d)
    return out


def issues(p: Product, shelves: set, rules: set, by_code: dict, with_price: bool = False) -> list[str]:
    from .maintenance import photo_path
    found = []
    if p.ifs_request:
        found.append("ifs_pending")
    elif not p.ifs:
        found.append("ifs")
    if len(by_code.get(_code_key(p.code), [])) > 1:
        found.append("dup_code")
    if not (p.brand or "").strip():
        found.append("brand")
    if len((p.name or "").strip()) < 3:
        found.append("name")
    if not p.category_id:
        found.append("category")
    if p.id not in shelves:
        found.append("shelf")
    if p.id not in rules:
        found.append("rule")
    if not p.supplier_id:
        found.append("supplier")
    if not photo_path(p):
        found.append("photo")
    if with_price and p.price is None:
        found.append("price")
    return found


def product_issues(s: Session, product_id: int, with_price: bool = False) -> list[str]:
    """The findings of one product (the product form's quality line)."""
    p = s.get(Product, product_id)
    if p is None:
        return []
    shelves = {product_id} if s.scalar(select(ProductLocation.id).where(ProductLocation.product_id == product_id)) else set()
    ana = s.scalar(select(Warehouse.id).where(Warehouse.code == "ANA"))
    rules = {product_id} if s.scalar(select(StockRule.id).where(StockRule.product_id == product_id,
                                                                StockRule.warehouse_id == ana)) else set()
    key = _code_key(p.code)
    same = [x.id for x in s.scalars(select(Product).where(Product.active.is_(True)))
            if _code_key(x.code) == key] if key else []
    return issues(p, shelves, rules, {key: same}, with_price)


def same_code(s: Session, code: str, exclude_id: int | None = None) -> list[Product]:
    """Active products whose maker code is the same ignoring case, spaces and punctuation (duplicate warning)."""
    key = _code_key(code)
    if not key:
        return []
    return [p for p in s.scalars(select(Product).where(Product.active.is_(True)))
            if p.id != exclude_id and _code_key(p.code) == key]


def product_entry_matches(s: Session, product_id: int | None, name: str, code: str, brand: str,
                          category_id: int | None) -> list[dict]:
    """Find likely matches, including archived products, when a form creates or changes an identity."""
    from . import catalog, picklists

    category_id = category_id or None
    current = s.get(Product, product_id) if product_id else None
    model_key, brand_key, name_key = _code_key(code), picklists.key(brand), picklists.key(name)
    if current and (_code_key(catalog.model_of(current)), picklists.key(current.brand),
                    picklists.key(current.name), current.category_id) == (model_key, brand_key, name_key, category_id):
        return []
    if not model_key and not name_key:
        return []
    candidates = (select(Product.brand, Product.code, Product.sku, Product.name, Product.active)
                  .where(Product.id != (product_id or 0)).order_by(Product.active.desc(), Product.sku))
    if not model_key:
        candidates = candidates.where(Product.category_id == category_id)
    matches = []
    normalized_code = catalog.norm_code(code)
    for p in s.execute(candidates):
        old_brand = picklists.key(p.brand)
        model = catalog.real_model(p.code, p.sku)
        if model_key:
            same = _code_key(model) == model_key
        else:
            same = picklists.key(p.name) == name_key and (not brand_key or not old_brand or brand_key == old_brand)
        if same:
            duplicate = bool(code and catalog.norm_code(model) == normalized_code
                             and old_brand == brand_key)
            matches.append({"sku": p.sku, "title": p.name or p.code, "active": p.active, "duplicate": duplicate})
    return sorted(matches, key=lambda item: not item["duplicate"])[:5]


def active_count(s: Session) -> int:
    from sqlalchemy import func
    return s.scalar(select(func.count()).select_from(Product).where(Product.active.is_(True))) or 0


def score(found: list[str], with_price: bool = False) -> int:
    """Percentage of the checks passed."""
    n = len(CHECKS) - (0 if with_price else 1)
    return round(100 * (n - len(found)) / n) if n else 100
