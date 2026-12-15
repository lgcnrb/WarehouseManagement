# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Label templates: built-in templates + the user's own designs (stored as JSON in the Setting table).

There are two kinds of template:
  sheet = "A4"   → A4 adhesive label sheet; cols × rows grid, margins and gaps in mm.
  sheet = "roll" → label printer (thermal, roll); one label per page, page size = label size.
"""
import base64
import binascii
import json
import math
from dataclasses import asdict, dataclass, field, replace
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageOps
from sqlalchemy.orm import Session

from ..db import get_setting, set_setting

FIELDS = {          # key → name in the UI
    "company": "Firma / depo adı",
    "sku": "IFS / stok kodu",
    "name": "Ürün adı",
    "batch": "Parti",
    "qty": "Miktar",
    "maker": "Marka + üretici kodu",
    "expiry": "Son kullanma (SKT)",
    "date": "Basım tarihi",
    "location": "Bulunduğu adres",
    "category": "Kategori",
    "specs": "Teknik özellikler",
    "shelf": "Tanımlı raf",
    "barcode": "Barkod",
}
NEW_FIELDS = ("expiry", "barcode")      # fields added later: on by default in old templates too
OFF_FIELDS = ("date", "location", "category", "specs", "shelf")      # off in a new template
# What each kind of label can show (the QR code is always there), and what it shows unless changed. The card labels
# (product and lot) start with the template's own fields (show).
CONTENT = {
    "product": {k: FIELDS[k] for k in ("name", "sku", "maker", "category", "specs", "shelf", "qty", "company", "date", "barcode")},
    "lot": FIELDS,
    "location": {"address": "Adres", "warehouse": "Depo adı", "products": "Tanımlı ürünler", "company": FIELDS["company"],
                 "date": FIELDS["date"], "barcode": FIELDS["barcode"]},
    "equipment": {"code": "Ekipman kodu", "name": "Ekipman adı", "cal": "Sonraki kalibrasyon",
                  "company": FIELDS["company"], "date": FIELDS["date"], "barcode": FIELDS["barcode"]},
}
DEFAULT_CONTENT = {"location": ("address",), "equipment": ("code", "name", "cal", "barcode")}
MAX_TEXT = 60
QR_MAX_BYTES = 160
LOGO_MAX_BYTES = 2 * 1024 * 1024
LOGO_MAX_PIXELS = (256, 128)
LOGO_POSITIONS = {"left": "Sol", "center": "Orta", "right": "Sağ"}
QR_MODES = {"operation": "İşlem QR’ı (ürün, parti ve miktar)", "lot": "Parti kodu",
            "ifs": "IFS kodu (yoksa stok kodu)", "sku": "Stok kodu", "custom": "Özel metin veya bağlantı"}
A4_W, A4_H = 210.0, 297.0
DESIGN_RANGES = {"w_mm": (15, 210), "h_mm": (10, 297), "cols": (1, 10), "rows": (1, 30),
                 "margin_left_mm": (0, 100), "margin_top_mm": (0, 100), "gap_x_mm": (0, 50), "gap_y_mm": (0, 50),
                 "qr_pct": (40, 100), "title_pt": (5, 40), "text_pt": (5, 40),
                 "barcode_w_mm": (0, 210), "barcode_h_mm": (0, 100),
                 "offset_x_mm": (-20, 20), "offset_y_mm": (-20, 20), "logo_w_mm": (4, 80)}


@dataclass
class LabelTemplate:
    name: str
    sheet: str = "A4"                  # "A4" | "roll"
    w_mm: float = 105.0
    h_mm: float = 57.0
    cols: int = 2
    rows: int = 5
    margin_left_mm: float = 0.0
    margin_top_mm: float = 6.0
    gap_x_mm: float = 0.0
    gap_y_mm: float = 0.0
    qr_pct: float = 86.0               # QR edge as a percentage of the label height
    title_pt: float = 16.0
    text_pt: float = 8.5
    show: dict = field(default_factory=lambda: {k: k not in OFF_FIELDS for k in FIELDS})    # the lot label
    content: dict = field(default_factory=dict)      # kind → {"fields": [...], "text": "..."}: only what was changed
    company: str = ""
    border: bool = True
    builtin: bool = False
    # --- label printer (roll) settings ---
    dpi: int = 203                     # thermal printer resolution: 203 / 300 / 600 (the QR module is snapped to the dot grid)
    thermal: bool | None = None        # black only, no anti-aliasing (a thermal head cannot print grey); None = on if roll
    rotate: int = 0                    # 0 / 90 / 180 / 270 — if the label comes out of the printer sideways
    offset_x_mm: float = 0.0           # fine adjustment if the printer shifts (+ right / down)
    offset_y_mm: float = 0.0
    method: str = "driver"             # "driver" = Windows driver | "zpl" = Zebra ZPL direct (RAW)
    printer: str = ""                  # printer name for ZPL (empty = default)
    qr_mode: str = "operation"
    qr_text: str = ""
    barcode_w_mm: float = 0.0           # total width including quiet zones; 0 = automatic
    barcode_h_mm: float = 0.0           # bar height; 0 = automatic
    logo_png: str = ""                 # bounded PNG, base64; stored with the template and its backup
    logo_position: str = "left"
    logo_w_mm: float = 20.0

    def __post_init__(self):
        if self.thermal is None:
            self.thermal = self.sheet == "roll"

    def fields(self, kind: str) -> set[str]:
        """What a label of this kind shows besides the QR code."""
        chosen = (self.content or {}).get(kind)
        if chosen is not None:
            return set(chosen["fields"])
        if kind in ("product", "lot"):
            return {k for k in CONTENT[kind] if self.show.get(k, k in NEW_FIELDS)}
        return set(DEFAULT_CONTENT.get(kind, ()))

    def text_of(self, kind: str) -> str:
        """The user's own line on labels of this kind."""
        return ((self.content or {}).get(kind) or {}).get("text", "")

    @property
    def per_page(self) -> int:
        return self.cols * self.rows if self.sheet == "A4" else 1

    @property
    def page_mm(self) -> tuple[float, float]:
        """Page size sent to the printer (width and height swap for 90/270 rotation)."""
        return (self.h_mm, self.w_mm) if self.sheet == "roll" and self.rotate in (90, 270) else (self.w_mm, self.h_mm)

    def qr_module_mm(self, modules: int = 33) -> float:
        """Size in mm of the QR module snapped to the printer dot. 33 modules ≈ long label content
        (STOCKCODE&MAKERCODE&LOT&QTY, ~50–70 characters, incl. quiet zone); with shorter content the modules grow."""
        height = self.h_mm - logo_band(self, self.h_mm, 1)
        side_mm = min(height - 3.2, height * self.qr_pct / 100, self.w_mm * 0.6)
        dots = int(side_mm / 25.4 * self.dpi) // modules
        return dots * 25.4 / self.dpi

    def problems(self) -> list[str]:
        """Inconsistencies to warn about before printing."""
        out = []
        if self.w_mm < 20 or self.h_mm < 12:
            out.append("Etiket çok küçük (en az 20 × 12 mm)")
        if self.sheet == "roll":
            mod = self.qr_module_mm()
            if mod < 0.25:
                out.append(f"QR kareleri çok küçük ({f'{mod:.2f}'.replace('.', ',')} mm, {self.dpi} dpi): okuyucu zorlanabilir — QR boyutunu "
                           "büyütün veya daha büyük etiket seçin (en az 0,25 mm önerilir)")
            if self.rotate not in (0, 90, 180, 270):
                out.append("Döndürme 0, 90, 180 veya 270 olmalı")
            if self.method == "zpl" and self.rotate in (90, 270):
                out.append("ZPL ile 90° / 270° döndürme desteklenmiyor; yazıcıda etiket yönünü ayarlayın")
        if self.sheet == "A4":
            need_w = self.margin_left_mm + self.cols * self.w_mm + (self.cols - 1) * self.gap_x_mm
            need_h = self.margin_top_mm + self.rows * self.h_mm + (self.rows - 1) * self.gap_y_mm
            if need_w > A4_W + 0.5:
                out.append(f"Yan yana {self.cols} etiket A4 genişliğine sığmıyor ({need_w:.1f} mm > 210 mm)")
            if need_h > A4_H + 0.5:
                out.append(f"Alt alta {self.rows} etiket A4 yüksekliğine sığmıyor ({need_h:.1f} mm > 297 mm)")
        return out

    def to_json(self) -> dict:
        d = asdict(self)
        d.pop("builtin", None)
        return d


