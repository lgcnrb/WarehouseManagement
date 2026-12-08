# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Definitions from Excel: products (without stock) and machines, plus their empty templates.

The file is checked first (`plan`: nothing is written) and saved after the user's confirmation (`apply`). Rules:
- Stock is never touched; stock / price columns are ignored. The unit of a product with movements cannot change.
- Empty cells never erase anything. A row with a problem is left out and reported with its row number; a problem while
  saving cancels the whole import.
- A filled "Stok kodu" finds the product (its other cells, the product code too, can then be changed); otherwise the
  product code (and brand) does. Without both, the same name, category and brand find a product that has no model.
- All problems of a row are reported together; for products that would be updated, each change is listed.
- The IFS code is optional and never finds a product. A wrong one, one of another product, or the same one on two
  rows is not taken over (reported); the product itself is still saved. Every code from a file
  waits for the administrator's approval, whoever imports it.
- Properties: "Özellik 1 | Değer 1 | …" pairs, or columns named after the category's property. New categories and
  properties come from the workbook's "Kategoriler" sheet.
- Pictures (in a cell or over it) in the picture columns become the product's photos. They only fill empty photo
  places. A picture that cannot be used is reported, never dropped silently.
- Desktop: pictures can also be files in the "Resimler" folder beside the workbook (PhotoFolder)."""
import re
import unicodedata
import zlib
from datetime import date, datetime, time
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import authz
from ..config import UNITS
from ..errors import DomainError
from ..models import Category, Machine, Movement, Product
from . import catalog, excel_pictures, importer, maintenance, nameplate, picklists

PRODUCTS, MACHINES = "products", "machines"
SHEET = {PRODUCTS: "Veri Girişi", MACHINES: "Makineler"}
CATEGORY_SHEET = "Kategoriler"
TEMPLATE_NAME = {PRODUCTS: "urun_sablonu.xlsx", MACHINES: "makine_sablonu.xlsx"}
FILLED_NAME = "urunler_duzenle.xlsx"
PAIRS, ROWS, HEADER_ROW = 8, 1000, 3         # template: property pairs (at least), prepared rows, header row
NEW, UPDATE, SAME, NOTE, ERROR = "new", "update", "same", "note", "error"
MAX_ROWS = 20000
MAX_BYTES = 800 * 1024 * 1024                # the file is kept in memory between the check and saving

# header key (picklists.key of the header text) → field, the preferred header first
PRODUCT_HEADS = {"code": ("urunkodu", "ureticikodu", "parcakodu", "kod", "model"), "name": ("urunadi", "tanim", "ad", "adi"),
                 "ifs": ("ifskodu", "ifs", "ifskod"), "sku": ("stokkodu",), "brand": ("marka",), "category": ("kategori",),
                 "unit": ("birim",), "supplier": ("tedarikci",), "description": ("aciklama",),
                 "model": ("model",), "supplier_code": ("tedarikcikodu",)}
# picture columns: photo place → header keys
PHOTO_HEADS = {1: ("urungorseli", "urunresmi", "urunfotografi", "fotograf1", "fotograf", "resim"),
               2: ("urunetiketi", "urunetiketgorseli", "etiketfotografi", "fotograf2"),
               3: ("tedarikcietiketgorseli", "tedarikcietiketi", "fotograf3")}
PHOTO_DIR_NAME = "Resimler"
PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
PHOTO_SUFFIX = {"": 1, "_1": 1, "_urun": 1, "_2": 2, "_etiket": 2, "_3": 3, "_tedarikci": 3}       # KOD_etiket.jpg
MACHINE_HEADS = {"name": ("makineadi", "makine", "ad"), "line": ("hatbolum", "hat", "bolum"), "station": ("istasyon",),
                 "maker": ("uretici",), "model": ("model",), "serial": ("serino", "serinumarasi"), "note": ("not",)}
# information columns of the definition list (filled by formulas): nothing to report when they are not used
INFO_HEADS = {"no", "sira", "durum", "eksikhatalibilgi", "markanotu", "ozelliklerinkategorisi", "aciknotsayisi",
              "fotograf", "engel", "dolu", "alan"}


class ExcelSetupError(DomainError):
    pass


class _RowError(Exception):
    pass


# ================================================================ reading
def _text(v) -> str:
    """A cell as text; a date means Excel changed what was typed (e.g. "1-2"), an error cell has no value."""
    if v is None:
        return ""
    if isinstance(v, (datetime, date, time)):
        raise _RowError("Excel bir değeri tarihe çevirmiş; hücreyi Metin biçimine alıp yeniden yazın")
    if isinstance(v, bool):
        raise _RowError("DOĞRU / YANLIŞ değeri kullanılamaz; metin yazın")
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else f"{v:.10g}".replace(".", ",")
    t = picklists.tidy(str(v))
    if re.fullmatch(r"#(N/A|REF!|VALUE!|NAME\?|DIV/0!|NUM!|NULL!|YOK|BAŞV!|DEĞER!|AD\?|SAYI/0!|SAYI!|BOŞ!)", t):
        raise _RowError(f"Hücrede Excel hatası var: {t}")
    return t


def _number(v, label: str):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        n = float(v)
    else:
        t = _text(v)
        if re.fullmatch(r"[+-]?\d{1,3}(\.\d{3})+", t):
            raise _RowError(f"{label}: {t} belirsiz; ondalık için virgül kullanın, binlik noktası yazmayın")
        if not re.fullmatch(r"[+-]?\d+([.,]\d+)?", t):
            raise _RowError(f"{label}: sayı olmalı ({t})")
        n = float(t.replace(",", "."))
    return int(n) if n.is_integer() else n


def _head(v) -> str:
    return picklists.key(str(v)) if v is not None else ""


def _same_text(v: str) -> str:
    """For comparing names: letter case and spaces do not matter, punctuation does ("6-10" is not "610")."""
    return " ".join(v.split()).replace("I", "ı").replace("İ", "i").lower()


def _columns(heads: list[str], wanted: dict) -> dict[str, int]:
    return {f: next(heads.index(n) for n in names if n in heads) for f, names in wanted.items()
            if any(n in heads for n in names)}


def read_file(path: str | Path) -> bytes:
    try:
        if Path(path).stat().st_size > MAX_BYTES:
            raise ExcelSetupError("Dosya çok büyük (en çok 800 MB). Excel'de resimleri sıkıştırıp yeniden kaydedin.")
        return Path(path).read_bytes()
    except OSError:
        raise ExcelSetupError("Dosya okunamadı. Excel'de açıksa kapatıp yeniden deneyin.") from None


def _open(source):
    """Opens the workbook from memory, so the user's file is never locked."""
    importer._xl()
    from zipfile import BadZipFile
    data = source if isinstance(source, bytes) else read_file(source)
    try:
        return importer.load_workbook(BytesIO(data), data_only=True, read_only=True)
    except (BadZipFile, KeyError, ValueError, OSError):
        raise ExcelSetupError("Dosya açılamadı. Geçerli bir .xlsx dosyası seçin.") from None


