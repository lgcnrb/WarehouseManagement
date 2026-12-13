# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Invoice & packing-list reader, matcher, and batch goods-receipt service.

Supports:
- Excel (.xlsx) and CSV/TSV (offline, instant, automatic header & multilingual column detection)
- PDF (text layer + page previews) and Photos (.jpg/.png/.webp) via local WinRT OCR or Gemini Vision AI
- Pasted Excel tables, Markdown tables, or Gemini JSON replies (zero-API fallback)
- Catalog matching by IFS code, SKU, barcode, and exact/normalized manufacturer model code
- Atomic multi-line goods receipt sharing one operation ID (single undo + one-click batch lot labels)
"""
from __future__ import annotations

import asyncio
import base64
import csv
import hashlib
import io
import json
import math
import os
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from contextlib import closing
from datetime import date, datetime, timedelta
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select

from .. import units
from ..config import UNITS
from ..db import get_setting
from ..models import Movement, Product, ProductBarcode
from . import catalog, picklists, product_ai, stock

MAX_BYTES = 16 * 1024 * 1024
MAX_PAGES = 12
MAX_AI_PAGES = 6
_PDF_LOCK = threading.Lock()  # PDFium calls must not overlap across requests
_READ_LIMIT = threading.BoundedSemaphore(2)

_QUANTITY_HEADERS = {
    "miktar", "miktari", "miktarı", "quantity", "qty", "q'ty", "q’ty",
    "adet", "pcs", "quantite", "quantité", "menge", "toplam miktar",
}
_UNIT_HEADERS = {"birim", "unit", "uom", "olcu birimi", "ölçü birimi"}
_CODE_HEADERS = {
    "model", "model no", "malzeme kodu", "urun kodu", "ürün kodu", "uretici kodu", "üretici kodu",
    "parca kodu", "parça kodu", "part no", "part number", "part code", "stok kodu", "sku",
    "item code", "product code", "manufacturer code", "kod", "code", "material code", "article", "referans", "ref",
}
_IFS_HEADERS = {"ifs", "ifs kodu", "ifs code", "musteri kodu", "müşteri kodu", "customer code", "sap", "sap kodu"}
_DESC_HEADERS = {
    "description", "malzeme aciklamasi", "malzeme açıklaması", "satir aciklamasi", "satır açıklaması",
    "urun adi", "ürün adı", "urun", "ürün", "tanim", "tanım", "aciklama", "açıklama",
    "item name", "product", "specification", "spec", "malzeme", "parca", "parça",
}
_BRAND_HEADERS = {"marka", "brand", "maker", "manufacturer", "uretici", "üretici"}
_SKIP_ROW_WORDS = {"total", "subtotal", "toplam", "genel toplam", "toplam tutar", "grand total", "ara toplam"}

_UNIT_TOKEN = r"(?:adet|ad|pcs?|pieces?|ea|kg|kgs|gr?|g|metre|mt|m|litre|lt|l|sets?|set|kutu|paket|rulo|cift|çift)"
_INLINE_QUANTITY = re.compile(
    rf"(?<![\w.,-])(\d+(?:[.,]\d+)?)\s+({_UNIT_TOKEN})(?![\w.])",
    re.IGNORECASE,
)
_UNIT_BEFORE_QTY = re.compile(
    rf"(?<![\w.,-])({_UNIT_TOKEN})\s+(\d+(?:[.,]\d+)?)(?![\w.])",
    re.IGNORECASE,
)
_PACKING_COUNT = re.compile(
    r"(?<![\w./-])(?:e\.?a\.?|pcs?\.?|pieces?|adet)\s*(\d+(?:[.,]\d+)?)(?![\w.,/\-])",
    re.IGNORECASE,
)
_WEIGHT_UNIT = re.compile(r"^\s*(?:kgs?|g|gr|lbs?)\.?(?:\s|$)", re.IGNORECASE)
_EXPLICIT_QUANTITY = re.compile(r"(?:\bmiktar|\bquantity|\bq['’]?ty)\s*[:=]\s*(\d+(?:[.,]\d+)?)(?![\d.,])",
                                re.IGNORECASE)
_QTY_WITH_UNIT = re.compile(
    rf"^\s*(?:({_UNIT_TOKEN})\s*)?(\d+(?:[.,]\d+)?)\s*({_UNIT_TOKEN})?\s*$",
    re.IGNORECASE,
)
_IFS_RE = re.compile(r"\b\d-\d{2}-\d{2}-\d{3,6}-\d{3,6}\b")
_IFS_PREFIX = re.compile(r"\d-\d{2}-\d{2}-")
_IFS_SUFFIX = re.compile(r"\d{3,6}-\d{3,6}")
_TOKEN = re.compile(r"[\w]+(?:[.\-/_][\w]+)*")

_UNIT_MAP = {
    "ea": "adet", "pc": "adet", "pcs": "adet", "piece": "adet", "pieces": "adet",
    "adet": "adet", "ad": "adet",
    "m": "m", "mt": "m", "metre": "m", "meter": "m", "meters": "m",
    "kg": "kg", "kgs": "kg", "g": "g", "gr": "g",
    "l": "L", "lt": "L", "litre": "L", "gram": "g", "takım": "set",
    "set": "set", "sets": "set", "kutu": "kutu", "paket": "paket", "rulo": "rulo",
}


class DocumentError(ValueError):
    pass


# ---------------------------------------------------------------- image & PDF helpers
def _jpeg(image):
    view = image.convert("RGB")
    view.thumbnail((1600, 1800))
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
        words = [(word.bounding_rect, word.text) for line in result.lines for word in line.words]
        return _ocr_rows(words)


def _ocr_rows(words):
    """Recover physical table rows when OCR emits separate lines for adjacent cells."""
    rows = []
    for rect, word in sorted(words, key=lambda item: item[0].y + item[0].height / 2):
        center = rect.y + rect.height / 2
        if not rows or center - rows[-1][0] > 0.55 * max(rect.height, rows[-1][1]):
            rows.append((center, rect.height, []))
        rows[-1][2].append((rect.x, rect.width, word))
    return [sorted(words, key=lambda item: item[0]) for _, _, words in rows]


def _image_lines(image):
    try:
        return asyncio.run(_ocr(image)), ""
    except (ImportError, OSError, RuntimeError):
        return [], "Fotoğraf yazısı yerel OCR ile okunamadı. 'AI ile oku (Gemini)' kullanabilir veya belgeyi önizleyip elle seçebilirsiniz."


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
    try:
        import pypdfium2 as pdf
    except ImportError:
        raise DocumentError("PDF desteği kurulu değil (pypdfium2).") from None

    pages = []
    try:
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
    except pdf.PdfiumError:
        raise DocumentError("Belge açılamadı. Dosyayı ve varsa PDF parolasını kontrol edin.") from None
    return pages


# ---------------------------------------------------------------- Excel & CSV structured readers
def _norm_header(value: Any) -> str:
    txt = str(value or "").strip().casefold().replace("i̇", "i")
    txt = re.sub(r"[\s_\-:./]+", " ", txt).strip()
    return txt


def _norm_unit(raw: Any) -> str:
    k = str(raw or "").strip().casefold().rstrip(".")
    return _UNIT_MAP.get(k, str(raw or "").strip())


def _parse_qty_unit(raw_qty: Any, raw_unit: Any = "") -> tuple[float | None, str]:
    unit_out = _norm_unit(raw_unit)
    if isinstance(raw_qty, (int, float)) and not isinstance(raw_qty, bool):
        val = float(raw_qty)
        return (units.norm(val) if 0 < val <= 10_000_000 else None), unit_out
    txt = str(raw_qty or "").strip()
    if not txt:
        return None, unit_out
    m = _QTY_WITH_UNIT.match(txt)
    if not m:
        return None, unit_out
    u1, num_s, u2 = m.group(1), m.group(2), m.group(3)
    if re.fullmatch(r"[1-9]\d*[.,]\d{3}", num_s):
        return None, unit_out
    val = float(num_s.replace(",", "."))
    if not 0 < val <= 10_000_000:
        return None, unit_out
    return units.norm(val), unit_out or _norm_unit(u2 or u1 or "")


def _is_cjk_only(text: str) -> bool:
    cleaned = re.sub(r"[\s\d\-_/.,()]+", "", text)
    if not cleaned:
        return False
    return all("\u4e00" <= ch <= "\u9fff" for ch in cleaned)


def _is_summary_row(cells: list[str]) -> bool:
    joined = " ".join(c.strip().casefold() for c in cells[:4] if c.strip())
    if not joined:
        return True
    first = next((c.strip().casefold() for c in cells if c.strip()), "")
    return first in _SKIP_ROW_WORDS or any(w in joined for w in ("toplam tutar", "grand total", "say:total"))


def _parse_matrix_rows(matrix: list[list[Any]], page_num: int = 1) -> list[dict[str, Any]]:
    """Detect the invoice/packing-list header row in a 2D table and extract normalized item rows."""
    cleaned = [["" if v is None else str(v).strip() for v in row] for row in matrix]
    cleaned = [r for r in cleaned if any(r)]
    if not cleaned:
        return []

    best_idx, best_score, col_map = -1, 0, {}
    for idx, row in enumerate(cleaned[:25]):
        score = 0
        cmap: dict[str, list[int]] = {"code": [], "ifs": [], "desc": [], "qty": [], "unit": [], "brand": []}
        for c, cell in enumerate(row):
            h = _norm_header(cell)
            if not h:
                continue
            if h in _IFS_HEADERS or "ifs" in h:
                cmap["ifs"].append(c)
                score += 3
            elif h in _CODE_HEADERS:
                cmap["code"].append(c)
                score += 3
            elif h in _QUANTITY_HEADERS:
                cmap["qty"].append(c)
                score += 3
            elif h in _UNIT_HEADERS:
                cmap["unit"].append(c)
                score += 2
            elif h in _DESC_HEADERS:
                cmap["desc"].append(c)
                score += 2
            elif h in _BRAND_HEADERS:
                cmap["brand"].append(c)
                score += 1
        if score > best_score and (cmap["qty"] or cmap["code"] or cmap["ifs"] or cmap["desc"]):
            best_idx, best_score, col_map = idx, score, cmap

    if best_idx < 0:
        return []

    out: list[dict[str, Any]] = []
    for row in cleaned[best_idx + 1:]:
        if _is_summary_row(row):
            continue
        get = lambda idx: row[idx].strip() if 0 <= idx < len(row) else ""
        # Detect IFS code from IFS column or any cell matching IFS pattern
        ifs = next((get(c) for c in col_map["ifs"] if get(c)), "")
        if not ifs:
            for cell in row:
                m = _IFS_RE.search(cell)
                if m:
                    ifs = m.group(0)
                    break
        code = next((get(c) for c in col_map["code"] if get(c)), "")
        brand = next((get(c) for c in col_map["brand"] if get(c)), "")
        desc_parts = [get(c) for c in col_map["desc"] if get(c)]
        non_cjk = [d for d in desc_parts if not _is_cjk_only(d)]
        name = " · ".join(non_cjk or desc_parts)
        # Quantity + optional adjacent unit column (handles merged Q'TY spanning EA | 1)
        qty, unit = None, ""
        raw_unit = next((get(c) for c in col_map["unit"] if get(c)), "")
        for qc in col_map["qty"]:
            q1, u1 = _parse_qty_unit(get(qc), raw_unit)
            if q1 is not None:
                qty, unit = q1, u1
                break
            # Check next cell if Q'TY spanned two columns (e.g. "EA" | "1")
            if qc + 1 < len(row):
                q2, u2 = _parse_qty_unit(get(qc + 1), get(qc) or raw_unit)
                if q2 is not None:
                    qty, unit = q2, u2
                    break
        if not (code or ifs or name):
            continue
        if qty is None and not code and not ifs:
            continue
        line_text = " | ".join(c for c in row if c)
        out.append({
            "code": code, "ifs": ifs, "brand": brand, "name": name,
            "qty": qty, "unit": unit, "page": page_num, "line": line_text[:300],
        })
    return out


def _excel_pages(content: bytes) -> list[dict[str, Any]]:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True, read_only=True)
    pages = []
    try:
        for num, name in enumerate(wb.sheetnames[:MAX_PAGES], 1):
            ws = wb[name]
            matrix = [list(r) for r in ws.iter_rows(max_row=2000, values_only=True)]
            table_rows = _parse_matrix_rows(matrix, page_num=num)
            text_lines = [" | ".join(str(c).strip() for c in r if c is not None and str(c).strip())
                          for r in matrix[:250]]
            text = "\n".join(x for x in text_lines if x)
            pages.append({
                "number": num, "title": name, "image": "", "lines": [],
                "table_rows": table_rows, "text": text, "warning": "",
            })
    finally:
        wb.close()
    if not pages:
        raise DocumentError("Excel dosyasında okunabilir sayfa bulunamadı.")
    return pages


def _csv_pages(content: bytes) -> list[dict[str, Any]]:
    text = None
    for enc in ("utf-8-sig", "utf-8", "cp1254", "latin-1"):
        try:
            text = content.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None or "\x00" in text:
        raise DocumentError("Metin / CSV dosyası okunamadı.")
    sample = "\n".join(text.splitlines()[:15])
    delim = "\t" if "\t" in sample else (";" if sample.count(";") >= sample.count(",") else ",")
    matrix = list(csv.reader(io.StringIO(text), delimiter=delim))
    table_rows = _parse_matrix_rows(matrix, page_num=1)
    return [{"number": 1, "image": "", "lines": [], "table_rows": table_rows,
             "text": text[:40000], "warning": ""}]


def _is_xlsx(content: bytes, filename: str) -> bool:
    if filename.lower().endswith(".xlsx"):
        return True
    if content[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                return "xl/workbook.xml" in zf.namelist()
        except zipfile.BadZipFile:
            return False
    return False


def doc_fingerprint(content: bytes) -> str:
    """Short deterministic SHA-256 fingerprint for uploaded document bytes."""
    return hashlib.sha256(content).hexdigest()[:16]


def _paste_fingerprint(raw_text: str) -> str:
    normalized = " ".join((raw_text or "").split()).casefold().encode("utf-8")
    return hashlib.sha256(normalized).hexdigest()[:16]


def norm_doc_ref(ref: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (ref or "").strip().upper())


def _clean_hash(raw: str) -> str:
    return re.sub(r"[^0-9a-f]", "", (raw or "").strip().lower())[:16]


def _extract_doc_hash(pages: list[dict] | None) -> str:
    for p in (pages or []):
        h = _clean_hash(str(p.get("doc_hash") or ""))
        if len(h) >= 12:
            return h
    return ""


def _ref_from_note(note: str) -> str:
    text = (note or "").strip()
    if not text.startswith("Belge:"):
        return ""
    body = text[len("Belge:"):].strip()
    body = re.sub(r"\s*\[#[0-9a-f]{12,16}\]\s*$", "", body, flags=re.IGNORECASE).strip()
    return body


def _duplicate_info(s, reason: str, movements: list[Movement], requested_ref: str = "") -> dict[str, Any]:
    first = sorted(movements, key=lambda m: (m.ts, m.id))[0]
    if first.op_id:
        op_rows = list(s.scalars(
            select(Movement).where(Movement.type == "RECEIVE", Movement.op_id == first.op_id)
        ))
        rev = stock.reversed_ids(s, [m.id for m in op_rows])
        active_group = [m for m in op_rows if m.id not in rev]
    else:
        active_group = movements
    count = len(active_group) or len(movements)
    ts_str = first.ts.strftime("%d.%m.%Y %H:%M") if first.ts else ""
    user_str = first.user or "-"
    existing_ref = (first.ref or "").strip()
    if existing_ref.startswith("DOC-") and _ref_from_note(first.note):
        existing_ref = _ref_from_note(first.note)
    elif not existing_ref:
        existing_ref = _ref_from_note(first.note)
    ref_part = f" · {existing_ref}" if existing_ref else ""
    if reason == "doc_ref":
        shown_ref = (requested_ref or existing_ref).strip()
        msg = (
            f"'{shown_ref}' belge numarasıyla daha önce mal kabul yapılmış "
            f"({ts_str} · {user_str} · {count} kalem). Aynı belge tekrar alınamaz."
        )
    elif reason == "items":
        msg = (
            f"Aynı malzeme listesi son 24 saatte zaten mal kabul edilmiş "
            f"({ts_str} · {user_str} · {count} kalem{ref_part}). "
            f"Farklı bir sevkiyatsa yeni Belge / İrsaliye no girin."
        )
    else:
        msg = (
            f"Bu belge daha önce mal kabul edilmiş "
            f"({ts_str} · {user_str} · {count} kalem{ref_part}). Aynı belge tekrar alınamaz."
        )
    return {
        "reason": reason,
        "op_id": first.op_id or "",
        "ts": ts_str,
        "user": user_str,
        "doc_ref": existing_ref,
        "count": count,
        "message": msg,
    }


def find_duplicate_receipt(
    s,
    *,
    doc_hash: str = "",
    doc_ref: str = "",
    items: list[tuple[int, float]] | None = None,
) -> dict[str, Any] | None:
    """Return previous active receipt metadata if this document/ref/batch was already received (and not undone)."""
    clean_h = _clean_hash(doc_hash)
    if len(clean_h) >= 12:
        marker = f"[#{clean_h}]"
        hits = list(s.scalars(
            select(Movement).where(Movement.type == "RECEIVE", Movement.note.contains(marker))
            .order_by(Movement.ts.desc(), Movement.id.desc())
        ))
        if hits:
            rev = stock.reversed_ids(s, [m.id for m in hits])
            active = [m for m in hits if m.id not in rev]
            if active:
                return _duplicate_info(s, "file", active, requested_ref=doc_ref)

    clean_ref = (doc_ref or "").strip()
    norm_ref = norm_doc_ref(clean_ref)
    if len(norm_ref) >= 3:
        candidates = list(s.scalars(
            select(Movement).where(
                Movement.type == "RECEIVE",
                (Movement.ref != "") | Movement.note.like("Belge:%"),
            ).order_by(Movement.ts.desc(), Movement.id.desc())
        ))
        if candidates:
            rev = stock.reversed_ids(s, [m.id for m in candidates])
            matched_ref = []
            for m in candidates:
                if m.id in rev:
                    continue
                if norm_doc_ref(m.ref) == norm_ref or norm_doc_ref(_ref_from_note(m.note)) == norm_ref:
                    matched_ref.append(m)
            if matched_ref:
                return _duplicate_info(s, "doc_ref", matched_ref, requested_ref=clean_ref)

    # Same-day multi-item content guard (catches re-photographing the same paper without a doc_ref)
    if not clean_ref and items and len(items) >= 2:
        target_sig = sorted((int(pid), round(float(qty), 4)) for pid, qty in items)
        cutoff = datetime.now() - timedelta(hours=24)
        recent = list(s.scalars(
            select(Movement).where(
                Movement.type == "RECEIVE",
                Movement.ts >= cutoff,
                Movement.op_id != "",
                Movement.note.contains("[#"),
            ).order_by(Movement.ts.desc(), Movement.id.desc())
        ))
        if recent:
            rev = stock.reversed_ids(s, [m.id for m in recent])
            by_op: dict[str, list[Movement]] = {}
            for m in recent:
                if m.id not in rev:
                    by_op.setdefault(m.op_id, []).append(m)
            for group in by_op.values():
                sig = sorted((int(m.product_id), round(float(m.qty), 4)) for m in group)
                if sig == target_sig:
                    return _duplicate_info(s, "items", group)
    return None


def read_document(content: bytes, filename: str = "") -> list[dict]:
    """Return thumbnails / structured rows / extracted text without persisting the document."""
    if not 0 < len(content) <= MAX_BYTES:
        raise DocumentError("16 MB veya daha küçük bir belge seçin.")
    if not _READ_LIMIT.acquire(blocking=False):
        raise DocumentError("Belge okuma meşgul. Biraz sonra yeniden deneyin.")
    fp = doc_fingerprint(content)
    try:
        if _is_xlsx(content, filename):
            pages = _excel_pages(content)
        elif filename.lower().endswith((".csv", ".tsv", ".txt")):
            pages = _csv_pages(content)
        elif content[:1024].lstrip().startswith(b"%PDF-"):
            pages = _pdf_pages(content)
        else:
            with Image.open(io.BytesIO(content)) as photo:
                if photo.width * photo.height > 32_000_000:
                    raise DocumentError("Fotoğrafın boyutu çok büyük.")
                if photo.format not in {"JPEG", "PNG", "WEBP"}:
                    raise DocumentError("Excel (.xlsx), CSV, PDF, JPG, PNG veya WebP dosyası seçin.")
                pages = [_page(ImageOps.exif_transpose(photo), [], 1)]
        for p in pages:
            p["doc_hash"] = fp
        return pages
    except DocumentError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, zipfile.BadZipFile):
        raise DocumentError("Belge açılamadı. Dosyayı ve varsa PDF parolasını kontrol edin.") from None
    finally:
        _READ_LIMIT.release()


# ---------------------------------------------------------------- Matching engine
def _build_catalog_index(s) -> dict[str, Any]:
    products = {row.id: row for row in s.scalars(select(Product).where(Product.active.is_(True)))}
    by_ifs: dict[str, set[int]] = {}
    by_sku: dict[str, set[int]] = {}
    by_barcode: dict[str, set[int]] = {}
    by_code: dict[str, set[int]] = {}
    by_norm_code: dict[str, set[int]] = {}

    def put(bucket: dict[str, set[int]], raw: Any, pid: int, min_len: int = 3):
        key = str(raw or "").strip().casefold()
        if len(key) >= min_len and pid in products:
            bucket.setdefault(key, set()).add(pid)

    for pid, pr in products.items():
        put(by_ifs, pr.ifs, pid, 4)
        put(by_ifs, pr.ifs_request, pid, 4)
        put(by_sku, pr.sku, pid, 3)
        put(by_code, pr.code, pid, 3)
        nc = catalog.norm_code(pr.code or "")
        if len(nc) >= 4:
            by_norm_code.setdefault(nc, set()).add(pid)
    for bc in s.scalars(select(ProductBarcode)):
        put(by_barcode, bc.code, bc.product_id, 3)
    return {
        "products": products, "ifs": by_ifs, "sku": by_sku,
        "barcode": by_barcode, "code": by_code, "norm_code": by_norm_code,
    }


def _match_one_structured(row: dict[str, Any], idx: dict[str, Any]) -> tuple[Product | None, str]:
    if issue := row.get("match_issue"):
        return None, issue
    products = idx["products"]
    ifs = str(row.get("ifs") or "").strip().casefold()
    code = str(row.get("code") or "").strip()
    name = str(row.get("name") or "").strip()
    line = str(row.get("line") or "").strip()

    # 1. Exact IFS code (column or embedded in name/line)
    ifs_candidates = [ifs] if ifs else []
    if not row.get("ocr"):
        for txt in (code, name, line):
            for m in _IFS_RE.findall(txt):
                ifs_candidates.append(m.casefold())
    ifs_hits = set().union(*(idx["ifs"].get(cand, set()) for cand in ifs_candidates))
    if len(ifs_hits) > 1:
        return None, "Belgedeki ürün kodları çelişiyor"

    ck = code.casefold()
    code_hits: set[int] = set()
    code_kind = ""
    if ck:
        for bucket, label in ((idx["sku"], "Stok kodu"), (idx["barcode"], "Barkod"), (idx["code"], "Model")):
            if hits := bucket.get(ck):
                code_hits.update(hits)
                code_kind = code_kind or label
        nc = catalog.norm_code(code)
        if not code_hits and len(nc) >= 4:
            code_hits = idx["norm_code"].get(nc, set())
            code_kind = "Model"

    if ifs_hits:
        if code_hits and not ifs_hits <= code_hits:
            return None, "Belgedeki ürün kodları çelişiyor"
        return products[next(iter(ifs_hits))], "IFS"
    if len(code_hits) == 1:
        return products[next(iter(code_hits))], code_kind
    if len(code_hits) > 1:
        return None, "Ürün kodu birden fazla kayıtla eşleşiyor"
    if (row.get("ocr") or row.get("edited")) and (code or ifs):
        return None, ""

    # 3. Token scan inside code + name (handles codes embedded inside English/Chinese descriptions!)
    tokens = _TOKEN.findall(f"{code} {name}".casefold())
    token_hits: set[int] = set()
    token_kind = ""
    for bucket, label in ((idx["sku"], "Stok kodu"), (idx["barcode"], "Barkod"), (idx["code"], "Model")):
        hits = set().union(*(bucket.get(tok, set()) for tok in tokens))
        if hits:
            token_hits.update(hits)
            token_kind = token_kind or label
    if len(token_hits) == 1:
        return products[next(iter(token_hits))], token_kind
    if len(token_hits) > 1:
        return None, "Belgedeki ürün kodları çelişiyor"
    norm_hits = set().union(*(idx["norm_code"].get(catalog.norm_code(tok), set())
                              for tok in tokens if len(catalog.norm_code(tok)) >= 5))
    if len(norm_hits) == 1:
        return products[next(iter(norm_hits))], "Model"
    if len(norm_hits) > 1:
        return None, "Ürün kodu birden fazla kayıtla eşleşiyor"

    # 4. Exact product name match
    if name and not row.get("ocr"):
        nk = picklists.key(name)
        name_hits = [pr for pr in products.values() if picklists.key(pr.name or "") == nk and nk]
        if len(name_hits) == 1:
            return name_hits[0], "Ad"

    return None, ""


def _quantity(line, text, column):
    # Packing lists often print EA and the count side by side under one QTY header.
    # A following weight unit identifies the count even when it falls outside the header bounds.
    packing = list(_PACKING_COUNT.finditer(text))
    if packing:
        count = packing[0]
        if len(packing) == 1 and _WEIGHT_UNIT.match(text[count.end():]):
            qty, _ = _parse_qty_unit(count[1])
            return (qty if qty is not None and units.is_whole(qty) else None), "adet"
    if column:
        left, right = column
        cell = " ".join(word for x, width, word in line if left <= x + width / 2 < right)
        return _parse_qty_unit(cell)
    for values in (
        _EXPLICIT_QUANTITY.findall(text),
        [f"{num} {unit}" for num, unit in _INLINE_QUANTITY.findall(text)],
        [f"{num} {unit}" for unit, num in _UNIT_BEFORE_QTY.findall(text)],
    ):
        if values:
            return _parse_qty_unit(values[0]) if len(values) == 1 else (None, "")
    return None, ""


def _photo_table_columns(line):
    """Find the model and quantity cells using the start of adjacent headers."""
    headers = []
    index = 0
    while index < len(line):
        x, width, word = line[index]
        label = _norm_header(word)
        for length in (3, 2):
            phrase = _norm_header(" ".join(item[2] for item in line[index:index + length]))
            if index + length <= len(line) and phrase in _CODE_HEADERS | _IFS_HEADERS | _QUANTITY_HEADERS:
                label = phrase
                index += length - 1
                break
        headers.append((x, width, label))
        index += 1
    qty_headers = [i for i, (_, _, label) in enumerate(headers) if label in _QUANTITY_HEADERS]
    if len(qty_headers) != 1 or len(headers) < 2:
        return None
    qty_index = qty_headers[0]
    model = next((i for i, (_, _, label) in enumerate(headers) if label in _CODE_HEADERS | _IFS_HEADERS), None)
    description = next((i for i, (_, _, label) in enumerate(headers) if label in _DESC_HEADERS), None)
    if model is None and description is None and headers[0][2] not in {"item", "item no", "sıra", "no"}:
        return None

    def bounds(i):
        x, width, _ = headers[i]
        prev_end = sum(headers[i - 1][:2]) if i else x - 4 * width
        next_x = headers[i + 1][0] if i + 1 < len(headers) else x + 5 * width
        return (x + min(prev_end, x)) / 2, (x + width + max(next_x, x + width)) / 2

    return (bounds(qty_index), bounds(model) if model is not None else None,
            bounds(description) if description is not None else None)


def _join_wrapped_ifs(lines):
    """Join complementary IFS fragments aligned in the same column of a PDF table."""
    lines = [list(line) for line in lines]
    for i, line in enumerate(lines):
        prefix = next((word for word in line if _IFS_PREFIX.fullmatch(word[2])), None)
        if not prefix:
            continue
        for j in range(i + 1, min(i + 3, len(lines))):
            nearby = [word for word in lines[j] if abs(word[0] - prefix[0]) <= prefix[1] / 3]
            if not nearby:
                continue
            suffix = next((word for word in nearby if _IFS_SUFFIX.fullmatch(word[2])), None)
            if not suffix:
                break
            candidates = [k for k in range(i, j + 1)
                          if any(pattern.search(" ".join(word[2] for word in lines[k]))
                                 for pattern in (_INLINE_QUANTITY, _PACKING_COUNT))]
            dest = candidates[0] if len(candidates) == 1 else i
            line.remove(prefix)
            lines[j].remove(suffix)
            lines[dest].append((prefix[0], max(prefix[1], suffix[1]), prefix[2] + suffix[2]))
            lines[dest].sort(key=lambda word: word[0])
            break
    return lines


def _review_line(row, product, kind):
    qty = row.get("qty")
    if qty is not None and not isinstance(qty, (int, float)):
        qty, _ = _parse_qty_unit(qty)
    doc_qty = qty
    doc_unit = str(row.get("unit") or "")
    unit = product.unit if product else _norm_unit(doc_unit) or "adet"
    matched = product is not None
    issue = "" if matched else kind
    if (matched and (row.get("ocr") or row.get("edited")) and doc_unit
            and _norm_unit(unit) != _norm_unit(doc_unit)):
        qty = None
        issue = "Belge birimi ile stok birimi farklı. Miktarı stok biriminde girin."
    if qty is not None and units.is_count_unit(unit) and not units.is_whole(qty):
        qty = None
    return {
        "id": product.id if matched else None,
        "sku": (product.sku or "") if matched else "",
        "name": (product.name or product.code) if matched else
                str(row.get("name") or row.get("code") or row.get("ifs") or ""),
        "qty": qty, "unit": unit, "decimals": units.decimals_for(unit),
        "page": int(row.get("page") or 1), "line": str(row.get("line") or ""),
        "match_kind": kind if matched else "", "match_issue": issue,
        "doc_code": str(row.get("code") or ""), "doc_ifs": str(row.get("ifs") or ""),
        "doc_name": str(row.get("name") or ""), "doc_unit": doc_unit, "doc_qty": doc_qty,
    }


def correct_draft_row(s, fields: dict[str, Any], product_id: int | None = None) -> dict[str, Any]:
    """Validate and match a user's draft correction without creating catalog or stock records."""
    row = {key: str(fields.get(key) or "").strip() for key in ("name", "code", "ifs", "unit")}
    if any(len(row[key]) > limit for key, limit in (("name", 240), ("code", 120), ("ifs", 40), ("unit", 24))):
        raise DocumentError("Belge satırındaki alanlardan biri çok uzun.")
    if not any(row[key] for key in ("name", "code", "ifs")):
        raise DocumentError("Ürün adı, model veya IFS kodundan en az birini girin.")
    if row["ifs"] and not _IFS_RE.fullmatch(row["ifs"]):
        raise DocumentError("IFS kodunu örnekteki biçimde girin.")
    raw_qty = fields.get("qty")
    if raw_qty is not None and str(raw_qty).strip():
        value = str(raw_qty).strip()
        if not re.fullmatch(r"\d+(?:[.,]\d{1,3})?", value):
            raise DocumentError("Miktarı sayı olarak girin (en fazla üç ondalık basamak).")
        qty, _ = _parse_qty_unit(float(value.replace(",", ".")))
        if qty is None:
            raise DocumentError("Miktar 0'dan büyük ve en fazla 10.000.000 olmalı.")
        if (row["unit"] and (units.is_count_unit(row["unit"]) or units.is_count_unit(_norm_unit(row["unit"])))
                and not units.is_whole(qty)):
            raise DocumentError("Seçilen birim için tam sayı miktar girin.")
        row["qty"] = qty
    row["edited"] = True
    if product_id:
        product = s.get(Product, product_id)
        if product is None or not product.active:
            raise DocumentError("Seçili ürün pasif veya bulunamadı. Ürünü yeniden eşleştirin.")
        kind = "Elle"
    else:
        product, kind = _match_one_structured(row, _build_catalog_index(s))
    return _review_line(row, product, kind)


