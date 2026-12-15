# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Category, product and supplier management."""
import math
import re
from datetime import datetime
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import units
from ..errors import DomainError
from ..models import Category, PriceChange, Product, Supplier
from . import labels as lab
from .. import authz


class CatalogError(DomainError):
    pass


# ---------------- categories ----------------
def slug(text: str) -> str:
    t = text.strip().lower().translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_") or "alan"


def parse_fields(text: str) -> list[dict]:
    """Each line: Label | type (text / number, in the Turkish UI words) | unit   e.g. 'Length|number|mm'"""
    fields = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("|")]
        label = parts[0]
        typ = "number" if len(parts) > 1 and parts[1].lower() in ("sayı", "sayi", "number") else "text"
        unit = parts[2] if len(parts) > 2 else ""
        fields.append({"key": slug(label), "label": label, "type": typ, "unit": unit})
    return fields


def fields_to_text(fields: list[dict]) -> str:
    return "\n".join(f"{f['label']}|{'sayı' if f['type'] == 'number' else 'metin'}|{f.get('unit', '')}" for f in fields)


def list_categories(s: Session) -> list[dict]:
    counts = dict(s.execute(select(Product.category_id, func.count()).where(Product.category_id.is_not(None))
                            .group_by(Product.category_id)).all())
    return [{"id": c.id, "name": c.name, "prefix": c.prefix, "fields": c.fields, "products": counts.get(c.id, 0)}
            for c in s.scalars(select(Category).order_by(Category.name))]


@authz.needs("catalog", CatalogError)
def save_category(s: Session, cat_id: int | None, name: str, fields: list[dict], prefix: str = "") -> Category:
    """If prefix is empty it is derived from the name. If the prefix changes only new products are affected; existing
    stock codes do not change."""
    name = " ".join(name.split())
    if not name:
        raise CatalogError("Kategori adı boş olamaz")
    c = s.get(Category, cat_id) if cat_id else Category(name=name)
    if not c:
        raise CatalogError("Kategori artık mevcut değil")
    if not cat_id or name != c.name:
        identity = _pl.key(name)
        other = next((known for known in s.scalars(select(Category.name).where(Category.id != (cat_id or 0)))
                      if known == name or (identity and _pl.key(known) == identity)), None)
        if other:
            raise CatalogError(f"Bu kategori zaten var: {other}")
    prefix = _clean_prefix(prefix)
    taken = {x for x in s.scalars(select(Category.prefix).where(Category.id != (cat_id or 0))) if x} | {GENERAL_PREFIX}
    if prefix:
        if not PREFIX_RE.match(prefix):
            raise CatalogError("Kod öneki 2–6 harf/rakam (örn. KNV) veya noktalı kod (örn. 01.1.01) olmalı")
        if prefix in taken:
            raise CatalogError(f"'{prefix}' öneki başka bir kategoride kullanılıyor")
        c.prefix = prefix
    elif not c.prefix:
        c.prefix = make_prefix(name, taken)
    c.name = name
    c.fields = fields
    s.add(c)
    s.flush()
    return c


# ---------------- unique stock code ----------------
GENERAL_PREFIX = "GEN"                       # products without a category
PREFIX_RE = re.compile(r"^(?:[A-Z][A-Z0-9]{1,5}|\d{1,3}(?:\.\d{1,3}){1,3})$")
SKU_RE = re.compile(r"^([A-Z][A-Z0-9]{1,5}|\d{1,3}(?:\.\d{1,3}){1,3})-(\d{3,})$")
_DOTTED_CODE = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){1,3})(?:\s|$)")
_VOWELS = set("AEIOU")