class PhotoFolder:
    """Picture files beside the workbook. A file belongs to the row whose picture column names it, otherwise to the
    product whose code is its name: KOD.jpg, KOD_etiket.jpg, KOD_tedarikci.jpg (or KOD_1 / _2 / _3). Characters that a
    file name cannot have are written as "-". Nothing is guessed: a name that fits two products is not used."""

    def __init__(self, path: Path):
        try:
            files = sorted(f for f in path.iterdir() if f.is_file() and f.suffix.lower() in PHOTO_TYPES)
        except OSError:
            raise ExcelSetupError(f"{PHOTO_DIR_NAME} klasörü okunamadı") from None
        self.by_name: dict[str, list[Path]] = {}
        for f in files:
            for name in (f.name, f.stem):
                self.by_name.setdefault(self.key(name), []).append(f)
        self.files, self.claimed = files, set()

    @staticmethod
    def key(text: str) -> str:
        t = unicodedata.normalize("NFC", text.strip()).replace("İ", "i").replace("ı", "i").casefold()
        return re.sub(r'[\\/:*?"<>|]', "-", re.sub(r"\s+", " ", t)).rstrip(". ")

    def named(self, text: str) -> list[Path]:
        hits = self.by_name.get(self.key(text), [])
        self.claimed.update(hits)
        return hits

    def by_code(self, rows: dict[int, set[str]]) -> dict[int, dict[int, list[Path]]]:
        """row → {photo place: files}; rows: row → its codes. A file that fits two rows is under place 0."""
        wants: dict[Path, set[tuple[int, int]]] = {}
        for n, codes in rows.items():
            for code in codes:
                for suffix, slot in PHOTO_SUFFIX.items():
                    for f in self.by_name.get(self.key(code + suffix), ()):
                        wants.setdefault(f, set()).add((n, slot))
        out: dict[int, dict[int, list[Path]]] = {}
        for f, places in wants.items():
            self.claimed.add(f)
            for n, slot in places:
                out.setdefault(n, {}).setdefault(slot if len(places) == 1 else 0, []).append(f)
        return out

    def unused(self) -> list[str]:
        return [f.name for f in self.files if f not in self.claimed]


def _data_sheet(wb, kind: str):
    return wb[SHEET[kind]] if SHEET[kind] in wb.sheetnames else wb.worksheets[0]


def _table(wb, kind: str):
    """(raw header cells, header keys, [(row number, cells)]) of the data sheet."""
    ws = _data_sheet(wb, kind)
    wanted, need = ((PRODUCT_HEADS, ("code", "name")) if kind == PRODUCTS else (MACHINE_HEADS, ("name",)))
    raw = heads = None
    out = []
    for i, cells in enumerate(ws.iter_rows(values_only=True), 1):
        if heads is None:
            keys = [_head(c) for c in cells]
            cols = _columns(keys, wanted)
            if all(f in cols for f in need) and (kind == PRODUCTS or "makineadi" in keys or "makine" in keys):
                raw, heads = list(cells), keys
            elif i >= 30:
                break
        elif any(c not in (None, "") for c in cells):
            out.append((i, cells))
            if len(out) > MAX_ROWS:
                raise ExcelSetupError(f"Dosyada çok fazla satır var (en çok {MAX_ROWS})")
    if heads is None:
        raise ExcelSetupError("Başlık satırı bulunamadı: 'Ürün kodu' ve 'Ürün adı' sütunları gerekli. Ürün şablonunu kullanın."
                              if kind == PRODUCTS else
                              "Başlık satırı bulunamadı: 'Makine adı' sütunu gerekli. Makine şablonunu kullanın.")
    return raw, heads, out


def _file_categories(wb) -> dict[str, tuple[str, list[dict]]]:
    """Categories of the workbook's own sheet: key → (name, fields in order)."""
    if CATEGORY_SHEET not in wb.sheetnames:
        return {}
    cols, out = None, {}
    for cells in wb[CATEGORY_SHEET].iter_rows(values_only=True):
        if cols is None:
            found = _columns([_head(c) for c in cells], {"category": ("uygulamakategorisi", "kategori"),
                                                         "label": ("ozellik",), "type": ("tur",), "unit": ("birim",)})
            cols = found if {"category", "label"} <= set(found) else None
            continue
        rec = {f: picklists.tidy(str(cells[i])) if i < len(cells) and cells[i] is not None else "" for f, i in cols.items()}
        if not rec["category"]:
            continue
        fields = out.setdefault(picklists.key(rec["category"]), (rec["category"], []))[1]
        if rec["label"] and catalog.slug(rec["label"]) not in {f["key"] for f in fields}:
            fields.append({"key": catalog.slug(rec["label"]), "label": rec["label"], "unit": rec.get("unit", ""),
                           "type": "number" if picklists.key(rec.get("type", "")) in ("sayi", "number") else "text"})
    return out


def _check_len(model, values: dict):
    for col, (v, label) in values.items():
        limit = getattr(model.__table__.c[col].type, "length", None)
        if limit and len(v) > limit:
            raise _RowError(f"{label} çok uzun (en çok {limit} karakter)")


class _Lists:
    """Shared lists during the check: the stored spelling without writing anything."""

    def __init__(self, s: Session):
        self.s, self.cache = s, {}

    def get(self, kind: str, text: str) -> str:
        if not text:
            return ""
        if kind not in self.cache:
            self.cache[kind] = {}
            for v in picklists.values(self.s, kind, with_inactive=True):
                self.cache[kind].setdefault(picklists.key(v), v)
        k = picklists.key(text)
        if not k:
            raise _RowError(f"'{text}' kullanılamaz; Latin harfi veya rakam içermeli")
        hit = self.cache[kind].get(k)
        if hit is None:
            if kind == picklists.BRAND:
                matches = picklists.similar_brand(text, self.cache[kind].values())
                if matches:
                    raise _RowError(f"Benzer marka var: {', '.join(matches)}. Excel'de mevcut markayı seçin.")
            self.cache[kind][k] = hit = text
        elif re.findall(r"\d+", hit) != re.findall(r"\d+", text):
            # the lists ignore punctuation: "1.5" and "15" would silently become the same value
            raise _RowError(f"'{text}' listedeki '{hit}' ile karışıyor (noktalama dışında aynı); yazımı düzeltin")
        return hit


