# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Label drawing: preview, PDF and printer use the same code (what is on screen is what gets printed).

The QR is drawn module by module as vectors (never blurry, small PDF, memory independent of the page count).
"""
from dataclasses import replace
from io import BytesIO

from PyQt6.QtCore import QMarginsF, QRectF, QSizeF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen

from ..services.label_content import (CARD_KINDS, card_fields, card_layout, code128, label_barcode, label_kind,
                                      label_lines, label_logo, label_qr, simple_layout, thermal_logo)
from ..services.label_content import qr_matrix as _qr_matrix
from ..services.label_templates import A4_H, A4_W, LabelTemplate

FONT = "Arial"


def draw_qr(p: QPainter, x: float, y: float, side: float, payload: str) -> float:
    """Draws the QR and returns the edge length used. The module size is rounded to a whole multiple of the device dot:
    on a thermal printer (203 dpi = 8 dots/mm) fractional modules print unevenly and hurt readability."""
    m = _qr_matrix(payload)
    n = len(m) + 8
    cell = side / n
    if cell >= 1:
        cell = float(int(cell))
        x, y = round(x), round(y)
        side = cell * n
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("black"))
    x, y = x + 4 * cell, y + 4 * cell
    for r, row in enumerate(m):
        c = 0
        while c < len(row):               # draw consecutive modules on the same row as one rectangle
            if row[c]:
                start = c
                while c < len(row) and row[c]:
                    c += 1
                p.drawRect(QRectF(x + start * cell, y + r * cell, (c - start) * cell + 0.01, cell + 0.01))
            else:
                c += 1
    p.restore()
    return side


def draw_barcode(p: QPainter, rect: QRectF, text: str, mod: float | None = None):
    """Code 128 barcode. With mod: at that module width (rect = barcode area incl. quiet zones); without: centred with the
    widest whole-dot module that fits in rect."""
    widths = code128(text)
    modules = sum(widths) + 20                          # quiet zone of 10 modules each
    if mod is None:
        mod = rect.width() / modules
        if mod >= 1:
            mod = float(int(mod))
    x = rect.x() + (rect.width() - mod * (modules - 20)) / 2
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("black"))
    bar = True
    for w in widths:
        if bar:
            p.drawRect(QRectF(round(x) if mod >= 1 else x, rect.y(), w * mod, rect.height()))
        x += w * mod
        bar = not bar
    p.restore()


def _font(pt: float, bold=False, dpi: float = 72) -> QFont:
    f = QFont(FONT)
    f.setPixelSize(max(1, round(pt / 72 * dpi)))
    f.setBold(bold)
    return f


def _fit(text: str, pt: float, bold: bool, width: float, dpi: float, min_pt: float) -> tuple[QFont, str]:
    """Shrink until it fits the width; if it still does not fit at the smallest size, cut the end with '…'."""
    size = pt
    while size > min_pt:
        f = _font(size, bold, dpi)
        if QFontMetricsF(f).horizontalAdvance(text) <= width:
            return f, text
        size -= 0.5
    f = _font(min_pt, bold, dpi)
    return f, QFontMetricsF(f).elidedText(text, Qt.TextElideMode.ElideRight, width)


BLUE = "#1E6FD0"                                             # top-left stripe of the card (colour print)


def draw_label(p: QPainter, rect: QRectF, t: LabelTemplate, d: dict, dpi: float):
    """rect in device units (by dpi). d: kind, payload, sku, name, batch, qty_text, maker, location, expiry
    | title (location)."""
    draw = _draw_item if label_kind(d) in CARD_KINDS else _draw_simple
    if not t.logo_png or d.get("kind") == "test":
        return draw(p, rect, t, d, dpi)
    mm = dpi / 25.4
    logo, x, y, band = label_logo(t, rect.width(), rect.height(), mm)
    buf = BytesIO()
    (thermal_logo(logo) if t.thermal else logo).save(buf, format="PNG")
    p.save()
    p.setClipRect(rect)
    p.fillRect(rect, QColor("white"))
    draw(p, rect.adjusted(0, band, 0, 0), replace(t, border=False), d, dpi)
    p.drawImage(QRectF(rect.x() + x, rect.y() + y, logo.width, logo.height), QImage.fromData(buf.getvalue()))
    if t.border:
        stroke = max(1.0, 0.25 * mm)
        p.setPen(QPen(QColor("black" if t.thermal else "#D0D5DD"), stroke))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(rect.adjusted(stroke / 2, stroke / 2, -stroke / 2, -stroke / 2))
    p.restore()


def _draw_item(p: QPainter, rect: QRectF, t: LabelTemplate, d: dict, dpi: float):
    """Product / lot label (card): blue stripe + large stock code at top left, QR (info) at top right, product name, thin
    divider, LOT NO · QTY · EXP columns, left-aligned lot barcode at the bottom with its text below."""
    mm = dpi / 25.4
    th = bool(t.thermal)
    ink = QColor("#000000" if th else "#1A1F2C")
    cap = QColor("#000000" if th else "#6B7280")
    accent = QColor("#000000" if th else BLUE)
    bc = label_barcode(t, d)
    modules = sum(code128(bc)) + 20 if bc else 0
    F = card_fields(t, d)
    L = card_layout(rect.width(), rect.height(), mm, modules, len(F["cols"]), th, t,
                    module_cap=10 if t.method == "zpl" else None)
    ox, oy = rect.x(), rect.y()
    R = lambda b: QRectF(ox + b[0], oy + b[1], b[2], b[3])
    left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter

    def text(box, s, k, bold, color, min_pt=4.0):
        if not s:
            return
        r = R(box)
        f, txt = _fit(s, r.height() / dpi * 72 * k, bold, r.width(), dpi, min_pt)
        if th:
            f.setStyleStrategy(QFont.StyleStrategy.NoAntialias)
        p.setFont(f)
        p.setPen(color)
        p.drawText(r, left, txt)

    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, not th)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, not th)
    p.fillRect(rect, QColor("white"))
    lw = L["line"]
    card = rect.adjusted(lw / 2, lw / 2, -lw / 2, -lw / 2)
    from PyQt6.QtGui import QPainterPath
    path = QPainterPath()
    path.addRoundedRect(card, L["radius"], L["radius"])
    p.save()                                                 # the blue stripe sits in the card's corner (clipped)
    p.setClipPath(path)
    tab = R(L["tab"])
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(accent)
    p.drawRoundedRect(tab.adjusted(-L["radius"], -L["radius"], 0, 0), L["radius"], L["radius"])
    p.restore()
    if t.border:
        p.setPen(QPen(QColor("#000000" if th else "#D0D5DD"), lw))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
    text(L["sku"], F["sku"], 0.80, True, ink, 5)
    if F["sku"]:
        text(L["sku_cap"], F["code_caption"], 0.78, False, cap)
    qx, qy, qs = L["qr"]
    draw_qr(p, ox + qx, oy + qy, qs, label_qr(t, d))
    text(L["company"], F["company"], 0.80, True, accent, 4.5)
    if F["name"]:
        if not F["company"]:
            text(L["name_cap"], "ÜRÜN", 0.78, False, cap)
        text(L["name"], F["name"], 0.80, True, ink, 4.5)
    text(L["maker"], F["maker"], 0.78, False, cap)
    p.fillRect(R(L["rule"]), QColor("#000000" if th else "#E4E7EC"))
    for (cx, cy, cw, ch, vh), (c_lab, c_val) in zip(L["cols"], F["cols"]):
        text((cx, cy, cw, ch), c_lab, 0.80, False, cap)
        text((cx, cy + ch, cw, vh), c_val, 0.80, True, ink, 4.5)
    if L["bc"]:
        bx, by, bw, bh, mod = L["bc"]
        draw_barcode(p, QRectF(ox + bx, oy + by, bw, bh), bc, mod)
        text(L["bc_text"], bc, 0.82, False, cap)
    if F["date"]:
        r = R(L["date"])
        f, txt = _fit(F["date"], r.height() / dpi * 72 * 0.8, False, r.width(), dpi, 4)
        p.setFont(f)
        p.setPen(cap)
        p.drawText(r, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, txt)
    p.restore()


def _draw_simple(p: QPainter, rect: QRectF, t: LabelTemplate, d: dict, dpi: float):
    """Location, equipment and test label: QR + the chosen lines (the first one large, on up to three lines)."""
    mm = dpi / 25.4
    bc = label_barcode(t, d)
    L = simple_layout(t, rect.width(), rect.height(), mm, bool(bc))
    pad, top = L["pad"], QRectF(rect.x(), rect.y(), rect.width(), L["top"])
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    p.fillRect(rect, QColor("white"))
    if t.border or d.get("kind") == "test":
        p.setPen(QPen(QColor("#000000"), max(1.0, 0.25 * mm)))
        p.drawRect(rect.adjusted(0.5, 0.5, -0.5, -0.5))
    if bc:
        draw_barcode(p, QRectF(rect.x() + pad, rect.bottom() - pad - L["bar"], rect.width() - 2 * pad, L["bar"]), bc)
    lines = label_lines(t, d)
    if not lines:                                              # only the QR: in the middle
        side = L["qr"]
        draw_qr(p, top.x() + (top.width() - side) / 2, top.y() + (top.height() - side) / 2, side, d["payload"])
        p.restore()
        return
    side = draw_qr(p, top.x() + pad, top.y() + (top.height() - L["qr"]) / 2, L["qr"], d["payload"])
    tx = rect.x() + pad + side + pad
    tw, room = rect.right() - pad - tx, top.height() - 2 * pad
    wrap = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap)
    # the other lines first (those that do not fit, from the bottom, are skipped), then the title in what is left
    small, used = [], 0.0
    for text, pt, bold, color in lines[1:]:
        f, txt = _fit(text, pt, bold, tw, dpi, min(pt, 5.5))
        h = QFontMetricsF(f).height() * 1.08
        if used + h > room * 0.6:
            break
        small.append((f, txt, color, h))
        used += h
    text, size, bold, color = lines[0]
    while True:
        font = _font(size, bold, dpi)
        m = QFontMetricsF(font)
        words = max((m.horizontalAdvance(w) for w in text.split()), default=0)
        box = m.boundingRect(QRectF(0, 0, tw, 1e6), wrap, text)
        if size <= 5 or (words <= tw and box.height() <= min(room - used, m.height() * 3.2)):
            break
        size -= 0.5
    th = min(box.height(), room - used)
    if words > tw:                                             # one very long word: shortened
        text, th = m.elidedText(text, Qt.TextElideMode.ElideRight, tw), m.height()
    y = top.y() + (top.height() - th - used) / 2
    # thermal: no grey (the head either prints or not → grey comes out dotted / blurry), anti-aliasing off
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, not t.thermal)

    def draw(f, color, h, txt):
        nonlocal y
        if t.thermal:
            f.setStyleStrategy(QFont.StyleStrategy.NoAntialias)
        p.setFont(f)
        p.setPen(QColor("#000000" if t.thermal else color))
        p.drawText(QRectF(tx, y, tw, h), wrap, txt)
        y += h
    p.setClipRect(QRectF(tx, top.y(), tw + 1, top.height()))
    draw(font, color, th, text)
    for f, txt, c, h in small:
        draw(f, c, h, txt)
    p.restore()


def _cells(t: LabelTemplate, dpi: float) -> list[QRectF]:
    mm = dpi / 25.4
    if t.sheet != "A4":
        return [QRectF(0, 0, t.w_mm * mm, t.h_mm * mm)]
    return [QRectF((t.margin_left_mm + c * (t.w_mm + t.gap_x_mm)) * mm, (t.margin_top_mm + r * (t.h_mm + t.gap_y_mm)) * mm,
                   t.w_mm * mm, t.h_mm * mm) for r in range(t.rows) for c in range(t.cols)]


def paint_pages(device, t: LabelTemplate, items: list[dict], dpi: float, start_at: int = 0):
    """Lay items out on pages. start_at: how many labels to skip on the first A4 page (partly used sheet)."""
    p = QPainter(device)
    if not p.isActive():
        raise RuntimeError("Etiket çıktısı başlatılamadı")
    cells = _cells(t, dpi)
    slots = [None] * (start_at % len(cells) if t.sheet == "A4" else 0) + list(items)
    for i, d in enumerate(slots):
        k = i % len(cells)
        if i and k == 0:
            if not device.newPage():
                p.end()
                raise RuntimeError("Etiket sayfası oluşturulamadı")
        if d is not None:
            if t.sheet == "roll":
                p.save()
                _roll_transform(p, t, dpi)
                draw_label(p, cells[k], t, d, dpi)
                p.restore()
            else:
                draw_label(p, cells[k], t, d, dpi)
    if not p.end():
        raise RuntimeError("Etiket çıktısı tamamlanamadı")


def _roll_transform(p: QPainter, t: LabelTemplate, dpi: float):
    """Offset and rotation on roll labels: the label is rotated around the page centre."""
    mm = dpi / 25.4
    pw, ph = t.page_mm
    p.translate(t.offset_x_mm * mm, t.offset_y_mm * mm)
    if t.rotate:
        p.translate(pw * mm / 2, ph * mm / 2)
        p.rotate(t.rotate)
        p.translate(-t.w_mm * mm / 2, -t.h_mm * mm / 2)


def _setup(device, t: LabelTemplate):
    if t.sheet == "A4":
        device.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    else:
        pw, ph = t.page_mm
        device.setPageSize(QPageSize(QSizeF(pw, ph), QPageSize.Unit.Millimeter, f"Etiket {pw:g}x{ph:g}",
                                     QPageSize.SizeMatchPolicy.ExactMatch))
    # orientation explicitly portrait: otherwise a label wider than tall (100×50) is rotated by some drivers
    device.setPageOrientation(QPageLayout.Orientation.Portrait)
    device.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)


def save_pdf(path: str, t: LabelTemplate, items: list[dict], start_at: int = 0) -> int:
    w = QPdfWriter(path)
    dpi = t.dpi if t.sheet == "roll" else 300          # roll: same as the printer's dot grid (equal QR modules)
    w.setResolution(dpi)
    w.setTitle("Etiketler")
    _setup(w, t)
    paint_pages(w, t, items, dpi, start_at)
    per = t.per_page
    return -(-(len(items) + (start_at % per if t.sheet == "A4" else 0)) // per)


def print_labels(parent, t: LabelTemplate, items: list[dict], start_at: int = 0) -> bool:
    """With roll + ZPL the Windows driver is bypassed and the commands go straight (RAW) to the printer."""
    if t.sheet == "roll" and t.method == "zpl":
        from ..services import rawprint, zpl
        printer = t.printer or rawprint.default_printer()
        rawprint.send_raw(printer, zpl.render(t, items).encode("utf-8"), "Etiketler")
        return True
    from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
    pr = QPrinter(QPrinter.PrinterMode.HighResolution)
    if t.sheet == "roll":
        pr.setResolution(t.dpi)                          # the printer's real dot grid if the driver supports it
    _setup(pr, t)
    pr.setFullPage(True)
    if not QPrintDialog(pr, parent).exec():
        return False
    _setup(pr, t)                                        # size again if another printer was chosen in the dialog
    pr.setFullPage(True)
    paint_pages(pr, t, items, pr.resolution(), start_at)
    return True


def print_to_queue(t: LabelTemplate, items: list[dict], skip: int, printer: str):
    """Web users select an installed queue in their browser instead of a dialog on the host PC."""
    from PyQt6.QtPrintSupport import QPrinter
    from ..services import rawprint, zpl
    if t.sheet == "roll" and t.method == "zpl":
        rawprint.send_raw(printer, zpl.render(t, items).encode("utf-8"), "Etiketler")
        return
    pr = QPrinter(QPrinter.PrinterMode.HighResolution)
    pr.setPrinterName(printer)
    if not pr.isValid() or pr.printerName() != printer or pr.outputFormat() != QPrinter.OutputFormat.NativeFormat:
        raise ValueError("Yazıcı açılamadı")
    if t.sheet == "roll":
        pr.setResolution(t.dpi)
    pr.setFullPage(True)
    _setup(pr, t)
    paint_pages(pr, t, items, pr.resolution(), skip)


def preview(t: LabelTemplate, d: dict, px_per_mm: float = 5.0) -> QImage:
    """Preview of a single label."""
    dpi = px_per_mm * 25.4
    img = QImage(int(t.w_mm * px_per_mm) + 2, int(t.h_mm * px_per_mm) + 2, QImage.Format.Format_RGB32)
    img.fill(QColor("#ffffff"))
    p = QPainter(img)
    draw_label(p, QRectF(1, 1, t.w_mm * px_per_mm, t.h_mm * px_per_mm), t, d, dpi)
    p.end()
    return img


def sheet_preview(t: LabelTemplate, d: dict, px_per_mm: float = 1.0) -> QImage:
    """Small preview of the A4 sheet (to see the layout)."""
    dpi = px_per_mm * 25.4
    img = QImage(int(A4_W * px_per_mm), int(A4_H * px_per_mm), QImage.Format.Format_RGB32)
    img.fill(QColor("#ffffff"))
    p = QPainter(img)
    for r in _cells(t, dpi):
        draw_label(p, r, t, d, dpi)
    p.setPen(QPen(QColor("#98A2B3"), 1))
    p.drawRect(0, 0, img.width() - 1, img.height() - 1)
    p.end()
    return img
