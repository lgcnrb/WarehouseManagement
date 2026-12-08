# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Report layout engine for PDF, printing and print preview.

Drawn with QPainter (not an HTML page), so every page has the same frame:
- page header: company, report title, period / filters, printed at; a coloured rule
- first page: parameter box, highlight cards, bar chart
- the table: column widths measured from the content, long texts wrap, numbers right aligned, status values as coloured
  badges, zebra rows, the column header repeated on every page, grand total on the last row
- notes, then the page footer on every page: app · who · when · row count · "Page x / y"
Reports use portrait A4."""
from datetime import datetime
from functools import lru_cache
from pathlib import Path
import os

from PyQt6.QtCore import QMarginsF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QPageLayout, QPageSize, QPainter, QPen

from ..i18n import t
from ..services import report_builder as rb
from ..services.report_export import cell_text

NUM = {"qty", "money", "pct", "int", "days"}
INK, MUTED, LINE, PRIMARY, BAND, ZEBRA, TOTAL = ("#1D2939", "#667085", "#D0D5DD", "#1E3A8A", "#EEF2FF", "#F8FAFC",
                                                 "#E8ECFD")
TONE = {"danger": ("#B42318", "#FEE4E2"), "warning": ("#B54708", "#FEF0C7"), "success": ("#067647", "#DCFAE6"),
        "primary": ("#1E3A8A", "#E0E7FF"), "muted": ("#475467", "#F2F4F7")}
STATUS_TONE = {"KRİTİK": "danger", "UYARI": "warning", "A": "danger", "B": "warning", "C": "muted", "GEÇTİ": "danger",
               "YAKLAŞTI": "warning", "İYİ": "success", "GECİKTİ": "danger", "YAKLAŞIYOR": "warning",
               "YETERLİ": "success"}
MARGIN_MM = 12
PAD_MM = 1.5                                              # cell padding left / right


@lru_cache(maxsize=1)
def _font_family() -> str:
    family = "Segoe UI"
    if family not in QFontDatabase.families() and os.name == "nt":
        fonts = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Fonts"
        for filename in ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf"):
            QFontDatabase.addApplicationFont(str(fonts / filename))
    return family


def _font(pt: float, bold=False, italic=False) -> QFont:
    f = QFont(_font_family())
    f.setStyleHint(QFont.StyleHint.SansSerif)
    f.setPointSizeF(pt)
    f.setBold(bold)
    f.setItalic(italic)
    return f


def _drop_empty_columns(r: rb.Report) -> rb.Report:
    """Columns with no value in any row ("—" everywhere, e.g. no work orders in the period) are left out of the printed
    page, so the rest stays readable on a portrait page. Nothing changes when every column has data."""
    from dataclasses import replace
    if not r.rows:
        return r
    keep = [i for i, c in enumerate(r.columns)
            if any(row[i] not in (None, "", "—") for row in r.rows)]
    if len(keep) == len(r.columns) or not keep:
        return r
    return replace(r, columns=[r.columns[i] for i in keep], rows=[[row[i] for i in keep] for row in r.rows])


class ReportPrinter:
    def __init__(self, r: rb.Report, who: str = "", company: str = "", app: str = ""):
        from ..config import APP_NAME
        self.r, self.who, self.company, self.app = _drop_empty_columns(r), who, company, app or APP_NAME
        self.stamp = datetime.now()
        self.fs = 7.5                                      # table font (pt): chosen so the table fits portrait

    # ---- page setup ----
    def orientation(self, device=None) -> QPageLayout.Orientation:
        """Reports are always portrait A4; wide tables get a smaller font instead."""
        return QPageLayout.Orientation.Portrait

    def choose_font(self, device) -> float:
        """The largest table font (8 → 6 pt) with which the table fits the portrait page width; text wraps."""
        for fs in (8.0, 7.5, 7.0, 6.5, 6.0, 5.5):
            self.fs = fs
            if self._fits_portrait(device):
                break
        return self.fs

    def setup(self, device):
        device.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        device.setPageOrientation(self.orientation())
        device.setPageMargins(QMarginsF(MARGIN_MM, MARGIN_MM, MARGIN_MM, MARGIN_MM), QPageLayout.Unit.Millimeter)
        self.choose_font(device)

    # ---- measuring ----
    def _fm(self, device, font) -> QFontMetricsF:
        return QFontMetricsF(font, device)

    def _texts(self):
        return [[cell_text(v, c.kind) for v, c in zip(row, self.r.columns)] for row in self.r.rows]

    def _measure(self, device) -> tuple[list[float], list[float]]:
        """Per column: natural width (longest cell on one line) and minimum width (longest single word — codes,
        dates, lot numbers and amounts are never cut; only text between words wraps)."""
        dpi = device.resolution()
        pad = PAD_MM / 25.4 * dpi * 2
        fh, fb = self._fm(device, _font(self.fs, True)), self._fm(device, _font(self.fs))
        texts = self._texts()
        tot = self.r.totals() or []
        nat, mins = [], []
        for i, c in enumerate(self.r.columns):
            head_word = max((fh.horizontalAdvance(w_) for w_ in c.title.split()), default=0)
            w, m = max(head_word, min(fh.horizontalAdvance(c.title), 16 / 25.4 * dpi)), head_word   # titles wrap
            for row in texts[:3000]:
                full = fb.horizontalAdvance(row[i])
                w = max(w, full)
                m = max(m, full if c.kind in NUM or c.kind in ("date", "datetime", "status") else
                        max((fb.horizontalAdvance(x) for x in row[i].split()), default=0))
            if tot and c.total:
                tw = fh.horizontalAdvance(cell_text(tot[i], c.kind))
                w, m = max(w, tw), max(m, tw)
            extra = 2 / 25.4 * dpi if c.kind == "status" else 0
            nat.append(w + pad + extra)
            mins.append(m + pad + extra)
        return nat, mins

    def _natural_widths(self, device) -> list[float]:
        return self._measure(device)[0]

    def _fits_portrait(self, device) -> bool:
        """Fits when every column gets at least its minimum and text columns about 18 mm (longer text wraps)."""
        cap = 18 / 25.4 * device.resolution()      # text columns: wrap rather than shrink the font
        nat, mins = self._measure(device)
        need = sum(max(m, min(w, cap)) if c.kind not in NUM and c.kind not in ("date", "datetime", "status") else m
                   for w, m, c in zip(nat, mins, self.r.columns))         # number / date titles may wrap
        return need <= (210 - 2 * MARGIN_MM) / 25.4 * device.resolution()

    def _widths(self, device, avail: float) -> list[float]:
        """Natural widths; when too wide the text columns give up space down to their longest word (their text
        wraps), when narrower the widest text column gets the rest."""
        nat, mins = self._measure(device)
        total = sum(nat)
        cols = self.r.columns
        if total <= avail:
            text_cols = [i for i, c in enumerate(cols) if c.kind not in NUM and c.kind != "date"]
            target = max(text_cols, key=lambda i: nat[i]) if text_cols else len(nat) - 1
            nat[target] += avail - total
            return nat
        flex = [i for i, c in enumerate(cols) if c.kind not in NUM and c.kind not in ("date", "datetime", "status")]
        w = list(nat)
        for group in (flex, list(range(len(w)))):  # text columns first (wrap), then number titles (wrap)
            for _ in range(60):                    # shave the widest column step by step, never below its minimum
                over = sum(w) - avail
                if over <= 0:
                    break
                cand = [i for i in group if w[i] > mins[i] + 0.5]
                if not cand:
                    break
                i = max(cand, key=lambda k: w[k] - mins[k])
                w[i] = max(mins[i], w[i] - over)
        if sum(w) > avail:                        # cannot fit even at the minimum font: scale (rare)
            scale = avail / sum(w)
            w = [x * scale for x in w]
        else:
            text_cols = flex or list(range(len(w)))
            w[max(text_cols, key=lambda k: w[k])] += avail - sum(w)
        return w

    # ---- drawing ----
    def render(self, device) -> int:
        """Draws the report onto a QPdfWriter / QPrinter (already set up). Returns the number of pages."""
        p = QPainter(device)
        try:
            pages = self._layout(device)
            for n, ops in enumerate(pages):
                if n:
                    device.newPage()
                top = self._header(p, device, n)
                for op in ops:
                    op(p, top)
                self._footer(p, device, n, len(pages))
            return len(pages)
        finally:
            p.end()

    def _page(self, device) -> QRectF:
        lay = device.pageLayout()
        r = lay.paintRectPixels(device.resolution())
        return QRectF(0, 0, r.width(), r.height())

    def _mm(self, device, v: float) -> float:
        return v / 25.4 * device.resolution()

    def _header_height(self, device, first: bool) -> float:
        return self._mm(device, 27 if first else 16)

    def _header(self, p: QPainter, device, n: int) -> float:
        page, mm = self._page(device), lambda v: self._mm(device, v)
        first = n == 0
        y = 0.0
        p.setPen(QColor(MUTED))
        p.setFont(_font(8, True))
        if self.company:
            width = page.width() * 0.55
            company = self._fm(device, _font(8, True)).elidedText(self.company, Qt.TextElideMode.ElideRight, width)
            p.drawText(QRectF(0, y, width, mm(4.5)), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, company)
        p.setFont(_font(7.5))
        p.drawText(QRectF(page.width() * 0.4, y, page.width() * 0.6, mm(4.5)),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{self.app}  ·  {self.stamp:%d.%m.%Y %H:%M}")
        y += mm(5)
        p.setPen(QColor(PRIMARY))
        p.setFont(_font(16 if first else 11, True))
        h = mm(8 if first else 5.5)
        p.drawText(QRectF(0, y, page.width(), h), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.r.title)
        y += h
        if first:
            p.setPen(QColor(MUTED))
            p.setFont(_font(8.5))
            p.drawText(QRectF(0, y, page.width(), mm(8.5)), int(Qt.TextFlag.TextWordWrap), self.r.subtitle)
            y += mm(9)
        y += mm(1)
        p.setPen(QPen(QColor(PRIMARY), mm(0.6)))
        p.drawLine(0, int(y), int(page.width()), int(y))
        return y + mm(3)

    def _footer(self, p: QPainter, device, n: int, total: int):
        page, mm = self._page(device), lambda v: self._mm(device, v)
        y = page.height() - mm(6)
        p.setPen(QPen(QColor(LINE), mm(0.25)))
        p.drawLine(0, int(y), int(page.width()), int(y))
        p.setPen(QColor(MUTED))
        p.setFont(_font(7))
        left = f"{t('Hazırlayan')}: {self.who}" if self.who else self.app
        right = t("{} kayıt").replace("{}", str(len(self.r.rows))) + "  ·  " + t("Sayfa {} / {}").format(n + 1, total)
        fm = self._fm(device, _font(7))
        left_width = max(0, page.width() - fm.horizontalAdvance(right) - mm(6))
        p.drawText(QRectF(0, y + mm(1), left_width, mm(4.5)), Qt.AlignmentFlag.AlignVCenter,
                   fm.elidedText(left, Qt.TextElideMode.ElideRight, left_width))
        p.drawText(QRectF(0, y + mm(1), page.width(), mm(4.5)), Qt.AlignmentFlag.AlignRight |
                   Qt.AlignmentFlag.AlignVCenter, right)

    def _layout(self, device) -> list[list]:
        """Pages as lists of draw operations (each op(p, top) draws relative to the page's content top)."""
        page, mm = self._page(device), lambda v: self._mm(device, v)
        bottom = page.height() - mm(8)                      # footer zone
        pages: list[list] = [[]]
        y = 0.0                                             # offset below the header of the current page

        def avail():
            return bottom - self._header_height(device, len(pages) == 1) - y

        def new_page():
            nonlocal y
            pages.append([])
            y = 0.0

        # highlight cards
        if self.r.kpis:
            h = mm(22)
            kp = list(self.r.kpis)
            gap = mm(3)
            w = (page.width() - gap * (len(kp) - 1)) / len(kp)
            y0 = y

            def draw_kpis(p, top, y0=y0, kp=kp, w=w, h=h, gap=gap):
                for i, (title, value, tone) in enumerate(kp):
                    x = i * (w + gap)
                    fg, bg = TONE.get(tone, TONE["primary"])
                    rect = QRectF(x, top + y0, w, h)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(bg))
                    p.drawRoundedRect(rect, mm(1.5), mm(1.5))
                    p.setBrush(QColor(fg))
                    p.drawRect(QRectF(x, top + y0, mm(1.2), h))
                    p.setPen(QColor(MUTED))
                    p.setFont(_font(7.5))
                    p.drawText(rect.adjusted(mm(3.5), mm(1.5), -mm(2), -h / 2), int(Qt.TextFlag.TextWordWrap), title)
                    p.setPen(QColor(fg))
                    value_box = rect.adjusted(mm(3.5), h / 2 - mm(1.5), -mm(2), -mm(1))
                    font = _font(13 if self._fm(device, _font(13, True)).horizontalAdvance(str(value)) <= value_box.width() else 8.5, True)
                    p.setFont(font)
                    p.drawText(value_box, int(Qt.TextFlag.TextWrapAnywhere) | int(Qt.AlignmentFlag.AlignVCenter), str(value))
            pages[-1].append(draw_kpis)
            y += h + mm(5)

        # bar chart (top 10)
        if self.r.chart and self.r.chart[1]:
            data = self.r.chart[1][:10]
            bar_h, gap = mm(4.6), mm(1.4)
            ch = mm(6) + len(data) * (bar_h + gap)
            if ch > avail():
                new_page()
            y0 = y
            mx = max(v for _, v in data) or 1
            money = any(c.kind == "money" for c in self.r.columns) and "maliyet" in self.r.chart[0].lower()

            def draw_chart(p, top, y0=y0, data=data, mx=mx, bar_h=bar_h, gap=gap, money=money):
                p.setPen(QColor(PRIMARY))
                p.setFont(_font(9, True))
                p.drawText(QRectF(0, top + y0, page.width(), mm(5)), Qt.AlignmentFlag.AlignLeft |
                           Qt.AlignmentFlag.AlignVCenter, self.r.chart[0])
                lab_w, val_w = page.width() * 0.28, mm(26)
                bar_max = page.width() * 0.62 - val_w
                yy = top + y0 + mm(6)
                for name, v in data:
                    p.setPen(QColor(INK))
                    p.setFont(_font(7.5))
                    p.drawText(QRectF(0, yy, lab_w - mm(2), bar_h), Qt.AlignmentFlag.AlignRight |
                               Qt.AlignmentFlag.AlignVCenter, self._fm(device, _font(7.5)).elidedText(
                                   str(name), Qt.TextElideMode.ElideRight, lab_w - mm(2)))
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor("#EEF2F6"))
                    p.drawRoundedRect(QRectF(lab_w, yy, bar_max, bar_h), mm(0.8), mm(0.8))
                    p.setBrush(QColor("#3858E9"))
                    p.drawRoundedRect(QRectF(lab_w, yy, max(mm(0.8), bar_max * v / mx), bar_h), mm(0.8), mm(0.8))
                    p.setPen(QColor(MUTED))
                    p.drawText(QRectF(lab_w + bar_max + mm(2), yy, val_w, bar_h), Qt.AlignmentFlag.AlignLeft |
                               Qt.AlignmentFlag.AlignVCenter, cell_text(v, "money" if money else "qty"))
                    yy += bar_h + gap
            pages[-1].append(draw_chart)
            y += ch + mm(4)

        # the table
        widths = self._widths(device, page.width())
        cols = self.r.columns
        fh, fb, ftot = _font(self.fs, True), _font(self.fs), _font(self.fs, True)
        mh, mb = self._fm(device, fh), self._fm(device, fb)
        pad = mm(PAD_MM)
        line_b = mb.height()

        def lines(text, w, fm):
            """Word-wrapped lines of a cell (at most 4; the rest is elided)."""
            words, out, cur = str(text).split(), [], ""
            for wd in words:
                trial = (cur + " " + wd).strip()
                if fm.horizontalAdvance(trial) <= w - 2 * pad or not cur:
                    cur = trial
                else:
                    out.append(cur)
                    cur = wd
            out.append(cur)
            if len(out) > 4:
                out = out[:4]
                out[-1] = fm.elidedText(out[-1] + " …", Qt.TextElideMode.ElideRight, w - 2 * pad)
            return [fm.elidedText(x, Qt.TextElideMode.ElideRight, w - 2 * pad) for x in out] or [""]

        head_lines = [lines(c.title, w, mh) for c, w in zip(cols, widths)]
        head_h = max(len(x) for x in head_lines) * mh.height() + 2 * pad * 0.8

        def draw_head(p, top, y0):
            x = 0.0
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PRIMARY))
            p.drawRect(QRectF(0, top + y0, sum(widths), head_h))
            p.setFont(fh)
            p.setPen(QColor("#FFFFFF"))
            for c, w, ls in zip(cols, widths, head_lines):
                al = Qt.AlignmentFlag.AlignRight if c.kind in NUM else Qt.AlignmentFlag.AlignLeft
                p.drawText(QRectF(x + pad, top + y0, w - 2 * pad, head_h), al | Qt.AlignmentFlag.AlignVCenter,
                           "\n".join(ls))
                x += w

        texts = self._texts()
        if head_h + line_b * 2 > avail():
            new_page()
        pages[-1].append(lambda p, top, y0=y: draw_head(p, top, y0))
        y += head_h
        for ri, (row, vals) in enumerate(zip(texts, self.r.rows)):
            cells = [lines(tx, w, mb) if c.kind not in NUM and c.kind != "status" else [tx]
                     for tx, c, w in zip(row, cols, widths)]
            rh = max(len(x) for x in cells) * line_b + mm(2.4)          # same breathing room for every row
            if rh > avail():
                new_page()
                pages[-1].append(lambda p, top, y0=y: draw_head(p, top, y0))      # header repeated on every page
                y += head_h

            def draw_row(p, top, y0=y, cells=cells, vals=vals, rh=rh, ri=ri):
                if ri % 2:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(ZEBRA))
                    p.drawRect(QRectF(0, top + y0, sum(widths), rh))
                x = 0.0
                p.setFont(fb)
                for c, w, ls, v in zip(cols, widths, cells, vals):
                    box = QRectF(x + pad, top + y0, w - 2 * pad, rh)
                    if c.kind == "status" and ls[0] not in ("", "—"):
                        tone = STATUS_TONE.get(str(v))
                        fg, bg = TONE.get(tone, TONE["muted"])
                        tw = mb.horizontalAdvance(ls[0]) + mm(3)
                        pill = QRectF(x + pad, top + y0 + (rh - line_b - mm(0.6)) / 2, min(tw, w - 2 * pad),
                                      line_b + mm(0.6))
                        p.setPen(Qt.PenStyle.NoPen)
                        p.setBrush(QColor(bg))
                        p.drawRoundedRect(pill, mm(1), mm(1))
                        p.setPen(QColor(fg))
                        p.setFont(_font(self.fs - 0.5, True))
                        p.drawText(pill, Qt.AlignmentFlag.AlignCenter, ls[0])
                        p.setFont(fb)
                    else:
                        neg = isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0
                        p.setPen(QColor("#B42318" if neg else INK))
                        al = Qt.AlignmentFlag.AlignRight if c.kind in NUM else Qt.AlignmentFlag.AlignLeft
                        p.drawText(box, al | Qt.AlignmentFlag.AlignVCenter, "\n".join(ls))
                    x += w
                p.setPen(QPen(QColor("#E4E7EC"), mm(0.15)))
                p.drawLine(0, int(top + y0 + rh), int(sum(widths)), int(top + y0 + rh))
            pages[-1].append(draw_row)
            y += rh
        if not self.r.rows:
            def draw_empty(p, top, y0=y):
                p.setPen(QColor(MUTED))
                p.setFont(_font(8.5, italic=True))
                p.drawText(QRectF(0, top + y0, sum(widths), mm(9)), Qt.AlignmentFlag.AlignCenter,
                           t("Bu ölçütlere uyan kayıt yok."))
            pages[-1].append(draw_empty)
            y += mm(9)

        tot = self.r.totals()
        if tot and self.r.rows:
            rh = line_b + mm(3)
            if rh > avail():
                new_page()
                pages[-1].append(lambda p, top, y0=y: draw_head(p, top, y0))
                y += head_h

            def draw_total(p, top, y0=y, rh=rh):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(TOTAL))
                p.drawRect(QRectF(0, top + y0, sum(widths), rh))
                p.setPen(QPen(QColor(PRIMARY), mm(0.4)))
                p.drawLine(0, int(top + y0), int(sum(widths)), int(top + y0))
                x = 0.0
                p.setFont(ftot)
                p.setPen(QColor(INK))
                first = next((i for i, c in enumerate(cols) if c.total), len(cols))
                label_w = sum(widths[:first]) if first else 0       # the label spans the columns before the first total
                if label_w:
                    p.drawText(QRectF(pad, top + y0, label_w - 2 * pad, rh), Qt.AlignmentFlag.AlignLeft |
                               Qt.AlignmentFlag.AlignVCenter, t("GENEL TOPLAM"))
                for i, (c, w) in enumerate(zip(cols, widths)):
                    if c.total:
                        p.drawText(QRectF(x + pad, top + y0, w - 2 * pad, rh), Qt.AlignmentFlag.AlignRight |
                                   Qt.AlignmentFlag.AlignVCenter, cell_text(tot[i], c.kind))
                    x += w
            pages[-1].append(draw_total)
            y += rh

        # notes
        if self.r.notes:
            fn = _font(7.5, italic=True)
            fmn = self._fm(device, fn)
            y += mm(4)
            for note in self.r.notes:
                rect = fmn.boundingRect(QRectF(0, 0, page.width(), 10_000), int(Qt.TextFlag.TextWordWrap), "• " + note)
                if rect.height() > avail():
                    new_page()

                def draw_note(p, top, y0=y, note=note, h=rect.height()):
                    p.setPen(QColor(MUTED))
                    p.setFont(fn)
                    p.drawText(QRectF(0, top + y0, page.width(), h), int(Qt.TextFlag.TextWordWrap), "• " + note)
                pages[-1].append(draw_note)
                y += rect.height() + mm(1)
        return pages