# ================================================================ products
def _plan_products(s: Session, wb, source: bytes, folder: PhotoFolder | None = None, keep_codes: bool = False) -> dict:
    """keep_codes: a stock code that is not stored becomes the new product's code (first load into an empty product
    list: the printed labels must keep pointing to the same product)."""
    raw, heads, table = _table(wb, PRODUCTS)
    cols = _columns(heads, PRODUCT_HEADS)
    photo_cols = {i: slot for slot, names in PHOTO_HEADS.items() for i, k in enumerate(heads) if k in names}
    try:
        pictures = excel_pictures.cells(source, _data_sheet(wb, PRODUCTS).title)
    except ValueError as e:
        raise ExcelSetupError(f"{e}. Hiçbir şey aktarılmadı.") from None
    by_row: dict[int, list[tuple[int, str]]] = {}            # row → [(photo place or 0, picture part)]
    for (n, i), parts in sorted(pictures.items()):
        by_row.setdefault(n, []).extend((photo_cols.get(i, 0), part) for part in parts)
    if cols.get("model") == cols["code"]:
        cols.pop("model")
    pairs = []
    for i, k in enumerate(heads):
        m = re.fullmatch(r"ozellik(\d+)", k)
        if m and f"deger{m.group(1)}" in heads:
            pairs.append((int(m.group(1)), i, heads.index(f"deger{m.group(1)}")))
    used = set(cols.values()) | {x for p in pairs for x in p[1:]} | set(photo_cols)
    free = [i for i, k in enumerate(heads) if k and i not in used]
    file_cats = _file_categories(wb)
    db_cats = {picklists.key(c.name): c for c in s.scalars(select(Category))}
    products = list(s.scalars(select(Product)))
    by_code: dict[str, list[Product]] = {}
    for p in products:
        by_code.setdefault(catalog.norm_code(p.code), []).append(p)
    by_name: dict[str, list[Product]] = {}
    for p in products:
        by_name.setdefault(_same_text(p.name), []).append(p)
    moved = set(s.scalars(select(Movement.product_id).distinct()))
    units = {picklists.key(u): u for u in UNITS}
    lists = _Lists(s)

    def ifs_of(cells) -> str:
        try:
            return catalog.norm_code(_text(cells[cols["ifs"]])) if "ifs" in cols and cols["ifs"] < len(cells) else ""
        except _RowError:
            return ""

    def codes_of(cells) -> set[str]:
        out = set()
        for f in ("code", "sku"):
            try:
                out.add(_text(cells[cols[f]]) if f in cols and cols[f] < len(cells) else "")
            except _RowError:
                pass
        return out - {""}

    named: dict[int, dict[int, list[Path]]] = {}             # row → place → files named in the picture column
    missing: dict[int, list[str]] = {}
    for n, cells in table:
        for i, slot in photo_cols.items():
            text = str(cells[i]).strip() if i < len(cells) and cells[i] is not None else ""
            if not text or text.startswith("#") or (n, i) in pictures:        # "#VALUE!": a picture placed in the cell
                continue
            hits = folder.named(text) if folder is not None else []
            if hits:
                named.setdefault(n, {}).setdefault(slot, []).extend(hits)
            elif folder is not None or Path(text).suffix.lower() in PHOTO_TYPES:
                missing.setdefault(n, []).append(text)
    taken = set(folder.claimed) if folder is not None else set()
    from_code = folder.by_code({n: codes_of(cells) for n, cells in table}) if folder is not None else {}

    def folder_photos(n: int, photos: dict) -> list[str]:
        """Adds the row's files to `photos` (a picture in the cell comes first); returns what could not be used."""
        notes = [f"Resim dosyası bulunamadı: {x}" for x in missing.get(n, ())]
        for slot in (0, *PHOTO_HEADS):
            files = named.get(n, {}).get(slot) or [f for f in from_code.get(n, {}).get(slot, []) if f not in taken]
            names = ", ".join(sorted(f.name for f in files))
            if files and slot == 0:
                notes.append(f"Resim alınmadı, birden çok ürüne uyuyor: {names}")
            elif len(files) > 1:
                notes.append(f"Resim alınmadı, aynı yer için birden çok dosya var: {names}")
            elif files and slot in photos:
                notes.append(f"Resim hem hücrede hem klasörde; hücredeki alındı: {names}")
            elif files:
                photos[slot] = files[0]
        return notes

    ifs_rows: dict[str, list[int]] = {}
    for n, cells in table:
        if ifs_of(cells):
            ifs_rows.setdefault(ifs_of(cells), []).append(n)
    seen, finals, rows, used_free = {}, {}, [], set()

    def fields_of(name: str) -> tuple[str, list[dict], list[dict]]:
        """(category name, all fields, the file's field order) — the application's definition first."""
        k = picklists.key(name)
        db, (file_name, file_fields) = db_cats.get(k), file_cats.get(k, ("", []))
        if db is None and not file_name:
            raise _RowError(f"'{name}' kategorisi yok; Kategoriler sayfasına ekleyin")
        fields = list(db.fields) if db is not None else []
        have = {f["key"] for f in fields}
        return (db.name if db is not None else file_name, fields + [f for f in file_fields if f["key"] not in have],
                file_fields or fields)

    def read(n: int, cells) -> dict | None:
        def cell(i):
            return cells[i] if i is not None and i < len(cells) else None
        rec = {f: _text(cell(i)) for f, i in cols.items()}
        values = [(no, cell(a), cell(b)) for no, a, b in pairs if cell(b) not in (None, "")]
        if not rec["code"] and not rec.get("sku"):
            if not any(v for f, v in rec.items() if f != "unit") and not values and n not in by_row:
                return None                                  # a prepared but empty row
            if not rec["name"]:
                raise _RowError("Ürün adı boş")
        brand = lists.get(picklists.BRAND, rec.get("brand", ""))
        if rec["code"]:
            same = by_code.get(catalog.norm_code(rec["code"]), [])
        else:                                                # no code: only a product that has no model either
            same = [p for p in by_name.get(_same_text(rec["name"]), ()) if not catalog.model_of(p) and p.category is not None
                    and picklists.key(p.category.name) == picklists.key(rec.get("category", ""))]
        if brand:
            hits = ([p for p in same if picklists.key(p.brand) == picklists.key(brand)]
                    or [p for p in same if not p.brand])     # the brand is being completed
        else:
            hits = same
        if rec.get("sku"):
            owner = catalog.by_code(s, rec["sku"])
            kept = catalog.norm_code(rec["sku"])
            if owner is None and keep_codes:
                if not catalog.SKU_RE.match(kept):
                    raise _RowError(f"'{kept}' geçerli bir stok kodu değil (ör. KNV-0001)")
            elif owner is None:
                raise _RowError(f"Stok kodu bulunamadı: {rec['sku']}. Yeni ürünlerde boş bırakın, kodu sistem verir")
            if owner is not None and rec["code"] and any(p is not owner and picklists.key(p.brand) == picklists.key(brand or owner.brand)
                                   for p in same):
                raise _RowError(f"Stok kodu ile ürün kodu farklı ürünleri gösteriyor: {owner.sku}")
            hits = [owner] if owner is not None else []
        if len(hits) > 1:
            raise _RowError("Bu kodda birden çok ürün var; markayı yazın" if rec["code"] else
                            "Aynı adda birden çok ürün var; stok kodunu yazın")
        old = hits[0] if hits else None
        ifs, note = catalog.norm_code(rec.get("ifs", "")), ""
        if ifs and (old is None or ifs != old.ifs):
            if not catalog.is_ifs(ifs) or (re.fullmatch(r"\d-\d\d-\d\d-\d{5}-\d+", ifs) and len(ifs.split("-")[-1]) != 5):
                note = f"IFS kodu alınmadı, hatalı: {ifs}"
            elif len(ifs_rows.get(ifs, ())) > 1:
                note = f"IFS kodu alınmadı, birden çok satırda: {', '.join(map(str, ifs_rows[ifs]))}"
            elif any(p is not old and ifs in (p.ifs, p.ifs_request) for p in products):
                note = "IFS kodu alınmadı, başka üründe kullanılıyor"
            elif old is not None and old.ifs and authz.allowed("ifs"):
                note = "IFS kodu alınmadı, üründe başka bir kod kayıtlı. Ürün kartından düzeltin"
        if note:
            ifs = ""
        new_sku = catalog.norm_code(rec.get("sku", "")) if old is None else ""
        if new_sku and ("sku", new_sku) in seen:
            raise _RowError(f"Aynı stok kodu {seen['sku', new_sku]}. satırda da var")
        ident = (("id", old.id) if old is not None else ("sku", new_sku) if new_sku else (picklists.key(brand), catalog.norm_code(rec["code"])) if rec["code"]
                 else ("name", _same_text(rec["name"]), picklists.key(rec.get("category", "")), picklists.key(brand)))
        if ident in seen:
            raise _RowError(f"Aynı ürün {seen[ident]}. satırda da var")
        seen[ident] = n
        if old is None and not rec["name"]:
            raise _RowError("Ürün adı boş")
        cat_text = rec.get("category", "") or (old.category.name if old is not None and old.category else "")
        if not cat_text:
            raise _RowError("Kategori boş")
        cat, fields, order = fields_of(cat_text)
        problems: list[str] = []                             # from here on everything wrong in the row is collected
        unit = rec.get("unit", "")
        if unit and picklists.key(unit) not in units:
            problems.append(f"Birim listede yok: {unit} ({', '.join(UNITS)})")
        elif unit:
            unit = units[picklists.key(unit)]
            if old is not None and unit != old.unit and old.id in moved:
                problems.append(f"Hareketi olan ürünün birimi değişemez: kayıtlı {old.unit}, dosyada {unit}")
        # technical properties: the pair's name, or the category's n-th property if Excel did not store the formula result
        names: dict[str, dict] = {}
        for f in fields:
            names[picklists.key(f["label"])] = f
            names[picklists.key(f"{f['label']} ({f.get('unit', '')})")] = f
        specs = {}

        def put(title: str, value):
            f = names.get(picklists.key(title))
            if f is None:
                raise _RowError(f"'{title}' özelliği '{cat}' kategorisinde yok; Kategoriler sayfasına ekleyin")
            in_file = next((x for x in order if x["key"] == f["key"]), f)
            if in_file.get("unit", "") and f.get("unit", "") and in_file["unit"] != f["unit"]:
                raise _RowError(f"{f['label']}: birim farklı, kayıtlı {f['unit']}, dosyada {in_file['unit']}")
            if f["key"] in specs:
                raise _RowError(f"'{f['label']}' özelliği iki kez yazılmış")
            if f["type"] == "number":
                specs[f["key"]] = _number(value, f["label"])
            else:
                v = _text(value)
                m = re.fullmatch(r"([+-]?\d+(?:[.,]\d+)?)\s*(\S+)", v)       # "24v" → "24 V", as picklists.canonical_specs
                specs[f["key"]] = (f"{m.group(1)} {picklists.UNITS[m.group(2).lower()]}"
                                   if m and m.group(2).lower() in picklists.UNITS
                                   else lists.get(picklists.spec_kind(f["key"]), v))

        def put_pair(no: int, title, value):
            title = _text(title) or (order[no - 1]["label"] if no <= len(order) else "")
            if not title:
                raise _RowError(f"Değer {no} dolu, ama özelliğin adı yok")
            put(title, value)

        jobs = [(put_pair, v) for v in values]
        for i in free:
            if cell(i) not in (None, "") and heads[i] in names:
                used_free.add(i)
                jobs.append((put, (str(raw[i]), cell(i))))
        for fn, args in jobs:
            try:
                fn(*args)
            except _RowError as e:
                problems.append(str(e))
        description = rec.get("description", "")
        if not description and old is None:                  # identity texts that have no field of their own
            description = " · ".join(f"{lb}: {rec[k]}" for k, lb in (("model", "Model"), ("supplier_code", "Tedarikçi kodu"))
                                     if rec.get(k) and rec[k] != rec["code"])
        supplier = lists.get(picklists.SUPPLIER, rec.get("supplier", ""))
        try:
            _check_len(Product, {"brand": (brand, "Marka"), "code": (rec["code"], "Ürün kodu"),
                                 "name": (rec["name"], "Ürün adı"), "ifs": (ifs, "IFS kodu")})
        except _RowError as e:
            problems.append(str(e))
        if problems:
            raise _RowError(" · ".join(problems))
        base = catalog.product_dict(old) if old is not None else {
            "brand": "", "code": rec["code"], "raw_name": "", "unit": "adet", "description": "", "specs": {}, "price": None,
            "supplier": ""}
        may_change = old is not None and (rec.get("sku") or not base["model"])
        data = {"brand": brand or base["brand"], "code": rec["code"] if may_change and rec["code"] else base["code"],
                "name": rec["name"] or base["raw_name"],
                "unit": unit or base["unit"], "description": description or base["description"],
                "supplier": supplier or base["supplier"], "price": base["price"], "specs": {**base["specs"], **specs},
                **({"ifs": ifs} if ifs else {}), **({"sku": new_sku} if new_sku else {})}
        if data["code"]:
            final = (picklists.key(data["brand"]), catalog.norm_code(data["code"]))
            if final in finals:
                raise _RowError(f"Aynı marka ve ürün kodu {finals[final]}. satırda da var")
            finals[final] = n
        if old is None and not rec["code"] and by_name.get(_same_text(rec["name"])):
            note = " · ".join(x for x in (note, "Aynı adda kayıtlı ürün var; bu satır yeni ürün olarak eklenir") if x)
        changes: list[list[str]] = []                        # [field, stored, new]
        if old is not None:
            for k, b, title in (("code", "code", "Ürün kodu"), ("name", "raw_name", "Ürün adı"), ("brand", "brand", "Marka"),
                                ("unit", "unit", "Birim"), ("supplier", "supplier", "Tedarikçi"),
                                ("description", "description", "Açıklama")):
                if data[k] != base[b]:
                    changes.append([title, base[b], data[k]])
            if old.category is None or old.category.name != cat:
                changes.append(["Kategori", old.category.name if old.category else "", cat])
            labels = {f["key"]: f["label"] for f in fields}
            for k, v in specs.items():
                was = str(base["specs"].get(k, ""))
                if was != str(v) and not (isinstance(v, str) and picklists.key(v) and picklists.key(was) == picklists.key(v)):
                    changes.append([labels[k], was, str(v)])
            if ifs not in ("", old.ifs, old.ifs_request):
                changes.append(["IFS kodu", "", ifs])        # a stored code is never shown here
        photos, extra = {}, 0
        for slot, part in by_row.get(n, ()):
            if not slot or slot in photos:
                extra += 1                                   # not under a picture column, or a second one in the cell
            else:
                photos[slot] = part
        found = folder_photos(n, photos)
        photos = {slot: part for slot, part in photos.items() if old is None or not maintenance.photo_path(old, slot)}
        if old is not None and photos:
            changes.append(["Resim", "", str(len(photos))])
        state = NEW if old is None else UPDATE if changes else SAME
        if extra:
            text = f"{extra} resim alınmadı: resim sütununda değil ya da hücrede birden çok resim var"
            found.insert(0, text)
        note = " · ".join(x for x in (note, *found) if x)
        return {"row": n, "title": f"{data['brand']} {data['code']}".strip() if rec["code"] or old is not None else data["name"],
                "state": state, "note": note, "photos": photos, "changes": changes,
                "id": old.id if old is not None else None, "data": data, "category": cat, "fields": fields}

    if table:                                                # rows with nothing but a picture
        have = {n for n, _ in table}
        table += [(n, ()) for n in by_row if n > table[0][0] and n not in have]
    for n, cells in table:
        try:
            r = read(n, cells)
        except _RowError as e:
            code = cells[cols["code"]] if cols["code"] < len(cells) else None
            r = {"row": n, "title": picklists.tidy(str(code or "")), "state": ERROR, "note": str(e)}
        if r is not None:
            rows.append(r)
    ignored = [picklists.tidy(str(raw[i])) for i in free
               if i not in used_free and heads[i] not in INFO_HEADS and not re.fullmatch(r"tur\d+", heads[i])]
    return {"rows": rows, "ignored": ignored, "categories": list(file_cats.values()),
            "unused_files": folder.unused() if folder is not None else []}