def clean_content(data) -> dict:
    """Only known kinds and fields, in the order of the lists; the own line is one short line."""
    out = {}
    for kind, v in (data.items() if isinstance(data, dict) else ()):
        if kind in CONTENT and isinstance(v, dict) and isinstance(v.get("fields"), (list, tuple)):
            out[kind] = {"fields": [k for k in CONTENT[kind] if k in v["fields"]],
                         "text": " ".join(str(v.get("text") or "").split())[:MAX_TEXT]}
    return out


def from_design(data: dict) -> LabelTemplate:
    """The inputs supported by the desktop designer, including its spin box limits."""
    t = LabelTemplate(name=str(data["name"]).strip(), sheet=data["sheet"])
    if t.sheet not in ("A4", "roll"):
        raise ValueError("Geçersiz kâğıt türü")
    for key, (low, high) in DESIGN_RANGES.items():
        value = float(data.get(key, getattr(t, key)))
        if not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f"{key}: {low} – {high}")
        if key in ("cols", "rows"):
            if not value.is_integer():
                raise ValueError("Izgara ölçüleri tam sayı olmalı")
            value = int(value)
        setattr(t, key, value)
    t.dpi, t.rotate, t.method = data["dpi"], data["rotate"], data["method"]
    if t.dpi not in (203, 300, 600) or t.rotate not in (0, 90, 180, 270) or t.method not in ("driver", "zpl"):
        raise ValueError("Geçersiz yazıcı ayarı")
    t.company, t.printer = str(data.get("company", "")).strip(), str(data.get("printer", ""))
    t.show = {k: data["show"].get(k) is True for k in FIELDS}
    t.content = clean_content(data.get("content"))
    t.content.pop("lot", None)                                # the designer's own check boxes are the lot label
    t.thermal, t.border = data["thermal"] is True, data["border"] is True
    t.qr_mode, t.qr_text = data.get("qr_mode", "operation"), str(data.get("qr_text") or "").strip()
    t.logo_png, t.logo_position = data.get("logo_png", ""), data.get("logo_position", "left")
    validate_codes(t)
    validate_logo(t)
    return t