@authz.needs("catalog", CatalogError)
def add_category_field(s: Session, category_id: int, name: str, number: bool = False, unit: str = "") -> list[dict]:
    """Adds one property to the category (from the product form). The same name in another spelling is refused.
    Returns the category's properties."""
    c = s.get(Category, category_id) if category_id else None
    if c is None:
        raise CatalogError("Önce kategori seçin")
    name, unit = " ".join((name or "").split()), " ".join((unit or "").split())
    if not _pl.key(name) or "|" in name or len(name) > 40:
        raise CatalogError("Özellik adını yazın (en çok 40 karakter)")
    same = next((f for f in c.fields if _pl.key(f["label"]) == _pl.key(name) or f["key"] == slug(name)), None)
    if same:
        raise CatalogError(f"Bu kategoride '{same['label']}' özelliği zaten var")
    unit = _pl.UNITS.get(unit.lower(), unit)[:12] if number else ""
    c.fields = c.fields + [{"key": slug(name), "label": name, "type": "number" if number else "text", "unit": unit}]
    s.flush()
    return c.fields


def _ascii(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", text.translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")))


def _clean_prefix(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9.]", "", text.translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))).upper().strip(".")


def make_prefix(name: str, taken: set[str]) -> str:
    """'01.1.01 SCR...' → 01.1.01; 'Konveyor bandi' → KNV, 'Senkron kayis' → SNK: dotted code if present, else first
    letter + following consonants. On a clash tries the second word, then a numeric suffix."""
    m = _DOTTED_CODE.match(name.strip())
    if m:
        code = m.group(1)
        if code not in taken and len(code) <= 16:
            return code
        name = name.strip()[m.end():].strip() or name
    words = [_ascii(w).upper() for w in name.split() if _ascii(w) and _ascii(w)[0].isalpha()] or ["KAT"]

    def cons(w):
        return w[0] + "".join(ch for ch in w[1:] if ch not in _VOWELS and not ch.isdigit())

    cands = [(cons(words[0]) + words[0][1:])[:3]]
    if len(words) > 1:
        cands.append((words[0][0] + cons(words[1]))[:3])
        cands.append((words[0][0] + words[1][0] + cons(words[0])[1:])[:3])
    for c in cands:
        if len(c) >= 2 and c not in taken:
            return c
    base = cands[0][:3]
    n = 2
    while f"{base}{n}" in taken:
        n += 1
    return f"{base}{n}"


def next_sku(s: Session, prefix: str) -> str:
    """The next free number. Earlier codes (barcodes) count as used too: an old label must never open a new product."""
    from ..models import ProductBarcode
    like = f"{prefix}-%"
    codes = [*s.scalars(select(Product.sku).where(Product.sku.like(like))),
             *s.scalars(select(ProductBarcode.code).where(ProductBarcode.code.like(like)))]
    nums = [int(m.group(2)) for x in codes if x and (m := SKU_RE.match(x)) and m.group(1) == prefix]
    return f"{prefix}-{(max(nums) + 1 if nums else 1):04d}"


def _prefix_for(s: Session, category_id: int | None) -> str:
    cat = s.get(Category, category_id) if category_id else None
    if cat is None:
        return GENERAL_PREFIX
    if not cat.prefix:
        taken = {x for x in s.scalars(select(Category.prefix)) if x} | {GENERAL_PREFIX}
        cat.prefix = make_prefix(cat.name, taken)
    return cat.prefix


def ensure_codes(s: Session) -> int:
    """Gives a prefix to categories without one and a code to products without a stock code (old database). Returns the
    number of products assigned."""
    taken = {x for x in s.scalars(select(Category.prefix)) if x} | {GENERAL_PREFIX}
    for c in s.scalars(select(Category).where(Category.prefix == "").order_by(Category.id)):
        c.prefix = make_prefix(c.name, taken)
        taken.add(c.prefix)
    s.flush()
    n = 0
    for p in s.scalars(select(Product).where(Product.sku.is_(None)).order_by(Product.id)).all():
        p.sku = next_sku(s, _prefix_for(s, p.category_id))
        s.flush()
        n += 1
    return n