def _picture(pics: excel_pictures.Pictures, part: str | Path) -> bytes:
    """A picture of the workbook (str) or a file of the folder (Path)."""
    if isinstance(part, str):
        return pics.read(part)
    try:
        if part.stat().st_size > excel_pictures.MAX_PICTURE:
            raise ValueError("resim çok büyük")
        return part.read_bytes()
    except OSError as e:                                     # removed or locked since the check
        raise ValueError("resim dosyası okunamadı") from e


def stage_photos(source: bytes, jobs: list[tuple[int, int, str | Path]], progress=None) -> dict[tuple[int, int], str | None]:
    """Writes the pictures into the photo folder before the database work (hundreds of pictures take a while and the
    database must not stay locked): (row, place) → file name, None if the picture cannot be read. apply() links them;
    discard_photos() removes them when it does not. progress(done, total) → False cancels."""
    out: dict[tuple[int, int], str | None] = {}
    if not jobs:
        return out
    try:
        with excel_pictures.Pictures(source) as pics:
            for k, (n, slot, part) in enumerate(jobs, 1):
                try:
                    out[n, slot] = maintenance._store_photo(BytesIO(_picture(pics, part)), f"product_x{n}_{slot}",
                                                            maintenance.PHOTO_SIZE[slot])
                except (maintenance.MaintenanceError, ValueError, KeyError, zlib.error, BadZipFile):
                    out[n, slot] = None                      # a full disk (OSError) stops everything instead
                if progress is not None and progress(k, len(jobs)) is False:
                    raise ExcelSetupError("Aktarım iptal edildi, hiçbir kayıt değişmedi")
    except BaseException:
        discard_photos(out)
        raise
    return out