def match_structured_rows(
    s,
    structured_rows: list[dict[str, Any]],
    pages: list[dict] | None = None,
    doc_ref: str = "",
    doc_hash: str = "",
) -> dict[str, Any]:
    """Match structured invoice/packing-list lines against the active catalog, keeping unmatched lines visible."""
    idx = _build_catalog_index(s)
    matched: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []

    for row in structured_rows:
        pr, kind = _match_one_structured(row, idx)
        if pr is None and row.get("ocr") and not (row.get("code") or row.get("ifs") or kind):
            continue
        (matched if pr is not None else unmatched).append(_review_line(row, pr, kind))
    clean_pages = [{k: v for k, v in p.items() if k not in ("lines", "table_rows")} for p in (pages or [])]
    fp = _clean_hash(doc_hash) or _extract_doc_hash(pages)
    preview_items = [(r["id"], float(r["qty"])) for r in matched if r.get("id") and r.get("qty") and float(r["qty"]) > 0]
    duplicate = find_duplicate_receipt(s, doc_hash=fp, doc_ref=doc_ref, items=preview_items)
    return {
        "pages": clean_pages,
        "rows": matched,
        "unmatched": unmatched,
        "unit_choices": UNITS,
        "doc_ref": doc_ref,
        "doc_hash": fp,
        "duplicate": duplicate,
    }