@authz.needs("catalog", CatalogError)
def delete_category(s: Session, cat_id: int):
    if s.scalar(select(Product.id).where(Product.category_id == cat_id).limit(1)):
        raise CatalogError("Ürünü bulunan kategori silinemez")
    s.delete(s.get(Category, cat_id))


# ---------------- suppliers ----------------
def list_suppliers(s: Session) -> list[dict]:
    return [{"id": x.id, "name": x.name, "phone": x.phone, "email": x.email, "lead_days": x.lead_days}
            for x in s.scalars(select(Supplier).order_by(Supplier.name))]


def get_or_create_supplier(s: Session, name: str) -> Supplier | None:
    """The supplier in the list's spelling ("abc ltd" → "ABC Ltd."-style existing record); new names join the list."""
    from . import picklists
    name = picklists.canonical(s, picklists.SUPPLIER, name)
    if not name:
        return None
    return s.scalar(select(Supplier).where(Supplier.name == name))


# ---------------- products ----------------
def real_model(code: str, sku: str | None) -> str:
    """The maker's code; "" when it is not known (the stock code is stored in its place)."""
    return "" if code == sku else code


def model_of(p: Product) -> str:
    return real_model(p.code, p.sku)


def product_line(p: dict) -> str:
    """One line for product lists: stock code · brand and model — name (a product without a model has no second code)."""
    maker = f"{p['brand']} {real_model(p['code'], p['sku'])}".strip()
    return f"{p['sku']}{' · ' + maker if maker else ''} — {p['name']}"


def product_dict(p: Product) -> dict:
    """The product for every screen (desktop and web). ifs_code / ifs_state are only for showing: they are not called
    "ifs", because this dict is also given back to save_product and would approve a waiting code."""
    return {"id": p.id, "sku": p.sku or "", "brand": p.brand, "code": p.code, "model": model_of(p), "name": p.title,
            "raw_name": p.name,
            "category_id": p.category_id, "category": p.category.name if p.category else "",
            "unit": p.unit, "description": p.description, "specs": p.specs, "price": p.price,
            "supplier_id": p.supplier_id, "supplier": p.supplier.name if p.supplier else "", "active": p.active,
            "has_expiry": p.has_expiry, "shelf_life_months": p.shelf_life_months,
            "consumable": p.consumable or "", "inactive_reason": p.inactive_reason or "",
            "ifs_code": p.ifs_request or p.ifs, "ifs_state": ifs_state(p)}


def ifs_state(p: Product) -> str:
    return "pending" if p.ifs_request else "approved" if p.ifs else "none"


def ifs_text(d: dict) -> str:
    """The IFS code as every screen shows it (d: product_dict)."""
    return f"{d['ifs_code']} · onay bekliyor" if d["ifs_state"] == "pending" else d["ifs_code"]


def ifs_warning(p: Product) -> str:
    """The critical warning on operations; it never stops one. "" with an approved code, and for everyone who cannot
    approve codes: only the administrator can act on it, and it would hide the warnings about stock."""
    if not authz.allowed("ifs"):
        return ""
    return {"pending": f"KRİTİK: IFS kodu onaylanmadı ({p.ifs_request}). Yönetici onaylamalı.",
            "none": "KRİTİK: IFS kodu yok. Sipariş için onaylı IFS kodu gerekir."}.get(ifs_state(p), "")


def specs_summary(p: dict, cat_fields: dict[int, list[dict]]) -> str:
    """Category fields (with label + unit) followed by the other freely entered technical data."""
    out, specs = [], p.get("specs") or {}
    fields = cat_fields.get(p["category_id"], [])

    def val(v, unit=""):
        if isinstance(v, (int, float)):
            return f"{v:g}".replace(".", ",") + (f" {unit}" if unit else "")
        return str(v)
    for f in fields:
        v = specs.get(f["key"])
        if v not in (None, ""):
            out.append(f"{f['label']}: {val(v, f.get('unit', ''))}")
    known = {f["key"] for f in fields}
    out += [f"{k}: {val(v)}" for k, v in specs.items() if k not in known and v not in (None, "")]
    return " · ".join(out)