def discard_photos(staged: dict):
    for name in staged.values():
        if name:
            (maintenance.PHOTO_DIR / name).unlink(missing_ok=True)


def _save_products(s: Session, rows: list[dict], actor: str, staged: dict,
                   extra_categories: list[tuple[str, list[dict]]] = ()):
    cats = {c.name: c for c in s.scalars(select(Category))}
    cats_by_key = {picklists.key(name): c for name, c in cats.items()}
    for cat_name, cat_fields in extra_categories:
        k = picklists.key(cat_name)
        c = cats.get(cat_name) or cats_by_key.get(k)
        if c is None:
            c = catalog.save_category(s, None, cat_name, cat_fields)
            cats[c.name] = cats_by_key[k] = c
        elif cat_fields:
            have = {f["key"] for f in c.fields}
            add = [f for f in cat_fields if f["key"] not in have]
            if add:
                c.fields = c.fields + add
    for r in sorted(rows, key=lambda r: not r["data"].get("sku")):      # given codes first: the next free number is after them
        c = cats.get(r["category"]) or cats_by_key.get(picklists.key(r["category"]))
        if c is None:
            c = catalog.save_category(s, None, r["category"], r["fields"])
            cats[c.name] = cats_by_key[picklists.key(c.name)] = c
        elif [f["key"] for f in c.fields] != [f["key"] for f in r["fields"]]:
            have = {f["key"] for f in c.fields}
            c.fields = c.fields + [f for f in r["fields"] if f["key"] not in have]
        try:
            p = catalog.save_product(s, r["id"], {**r["data"], "category_id": c.id, "ifs_wait": True}, actor=actor)
            r["id"] = p.id
            for slot in r["photos"]:
                if staged.get((r["row"], slot)):
                    setattr(p, maintenance.PHOTO_FIELDS[slot], staged[r["row"], slot])
        except DomainError as e:
            raise ExcelSetupError(f"{r['row']}. satır kaydedilemedi: {e}. Hiçbir satır kaydedilmedi.") from e