def review_document(s, pages):
    """Match active IFS, SKU, model and supplier barcode tokens across Excel, CSV, PDF, or OCR pages. No stock writes."""
    if any(p.get("table_rows") for p in pages):
        all_rows = [r for p in pages for r in (p.get("table_rows") or [])]
        return match_structured_rows(s, all_rows, pages)

    structured = []
    for page in pages:
        qty_column = model_column = desc_column = None
        for line in _join_wrapped_ifs(page["lines"]):
            words = [word for _, _, word in line]
            if _is_summary_row(words):
                continue
            columns = _photo_table_columns(line) if not any(c.isdigit() for word in words for c in word) else None
            if columns:
                qty_column, model_column, desc_column = columns
                continue
            raw = " ".join(words)
            ifs_codes = list(dict.fromkeys(_IFS_RE.findall(raw)))
            ifs = ifs_codes[0] if len(ifs_codes) == 1 else ""
            issue = "Belgedeki ürün kodları çelişiyor" if len(ifs_codes) > 1 else ""
            model = " ".join(word for x, w, word in line
                             if model_column and model_column[0] <= x + w / 2 < model_column[1])
            if model == ifs:
                model = ""
            if model.casefold() in _SKIP_ROW_WORDS:
                continue
            qty, unit = _quantity(line, raw, qty_column)
            if model and qty is None and not any(c.isdigit() for c in model) and not re.search(r"[./_-]", model):
                # Keep recognized codes with missing counts, while ignoring footer text in the model column.
                model = ""
            if not model and not model_column and not ifs:
                count = _PACKING_COUNT.search(raw)
                if count and _WEIGHT_UNIT.match(raw[count.end():]):
                    prefix = _TOKEN.findall(raw[:count.start()])
                    if prefix and len(prefix[-1]) >= 4 and any(c.isdigit() for c in prefix[-1]):
                        model = prefix[-1]
            description = " ".join(word for x, w, word in line
                                   if desc_column and desc_column[0] <= x + w / 2 < desc_column[1])
            if ifs and not description:
                description = raw.partition(ifs)[2]
                quantity = (_INLINE_QUANTITY.search(description) or _PACKING_COUNT.search(description))
                description = (description[:quantity.start()] if quantity else description).strip()
            codes = ""
            if not (model or ifs):
                quantity_pattern = _PACKING_COUNT.search(raw)
                if quantity_pattern:
                    codes = raw[:quantity_pattern.start()]
                else:
                    codes = (" ".join(word for x, w, word in line
                                      if not qty_column[0] <= x + w / 2 < qty_column[1])
                             if qty_column else _UNIT_BEFORE_QTY.sub("", _INLINE_QUANTITY.sub(
                                 "", _EXPLICIT_QUANTITY.sub("", raw))))
            if model or ifs or codes or issue:
                structured.append({"code": model, "ifs": ifs, "name": description or codes, "qty": qty, "unit": unit,
                                   "page": page["number"], "line": raw, "ocr": True, "match_issue": issue})
    return match_structured_rows(s, structured, pages)