_LENGTH_MM = {"mm": 1, "cm": 10, "m": 1000}


def _length(text):
    match = re.fullmatch(r"([+-]?\d+(?:[.,]\d+)?)\s*(mm|cm|m)", text.strip(), re.I)
    if match:
        return Decimal(match[1].replace(",", ".")) * _LENGTH_MM[match[2].lower()]
    return None


def _spec_matches(p, query, length, fields):
    if length is None:
        summary = specs_summary({"category_id": p.category_id, "specs": p.specs}, {p.category_id: fields})
        return query in summary.casefold()
    unit_by_key = {f["key"]: f.get("unit", "") for f in fields if f["type"] == "number"}
    for key, value in p.specs.items():
        if isinstance(value, (float, int)) or re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?", str(value)):
            value = f"{value} {unit_by_key.get(key, '')}"
        if _length(str(value)) == length:
            return True
    return False


def list_products(s: Session, text: str = "", category_id: int | None = None, active_only: bool = True,
                  inactive_only: bool = False) -> list[dict]:
    q = select(Product).order_by(Product.sku, Product.brand, Product.code)
    if category_id:
        q = q.where(Product.category_id == category_id)
    if inactive_only:
        q = q.where(Product.active.is_(False))
    elif active_only:
        q = q.where(Product.active.is_(True))
    t = text.strip().casefold()
    length = _length(t) if t else None
    out = []
    category_fields = {}
    for p in s.scalars(q):
        if t:
            category = p.category
            text_fields = " ".join((p.sku or "", p.brand or "", p.code or "", p.title,
                                    category.name if category else "", p.description or "",
                                    p.ifs_request or p.ifs or "")).casefold()
            if t not in text_fields:
                if p.category_id not in category_fields:
                    category_fields[p.category_id] = category.fields if category else []
                if not _spec_matches(p, t, length, category_fields[p.category_id]):
                    continue
        out.append(product_dict(p))
    return out


def incompatible_spec_fields(old_fields: list[dict], new_fields: list[dict], values: dict) -> list[str]:
    """Fields with a value whose key would change type or unit in the new category."""
    source = {f["key"]: (f["type"], f.get("unit") or "") for f in old_fields}
    return [f["label"] for f in new_fields
            if f["key"] in source and values.get(f["key"]) not in (None, "")
            and source[f["key"]] != (f["type"], f.get("unit") or "")]


def _validated_specs(s: Session, category_id: int | None, specs: dict, previous: dict) -> dict:
    category = s.get(Category, category_id) if category_id else None
    values = dict(specs)
    for field in category.fields if category else ():
        key = field["key"]
        value = values.get(key)
        if field["type"] != "number" or value is None or value == "":
            continue
        old_value = previous.get(key)
        if type(value) is type(old_value) and value == old_value:
            continue
        text = str(value).strip().replace(",", ".")
        if not isinstance(value, (int, float)) and not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", text):
            raise CatalogError(f"'{field['label']}' alanı sayı olmalı")
        number = float(text) if not isinstance(value, bool) else math.nan
        if not math.isfinite(number):
            raise CatalogError(f"'{field['label']}' alanı sayı olmalı")
        values[key] = int(number) if number.is_integer() else number
    return values


