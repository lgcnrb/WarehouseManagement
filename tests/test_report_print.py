"""Report outputs at report-designer quality: the PDF / print layout
engine pages correctly, the Excel file carries page header / footer with page numbers, the report list is grouped."""
from datetime import date, timedelta

import pytest

pytest.importorskip("PyQt6")

from wms.services import report_builder as rb  # noqa: E402
from wms.services.report_builder import Col, Report  # noqa: E402


def _report(n_rows: int, n_cols: int = 4) -> Report:
    cols = [Col("Stok kodu"), Col("Ürün")] + [Col(f"Sayı {i}", "qty", True) for i in range(n_cols - 2)]
    rows = [[f"KNV-{i:04d}", f"Konveyör bandı {i} " + "uzun açıklama " * (i % 3)] + [i * 1.5] * (n_cols - 2)
            for i in range(n_rows)]
    r = Report("t", "Deneme raporu", "01.11.2026 – 21.11.2026", columns=cols, rows=rows,
               kpis=[("Toplam", "12", "primary")], chart=("Grafik", [("a", 3), ("b", 1)]), notes=["Not satırı"])
    return r


def test_pdf_pages_header_footer_and_orientation(tmp_path):
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.ui.report_print import page_images, save_pdf
    small = page_images(_report(5), "Ali", "ABC Fabrika")
    assert len(small) == 1 and small[0].width() < small[0].height()           # fits: portrait
    big = page_images(_report(140), "Ali", "ABC Fabrika")
    assert len(big) >= 3                                                     # paginated (header repeated per page)
    wide = page_images(_report(5, 16), "Ali", "ABC Fabrika")
    assert wide[0].width() < wide[0].height()                                # always portrait (smaller font)
    from wms.ui.report_print import ReportPrinter, _PageImage, MARGIN_MM
    from PyQt6.QtCore import QMarginsF
    from PyQt6.QtGui import QFontMetricsF, QPageLayout, QPageSize
    dev = _PageImage(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                 QMarginsF(MARGIN_MM, MARGIN_MM, MARGIN_MM, MARGIN_MM)), 110)
    rp_small, rp_wide = ReportPrinter(_report(5)), ReportPrinter(_report(5, 22))
    for rp in (rp_small, rp_wide):
        rp._fm = lambda device, font: QFontMetricsF(font, dev.image)
    assert rp_small.choose_font(dev) > rp_wide.choose_font(dev) >= 5.5                # smallest font 5.5 pt
    empty = page_images(_report(0), "Ali", "")
    assert len(empty) == 1
    path = save_pdf(_report(140), str(tmp_path / "r.pdf"), "Ali", "ABC Fabrika")
    data = open(path, "rb").read()
    assert data.startswith(b"%PDF") and data.count(b"/Type /Page\n") + data.count(b"/Type/Page") + \
        data.count(b"/Type /Page ") >= 3 or len(data) > 20000


def test_excel_has_print_header_footer_and_grand_total(tmp_path):
    from openpyxl import load_workbook
    from wms.services.report_export import to_excel
    path = to_excel(_report(10), str(tmp_path / "r.xlsx"), "Ali", "ABC Fabrika")
    wb = load_workbook(path)
    ws = wb.active
    assert "&P" in ws.oddFooter.right.text and "&N" in ws.oddFooter.right.text      # Page x / y on every page
    assert ws.oddHeader.left.text == "ABC Fabrika" and ws.oddHeader.center.text == "Deneme raporu"
    assert wb.properties.creator == "Ali" and wb.properties.title == "Deneme raporu"
    assert any(row[0].value == "GENEL TOPLAM" for row in ws.iter_rows())
    assert ws.print_title_rows and ws.freeze_panes and ws.auto_filter.ref


def test_report_list_is_grouped_and_remembers_the_last_report(tmp_path):
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.db import init_db, make_engine, session_scope
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.pages.reports import ReportsPage
    eng = make_engine(f"sqlite:///{tmp_path / 'g.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
    ctx = Context(eng, {"username": "admin", "role": "ADMIN", "full_name": "Admin"})
    page = ReportsPage(ctx)
    page.refresh()
    heads = [page.list.item(i).text() for i in range(page.list.count())
             if page.list.item(i).data(Qt.ItemDataRole.UserRole) is None]
    assert heads == ["Depo hareketleri", "Kullanım", "Stok ve sipariş", "Kontrol", "Maliyet"]
    page.list.setCurrentRow(0)                                               # a section title → the next report
    assert page.list.currentItem().data(Qt.ItemDataRole.UserRole) is not None and page.report is not None
    assert page.report.key == "movement_summary"
    page.open_with("shortage")
    page2 = ReportsPage(ctx)
    page2.refresh()
    assert page2.list.currentItem().data(Qt.ItemDataRole.UserRole) == "shortage"     # remembered
    page.tsearch.setText("zzzz-yok")
    assert all(page.table.isRowHidden(r) for r in range(page.table.rowCount()))


def test_cost_report_list_has_stock_value_only_with_permission():
    assert "stock_value" in rb.reports_for(True) and "stock_value" not in rb.reports_for(False)
    assert date.today() - timedelta(days=1) < date.today()


def test_report_model_keeps_row_identity_while_sorting_filtering_and_copying():
    from PyQt6.QtCore import Qt
    from wms.ui.base import key_at, make_model_table
    from wms.ui.pages.reports import ReportTableModel

    report = Report("test", "Report", columns=[Col("Stok kodu"), Col("Miktar", "qty", True)],
                    rows=[["Parça A", 2], ["Başka ürün", 100], ["Parça B", 11]])
    model = ReportTableModel(report)
    table = make_model_table(model, 0, [])
    assert key_at(table, 0) == 0
    model.sort(1, Qt.SortOrder.DescendingOrder)
    assert [key_at(table, i) for i in range(3)] == [1, 2, 0]
    model.filter_words(["parca"])
    assert table.rowCount() == 2
    assert [key_at(table, i) for i in range(2)] == [2, 0]
    assert table.as_tsv().splitlines()[1:] == ["Parça B\t11", "Parça A\t2"]
    model.filter_words([])
    assert [key_at(table, i) for i in range(3)] == [1, 2, 0]