# ---------------------------------------------------------------- entry points
def save_pdf(r: rb.Report, path: str, who: str = "", company: str = "") -> str:
    from PyQt6.QtGui import QPdfWriter
    w = QPdfWriter(path)
    w.setResolution(300)
    w.setTitle(r.title)
    w.setCreator("Depo Yönetimi")
    rp = ReportPrinter(r, who, company)
    rp.setup(w)
    rp.render(w)
    return path


def print_to(printer, r: rb.Report, who: str = "", company: str = "") -> int:
    rp = ReportPrinter(r, who, company)
    rp.setup(printer)
    return rp.render(printer)



class _PageImage:
    """A page as an image (preview / checks): the same layout code draws on it like on a PDF page."""

    def __init__(self, layout: QPageLayout, dpi: int):
        from PyQt6.QtGui import QImage
        self.layout, self.dpi = layout, dpi
        full = layout.fullRectPixels(dpi)
        self.image = QImage(full.width(), full.height(), QImage.Format.Format_RGB32)
        self.image.setDotsPerMeterX(round(dpi / 0.0254))
        self.image.setDotsPerMeterY(round(dpi / 0.0254))
        self.image.fill(QColor("#FFFFFF"))

    def pageLayout(self):            # noqa: N802 (Qt name)
        return self.layout

    def resolution(self):
        return self.dpi


def page_images(r: rb.Report, who: str = "", company: str = "", dpi: int = 110) -> list:
    """All pages as QImages (A4, the orientation the PDF would use)."""
    rp = ReportPrinter(r, who, company)
    probe = _PageImage(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                   QMarginsF(MARGIN_MM, MARGIN_MM, MARGIN_MM, MARGIN_MM)), dpi)
    rp._fm = lambda device, font: QFontMetricsF(font, probe.image)          # measure on the image device
    rp.choose_font(probe)
    orient = rp.orientation()
    lay = QPageLayout(QPageSize(QPageSize.PageSizeId.A4), orient, QMarginsF(MARGIN_MM, MARGIN_MM, MARGIN_MM, MARGIN_MM))
    dev = _PageImage(lay, dpi)
    rp._fm = lambda device, font: QFontMetricsF(font, dev.image)
    pages = rp._layout(dev)
    out = []
    m = lay.paintRectPixels(dpi)
    for n, ops in enumerate(pages):
        img = _PageImage(lay, dpi).image
        p = QPainter(img)
        p.translate(m.left(), m.top())
        top = rp._header(p, dev, n)
        for op in ops:
            op(p, top)
        rp._footer(p, dev, n, len(pages))
        p.end()
        out.append(img)
    return out
