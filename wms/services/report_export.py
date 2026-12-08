# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Excel output of a report: title, parameters, highlights, formatted table, totals row, notes."""
from datetime import date, datetime

from ..i18n import t, tc
from .report_builder import Report


def _xl():
    """Loads openpyxl (and the styles built from it) only when an Excel file is written or read: the
    library takes a third of a second to import, and most screens never need it."""
    global Workbook, Alignment, Border, Font, PatternFill, Side, get_column_letter, _HEAD, _TOT, _thin, _KPI_FILL
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    _HEAD = PatternFill("solid", fgColor="1E3A8A")
    _TOT = PatternFill("solid", fgColor="E8ECFD")
    _thin = Side(style="thin", color="D0D7E2")
    _KPI_FILL = PatternFill("solid", fgColor="F3F5F9")
    from ..money import excel_format
    FMT["money"] = excel_format()                 # the currency of the setting


FMT = {"qty": "#,##0.###;[Red]-#,##0.###", "money": '#,##0.00 "₺";[Red]-#,##0.00 "₺"', "pct": '"%"0.0;[Red]-"%"0.0',
       "int": "#,##0;[Red]-#,##0", "days": "#,##0", "date": "dd.mm.yyyy", "datetime": "dd.mm.yyyy hh:mm:ss"}
STATUS_FILL = {"KRİTİK": "FDE4E2", "UYARI": "FEF0D6", "A": "FDE4E2", "B": "FEF0D6", "C": "EEF2F6",
               "GEÇTİ": "FDE4E2", "YAKLAŞTI": "FEF0D6", "GECİKTİ": "FDE4E2", "YAKLAŞIYOR": "FEF0D6"}


def sheet_name(title: str, used: set | None = None) -> str:
    name = "".join(" " if ch in '/\\?*[]:' else ch for ch in title)[:30].strip()   # Excel sheet-name restrictions
    if used is not None:
        base, n = name, 2
        while name in used:
            name = f"{base[:27]} {n}"
            n += 1
        used.add(name)
    return name


_KPI_TONE = {"danger": "B42318", "warning": "B54708", "success": "067647", "primary": "1E3A8A", "muted": "475467"}


def _props(wb, title: str, generated_by: str, company: str):
    """File → Info in Excel: title, author, company."""
    from ..config import APP_NAME
    wb.properties.title = title
    wb.properties.creator = generated_by or APP_NAME
    wb.properties.lastModifiedBy = generated_by or APP_NAME
    wb.properties.subject = company or APP_NAME
    wb.properties.keywords = APP_NAME


def to_excel(r: Report, path: str, generated_by: str = "", company: str = "") -> str:
    _xl()
    wb = Workbook()
    write_sheet(wb.active, r, generated_by, company)
    _props(wb, r.title, generated_by, company)
    wb.save(path)
    return path


def to_excel_pack(reports: list[Report], path: str, generated_by: str = "", period: str = "", company: str = "") -> str:
    """Several reports in one file: a 'Summary' sheet (highlights per report, link to the sheet) + one sheet per report."""
    _xl()
    wb = Workbook()
    cover = wb.active
    cover.title = t("Özet")
    cover.append([t("Bakım deposu rapor paketi")])
    cover["A1"].font = Font(name="Arial", size=16, bold=True, color="1E3A8A")
    cover.append([period])
    cover.append([t("Oluşturma: {}").replace("{}", f"{datetime.now():%d.%m.%Y %H:%M}") + (f" · {generated_by}" if generated_by else "")])
    for c in ("A2", "A3"):
        cover[c].font = Font(name="Arial", size=10, color="667085")
    cover.append([])
    cover.append([t("Rapor"), t("Satır"), t("Öne çıkanlar")])
    for c in cover[cover.max_row]:
        c.font, c.fill = Font(name="Arial", bold=True, color="FFFFFF"), _HEAD
    used = {t("Özet")}
    for r in reports:
        name = sheet_name(r.title, used)
        write_sheet(wb.create_sheet(name), r, generated_by, company)
        cover.append([r.title, len(r.rows), "   ·   ".join(f"{k}: {v}" for k, v, _ in r.kpis)])
        link = cover.cell(cover.max_row, 1)
        link.hyperlink = f"#'{name}'!A1"
        link.font = Font(name="Arial", color="3858E9", underline="single")
        for c in cover[cover.max_row][1:]:
            c.font = Font(name="Arial", size=10)
            c.border = Border(bottom=_thin)
    cover.column_dimensions["A"].width = 30
    cover.column_dimensions["B"].width = 8
    cover.column_dimensions["C"].width = 110
    cover.sheet_view.showGridLines = False
    _props(wb, t("Bakım deposu rapor paketi"), generated_by, company)
    wb.save(path)
    return path