# ---------------------------------------------------------------- Gemini Vision AI & Paste parsers
AI_DOCUMENT_BROWSER_URL = "https://gemini.google.com/"
AI_DOCUMENT_PROMPT = (
    "Bu fatura / paket listesi / irsaliye görsellerindeki TÜM malzeme kalemlerini çıkar ve SADECE geçerli JSON dön.\n"
    "Kurallar:\n"
    "- TOTAL / Toplam / Ara Toplam / Paket sayısı / Ağırlık (N.W., G.W., CBM) / Fiyat sütunlarını ALMA.\n"
    "- Her malzeme satırında varsa IFS/Müşteri kodunu (ör. 1-03-15-00000-01350) 'ifs', üretici/model/malzeme kodunu 'code', "
    "açıklamayı (Çince varsa İngilizce veya Türkçe açıklamayı tercih et, satır açıklamasını ekle) 'name', "
    "miktarı sayı olarak 'qty', birimi (EA/PC/Adet→adet, m/metre→m, kg→kg) 'unit' olarak yaz.\n"
    "- QTY sütunundaki adedi ayrı okuyun. Örneğin 'EA 10 KGS 6.642' satırında qty=10, unit='adet'.\n"
    "- Bölünmüş IFS kodunu aynı satırdaki parçalarından birleştir. Belirsiz adedi null, belirsiz kodu boş bırak.\n"
    "- Belgede fatura/irsaliye/sipariş numarası görünüyorsa 'doc_ref' alanına yaz.\n"
    'JSON biçimi:\n'
    '{\n'
    '  "doc_ref": "İrsaliye / Fatura No (yoksa boş)",\n'
    '  "items": [\n'
    '    {"code": "Model veya Malzeme Kodu", "ifs": "IFS kodu (yoksa boş)", "name": "Malzeme tanımı", "qty": 10, "unit": "adet", "page": 1}\n'
    '  ]\n'
    '}'
)


