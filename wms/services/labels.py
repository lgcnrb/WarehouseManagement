# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""QR label generation and decoding of scanned content.

Product / lot QR content (four fields, separated by '&'):
    STOCKCODE&MAKERCODE&LOTCODE&QTY       e.g.  KNV-0002&ORNEK-480-L480&26110401010001&20
  - product label, lot empty:             KNV-0002&ORNEK-480-L480&&20
  - label without quantity:               KNV-0002&ORNEK-480-L480&26110401010001&
  The STOCK CODE decides the product; the maker code lets the reader verify without looking at the label and be
  searched in other systems (when scanned it is compared with the recorded code; a warning if different).
  The maker code is written in the QR as upper-case ASCII (dotless i → I, s-cedilla → S…; hand scanners trip over
  Turkish letters), '&' and '|' become '+' / '/'. When reading, the first field is the stock code, the last two are
  lot and quantity; everything in between is the maker code.
Location QR content:    L|WAREHOUSE:LOCATION
Labels printed earlier are still read: STOCKCODE|LOT|QTY, P|brand|code and a bare stock code (KNV-0002).
"""
import os
import re

import qrcode
from PIL import Image, ImageDraw, ImageFont

_SKU = re.compile(r"^(?:(?:[A-Z][A-Z0-9]{1,5}|\d{1,3}(?:\.\d{1,3}){1,3})-\d{3,}|\d+(?:-\d+){2,})$")   # KNV-0001, 01.1.01-0001, or IFS code

_FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/segoeui.ttf",
          "C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/segoeuib.ttf",
         "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]


def _font(size, bold=False):
    for f in (_BOLD if bold else []) + _FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def product_payload(brand: str, code: str) -> str:
    """Old format (kept for reading compatibility only)."""
    return f"P|{brand}|{code}"


SEP = "&"
_FOLD = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")


def maker_code(code: str) -> str:
    """The maker code as written into the QR: ASCII, upper case, single spaces, no separator characters."""
    t = " ".join((code or "").translate(_FOLD).upper().split())
    return t.replace(SEP, "+").replace("|", "/").replace("^", "").replace("~", "-")


def item_payload(sku: str, batch: str = "", qty=None, maker: str = "") -> str:
    """Product / lot label: STOCKCODE&MAKERCODE&LOT&QTY  (e.g. KNV-0002&ORNEK-480&26110401010001&20)"""
    from ..units import fmt
    q = "" if qty in (None, "") else fmt(qty, thousands=False).replace(",", ".")
    return SEP.join((sku.strip().upper(), maker_code(maker), (batch or "").strip().upper(), q))


def location_payload(full_code: str) -> str:
    return f"L|{full_code.upper()}"


# A scanner set to the US layout sends key codes; on a Windows with the Turkish-Q keyboard the characters shift:
# '&' → '/'  '/' → '.'  '.' → c-cedilla  ',' → o-umlaut  '|' → ';'  ':' → S-cedilla  '-' → '*'  'I' → dotted I  '+' → '_'  '_' → '?'.
# Label content only consists of capitals, digits and these signs, so the shift can be reversed. The reversal is only
# applied if the result really looks like label content (so e.g. a real maker barcode containing '/' is not broken).
_US_ON_TRQ = str.maketrans({"/": "&", ".": "/", "ç": ".", "ö": ",", ";": "|", "Ş": ":", "*": "-", "İ": "I",
                            "_": "+", "?": "_"})
_PAYLOAD = re.compile(r"^(L\||(?:[A-Z][A-Z0-9]{1,5}|\d{1,3}(?:\.\d{1,3}){1,3})-\d{3,}(&|\||$))")


def normalize_scan(text: str) -> str:
    t = text.strip()
    if "|" not in t and SEP not in t and any(c in t for c in ";Ş*/İç"):
        cand = t.translate(_US_ON_TRQ)
        if _PAYLOAD.match(cand):
            return cand
    return t


def _qty(raw: str):
    if not raw:
        return None
    try:
        q = float(raw.replace(",", "."))
    except ValueError:
        raise ValueError(f"QR'daki miktar okunamadı: {raw!r}") from None
    if not 0 < q < float("inf"):
        raise ValueError(f"QR'daki miktar geçersiz: {raw!r}")
    return q


def parse_scan(text: str):
    """Returns:
      ('item', {'sku', 'maker', 'batch', 'qty'}) — STOCKCODE&MAKERCODE&LOT&QTY (old: STOCKCODE|LOT|QTY)
                                                   empty field → None (batch None = product label without lot)
      ('lot', '26110620280001')                  — a bare lot code (typed or scanned)
      ('location', 'ANA:A1-1')                   — L|ANA:A1-1
      ('product', (brand, code))                 — old P|brand|code
    ValueError if not recognised."""
    raw = normalize_scan(text)
    from .stock import is_lot_code
    if is_lot_code(raw):                         # a bare lot code: unique; product + location + quantity are found from it
        return "lot", raw.upper()
    if SEP in raw:
        parts = [p.strip() for p in raw.split(SEP)]
        head = parts[0].upper()
        if not _SKU.match(head) or len(parts) < 4:
            raise ValueError(f"Tanınmayan QR içeriği: {text!r} — beklenen STOKKODU&ÜRETİCİKODU&PARTİ&ADET")
        maker = SEP.join(parts[1:-2]).strip().upper()          # stays whole even if '&' is left in the code
        return "item", {"sku": head, "maker": maker or None, "batch": parts[-2].upper() or None,
                        "qty": _qty(parts[-1])}
    parts = [p.strip() for p in raw.split("|")]
    head = parts[0].upper()
    if head == "L" and len(parts) == 2 and ":" in parts[1]:
        return "location", parts[1].upper()
    if head == "P" and len(parts) == 3:
        return "product", (parts[1], parts[2])
    if _SKU.match(head) and len(parts) <= 3:            # old label: STOCKCODE[|LOT[|QTY]]
        # lot: None = no lot on the label (product label; the lot comes from the system at receipt / FIFO on issue)
        return "item", {"sku": head, "maker": None,
                        "batch": (parts[1].upper() or None) if len(parts) > 1 else None,
                        "qty": _qty(parts[2]) if len(parts) == 3 else None}
    raise ValueError(f"Tanınmayan QR içeriği: {text!r}")


def maker_matches(scanned: str | None, product_code: str) -> bool:
    """Is the maker code on the label the same as the recorded one (compared after converting to the QR format)."""
    return not scanned or maker_code(product_code) == maker_code(scanned)


def make_label_image(payload: str, title: str, subtitle: str, width: int = 520) -> Image.Image:
    qr = qrcode.QRCode(box_size=8, border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB").resize((260, 260))
    img = Image.new("RGB", (width, 280), "white")
    img.paste(qr_img, (10, 10))
    d = ImageDraw.Draw(img)
    avail = width - 285 - 12
    size = 28
    while size > 12 and d.textlength(title, font=_font(size, True)) > avail:
        size -= 1
    if d.textlength(title, font=_font(size, True)) > avail:      # split into two lines if it does not fit
        half = len(title) // 2
        cut = max(title.rfind("-", 0, half + 4), half)
        lines = [title[:cut + 1], title[cut + 1:]]
    else:
        lines = [title]
    y = 22
    for line in lines:
        d.text((285, y), line, fill="black", font=_font(size, True))
        y += size + 8
    for sub in subtitle.split("\n")[:3]:
        d.text((285, y + 10), sub, fill="#333333", font=_font(19))
        y += 28
    d.rectangle([0, 0, width - 1, 279], outline="black", width=2)
    return img


def make_label(payload, title, subtitle, path, width=520):
    make_label_image(payload, title, subtitle, width).save(path)
    return path


def make_sheet_pdf(items: list[tuple[str, str, str]], path: str) -> int:
    """items: [(payload, title, subtitle)] → A4 label pages (2 columns × 5 rows). Returns the page count."""
    W, H, margin, gap, scale = 2480, 3508, 140, 40, 2
    cols, rows = 2, 5
    pages, per = [], cols * rows
    for start in range(0, max(len(items), 1), per):
        page = Image.new("RGB", (W, H), "white")
        for i, (payload, title, sub) in enumerate(items[start:start + per]):
            img = make_label_image(payload, title, sub).resize((520 * scale, 280 * scale))
            r, c = divmod(i, cols)
            page.paste(img, (margin + c * (520 * scale + gap), margin + r * (280 * scale + gap)))
        pages.append(page)
    pages[0].save(path, "PDF", resolution=300, save_all=True, append_images=pages[1:])
    return len(pages)