@authz.needs("catalog", CatalogError)
def save_product(s: Session, product_id: int | None, data: dict, actor: str = "") -> Product:
    from . import picklists                 # brand / supplier / text values always in the shared list's spelling
    try:
        brand = picklists.canonical(s, picklists.BRAND, data.get("brand", ""))
    except picklists.SimilarExists as error:
        raise CatalogError(str(error)) from error
    p = s.get(Product, product_id) if product_id else Product()
    if p is None:
        raise CatalogError("Ürün bulunamadı")
    code = " ".join((data.get("code") or "").split())
    if not code and not (data.get("name") or "").strip():
        raise CatalogError("Ürün adını veya üretici kodunu yazın")
    given = norm_code(data.get("sku") or "")
    ifs = norm_code(data["ifs"] or "") if "ifs" in data else None
    if given and is_ifs(given) and given != p.sku:          # an older list: the IFS code in the stock code column
        given, ifs = "", given if ifs is None else ifs
    if given and given != p.sku:
        if p.sku:
            raise CatalogError("Stok kodu değiştirilemez; kodu sistem verir")
        if not SKU_RE.match(given):
            raise CatalogError(f"'{given}' geçerli bir stok kodu değil (ör. KNV-0001)")
        if by_code(s, given) is not None:
            raise CatalogError(f"{given} stok kodu zaten kullanılıyor")
        p.sku = given
    if not p.sku:                                           # the system gives the code (category prefix + next number)
        p.sku = next_sku(s, _prefix_for(s, data.get("category_id")))
    code = code or p.sku
    candidates = select(Product.brand, Product.code, Product.sku, Product.active).where(Product.id != (product_id or 0))
    if code.isascii():
        candidates = candidates.where(func.upper(func.replace(Product.code, " ", "")) == norm_code(code))
    duplicate = next((row for row in s.execute(candidates)
                      if picklists.key(row.brand) == picklists.key(brand) and norm_code(row.code) == norm_code(code)), None)
    identity_changed = not product_id or (picklists.key(p.brand), norm_code(p.code)) != (picklists.key(brand), norm_code(code))
    if duplicate and identity_changed:
        status = "" if duplicate.active else " (pasif)"
        raise CatalogError(f"Bu marka ve koda sahip ürün zaten kayıtlı: {duplicate.sku}{status}. Mevcut ürün kartını açın.")
    unit = (data.get("unit") or "adet").strip()
    if product_id and units.is_count_unit(unit) and not units.is_count_unit(p.unit):
        from .stock import totals   # here to avoid a circular import
        frac = [q for q in totals(s, product_id).values() if not units.is_whole(q)]
        if frac:
            raise CatalogError(f"Stokta küsuratlı miktar var ({units.fmt(frac[0])} {p.unit}); "
                               f"birim '{unit}' yapılamaz. Önce sayım düzeltmesi yapın")
    new_category_id = data.get("category_id")
    specs = data.get("specs", {})
    if p.category_id != new_category_id and p.category and new_category_id:
        new_category = s.get(Category, new_category_id)
        if new_category:
            retained = {key: value for key, value in specs.items() if value == p.specs.get(key)}
            conflicts = incompatible_spec_fields(p.category.fields, new_category.fields, retained)
            if conflicts:
                raise CatalogError(f"Kategori değişince şu alanların türü veya birimi değişiyor: {', '.join(conflicts)}. "
                                   "Değerleri yeni kategoriye göre girin.")
    p.brand, p.code = brand, code
    p.name = data.get("name", "").strip()
    p.category_id = new_category_id
    p.unit = unit
    p.description = data.get("description", "").strip()
    p.specs = picklists.canonical_specs(s, _validated_specs(s, p.category_id, specs, p.specs))
    old_price = p.price
    if "price" in data:
        p.price = data["price"]
    sup = get_or_create_supplier(s, data.get("supplier", ""))
    p.supplier_id = sup.id if sup else None
    if "active" in data:
        p.active = bool(data["active"])
    elif p.active is None:          # new product; an existing product keeps its status
        p.active = True
    if "consumable" in data:                # sarf type from the shared list ("" = not a consumable)
        from . import picklists as _plc
        p.consumable = _plc.canonical(s, _plc.CONSUMABLE, data.get("consumable") or "")
    if "shelf_life_months" in data:
        p.shelf_life_months = max(0, int(data.get("shelf_life_months") or 0))
    if data.get("has_expiry") is not None:
        if type(data["has_expiry"]) is not bool:
            raise CatalogError("Ürün için SKT var veya SKT yok seçin")
        p.has_expiry = data["has_expiry"]
    if p.has_expiry is False:
        p.shelf_life_months = 0
    s.add(p)
    s.flush()
    if old_price != p.price:
        from .. import money
        from ..db import get_setting
        s.add(PriceChange(product_id=p.id, old_price=old_price, new_price=p.price,
                          currency=get_setting(s, money.SETTING, "TRY"),
                          username=actor or (authz.actor() or ("", ""))[1]))
    if ifs is not None:
        _enter_ifs(s, p, ifs, actor, wait=bool(data.get("ifs_wait")))
    if "barcodes" in data:
        set_barcodes(s, p.id, list(data["barcodes"]))
    return p