def _preset(name, sheet, w, h, cols=1, rows=1, ml=0.0, mt=0.0, gx=0.0, gy=0.0, qr=86.0, title=16.0, text=8.5,
            show=None) -> LabelTemplate:
    t = LabelTemplate(name, sheet, w, h, cols, rows, ml, mt, gx, gy, qr, title, text, builtin=True)
    if show is not None:
        t.show = {k: k in show or k == "barcode" for k in FIELDS}
    return t


PRESETS = [
    _preset("A4 · 2×5 (105×57 mm)", "A4", 105, 57, 2, 5, 0, 6, 0, 0, 86, 18, 9),
    _preset("A4 · 3×8 (70×37 mm)", "A4", 70, 37, 3, 8, 0, 0.5, 0, 0, 88, 12, 7,
            show={"sku", "name", "batch", "qty", "expiry"}),
    _preset("Etiket yazıcısı · 100×50 mm", "roll", 100, 50, qr=86, title=18, text=9),
    _preset("Etiket yazıcısı · 60×40 mm", "roll", 60, 40, qr=80, title=11, text=7,
            show={"sku", "name", "batch", "qty", "expiry"}),
    _preset("Etiket yazıcısı · 50×30 mm", "roll", 50, 30, qr=88, title=9.5, text=6.5,
            show={"sku", "batch", "qty", "expiry"}),
]
_KEY, _CURRENT = "label_templates", "label_template_current"
_BUILTIN_CONTENT = "label_content"           # {built-in template name: content}


def _builtin_content(s: Session) -> dict:
    try:
        data = json.loads(get_setting(s, _BUILTIN_CONTENT, "{}") or "{}")
    except ValueError:
        data = {}
    return data if isinstance(data, dict) else {}


def set_content(s: Session, name: str, kind: str, fields: list[str] | None, text: str = "") -> LabelTemplate:
    """What labels of `kind` show with this template (built-in ones too); fields=None: back to the default."""
    if kind not in CONTENT:
        raise ValueError("Geçersiz etiket türü")
    t = next((t for t in load(s) if t.name == name), None)
    if t is None:
        raise ValueError("Etiket şablonu bulunamadı")
    content = dict(t.content)
    content.pop(kind, None)
    if fields is not None:
        content.update(clean_content({kind: {"fields": list(fields), "text": text}}))
    t.content = content
    if t.builtin:
        chosen = _builtin_content(s)
        chosen[name] = content
        set_setting(s, _BUILTIN_CONTENT, json.dumps(chosen, ensure_ascii=False))
    else:
        custom = [t.to_json() if x.name == name else x.to_json() for x in load(s) if not x.builtin]
        set_setting(s, _KEY, json.dumps(custom, ensure_ascii=False))
    return t