def _gemini_vision_post(api_key: str, model: str, payload: dict[str, Any], timeout: int = 75) -> dict[str, Any]:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{urllib.parse.quote(model, safe='.-_')}:generateContent"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            result = json.loads(resp.read().decode("utf-8", errors="replace"))
            if not isinstance(result, dict):
                raise DocumentError("Gemini geçerli bir belge yanıtı göndermedi.")
            return result
    except urllib.error.HTTPError as err:
        if err.code == 429:
            raise DocumentError("Gemini kullanım sınırına ulaşıldı. Belgeyi tarayıcıda okuyabilirsiniz.") from None
        if err.code in (401, 403):
            raise DocumentError("Gemini API erişimi reddedildi. Belgeyi tarayıcıda okuyabilirsiniz.") from None
        raise DocumentError(f"Google AI hatası ({err.code}).") from None
    except urllib.error.URLError as err:
        raise DocumentError(f"Google AI bağlantısı kurulamadı: {err.reason}") from None
    except TimeoutError:
        raise DocumentError("Google AI yanıt vermedi (zaman aşımı).") from None
    except json.JSONDecodeError:
        raise DocumentError("Gemini geçerli bir belge yanıtı göndermedi.") from None


def vision_config(s) -> tuple[str, str]:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip() or get_setting(s, "ai_api_key", "").strip()
    model = (os.environ.get("GEMINI_MODEL", "").strip() or get_setting(s, "ai_model", "").strip()
             or "gemini-2.5-flash")
    return api_key, model


