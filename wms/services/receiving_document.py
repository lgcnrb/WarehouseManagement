# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Local review of invoice and packing-list pages before goods receipt."""
from __future__ import annotations

import asyncio
import base64
import io
import re
import threading
from contextlib import closing

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select

from .. import units
from ..models import Product, ProductBarcode

MAX_BYTES = 16 * 1024 * 1024
MAX_PAGES = 12
_PDF_LOCK = threading.Lock()  # PDFium calls must not overlap across requests
_READ_LIMIT = threading.BoundedSemaphore(2)
_QUANTITY_HEADERS = {"miktar", "quantity", "qty", "adet", "miktarı", "quantité", "menge"}
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_INLINE_QUANTITY = re.compile(
    r"(?<![\w.,-])(\d+(?:[.,]\d+)?)\s+(?:adet|ad|pcs?|pieces?|ea|kg|metre|m|litre|lt|sets?|kutu)(?![\w.])",
    re.IGNORECASE,
)
_EXPLICIT_QUANTITY = re.compile(r"(?:\bmiktar|\bquantity|\bqty)\s*[:=]\s*(\d+(?:[.,]\d+)?)(?![\d.,])",
                                re.IGNORECASE)
_TOKEN = re.compile(r"[\w]+(?:[.\-/_][\w]+)*")


class DocumentError(ValueError):
    pass


def _jpeg(image):
    view = image.convert("RGB")
    view.thumbnail((1500, 1700))
    result = io.BytesIO()
    view.save(result, "JPEG", quality=84)
    return base64.b64encode(result.getvalue()).decode("ascii")


async def _ocr(image):
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise RuntimeError("No available OCR language")
    image = image.convert("RGBA")
    image.thumbnail((min(3000, OcrEngine.max_image_dimension),) * 2)
    with DataWriter() as data:
        data.write_bytes(image.tobytes("raw", "BGRA"))
        buffer = data.detach_buffer()
    with SoftwareBitmap.create_copy_with_alpha_from_buffer(
        buffer, BitmapPixelFormat.BGRA8, image.width, image.height, BitmapAlphaMode.IGNORE,
    ) as bitmap:
        result = await engine.recognize_async(bitmap)
        return [[(word.bounding_rect.x, word.bounding_rect.width, word.text) for word in line.words]
                for line in result.lines]


def _image_lines(image):
    try:
        return asyncio.run(_ocr(image)), ""
    except (ImportError, OSError, RuntimeError):
        return [], "Fotoğraf yazısı okunamadı. Belgeyi önizleyip ürünü ve miktarı elle seçebilirsiniz."


def _pdf_lines(page):
    import pypdfium2.raw as pdf

    glyphs = []
    with closing(page.get_textpage()) as text:
        if text.count_chars() > 40000:
            raise DocumentError("Belge sayfasında çok fazla metin var.")
        for i in range(text.count_chars()):
            char = chr(pdf.FPDFText_GetUnicode(text, i))
            if char.isspace() or char == "\x00":
                continue
            left, bottom, right, top = text.get_charbox(i, loose=True)
            if right > left and top > bottom:
                glyphs.append(((bottom + top) / 2, left, right, char))
    grouped = []
    for y, left, right, char in sorted(glyphs, key=lambda g: (-g[0], g[1])):
        if not grouped or grouped[-1][0] - y > 3:
            grouped.append((y, []))
        grouped[-1][1].append((left, right, char))
    lines = []
    for _, group in grouped:
        words = []
        for left, right, char in sorted(group):
            if words and left - words[-1][1] < 1.6:
                start, _, value = words[-1]
                words[-1] = (start, right, value + char)
            else:
                words.append((left, right, char))
        lines.append([(left, right - left, word) for left, right, word in words])
    return lines


def _page(image, lines, number):
    warning = ""
    if not lines:
        lines, warning = _image_lines(image)
    return {"number": number, "image": _jpeg(image), "lines": lines,
            "text": "\n".join(" ".join(word for _, _, word in line) for line in lines), "warning": warning}


def _pdf_pages(content):
    import pypdfium2 as pdf

    pages = []
    with _PDF_LOCK, pdf.PdfDocument(content) as document:
        if not 1 <= len(document) <= MAX_PAGES:
            raise DocumentError("En fazla 12 sayfalık bir belge seçin.")
        for index in range(len(document)):
            with closing(document[index]) as page:
                size = max(page.get_size())
                if size <= 0:
                    raise DocumentError("PDF sayfa boyutu geçersiz.")
                with closing(page.render(scale=min(3.0, 2400 / size))) as bitmap:
                    pages.append(_page(bitmap.to_pil(), _pdf_lines(page), index + 1))
    return pages