# ================================================================ machines
def _plan_machines(s: Session, wb) -> dict:
    raw, heads, table = _table(wb, MACHINES)
    cols = _columns(heads, MACHINE_HEADS)
    props = {}
    for p in picklists.values(s, picklists.PLATE_PROP):
        props[picklists.key(p)] = p
        if nameplate.unit_of(p) not in (None, "", nameplate.ID):
            props[picklists.key(f"{p} ({nameplate.unit_of(p)})")] = p
    plate_cols = {i: props[k] for i, k in enumerate(heads) if k in props and i not in cols.values()}
    ignored = [picklists.tidy(str(raw[i])) for i, k in enumerate(heads)
               if k and i not in cols.values() and i not in plate_cols]
    machines = {m.name.casefold(): m for m in s.scalars(select(Machine))}
    lines = {}
    for x in maintenance.line_names(s):
        lines.setdefault(picklists.key(x), x)
    lists, seen, rows = _Lists(s), {}, []

    def read(n: int, cells) -> dict | None:
        def cell(i):
            return cells[i] if i < len(cells) else None
        rec = {f: _text(cell(i)) for f, i in cols.items()}
        values = {p: cell(i) for i, p in plate_cols.items() if cell(i) not in (None, "")}
        if not rec["name"]:
            if not any(rec.values()) and not values:
                return None
            raise _RowError("Makine adı boş")
        k = rec["name"].casefold()
        if k in seen:
            raise _RowError(f"Aynı makine {seen[k]}. satırda da var")
        seen[k] = n
        old = machines.get(k)
        line = rec.get("line", "")
        if line:
            line = lines.setdefault(picklists.key(line), line)       # "hat 1" = "Hat 1": reports are not split
        plate = {}
        for p, v in values.items():
            unit = nameplate.unit_of(p)
            if unit is None:
                plate[p] = lists.get(nameplate.kind(p), _text(v))
            elif unit == nameplate.ID:
                plate[p] = _text(v)
            else:
                number = v if isinstance(v, (int, float)) else re.sub(rf"\s*{re.escape(unit)}$", "", _text(v)) if unit else v
                plate[p] = nameplate.fmt_number(float(_number(number, p)), unit)
        info = {f: rec.get(f, "") or (getattr(old, f) if old is not None else "") for f in maintenance.MACHINE_INFO}
        data = {"name": old.name if old is not None else rec["name"], "line": line or (old.line if old is not None else ""),
                "note": rec.get("note", "") or (old.note if old is not None else ""),
                "active": old.active if old is not None else True, **info}
        _check_len(Machine, {"name": (data["name"], "Makine adı"), "line": (data["line"], "Hat / bölüm"),
                             "station": (info["station"], "İstasyon"), "maker": (info["maker"], "Üretici"),
                             "model": (info["model"], "Model"), "serial": (info["serial"], "Seri no")})
        merged = {**(old.plate if old is not None else {}), **plate}
        same = old is not None and merged == old.plate and all(getattr(old, f) == v for f, v in data.items())
        return {"row": n, "title": data["name"], "state": NEW if old is None else SAME if same else UPDATE, "note": "",
                "id": old.id if old is not None else None, "data": {**data, "plate": merged}}

    for n, cells in table:
        try:
            r = read(n, cells)
        except _RowError as e:
            name = cells[cols["name"]] if cols["name"] < len(cells) else None
            r = {"row": n, "title": picklists.tidy(str(name or "")), "state": ERROR, "note": str(e)}
        if r is not None:
            rows.append(r)
    return {"rows": rows, "ignored": ignored}


def _save_machines(s: Session, rows: list[dict], actor: str):
    for r in rows:
        try:
            maintenance.save_machine(s, r["id"], user=actor, **r["data"])
        except DomainError as e:
            raise ExcelSetupError(f"{r['row']}. satır kaydedilemedi: {e}. Hiçbir satır kaydedilmedi.") from e


# ================================================================ check and save
def _plan(s: Session, kind: str, source, folder: Path | None = None) -> dict:
    if kind not in SHEET:
        raise ExcelSetupError("Geçersiz istek")
    source = source if isinstance(source, bytes) else read_file(source)
    wb = _open(source)
    try:
        return (_plan_products(s, wb, source, PhotoFolder(folder) if folder else None) if kind == PRODUCTS
                else _plan_machines(s, wb))
    finally:
        wb.close()


def _report(s: Session, kind: str, plan: dict) -> dict:
    rows = plan["rows"]
    out = {st: sum(r["state"] == st for r in rows) for st in (NEW, UPDATE, SAME, ERROR)}
    out[NOTE] = sum(bool(r["note"]) and r["state"] != ERROR for r in rows)
    out.update(kind=kind, total=len(rows), ignored=plan["ignored"], new_names=[],
               issues=[{"row": r["row"], "title": r["title"], "state": r["state"], "note": r["note"]}
                       for r in rows if r["note"]],
               changes=[{"row": r["row"], "title": r["title"], "fields": r["changes"]} for r in rows
                        if r["state"] == UPDATE and r.get("changes")])
    if kind == PRODUCTS:
        ok = [r for r in rows if r["state"] in (NEW, UPDATE)]
        out["photos"] = sum(len(r["photos"]) for r in ok)
        out["unused_files"] = plan["unused_files"]
        brands = {picklists.key(b) for b in picklists.values(s, picklists.BRAND, with_inactive=True)}
        cats = set(s.scalars(select(Category.name)))
        out["new_names"] = [["Yeni kategoriler", sorted({r["category"] for r in ok} - cats)],
                            ["Yeni markalar", sorted({r["data"]["brand"] for r in ok if r["data"]["brand"]
                                                      and picklists.key(r["data"]["brand"]) not in brands})]]
    return out


@authz.needs("catalog", ExcelSetupError)
def check(s: Session, kind: str, source, folder: Path | None = None) -> dict:
    """What the file would do; nothing is written. source: file path or the file's bytes; folder: picture files."""
    return _report(s, kind, _plan(s, kind, source, folder))


def _photo_jobs(plan: dict) -> list[tuple[int, int, str | Path]]:
    return [(r["row"], slot, part) for r in plan["rows"] if r["state"] in (NEW, UPDATE)
            for slot, part in r.get("photos", {}).items()]


@authz.needs("catalog", ExcelSetupError)
def photo_jobs(s: Session, kind: str, source, folder: Path | None = None) -> list[tuple[int, int, str | Path]]:
    """The pictures this file would add: (row, photo place, part or file) for stage_photos."""
    return _photo_jobs(_plan(s, kind, source, folder))


@authz.needs("catalog", ExcelSetupError)
def apply(s: Session, kind: str, source, actor: str, staged: dict | None = None, folder: Path | None = None) -> dict:
    """Checks again on the current data and saves the correct rows in one transaction (all of them or none).
    staged: the pictures already written by stage_photos (the caller removes them if this or the commit fails);
    without it they are written here."""
    from . import auth
    source = source if isinstance(source, bytes) else read_file(source)
    plan = _plan(s, kind, source, folder)
    out = _report(s, kind, plan)
    rows = [r for r in plan["rows"] if r["state"] in (NEW, UPDATE)]
    wanted = {(n, slot) for n, slot, _ in _photo_jobs(plan)}
    own = staged is None
    if own:
        staged = stage_photos(source, _photo_jobs(plan))
    try:
        if kind == PRODUCTS:
            _save_products(s, rows, actor, staged)
            out["photos_saved"] = sum(bool(staged.get(k)) for k in wanted)
            out["photo_errors"] = sorted({n for n, slot in wanted if not staged.get((n, slot))})
        else:
            _save_machines(s, rows, actor)
        out["saved"] = len(rows)
        pics = f", {out['photos_saved']} resim" if out.get("photos_saved") else ""
        auth.audit(s, actor, "IMPORT", f"Excel {'ürün' if kind == PRODUCTS else 'makine'}: {len(rows)} kayıt{pics}")
    except BaseException:
        if own:
            discard_photos(staged)
        raise
    discard_photos({k: v for k, v in staged.items() if k not in wanted})      # no longer needed since the check
    return out