# ---------------- IFS code: optional, approved by the administrator ----------------
def _check_ifs(s: Session, p: Product, code: str):
    if not is_ifs(code) or len(code) > 40:
        raise CatalogError(f"'{code}' geçerli bir IFS kodu değil (rakam ve tire, ör. {IFS_EXAMPLE})")
    with s.no_autoflush:
        taken = s.scalar(select(Product.id).where(Product.ifs == code, Product.id != p.id))
        asked = s.scalar(select(Product.id).where(Product.ifs_request == code, Product.id != p.id))
    if taken:
        other = s.get(Product, taken)
        # the owner is named only to the administrator: others must not be able to look codes up
        raise CatalogError(f"Bu IFS kodu başka üründe kayıtlı: {other.sku}" if authz.allowed("ifs")
                           else "Bu IFS kodu kullanılamıyor; yöneticiye sorun")
    if asked and not authz.allowed("ifs"):
        raise CatalogError("Bu IFS kodu kullanılamıyor; yöneticiye sorun")


def _clear_request(p: Product):
    p.ifs_request, p.ifs_request_by, p.ifs_request_at = "", "", None


def _enter_ifs(s: Session, p: Product, code: str, actor: str = "", wait: bool = False):
    """The administrator's entry is saved at once ("" removes the code). Anyone else's entry waits for approval, and so
    does every code from an Excel file (wait: hundreds of codes that nobody has looked at one by one); an empty one only withdraws the waiting request — an approved code never changes without the administrator."""
    if code:
        _check_ifs(s, p, code)
    if wait and code in ("", p.ifs):                         # the file repeats the approved code: a waiting one stays
        return
    if authz.allowed("ifs") and not wait:
        if p.ifs != code:
            p.ifs = code
        _clear_request(p)
    elif not code or code == p.ifs:
        _clear_request(p)
    elif code != p.ifs_request:
        who = authz.actor()
        p.ifs_request, p.ifs_request_by, p.ifs_request_at = code, actor or (who[1] if who else ""), datetime.now()
    s.flush()


def ifs_info(s: Session, product_id: int | None) -> dict:
    """For the product form: the approved code and the waiting one. state: none / pending / approved."""
    p = s.get(Product, product_id) if product_id else None
    if p is None:
        return {"state": "none", "code": "", "request": "", "by": ""}
    return {"state": ifs_state(p), "code": p.ifs, "request": p.ifs_request, "by": p.ifs_request_by}


@authz.needs("ifs", CatalogError)
def pending_ifs(s: Session) -> list[dict]:
    """IFS codes waiting for the administrator, the oldest first."""
    return [{"id": p.id, "sku": p.sku, "name": p.title, "brand": p.brand, "model": model_of(p), "current": p.ifs,
             "request": p.ifs_request, "by": p.ifs_request_by, "at": p.ifs_request_at}
            for p in s.scalars(select(Product).where(Product.ifs_request != "").order_by(Product.ifs_request_at, Product.id))]