def read_document(content: bytes) -> list[dict]:
    """Return thumbnails, extracted text and word positions without persisting the document."""
    import pypdfium2 as pdf

    if not 0 < len(content) <= MAX_BYTES:
        raise DocumentError("16 MB veya daha küçük bir belge seçin.")
    if not _READ_LIMIT.acquire(blocking=False):
        raise DocumentError("Belge okuma meşgul. Biraz sonra yeniden deneyin.")
    try:
        if content[:1024].lstrip().startswith(b"%PDF-"):
            return _pdf_pages(content)
        with Image.open(io.BytesIO(content)) as photo:
            if photo.width * photo.height > 32_000_000:
                raise DocumentError("Fotoğrafın boyutu çok büyük.")
            if photo.format not in {"JPEG", "PNG", "WEBP"}:
                raise DocumentError("PDF, JPG, PNG veya WebP dosyası seçin.")
            return [_page(ImageOps.exif_transpose(photo), [], 1)]
    except (pdf.PdfiumError, UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise DocumentError("Belge açılamadı. Dosyayı ve varsa PDF parolasını kontrol edin.") from None
    finally:
        _READ_LIMIT.release()


def _quantity(line, text, column):
    if column:
        left, right = column
        values = [word for x, width, word in line if left <= x + width / 2 <= right and _NUMBER.fullmatch(word)]
    else:
        values = _EXPLICIT_QUANTITY.findall(text) or _INLINE_QUANTITY.findall(text)
    if len(values) != 1:
        return None
    value_text = values[0]
    if re.fullmatch(r"[1-9]\d*[.,]\d{3}", value_text):
        return None  # ambiguous decimal mark versus thousands separator
    value = float(value_text.replace(",", "."))
    return units.norm(value) if 0 < value <= 10_000_000 else None


def review_document(s, pages):
    """Match unique active SKU, model and supplier barcode tokens. No stock writes."""
    products = {row.id: row for row in s.scalars(select(Product).where(Product.active.is_(True)))}
    aliases: dict[str, set[int]] = {}

    def add(value, pid):
        key = str(value or "").strip().casefold()
        if len(key) >= 3 and pid in products:
            aliases.setdefault(key, set()).add(pid)

    for pid, product in products.items():
        add(product.sku, pid)
        add(product.code, pid)
    for barcode in s.scalars(select(ProductBarcode)):
        add(barcode.code, barcode.product_id)
    found = []
    for page in pages:
        column = None
        for line in page["lines"]:
            words = [word for _, _, word in line]
            headers = [i for i, word in enumerate(words) if word.casefold().replace("i̇", "i").strip(".:") in _QUANTITY_HEADERS]
            if len(headers) == 1 and len(line) >= 2 and not any(any(ch.isdigit() for ch in word) for word in words):
                i = headers[0]
                x, width, _ = line[i]
                margin = max(width, 25)
                column = (max(x - margin, (line[i - 1][0] + x) / 2) if i else x - margin,
                          min(x + width + margin, (x + width + line[i + 1][0]) / 2)
                          if i + 1 < len(line) else x + width + margin)
                continue
            text = " ".join(words)
            codes = (" ".join(word for x, width, word in line if not column[0] <= x + width / 2 <= column[1])
                     if column else _INLINE_QUANTITY.sub("", _EXPLICIT_QUANTITY.sub("", text)))
            tokens = _TOKEN.findall(codes.casefold())
            matches = set().union(*(aliases.get(token, set()) for token in tokens))
            if len(matches) != 1:
                continue
            product = products[matches.pop()]
            quantity = _quantity(line, text, column)
            if quantity is not None and units.is_count_unit(product.unit) and not units.is_whole(quantity):
                quantity = None
            found.append({"id": product.id, "sku": product.sku or "", "name": product.name or product.code,
                          "qty": quantity, "unit": product.unit, "decimals": units.decimals_for(product.unit),
                          "page": page["number"], "line": text})
    return {"pages": [{key: value for key, value in page.items() if key != "lines"} for page in pages], "rows": found}