def _tr_upper(text: str) -> str:
    """Turkish capitals: i → İ, ı → I (Python's upper() would write HIZALAMA for 'hizalama')."""
    return (text or "").replace("i", "İ").replace("ı", "I").upper()


def purchase_request(s, path: str, generated_by: str = "", company: str = "") -> tuple[str, int, int]:
    """Purchase request for purchasing, in the company's table layout: NO · IFS KODU · MARKA · TANIM · MODEL ·
    Talep Miktarı · BİRİM. From the shortage list: main-store items at critical / warning level (the line-side store is
    refilled by transfer), request quantity = suggested order (can be changed in Excel). A product without an approved IFS code is marked: red while a code waits for approval
    (the code itself is not written), yellow when there is none. Returns (path, rows, rows without an approved code)."""
    _xl()
    from datetime import date as _d
    from ..models import Product
    from sqlalchemy import select
    from . import catalog, report_builder as rb
    r = rb.shortage(s, rb.Params(_d.today(), _d.today()))          # not localized: the column titles are known
    col = {c.title: i for i, c in enumerate(r.columns)}
    prods = {p.sku: p for p in s.scalars(select(Product))}
    items, waiting = [], []
    for row in r.rows:
        if row[col["Depo"]] != "Ana depo" or not row[col["Önerilen sipariş"]]:
            continue
        p = prods.get(row[col["Stok kodu"]])
        if p is None:
            continue
        waiting.append(bool(p.ifs_request and not p.ifs))
        items.append([p.ifs or (t("ONAY BEKLİYOR") if waiting[-1] else ""), p.brand, _tr_upper(p.name or p.code), catalog.model_of(p), row[col["Önerilen sipariş"]],
                      _tr_upper(p.unit or "adet")])
    wb = Workbook()
    ws = wb.active
    ws.title = "Talep"
    head = ["NO", "IFS KODU", "MARKA", "TANIM", "MODEL", "Talep Miktarı", "BİRİM"]
    ws.append(head)
    blue = PatternFill("solid", fgColor="4472C4")
    for c in ws[1]:
        c.font = Font(name="Calibri", bold=True, color="FFFFFF")
        c.fill = blue
        c.alignment = Alignment(vertical="center", wrap_text=True)
    zebra = PatternFill("solid", fgColor="D9E1F2")
    for n, it in enumerate(items, start=1):
        ws.append([n] + it)
        for c in ws[ws.max_row]:
            c.font = Font(name="Calibri", size=11)
            c.border = Border(bottom=_thin)
            if n % 2 == 0:
                c.fill = zebra
        ws.cell(ws.max_row, 6).number_format = "#,##0.###"
        if waiting[n - 1] or not it[0]:                      # no approved IFS code yet: stands out
            ws.cell(ws.max_row, 2).fill = PatternFill("solid", fgColor="F8CBAD" if waiting[n - 1] else "FFF2CC")
    for letter, w in zip("ABCDEFG", (5, 22, 14, 44, 40, 10, 8)):
        ws.column_dimensions[letter].width = w
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"
    if items:
        ws.auto_filter.ref = f"A1:G{ws.max_row}"
    ws.page_setup.orientation = "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"
    ws.oddHeader.left.text = company
    ws.oddHeader.center.text = t("Satın alma talep listesi")
    ws.oddHeader.right.text = "&D"
    ws.oddFooter.right.text = t("Sayfa {} / {}").replace("{}", "&P", 1).replace("{}", "&N", 1)
    _props(wb, t("Satın alma talep listesi"), generated_by, company)
    wb.save(path)
    return path, len(items), sum(w or not it[0] for it, w in zip(items, waiting))