def request_ai_text(pages: list[dict], api_key: str, model: str) -> str:
    """Read document images without holding a database session during the network request."""
    images = [p for p in pages if p.get("image")][:MAX_AI_PAGES]
    if not images:
        raise DocumentError("AI ile okunacak belge görseli yok — PDF veya fotoğraf seçin.")
    if not api_key:
        raise DocumentError("Gemini API anahtarı tanımlı değil — 'Tablo / yanıt yapıştır' ile API anahtarsız aktarabilirsiniz.")
    parts: list[dict[str, Any]] = [{"text": AI_DOCUMENT_PROMPT}]
    for p in images:
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": p["image"]}})
    data = _gemini_vision_post(api_key, model, {
        "contents": [{"parts": parts}],
        "generationConfig": {"temperature": 0},
    }, timeout=75)
    cands = data.get("candidates") or []
    if not cands:
        raise DocumentError("Google AI belgeden satır çıkaramadı.")
    reply = "\n".join(str(x["text"]) for x in ((cands[0].get("content") or {}).get("parts") or []) if x.get("text"))
    if not reply.strip():
        raise DocumentError("Google AI belgeden satır çıkaramadı.")
    return reply


def extract_with_ai(s, pages: list[dict]) -> dict[str, Any]:
    """Read document images and prepare matching candidates for review."""
    return parse_pasted_document(s, request_ai_text(pages, *vision_config(s)), pages=pages)