def backup_before(engine) -> Path:
    """A backup right before an import (the last five are kept)."""
    from .. import paths
    from ..db import _kept_backup
    return _kept_backup(engine, paths.PRE_IMPORT)


# ================================================================ templates
def _sheet(wb, title: str, note: str, heads: list[tuple[str, int, bool]]):
    """A sheet with a note, the header row and text cells; heads: (title, width, required)."""
    from openpyxl.styles import PatternFill
    from openpyxl.utils import get_column_letter as col
    ws = wb.create_sheet(title)
    ws["A1"] = note
    ws["A1"].font = importer.Font(name="Arial", size=11, bold=True, color="1E3A8A")
    for i, (head, width, required) in enumerate(heads, 1):
        c = ws.cell(HEADER_ROW, i, head)
        c.font = importer.Font(name="Arial", bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="B45309") if required else importer._HEAD
        c.alignment = importer.Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[col(i)].width = width
    ws.row_dimensions[HEADER_ROW].height = 32
    return ws


def _fill_sheet(ws, n_cols: int, rows: list[list], blank: int = 0):
    for r in range(len(rows) + blank):
        for i in range(n_cols):
            c = ws.cell(HEADER_ROW + 1 + r, i + 1, rows[r][i] if r < len(rows) and i < len(rows[r]) and rows[r][i] != "" else None)
            if isinstance(c.value, str) and c.value.startswith("="):
                c.data_type = "s"                            # a name, not a formula
            c.font, c.number_format = importer.Font(name="Arial", size=10), "@"    # text: Excel must not turn "1-2" into a date
            c.border = importer.Border(bottom=importer._thin)


def _choices(wb, columns: list[tuple[str, list[str]]]) -> dict[str, str]:
    """The sheet behind the drop-down lists; returns list name → cell range."""
    from openpyxl.utils import get_column_letter as col
    ws = wb.create_sheet("Listeler")
    out = {}
    for i, (name, values) in enumerate(columns, 1):
        ws.cell(1, i, name).font = importer.Font(name="Arial", bold=True)
        for r, v in enumerate(values, 2):
            ws.cell(r, i, v).data_type = "s"
        ws.column_dimensions[col(i)].width = 26
        out[name] = f"Listeler!${col(i)}$2:${col(i)}${max(2, len(values) + 1)}"
    return out


def _dropdown(ws, column: int, source: str, rows: int, strict: bool = False):
    from openpyxl.utils import get_column_letter as col
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type="list", formula1=source, allow_blank=True)
    dv.showErrorMessage = strict
    dv.errorTitle, dv.error = "Listeden seçin", "Bu değer listede yok."
    ws.add_data_validation(dv)
    dv.add(f"{col(column)}{HEADER_ROW + 1}:{col(column)}{HEADER_ROW + rows}")


def _product_rows(s: Session, n_pairs: int, extra: dict[int, list], n_extra: int) -> list[list]:
    """The active products in the template's columns. With the IFS codes (approved or waiting); no price.
    extra: product id → cells after the stock code."""
    fields = {c["id"]: c["fields"] for c in catalog.list_categories(s)}
    ifs = {p.id: p.ifs or p.ifs_request for p in s.scalars(select(Product))}
    out = []
    for p in catalog.list_products(s, "", active_only=True):
        pairs = []
        for f in fields.get(p["category_id"], []):
            pairs += [f["label"] + (f" ({f['unit']})" if f.get("unit") else ""), p["specs"].get(f["key"], "")]
        out.append([p["model"], p["raw_name"], ifs.get(p["id"], ""), p["brand"], p["category"], p["unit"], p["supplier"],
                    p["description"], p["sku"], *extra.get(p["id"], [""] * n_extra), *pairs[:2 * n_pairs]])
    return out


def _product_template(s: Session, wb, filled: bool = False, extra_heads: tuple = (), extra: dict | None = None, note: str = ""):
    """extra_heads / extra: more columns after the stock code (the first load: shelves and quantities), note: its text."""
    from openpyxl.utils import get_column_letter as col
    cats = catalog.list_categories(s)
    n_pairs = max([PAIRS] + [len(c["fields"]) for c in cats])
    base = [("Ürün kodu", 26, False), ("Ürün adı *", 34, True), ("IFS kodu", 24, False), ("Marka", 18, False),
            ("Kategori *", 22, True), ("Birim", 10, False), ("Tedarikçi", 18, False), ("Açıklama", 30, False),
            ("Stok kodu", 14, False), *extra_heads]
    heads = base + [x for n in range(1, n_pairs + 1) for x in ((f"Özellik {n}", 20, False), (f"Değer {n}", 16, False))]
    heads += [("Ürün görseli", 18, False), ("Ürün etiketi", 18, False), ("Tedarikçi etiket görseli", 22, False)]
    ws = _sheet(wb, SHEET[PRODUCTS], note or "Her satır bir ürün. Turuncu başlıklar zorunlu. Kategoriyi seçince özellik adları gelir; "
                "yalnız Değer sütunlarını doldurun. Stok koduna dokunmayın, yeni üründe boş bırakın. "
                "Boş hücre mevcut bilgiyi silmez; stok değişmez. "
                "Resim: son üç sütuna ekleyin ya da bu dosyanın yanındaki Resimler klasörüne ürün koduyla koyun "
                "(KOD.jpg, KOD_etiket.jpg, KOD_tedarikci.jpg).", heads)
    rows = _product_rows(s, n_pairs, extra or {}, len(extra_heads)) if filled else []
    total = max(ROWS, len(rows) + 200)
    _fill_sheet(ws, len(heads), rows, total - len(rows))
    sample = _sheet(wb, "Örnek", "Yalnız örnektir; bu sayfa aktarılmaz.", heads)
    _fill_sheet(sample, len(heads), [
        ["ORNEK-KAYIS-01", "Örnek senkron kayış 600×25 mm", "1-02-03-00000-99901", "Örnek Marka", "Senkron kayış", "adet", "", "", "",
         *[""] * len(extra_heads), "Uzunluk (mm)", "600", "Genişlik (mm)", "25", "Profil", "S5M"],
        ["ORNEK-SENSOR-01", "Örnek fotoelektrik sensör", "1-02-03-00000-99902", "Örnek Marka", "Sensör", "adet", "", "", "",
         *[""] * len(extra_heads), "Algılama tipi", "Fotoelektrik", "Besleme gerilimi", "24 V"]])
    cs = _sheet(wb, CATEGORY_SHEET, "Kategoriler ve özellikleri: her satır bir özellik. Yeni kategori veya özelliği en alta yazın. "
                "Son iki sütuna dokunmayın.",
                [("Kategori", 26, True), ("Özellik", 26, True), ("Tür", 10, False), ("Birim", 10, False),
                 ("Anahtar", 30, False), ("Alan adı", 30, False)])
    lines = [[c["name"], f["label"], "Sayı" if f["type"] == "number" else "Metin", f.get("unit", "")]
             for c in cats for f in (c["fields"] or [{"label": "", "type": "text"}])]
    blank = 300
    _fill_sheet(cs, 4, lines, blank)
    first, last = HEADER_ROW + 1, HEADER_ROW + len(lines) + blank
    for r in range(first, last + 1):
        cs.cell(r, 5, f'=IF(A{r}="","",A{r}&"|"&COUNTIF(A${first}:A{r},A{r}))')
        cs.cell(r, 6, f'=IF(B{r}="","",B{r}&IF(D{r}="",""," ("&D{r}&")"))')
    where = _choices(wb, [("Kategori", [c["name"] for c in cats]), ("Marka", picklists.values(s, picklists.BRAND)),
                          ("Birim", list(UNITS)), ("Tedarikçi", picklists.values(s, picklists.SUPPLIER)),
                          ("Tür", ["Metin", "Sayı"])])
    for column, name, strict in ((4, "Marka", False), (5, "Kategori", False), (6, "Birim", True), (7, "Tedarikçi", False)):
        _dropdown(ws, column, where[name], total, strict)
    _dropdown(cs, 3, where["Tür"], len(lines) + blank, True)
    for n in range(1, n_pairs + 1):
        c = len(base) + 2 * n - 1
        for r in range(HEADER_ROW + 1 + len(rows), HEADER_ROW + total + 1):      # a stored product has the names as text
            cell = ws.cell(r, c, f'=IF($E{r}="","",IFERROR(INDEX({CATEGORY_SHEET}!$F${first}:$F${last},'
                                 f'MATCH($E{r}&"|{n}",{CATEGORY_SHEET}!$E${first}:$E${last},0)),""))')
            cell.number_format = "General"                   # a formula in a text cell turns into plain text when edited
            cell.font = importer.Font(name="Arial", size=10, color="64748B")
    ws.freeze_panes, cs.freeze_panes = f"{col(3)}{HEADER_ROW + 1}", f"A{HEADER_ROW + 1}"