def ifs_alerts(s: Session, critical: list[dict]) -> dict:
    """What endangers the order list, as counts (never a code). pending: codes waiting for the administrator.
    order: products that must be ordered (main store critical, `critical` = reports.critical_items) without an
    approved code."""
    must = {c["product_id"] for c in critical if c["wh"] == "ANA" and c["status"] == "KRİTİK"}
    active = Product.active.is_(True)
    return {"pending": len(s.scalars(select(Product.id).where(active, Product.ifs_request != "")).all()),
            "order": len(must & set(s.scalars(select(Product.id).where(active, Product.ifs == ""))))}


def ifs_gaps(s: Session) -> dict:
    """The administrator's banner: active products without any code, and with a code that waits for approval."""
    count = lambda *where: s.scalar(select(func.count()).select_from(Product).where(Product.active.is_(True), *where))
    return {"missing": count(Product.ifs == "", Product.ifs_request == ""), "pending": count(Product.ifs_request != "")}


@authz.needs("ifs", CatalogError)
def decide_ifs_many(s: Session, items: list[tuple[int, str]], approve: bool) -> tuple[list[str], list[str]]:
    """Several codes as they were on the screen. A code that cannot be decided stays waiting and is reported; the others
    are saved: (stock codes, problems)."""
    done, problems = [], []
    for product_id, code in items:
        try:
            done.append(decide_ifs(s, product_id, code, approve).sku)
        except CatalogError as e:
            p = s.get(Product, product_id)
            problems.append(f"{p.sku if p else product_id}: {e}")
    return done, problems


@authz.needs("ifs", CatalogError)
def decide_ifs(s: Session, product_id: int, code: str, approve: bool) -> Product:
    """Approves or rejects the request that was on the screen (`code`): a request changed meanwhile is not approved."""
    p = s.get(Product, product_id)
    if p is None or not p.ifs_request:
        raise CatalogError("Bekleyen IFS kodu yok; listeyi yenileyin")
    if p.ifs_request != norm_code(code):
        raise CatalogError("IFS kodu bu arada değişti; listeyi yenileyip yeniden kontrol edin")
    if approve:
        _check_ifs(s, p, p.ifs_request)
        p.ifs = p.ifs_request
    _clear_request(p)
    s.flush()
    return p


@authz.needs("catalog", CatalogError)
def deactivate_product(s: Session, product_id: int, reason: str = "") -> str:
    """A product is NEVER deleted: it leaves the lists and waits under 'Pasife alınanlar' with its reason, data, photos,
    shelves and history, and can be activated again. Returns 'deactivated'."""
    p = s.get(Product, product_id)
    if p is None:
        raise CatalogError("Ürün bulunamadı")
    p.inactive_reason = " ".join((reason or "").split())[:240]
    p.active = False
    return "deactivated"


def inactive_count(s: Session) -> int:
    return s.scalar(select(func.count(Product.id)).where(Product.active.is_(False))) or 0


@authz.needs("catalog", CatalogError)
def reactivate_product(s: Session, product_id: int):
    p = s.get(Product, product_id)
    if p is None:
        raise CatalogError("Ürün bulunamadı")
    p.active = True
    p.inactive_reason = ""


def get_by_sku(s: Session, sku: str) -> Product | None:
    return s.scalar(select(Product).where(Product.sku == sku.strip().upper()))


# The company's IFS code (purchasing): digit groups with dashes. The example is invented.
IFS_EXAMPLE = "1-02-03-00000-00001"
IFS_RE = re.compile(r"^\d+(?:-\d+){2,}$")


def is_ifs(code: str | None) -> bool:
    """Does the code look like an IFS code (digit groups with dashes), not like a stock code (KNV-0001)."""
    return bool(IFS_RE.match((code or "").strip()))


def norm_code(code: str) -> str:
    return "".join((code or "").split()).upper()