def to_csv(r: Report, path: str) -> str:
    """CSV that Turkish Excel opens directly: ';' separator, decimal comma, UTF-8 (with BOM)."""
    import csv

    def val(v, kind):
        if v is None:
            return ""
        if isinstance(v, bool):
            return t("Evet") if v else t("Hayır")
        if isinstance(v, (int, float)):
            return f"{v}".replace(".", ",")
        if isinstance(v, (date, datetime)):
            return v.strftime("%d.%m.%Y %H:%M" if isinstance(v, datetime) else "%d.%m.%Y")
        return tc(str(v)) if kind == "status" else str(v)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([c.title for c in r.columns])
        for row in r.rows:
            w.writerow([val(v, c.kind) for v, c in zip(row, r.columns)])
    return path


def write_sheet(ws, r: Report, generated_by: str = "", company: str = ""):
    _xl()
    from ..config import APP_NAME
    ws.title = sheet_name(r.title) if ws.title.startswith("Sheet") else ws.title
    ncol = len(r.columns)
    ws.append([r.title])
    ws["A1"].font = Font(name="Arial", size=15, bold=True, color="1E3A8A")
    ws.append([r.subtitle + (f"   ·   {company}" if company else "")])
    ws.append([t("Oluşturma: {}").replace("{}", f"{datetime.now():%d.%m.%Y %H:%M}") + (f" · {generated_by}" if generated_by else "")])
    for c in ("A2", "A3"):
        ws[c].font = Font(name="Arial", size=10, color="667085")
    # printed pages: company / title / date on top, who and "Page x / y" at the bottom (like a report designer)
    ws.oddHeader.left.text = company or APP_NAME
    ws.oddHeader.left.size = 8
    ws.oddHeader.center.text = r.title
    ws.oddHeader.center.size = 10
    ws.oddHeader.center.font = "Arial,Bold"
    ws.oddHeader.right.text = "&D &T"
    ws.oddHeader.right.size = 8
    ws.oddFooter.left.text = APP_NAME + (f" · {generated_by}" if generated_by else "")
    ws.oddFooter.left.size = 8
    ws.oddFooter.center.text = t("{} kayıt").replace("{}", str(len(r.rows)))
    ws.oddFooter.center.size = 8
    ws.oddFooter.right.text = t("Sayfa {} / {}").replace("{}", "&P", 1).replace("{}", "&N", 1)
    ws.oddFooter.right.size = 8
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.6
    ws.page_margins.header = ws.page_margins.footer = 0.25
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.print_options.horizontalCentered = True
    if r.kpis:                                   # highlights: title + large value boxes
        ws.append([k for k, _, _ in r.kpis])
        ws.append([v for _, v, _ in r.kpis])
        top = ws.max_row - 1
        for i, (_, _, tone) in enumerate(r.kpis, start=1):
            h, v = ws.cell(top, i), ws.cell(top + 1, i)
            h.font = Font(name="Arial", size=9, color="667085")
            v.font = Font(name="Arial", size=14, bold=True, color=_KPI_TONE.get(tone, "1E3A8A"))
            for c in (h, v):
                c.fill = _KPI_FILL
                c.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[top + 1].height = 24
    ws.append([])
    head_row = ws.max_row + 1
    ws.append([c.title for c in r.columns])
    for i, c in enumerate(ws[head_row]):
        c.font, c.fill = Font(name="Arial", bold=True, color="FFFFFF"), _HEAD
        num = r.columns[i].kind in FMT and r.columns[i].kind != "date"
        c.alignment = Alignment(horizontal="right" if num else "left", vertical="center", wrap_text=True, indent=0)
    for row in r.rows:
        ws.append([v.replace(tzinfo=None) if isinstance(v, datetime) else v for v in row])
    first, last = head_row + 1, ws.max_row
    zebra = PatternFill("solid", fgColor="F8FAFC")
    for i, col in enumerate(r.columns, start=1):
        for (cell,) in ws.iter_rows(min_row=first, max_row=last, min_col=i, max_col=i):
            cell.font = Font(name="Arial", size=10)
            cell.border = Border(bottom=_thin)
            if (cell.row - first) % 2:
                cell.fill = zebra
            if col.kind in FMT:
                cell.number_format = FMT[col.kind]
            cell.alignment = Alignment(vertical="center", horizontal="center" if col.kind == "status" else None)
            if col.kind == "status" and cell.value in STATUS_FILL:
                cell.fill = PatternFill("solid", fgColor=STATUS_FILL[cell.value])
                cell.font = Font(name="Arial", size=10, bold=True)
            if col.kind == "status" and isinstance(cell.value, str):
                cell.value = tc(cell.value)
    tot = r.totals()
    if tot and r.rows:
        ws.append([t("GENEL TOPLAM") if i == 0 else (v if r.columns[i].total else None) for i, v in enumerate(tot)])
        double = Side(style="double", color="1E3A8A")
        for i, c in enumerate(ws[ws.max_row], start=1):
            c.font, c.fill = Font(name="Arial", bold=True), _TOT
            c.border = Border(top=double, bottom=_thin)
            if r.columns[i - 1].kind in FMT:
                c.number_format = FMT[r.columns[i - 1].kind]
        ws.row_dimensions[ws.max_row].height = 20
    for note in r.notes:
        ws.append([])
        ws.append([t("Not: {}").replace("{}", note)])
        ws.cell(ws.max_row, 1).font = Font(name="Arial", size=9, italic=True, color="667085")
    for i, col in enumerate(r.columns, start=1):
        sample = [len(str(row[i - 1])) for row in r.rows[:200] if row[i - 1] is not None]
        width = max([len(col.title)] + sample) + 2
        if col.kind in ("money",):
            width += 4
        ws.column_dimensions[get_column_letter(i)].width = min(max(width, 9), 48)
    ws.row_dimensions[head_row].height = 30
    ws.freeze_panes = ws.cell(head_row + 1, 1)
    if r.rows:
        ws.auto_filter.ref = f"A{head_row}:{get_column_letter(ncol)}{last}"
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "portrait"     # reports are portrait
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{head_row}:{head_row}"
    ws.print_area = f"A1:{get_column_letter(ncol)}{ws.max_row}"
    if r.chart and r.chart[1]:                   # native Excel chart: data to the right of the table, chart below
        from openpyxl.chart import BarChart, Reference
        c0 = ncol + 2
        ws.cell(head_row, c0, t("Grafik verisi")).font = Font(name="Arial", size=9, color="667085")
        ws.cell(head_row, c0 + 1, r.chart[0]).font = Font(name="Arial", size=9, color="667085")
        for k, (name, v) in enumerate(r.chart[1], start=1):
            ws.cell(head_row + k, c0, str(name))
            ws.cell(head_row + k, c0 + 1, v)
        n = len(r.chart[1])
        ch = BarChart()
        ch.type = "bar"
        ch.style = 10
        ch.title = r.chart[0]
        ch.legend = None
        ch.y_axis.majorGridlines = None
        ch.add_data(Reference(ws, min_col=c0 + 1, min_row=head_row, max_row=head_row + n), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=c0, min_row=head_row + 1, max_row=head_row + n))
        ch.x_axis.scaling.orientation = "maxMin"        # largest on top
        ch.height, ch.width = max(6, 0.7 * n + 2), 16
        ws.add_chart(ch, ws.cell(head_row + n + 2, c0).coordinate)
        ws.column_dimensions[get_column_letter(c0)].width = 28



def cell_text(v, kind: str) -> str:
    """Display on screen / in the PDF."""
    from ..units import fmt
    from .report_builder import money
    if v is None or v == "":
        return "—"
    if kind == "money":
        return money(v)
    if kind == "pct":
        return ("−" if v < 0 else "") + f"%{abs(v):.1f}".replace(".", ",")         # −%8,7, never %-8,7
    if kind in ("qty", "int", "days"):
        return fmt(v)
    if kind == "datetime" and isinstance(v, datetime):
        return v.strftime("%d.%m.%Y %H:%M:%S")
    if kind == "date":
        return v.strftime("%d.%m.%Y") if isinstance(v, (date, datetime)) else str(v)
    return tc(str(v)) if kind == "status" else str(v)