def parse_pasted_document(s, raw_text: str, pages: list[dict] | None = None, doc_hash: str = "") -> dict[str, Any]:
    """Parse pasted Gemini JSON, Markdown table, or Excel TSV/CSV into matched & unmatched receipt lines."""
    text = (raw_text or "").strip()
    if not text:
        raise DocumentError("Yapıştırılan metin boş.")
    fp = _extract_doc_hash(pages) or _clean_hash(doc_hash) or _paste_fingerprint(text)
    obj = product_ai._extract_json_block(text)
    if obj is not None and isinstance(obj.get("items"), list):
        structured = []
        for it in obj["items"]:
            if not isinstance(it, dict):
                continue
            qty, unit = _parse_qty_unit(it.get("qty"), it.get("unit", ""))
            code = str(it.get("code") or "").strip()
            ifs = str(it.get("ifs") or "").strip()
            name = str(it.get("name") or "").strip()
            if not (code or ifs or name):
                continue
            structured.append({
                "code": code, "ifs": ifs, "brand": str(it.get("brand") or "").strip(),
                "name": name, "qty": qty, "unit": unit, "page": int(it.get("page") or 1),
                "line": " · ".join(x for x in (ifs, code, name, f"{qty:g} {unit}".strip() if qty else "") if x),
            })
        return match_structured_rows(
            s, structured, pages=pages, doc_ref=str(obj.get("doc_ref") or "").strip(), doc_hash=fp,
        )

    # Markdown table or TSV / CSV paste
    lines = [ln for ln in text.splitlines() if ln.strip() and not re.fullmatch(r"[\s|:\-]+", ln)]
    if any("|" in ln for ln in lines[:5]):
        matrix = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines if "|" in ln]
    else:
        sample = "\n".join(lines[:10])
        delim = "\t" if "\t" in sample else (";" if sample.count(";") >= sample.count(",") else ",")
        matrix = list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delim))
    structured = _parse_matrix_rows(matrix, page_num=1)
    if not structured:
        raise DocumentError("Yapıştırılan metinde geçerli malzeme tablosu veya JSON bulunamadı.")
    return match_structured_rows(s, structured, pages=pages, doc_hash=fp)