def by_code(s: Session, code: str) -> Product | None:
    """The product of a stock code, or of an old code kept for old labels (stored as a barcode alias)."""
    return get_by_sku(s, code) or by_barcode(s, code)


def by_ifs(s: Session, code: str) -> Product | None:
    code = (code or "").strip()
    if not is_ifs(code):
        return None
    return s.scalar(select(Product).where(Product.ifs == code, Product.active.is_(True)))


def current_sku(s: Session, code: str) -> str:
    """The current stock code of a scanned code (a code on an old label → today's code); unknown → unchanged."""
    p = by_code(s, code) if code else None
    return p.sku if p and p.sku else (code or "")


def resolve_product(s: Session, text: str) -> Product | None:
    """Finds the product by QR content (STOCKCODE&MAKERCODE&LOT&QTY, old STOCKCODE|lot|qty and P|brand|code), stock code
    or maker code."""
    text = text.strip()
    if not text:
        return None
    try:
        kind, val = lab.parse_scan(text)
        if kind == "item":
            return by_code(s, val["sku"])
        if kind == "lot":                                  # lot codes are unique: find its product
            from . import stock
            lot = stock.find_lot(s, val)
            if lot:
                return s.get(Product, lot["product_id"])
            return by_barcode(s, text)                     # a 14-digit supplier barcode may look like a lot
        if kind == "product":
            return s.scalar(select(Product).where(Product.brand == (_pl.find(s, _pl.BRAND, val[0]) or val[0]), Product.code == val[1]))
    except ValueError:
        pass
    return (by_ifs(s, text) or by_code(s, text) or s.scalar(select(Product).where(Product.code == text, Product.active.is_(True)))
            or by_barcode(s, text))


# ---------------------------------------------------------------- supplier / maker barcodes
def norm_barcode(code: str) -> str:
    return "".join((code or "").split()).upper()


def by_barcode(s: Session, code: str) -> Product | None:
    from ..models import ProductBarcode
    pid = s.scalar(select(ProductBarcode.product_id).where(ProductBarcode.code == norm_barcode(code)))
    return s.get(Product, pid) if pid else None


def barcodes_of(s: Session, product_id: int) -> list[str]:
    from ..models import ProductBarcode
    return list(s.scalars(select(ProductBarcode.code).where(ProductBarcode.product_id == product_id,
                                                            ProductBarcode.legacy.is_(False))
                          .order_by(ProductBarcode.code)))


@authz.needs("catalog", CatalogError)
def link_barcode(s: Session, code: str, product_id: int):
    """Links the barcode to the product. Error if it is linked to another product (one barcode, one product — so the
    wrong product is never scanned)."""
    from ..models import ProductBarcode
    code = norm_barcode(code)
    if len(code) < 4:
        raise CatalogError("Barkod çok kısa")
    other = get_by_sku(s, code)
    if other is not None and other.id != product_id:
        raise CatalogError("Bu bir stok kodu; barkod olarak bağlanamaz")
    cur = s.scalar(select(ProductBarcode).where(ProductBarcode.code == code))
    if cur is not None:
        if cur.product_id == product_id:
            return
        p = s.get(Product, cur.product_id)
        raise CatalogError(f"{code} barkodu zaten {p.sku if p else 'başka ürün'} ürününe bağlı")
    s.add(ProductBarcode(code=code, product_id=product_id))
    s.flush()


@authz.needs("catalog", CatalogError)
def set_barcodes(s: Session, product_id: int, codes: list[str]):
    from ..models import ProductBarcode
    want = {norm_barcode(c) for c in codes if norm_barcode(c)}
    for b in s.scalars(select(ProductBarcode).where(ProductBarcode.product_id == product_id,
                                                    ProductBarcode.legacy.is_(False))):
        if b.code not in want:
            s.delete(b)
    s.flush()
    for c in sorted(want):
        link_barcode(s, c, product_id)


from . import picklists as _pl  # noqa: E402  (brand spelling of old P|brand|code labels)