def load(s: Session) -> list[LabelTemplate]:
    chosen = _builtin_content(s)
    out = [replace(p, show=dict(p.show), content=clean_content(chosen.get(p.name))) for p in PRESETS]
    try:
        custom = json.loads(get_setting(s, _KEY, "[]") or "[]")
    except ValueError:
        custom = []
    for d in custom:
        show = {k: bool(d.get("show", {}).get(k, k == "barcode")) for k in FIELDS}
        known = {k: v for k, v in d.items() if k in LabelTemplate.__dataclass_fields__ and k not in ("show", "content", "builtin")}
        out.append(LabelTemplate(**{**known, "show": show, "content": clean_content(d.get("content"))}))
    return out


def get(s: Session, name: str) -> LabelTemplate:
    every = load(s)
    return next((t for t in every if t.name == name), every[0])


def current(s: Session) -> LabelTemplate:
    return get(s, get_setting(s, _CURRENT, PRESETS[0].name))


def set_current(s: Session, name: str):
    set_setting(s, _CURRENT, name)


def save(s: Session, t: LabelTemplate):
    validate_codes(t)
    validate_logo(t)
    name = t.name.strip()
    if not name:
        raise ValueError("Şablon adı boş olamaz")
    if any(p.name == name for p in PRESETS):
        raise ValueError("Hazır şablonun adı kullanılamaz; farklı bir ad verin")
    t.name, t.builtin = name, False
    custom = [x.to_json() for x in load(s) if not x.builtin and x.name != name] + [t.to_json()]
    set_setting(s, _KEY, json.dumps(custom, ensure_ascii=False))


def validate_codes(t: LabelTemplate):
    if not isinstance(t.qr_mode, str) or t.qr_mode not in QR_MODES:
        raise ValueError("Geçersiz QR içeriği")
    if ((t.qr_mode == "custom" and not t.qr_text.strip()) or len(t.qr_text.encode("utf-8")) > QR_MAX_BYTES
            or (t.qr_text and not t.qr_text.isprintable())):
        raise ValueError("Özel QR içeriği tek satır olmalı ve 160 baytı geçmemeli.")


def make_logo(data: bytes) -> str:
    """Flatten a supported image onto white and keep a small, self-contained PNG."""
    if not data or len(data) > LOGO_MAX_BYTES:
        raise ValueError("PNG veya JPEG logo seçin. Dosya en çok 2 MB olabilir.")
    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as image:
            if image.width * image.height > 12_000_000:
                raise ValueError("Logo görselinin çözünürlüğü çok büyük.")
            logo = ImageOps.exif_transpose(image).convert("RGBA")
            logo.thumbnail(LOGO_MAX_PIXELS, Image.Resampling.LANCZOS)
            white = Image.new("RGB", logo.size, "white")
            white.paste(logo, mask=logo.getchannel("A"))
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("Logo okunamadı. PNG veya JPEG dosyası seçin.") from error
    out = BytesIO()
    white.save(out, format="PNG", optimize=True)
    return base64.b64encode(out.getvalue()).decode("ascii")


@lru_cache(maxsize=16)
def logo_image(encoded: str) -> Image.Image:
    if not isinstance(encoded, str) or not 0 < len(encoded) <= 180_000:
        raise ValueError("Geçersiz logo verisi")
    try:
        with Image.open(BytesIO(base64.b64decode(encoded, validate=True)), formats=["PNG"]) as image:
            if image.width > LOGO_MAX_PIXELS[0] or image.height > LOGO_MAX_PIXELS[1]:
                raise ValueError("Geçersiz logo boyutu")
            return image.convert("RGB")
    except (OSError, binascii.Error, Image.DecompressionBombError) as error:
        raise ValueError("Logo okunamadı") from error


def validate_logo(t: LabelTemplate):
    if not isinstance(t.logo_position, str) or t.logo_position not in LOGO_POSITIONS:
        raise ValueError("Geçersiz logo konumu")
    if t.logo_png != "":
        if not isinstance(t.logo_png, str):
            raise ValueError("Geçersiz logo verisi")
        logo_image(t.logo_png)


def logo_band(t: LabelTemplate, height: float, dots_per_mm: float) -> float:
    return min(height * 0.22, 12 * dots_per_mm) if t.logo_png else 0.0


def delete(s: Session, name: str):
    custom = [x.to_json() for x in load(s) if not x.builtin and x.name != name]
    set_setting(s, _KEY, json.dumps(custom, ensure_ascii=False))
    if get_setting(s, _CURRENT, "") == name:
        set_setting(s, _CURRENT, PRESETS[0].name)