# ---------------------------------------------------------------- Atomic batch receipt commit
def commit_batch(
    s,
    items: list[dict[str, Any]],
    wh: str = "ANA",
    user: str = "",
    doc_ref: str = "",
    doc_hash: str = "",
) -> dict[str, Any]:
    """Receive multiple approved invoice/packing-list items atomically under one op_id."""
    if wh not in ("ANA", "KUCUK"):
        raise DocumentError("Geçersiz depo.")
    if not isinstance(items, list) or not items:
        raise DocumentError("Mal kabul yapılacak satır seçilmedi.")

    prepared: list[tuple[Product, float, date | None]] = []
    for idx, it in enumerate(items, 1):
        try:
            pid = int(it["product_id"])
            raw_qty = float(str(it["qty"]).replace(",", "."))
            if not math.isfinite(raw_qty) or not 0 < raw_qty <= 10_000_000:
                raise ValueError
            qty = units.norm(raw_qty)
        except (KeyError, TypeError, ValueError):
            raise DocumentError(f"{idx}. satırda geçersiz ürün veya miktar.") from None
        pr = s.get(Product, pid)
        if pr is None or not pr.active:
            raise DocumentError(f"{idx}. satırdaki ürün bulunamadı veya pasif.")
        if qty <= 0:
            raise DocumentError(f"{pr.sku}: miktar 0'dan büyük olmalı.")
        if units.is_count_unit(pr.unit) and not units.is_whole(raw_qty):
            raise DocumentError(f"{pr.sku} ({pr.unit}): tam sayı miktar girin.")
        exp_raw = str(it.get("expiry") or "").strip()
        exp = None
        if exp_raw:
            try:
                exp = date.fromisoformat(exp_raw[:10])
            except ValueError:
                raise DocumentError(f"{pr.sku}: geçersiz SKT ({exp_raw}).") from None
        prepared.append((pr, qty, exp))

    clean_ref = (doc_ref or "").strip()[:60]
    clean_h = _clean_hash(doc_hash)
    dup = find_duplicate_receipt(
        s,
        doc_hash=clean_h,
        doc_ref=clean_ref,
        items=[(pr.id, qty) for pr, qty, _ in prepared],
    )
    if dup:
        raise DocumentError(dup["message"])

    op_id = uuid.uuid4().hex
    tag = f" [#{clean_h}]" if len(clean_h) >= 12 else ""
    ref_val = clean_ref or (f"DOC-{clean_h[:12].upper()}" if len(clean_h) >= 12 else "")
    note = ((f"Belge: {clean_ref}" if clean_ref else "Mal kabul belgesi") + tag)[:200]
    first_mid = None
    total_qty = 0.0
    with s.begin_nested():
        for pr, qty, exp in prepared:
            mv = stock.receive(s, pr.id, qty, wh, batch=None, user=user, op_id=op_id, ref=ref_val, note=note, expiry=exp)
            if first_mid is None:
                first_mid = mv.id
            total_qty += qty

        if first_mid is None:
            first_mid = s.scalar(select(Movement.id).where(Movement.op_id == op_id).order_by(Movement.id).limit(1))
        lots = stock.new_lots_of_op(s, op_id)
    return {
        "count": len(prepared),
        "total_qty": units.norm(total_qty),
        "movement_id": first_mid,
        "op_id": op_id,
        "lots": lots,
        "doc_hash": clean_h,
        "text": f"{len(prepared)} kalem mal kabul kaydedildi · {stock.receiving_address(wh)}",
    }