def _machine_heads(s: Session) -> tuple[list[str], list[tuple[str, int, bool]]]:
    """(nameplate properties, the columns of the machine sheet)."""
    props = picklists.values(s, picklists.PLATE_PROP)

    def title(p):
        u = nameplate.unit_of(p)
        return f"{p} ({u})" if u not in (None, "", nameplate.ID) else p
    base = [("Makine adı *", 30, True), ("Hat / bölüm", 20, False), ("İstasyon", 18, False), ("Üretici", 18, False),
            ("Model", 20, False), ("Seri no", 20, False), ("Not", 30, False)]
    return props, base + [(title(p), 18, False) for p in props]


def machine_sheet(s: Session, wb):
    """The machine sheet with the stored machines (a part of the first load's workbook)."""
    props, heads = _machine_heads(s)
    ws = _sheet(wb, SHEET[MACHINES], "İsteğe bağlı. Her satır bir makine; yalnız makine adı zorunlu.", heads)
    rows = [[m["name"], m["line"], *(m[k] for k in ("station", "maker", "model", "serial")), m["note"],
             *((m["plate"] or {}).get(p, "") for p in props)] for m in maintenance.list_machines(s, active_only=True)]
    _fill_sheet(ws, len(heads), rows, 100)
    ws.freeze_panes = f"B{HEADER_ROW + 1}"


def _machine_template(s: Session, wb):
    props, heads = _machine_heads(s)
    n_base = len(heads) - len(props)
    ws = _sheet(wb, SHEET[MACHINES], "Her satır bir makine. Yalnız makine adı zorunlu. Nottan sonraki sütunlar makinenin "
                "plakasındaki bilgilerdir. Boş hücre mevcut bilgiyi silmez.", heads)
    _fill_sheet(ws, len(heads), [], ROWS)
    sample = _sheet(wb, "Örnek", "Yalnız örnektir; bu sayfa aktarılmaz.", heads)
    values = {"Gerilim (AC)": "400 V", "Frekans": "50 Hz", "Nominal güç": "15", "Üretim yılı": "2024"}
    _fill_sheet(sample, len(heads), [["Örnek pres", "Hat 1", "1. istasyon", "Örnek üretici", "OM-100", "SN-0001", ""]
                                     + [values.get(p, "") for p in props]])
    listed = [p for p in props if nameplate.unit_of(p) is None and picklists.values(s, nameplate.kind(p))]
    where = _choices(wb, [("Hat / bölüm", maintenance.line_names(s))]
                     + [(p, picklists.values(s, nameplate.kind(p))) for p in listed])
    if maintenance.line_names(s):
        _dropdown(ws, 2, where["Hat / bölüm"], ROWS)
    for p in listed:
        _dropdown(ws, n_base + 1 + props.index(p), where[p], ROWS)
    ws.freeze_panes = f"B{HEADER_ROW + 1}"


def save_report(res: dict, path: str) -> str:
    """The check result as an Excel list (problems, then changes), to correct the file by it."""
    importer._xl()
    names = {ERROR: "Hatalı"}
    rows = [[r["row"], names.get(r["state"], "Uyarı"), r["title"], r["note"]]
            for r in sorted(res["issues"], key=lambda r: (r["state"] != ERROR, r["row"]))]
    rows += [[r["row"], "Güncellenecek", r["title"], " · ".join(f"{f}: {a or '—'} → {b}" for f, a, b in r["fields"])]
             for r in res["changes"]]
    rows = [[("'" + v if isinstance(v, str) and v.startswith(("=", "+", "@")) else v) for v in r] for r in rows]
    importer._write(path, "Kontrol", ["Satır no", "Durum", "Kayıt", "Açıklama"], rows, [10, 16, 36, 100])
    return path


@authz.needs("catalog", ExcelSetupError)
def template(s: Session, kind: str, path: str, filled: bool = False) -> str:
    """Writes the Excel form with the application's current categories and lists; filled: also with the stored
    products, to be corrected in Excel and imported again (products only)."""
    if kind not in SHEET or (filled and kind != PRODUCTS):
        raise ExcelSetupError("Geçersiz istek")
    importer._xl()
    wb = importer.Workbook()
    wb.remove(wb.active)
    if kind == PRODUCTS:
        _product_template(s, wb, filled)
    else:
        _machine_template(s, wb)
    wb.active = 0
    wb.save(path)
    return path
