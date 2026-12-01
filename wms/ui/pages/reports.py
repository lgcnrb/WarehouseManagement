# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reports: parameterised reports, highlight values, chart, table; Excel / PDF / print."""
from datetime import date, datetime, timedelta

from PyQt6.QtCore import QDate, QSize, Qt
from PyQt6.QtWidgets import (QComboBox, QDateEdit, QFileDialog, QHBoxLayout, QListWidget, QListWidgetItem, QSpinBox,
                             QVBoxLayout, QWidget)
from sqlalchemy import select

from ...models import Category
from ...services import report_builder as rb
from ...services.report_export import cell_text, to_csv, to_excel, to_excel_pack
from ..base import Cell, Page, make_table, set_rows
from ..widgets import Card, HBarChart, KpiCard, Segmented, button, label

TONE = {"KRİTİK": "danger", "UYARI": "warning", "A": "danger", "B": "warning", "C": "muted", "GEÇTİ": "danger",
        "YAKLAŞTI": "warning", "İYİ": "success", "GECİKTİ": "danger", "YAKLAŞIYOR": "warning"}
# report list sections (most used first)
GROUPS = [("Kullanım", ["usage_summary", "usage_by_machine", "usage_history", "machine_analysis", "usage_trend",
                        "replacement_interval"]),
          ("Stok ve sipariş", ["shortage", "stock_value", "lot_aging", "expiry"]),
          ("Kontrol", ["count_diffs", "cancel_reasons"])]
PRESETS = [("month", "Bu ay"), ("last_month", "Geçen ay"), ("30", "Son 30 gün"), ("90", "Son 90 gün"), ("year", "Bu yıl")]


def preset_range(key: str) -> tuple[date, date]:
    t = date.today()
    if key == "month":
        return t.replace(day=1), t
    if key == "last_month":
        end = t.replace(day=1) - timedelta(days=1)
        return end.replace(day=1), end
    if key == "year":
        return t.replace(month=1, day=1), t
    return t - timedelta(days=int(key) - 1), t


class ReportsPage(Page):
    title = "Raporlar"
    subtitle = "Kullanım, eksikler, sayım farkları · Excel / PDF"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.report: rb.Report | None = None
        from PyQt6.QtWidgets import QMenu
        for text, icon, tip, fn, variant in (
                ("Önizleme", "search", "Basılacak sayfaları olduğu gibi gösterir (sayfa başlığı, sayfa numarası)",
                 self.preview, ""),
                ("PDF", "download", "Kurumsal rapor PDF'i: sayfa başlığı, öne çıkanlar, grafik, toplamlar, sayfa no",
                 self.export_pdf, ""),
                ("Excel", "download", "Biçimli Excel: başlık, filtreli tablo, toplam, grafik, yazdırma ayarları",
                 self.export_excel, "primary")):
            b = button(text, icon, variant=variant, tip=tip)
            b.clicked.connect(fn)
            self.actions.addWidget(b)
        self.req_btn = button("Talep listesi", "download", tip="Satın almaya: NO · IFS KODU · MARKA · TANIM · MODEL · "
                                                              "Talep Miktarı · BİRİM (ana depoda kritik / uyarıdakiler)")
        self.req_btn.clicked.connect(self.export_request)
        self.req_btn.setVisible(False)
        self.actions.addWidget(self.req_btn)
        more = button("Diğer", "more", tip="Yazdır, tüm raporlar tek Excel'de, CSV")
        menu = QMenu(more)
        for text, fn in (("Yazdır…", self.print_report),
                         ("Excel paketi — tüm raporlar, aynı dönem", self.export_pack),
                         ("CSV — ham veri", self.export_csv)):
            menu.addAction(text, fn)
        more.setMenu(menu)
        self.actions.addWidget(more)

        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row, 1)

        leftcol = QVBoxLayout()
        leftcol.setSpacing(12)
        left = Card("Rapor seç")
        left.setFixedWidth(280)
        self.list = QListWidget()
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        reps = rb.reports_for(self.ctx.can("cost"))
        placed = set()
        for group, keys in GROUPS + [("Diğer", [k for k in reps if not any(k in g for _, g in GROUPS)])]:
            keys = [k for k in keys if k in reps]
            if not keys:
                continue
            head = QListWidgetItem(group)                           # section title (not selectable)
            head.setFlags(Qt.ItemFlag.NoItemFlags)
            f = head.font()
            f.setBold(True)
            head.setFont(f)
            from PyQt6.QtGui import QBrush, QColor
            from ..theme import T
            head.setForeground(QBrush(QColor(T.c["muted"])))
            head.setSizeHint(QSize(232, 30))
            self.list.addItem(head)
            for key in keys:
                title, desc = reps[key][0], reps[key][1]
                it = QListWidgetItem("   " + title)   # the description appears under the title on the right
                it.setData(Qt.ItemDataRole.UserRole, key)
                it.setToolTip(desc)
                it.setSizeHint(QSize(232, 36))
                self.list.addItem(it)
                placed.add(key)
        self.list.currentRowChanged.connect(self._row_changed)
        left.body.addWidget(self.list, 1)
        leftcol.addWidget(left, 3)
        self.ccard = Card("")          # chart on the left: the table uses the full width
        self.ccard.setFixedWidth(280)
        self.chart = HBarChart(0)
        self.ccard.body.addWidget(self.chart)
        self.ccard.body.addStretch(1)
        leftcol.addWidget(self.ccard, 2)
        row.addLayout(leftcol)

        from ..widgets import scroll_column
        area, right = scroll_column(12)                  # a low window scrolls here; the table keeps its rows
        row.addWidget(area, 1)

        # parameters: row 1 dates, row 2 filters
        pbar = QHBoxLayout()
        pbar.setSpacing(8)
        fbar = QHBoxLayout()
        fbar.setSpacing(8)
        self.preset = Segmented(PRESETS, "30")
        self.preset.changed.connect(self._preset)
        self.d_from, self.d_to = QDateEdit(), QDateEdit()
        for d in (self.d_from, self.d_to):
            d.setCalendarPopup(True)
            d.setDisplayFormat("dd.MM.yyyy")
            d.setMinimumHeight(36)
            d.setMinimumWidth(124)          # do not cut off the year
            d.dateChanged.connect(self._manual_date)
        self.wh = QComboBox()
        self.wh.addItem("Tüm depolar", "")
        self.wh.addItem("Ana depo", "ANA")
        self.wh.addItem("Küçük depo", "KUCUK")
        self.cat = QComboBox()
        self.idle = QSpinBox()
        self.idle.setRange(7, 3650)
        self.idle.setValue(60)
        self.idle.setSuffix(" gün hareketsiz")
        # usage reports: line → machine (machines of the chosen line) and part (searchable)
        self.f_line, self.f_machine, self.f_part = QComboBox(), QComboBox(), QComboBox()
        self.f_part.setEditable(True)
        self.f_part.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.f_part.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.f_part.completer().setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.f_part.lineEdit().setPlaceholderText("Tüm parçalar (yazarak arayın)")
        for w in (self.f_line, self.f_machine, self.f_part):
            w.setMinimumWidth(96)                        # they share the row; a wide window gives them more
        for w in (self.f_line, self.f_machine, self.f_part):          # long machine names must not push the row wider
            w.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            w.setMinimumContentsLength(4)
        self.f_line.currentIndexChanged.connect(self._line_changed)
        self.f_machine.currentIndexChanged.connect(lambda _: self.run())
        self.f_part.activated.connect(lambda _: self.run())
        self.f_part.lineEdit().editingFinished.connect(self._part_typed)
        for w in (self.wh, self.cat, self.idle, self.f_line, self.f_machine, self.f_part):
            w.setMinimumHeight(36)
        self.wh.currentIndexChanged.connect(lambda _: self.run())
        self.cat.currentIndexChanged.connect(lambda _: self.run())
        self.idle.valueChanged.connect(lambda _: self.run())
        self.date_box = QWidget()
        db = QHBoxLayout(self.date_box)
        db.setContentsMargins(0, 0, 0, 0)
        db.setSpacing(8)
        db.addWidget(self.preset)
        pbar.addWidget(self.date_box)
        pbar.addStretch(1)
        self.range_box = QWidget()                       # dates on the filter row: the presets keep their full width
        rb_ = QHBoxLayout(self.range_box)
        rb_.setContentsMargins(0, 0, 0, 0)
        rb_.setSpacing(6)
        rb_.addWidget(self.d_from)
        rb_.addWidget(label("–", muted=True))
        rb_.addWidget(self.d_to)
        fbar.addWidget(self.range_box)
        self.wh_lbl = label("Depo", muted=True)
        fbar.addWidget(self.wh_lbl)
        fbar.addWidget(self.wh)
        fbar.addWidget(label("Kategori", muted=True))
        fbar.addWidget(self.cat)
        fbar.addWidget(self.idle)
        fbar.addStretch(1)
        self.cat.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cat.setMinimumContentsLength(12)
        self.cat.setMinimumWidth(110)
        right.addLayout(pbar)
        right.addLayout(fbar)
        self.ubar = QWidget()                            # usage filters (row 3, only for usage reports)
        ub = QHBoxLayout(self.ubar)
        ub.setContentsMargins(0, 0, 0, 0)
        ub.setSpacing(8)
        for text, w in (("Hat", self.f_line), ("Makine", self.f_machine), ("Parça", self.f_part)):
            ub.addWidget(label(text, muted=True))
            ub.addWidget(w, 1)
        clear = button("", "x", variant="ghost", tip="Süzgeçleri temizle")
        clear.setFixedWidth(36)
        clear.clicked.connect(self._clear_usage_filters)
        ub.addWidget(clear)
        right.addWidget(self.ubar)

        head = QVBoxLayout()
        head.setSpacing(0)
        self.r_title = label("", h2=True)
        from ..widgets import ElideLabel
        self.r_sub = ElideLabel(weight=400, tone="muted")
        head.addWidget(self.r_title)
        head.addWidget(self.r_sub)
        right.addLayout(head)

        self.kpi_row = QHBoxLayout()
        self.kpi_row.setSpacing(12)
        self.kpis = [KpiCard("", "trend", "primary") for _ in range(5)]
        for k in self.kpis:
            self.kpi_row.addWidget(k, 1, Qt.AlignmentFlag.AlignTop)
        right.addLayout(self.kpi_row)

        self.tcard = Card()
        from ..widgets import search_edit
        self.tsearch = search_edit("Tabloda ara (yazdıkça süzer)…")
        self.tsearch.textChanged.connect(self._filter_table)
        self.tcard.body.addWidget(self.tsearch)
        self.table = make_table(["—"], stretch=[0])
        self.table.setMinimumHeight(220)
        self.tcard.body.addWidget(self.table, 1)
        self.foot = label("", wrap=True)
        self.foot.setStyleSheet("font-weight:600;")
        self.tcard.body.addWidget(self.foot)
        self.notes = label("", muted=True, wrap=True)
        self.tcard.body.addWidget(self.notes)
        right.addWidget(self.tcard, 1)

        self._loading = True
        self._preset("30")
        self._loading = False

    # ---- parameters ----
    def refresh(self, *_):
        super().refresh()
        cur = self.cat.currentData()
        self.cat.blockSignals(True)
        self.cat.clear()
        self.cat.addItem("Tüm kategoriler", None)
        with self.ctx.scope() as s:
            for c in s.scalars(select(Category).order_by(Category.name)):
                self.cat.addItem(c.name, c.id)
        self.cat.setCurrentIndex(max(0, self.cat.findData(cur)))
        self.cat.blockSignals(False)
        self._fill_usage_filters()
        if self.list.currentRow() < 0:
            from PyQt6.QtCore import QSettings
            from ...config import APP_ORG
            last = str(QSettings(APP_ORG, "WMS").value("reports/last", "") or "")
            self.list.setCurrentRow(self._row_of(last) if self._row_of(last) >= 0 else 0)        # → run()
        else:
            self.run()

    def _row_of(self, key: str) -> int:
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.ItemDataRole.UserRole) == key:
                return i
        return -1

    def _row_changed(self, row: int):
        it = self.list.item(row)
        if it is not None and it.data(Qt.ItemDataRole.UserRole) is None:      # a section title: the next report
            nxt = row + 1 if row + 1 < self.list.count() else row - 1
            return self.list.setCurrentRow(nxt)
        self.run()

    def open_with(self, report: str | None = None, **kw):
        row = self._row_of(report or "")
        if row >= 0:
            self.list.setCurrentRow(row)

    # ---- usage filters ----
    def _fill_usage_filters(self):
        from ...services import catalog, maintenance
        line, mach, part = self.f_line.currentData(), self.f_machine.currentData(), self.f_part.currentData()
        with self.ctx.scope() as s:
            self._machines = maintenance.list_machines(s)
            lines = maintenance.line_names(s)
            prods = catalog.list_products(s)
        for w in (self.f_line, self.f_part):
            w.blockSignals(True)
            w.clear()
        self.f_line.addItem("Tüm hatlar", "")
        for x in lines:
            self.f_line.addItem(x, x)
        self.f_line.setCurrentIndex(max(0, self.f_line.findData(line or "")))
        self.f_part.addItem("Tüm parçalar", None)
        for p in prods:
            self.f_part.addItem(f"{p['sku']} · {p['name']}" + (f" ({p['brand']} {p['model']})".replace(" )", ")") if p["brand"] else ""),
                                p["id"])
        self.f_part.setCurrentIndex(max(0, self.f_part.findData(part)))
        for w in (self.f_line, self.f_part):
            w.blockSignals(False)
        self._fill_machines(mach)

    def _fill_machines(self, keep: str | None = None):
        line = self.f_line.currentData()
        self.f_machine.blockSignals(True)
        self.f_machine.clear()
        self.f_machine.addItem("Tüm makineler", "")
        for m in getattr(self, "_machines", []):
            if not line or m["line"] == line:
                self.f_machine.addItem(m["name"], m["name"])
        self.f_machine.setCurrentIndex(max(0, self.f_machine.findData(keep or "")))
        self.f_machine.blockSignals(False)

    def _line_changed(self, *_):
        self._fill_machines(self.f_machine.currentData())   # only the chosen line's machines
        self.run()

    def _part_typed(self):
        i = self.f_part.findText(self.f_part.currentText(), Qt.MatchFlag.MatchContains)
        if not self.f_part.currentText().strip():
            i = 0
        if i >= 0 and i != self.f_part.currentIndex():
            self.f_part.setCurrentIndex(i)
            self.run()

    def _clear_usage_filters(self):
        for w in (self.f_line, self.f_part):
            w.blockSignals(True)
            w.setCurrentIndex(0)
            w.blockSignals(False)
        self._fill_machines("")
        self.run()

    def _preset(self, key):
        a, b = preset_range(key)
        for d, v in ((self.d_from, a), (self.d_to, b)):
            d.blockSignals(True)
            d.setDate(QDate(v.year, v.month, v.day))
            d.blockSignals(False)
        self.run()

    def _manual_date(self, *_):
        self.preset.set_current("", emit=False)       # a date was picked manually: clear the preset range marker
        self.run()

    def _params(self) -> rb.Params:
        f, t = self.d_from.date(), self.d_to.date()
        start, end = date(f.year(), f.month(), f.day()), date(t.year(), t.month(), t.day())
        if end < start:
            start, end = end, start
        usage = getattr(self, "_usage_report", False)
        return rb.Params(start, end, self.wh.currentData() or "", self.cat.currentData(), self.idle.value(),
                         line=(self.f_line.currentData() or "") if usage else "",
                         machine=(self.f_machine.currentData() or "") if usage else "",
                         product_id=self.f_part.currentData() if usage else None, cost=self.ctx.can("cost"))

    # ---- rapor ----
    def run(self):
        if getattr(self, "_loading", True):       # signals must not run the report during setup
            return
        it = self.list.currentItem()
        if it is None:
            return
        key = it.data(Qt.ItemDataRole.UserRole)
        if key is None:
            return
        from PyQt6.QtCore import QSettings
        from ...config import APP_ORG
        QSettings(APP_ORG, "WMS").setValue("reports/last", key)
        self.req_btn.setVisible(key == "shortage")             # purchase request only from the shortage list
        _, _, _, uses_dates, uses_idle, uses_wh = rb.reports_for(self.ctx.can("cost"))[key]
        self.date_box.setEnabled(uses_dates)
        self.range_box.setEnabled(uses_dates)
        self.date_box.setToolTip("" if uses_dates else "Bu rapor anlık durumu gösterir; tarih aralığı kullanılmaz")
        self.idle.setVisible(uses_idle)
        self.wh.setVisible(uses_wh)
        self.wh_lbl.setVisible(uses_wh)
        self._usage_report = key in rb.USAGE_FILTERED          # line / machine / part only where they apply
        self.ubar.setVisible(self._usage_report)
        with self.ctx.scope() as s:
            self.report = r = rb.build(s, key, self._params())
        self.r_title.setText(r.title)
        self._sub = f"{rb.reports_for(self.ctx.can("cost"))[key][1]}  ·  {r.subtitle}"
        self.r_sub.setText(self._sub + f"  ·  {len(r.rows)} satır")
        for i, k in enumerate(self.kpis):
            if i < len(r.kpis):
                title, value, tone = r.kpis[i]
                k.title.setText(title)
                k.title.setToolTip(title)
                k.tone = tone
                k.set(value, "")
                k.value.setWordWrap(True)
                k.value.setToolTip(value)
                k.setVisible(True)
            else:
                k.setVisible(False)
        self._fill_table(r)
        if r.chart and r.chart[1]:
            self.ccard.title.setText(r.chart[0])
            self.ccard.title.setVisible(True)
            self.chart.set_data(r.chart[1][:10])
            self.ccard.setVisible(True)
        else:
            self.ccard.setVisible(False)
        self.notes.setText("\n".join(f"• {n}" for n in r.notes))

    def _fill_table(self, r: rb.Report):
        old = self.table
        main = next((i for i, c in enumerate(r.columns) if c.title in ("Ürün", "Kullanıcı", "Product", "User")), 0)
        self.table = make_table([c.title for c in r.columns], stretch=[main],
                                keep=[i for i, c in enumerate(r.columns) if c.kind in ("status", "money", "date")])
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)   # the report's own order is kept
        self.tcard.body.replaceWidget(old, self.table)
        self.table.doubleClicked.connect(self._open_row)
        self.table.setToolTip("Çift tıklayın: satırdaki ürünün bilgi sayfası açılır")
        old.hide()                      # do not show above the new table while waiting for deletion
        old.setParent(None)
        old.deleteLater()
        rows = []
        for row in r.rows:
            cells = []
            for v, c in zip(row, r.columns):
                txt = cell_text(v, c.kind)
                if c.kind == "status":
                    cells.append(Cell(txt, TONE.get(v), align="center"))
                elif c.kind in ("qty", "money", "pct", "int", "days"):
                    cells.append(Cell(txt, num=v if isinstance(v, (int, float)) else -1))
                elif c.kind == "date":
                    cells.append(Cell(txt, num=v.timestamp() if isinstance(v, datetime) else
                                      datetime.combine(v, datetime.min.time()).timestamp() if isinstance(v, date) else 0,
                                      align="left"))
                else:
                    cells.append(Cell(txt))
            rows.append(cells)
        set_rows(self.table, rows)
        self._filter_table()
        tot = r.totals()
        if tot and r.rows:
            self.foot.setText("Toplam  ·  " + "   ·   ".join(f"{c.title}: {cell_text(v, c.kind)}"
                                                           for c, v in zip(r.columns, tot) if c.total))
        else:
            self.foot.setText("Bu ölçütlere uyan kayıt yok." if not r.rows else "")

    # ---- output ----
    def _need(self) -> bool:
        if not self.report:
            self.ctx.fail("Önce bir rapor seçin")
            return False
        return True

    def _filename(self, ext: str) -> str:
        return f"{self.report.title.lower().replace(' ', '_')}_{datetime.now():%Y%m%d}.{ext}"

    def export_excel(self):
        if not self._need():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Excel kaydet", self._filename("xlsx"), "Excel (*.xlsx)")
        if path:
            who, company = self.ctx.user["full_name"], self._company()
            self.ctx.save_file(lambda: to_excel(self.report, path, who, company), "Rapor Excel'e kaydedildi")

    def export_pack(self):
        path, _ = QFileDialog.getSaveFileName(self, "Rapor paketi kaydet",
                                              f"bakim_rapor_paketi_{datetime.now():%Y%m%d}.xlsx", "Excel (*.xlsx)")
        if path:
            self.ctx.save_file(lambda: self.build_pack(path), "Rapor paketi kaydedildi")

    def export_request(self):
        """Purchase request Excel in the company's layout (IFS code first)."""
        from ...services.report_export import purchase_request
        path, _ = QFileDialog.getSaveFileName(self, "Talep listesi kaydet",
                                              f"satin_alma_talep_{datetime.now():%Y%m%d}.xlsx", "Excel (*.xlsx)")
        if not path:
            return
        who, company = self.ctx.user["full_name"], self._company()

        def make():
            with self.ctx.scope() as s:
                out, n, missing = purchase_request(s, path, who, company)
            if not n:
                self.ctx.warn("Ana depoda kritik / uyarı seviyesinde ürün yok — talep listesi boş")
            if missing:
                self.ctx.fail(f"Talep listesindeki {missing} üründe onaylı IFS kodu yok (kırmızı / sarı hücreler)", "KRİTİK")
            return out
        self.ctx.save_file(make, "Talep listesi kaydedildi")

    def build_pack(self, path: str) -> str:
        p = self._params()
        with self.ctx.scope() as s:
            reps = [rb.build(s, k, p) for k in rb.reports_for(self.ctx.can("cost"))]
            period = p.label(s)
        return to_excel_pack(reps, path, self.ctx.user["full_name"], period, self._company())

    def export_csv(self):
        if not self._need():
            return
        path, _ = QFileDialog.getSaveFileName(self, "CSV kaydet", self._filename("csv"), "CSV (*.csv)")
        if path:
            self.ctx.save_file(lambda: to_csv(self.report, path), "Rapor CSV olarak kaydedildi")

    def _company(self) -> str:
        from ...db import get_setting
        with self.ctx.scope() as s:
            return get_setting(s, "company_name", "")

    def export_pdf(self):
        if not self._need():
            return
        path, _ = QFileDialog.getSaveFileName(self, "PDF kaydet", self._filename("pdf"), "PDF (*.pdf)")
        if path:
            who, company = self.ctx.user["full_name"], self._company()
            self.ctx.save_file(lambda: save_pdf(self.report, path, who, company), "Rapor PDF olarak kaydedildi")

    def _printer(self):
        from PyQt6.QtPrintSupport import QPrinter
        from ..report_print import ReportPrinter
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setDocName(self.report.title)
        rp = ReportPrinter(self.report, self.ctx.user["full_name"], self._company())
        rp.setup(printer)                     # A4, orientation from the table width, margins
        return printer, rp

    def preview(self):
        """Print preview: the pages exactly as they are printed / saved as PDF."""
        if not self._need():
            return
        from PyQt6.QtPrintSupport import QPrintPreviewWidget
        from PyQt6.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout
        printer, rp = self._printer()
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Önizleme · {self.report.title}")
        dlg.resize(1100, 820)
        layout = QVBoxLayout(dlg)
        layout.addWidget(label(self.report.title, h2=True))
        layout.addWidget(label(self.report.subtitle, muted=True, wrap=True))
        bar = QHBoxLayout()
        layout.addLayout(bar)
        view = QPrintPreviewWidget(printer, dlg)
        layout.addWidget(view, 1)
        page = label("")

        def step(offset):
            view.setCurrentPage(max(1, min(view.pageCount(), view.currentPage() + offset)))

        for title, callback in [
            ("Önceki sayfa", lambda: step(-1)), ("Sonraki sayfa", lambda: step(1)),
            ("Sayfaya sığdır", view.fitInView), ("Genişliğe sığdır", view.fitToWidth),
            ("−", view.zoomOut), ("+", view.zoomIn),
        ]:
            action = button(title)
            action.clicked.connect(lambda _checked=False, fn=callback: fn())
            bar.addWidget(action)
        bar.addWidget(page)
        bar.addStretch(1)
        for title, icon, callback in [("PDF kaydet", "download", self.export_pdf), ("Yazdır", "printer", self.print_report)]:
            action = button(title, icon)
            action.clicked.connect(callback)
            bar.addWidget(action)
        view.previewChanged.connect(lambda: page.setText(f"{view.currentPage()} / {view.pageCount()}"))
        view.paintRequested.connect(rp.render)
        view.updatePreview()
        view.fitInView()
        dlg.exec()

    def print_report(self):
        if not self._need():
            return
        from PyQt6.QtPrintSupport import QPrintDialog
        printer, rp = self._printer()
        if QPrintDialog(printer, self).exec():
            rp.render(printer)

    # ---- table helpers ----
    def _filter_table(self, *_):
        """Live search in the report table (all columns, Turkish case-insensitive)."""
        from ..global_search import norm
        words = norm(self.tsearch.text()).split() if hasattr(self, "tsearch") else []
        t_ = self.table
        shown = 0
        for r in range(t_.rowCount()):
            hay = norm(" ".join(t_.item(r, c).text() for c in range(t_.columnCount()) if t_.item(r, c)))
            hide = bool(words) and not all(w in hay for w in words)
            t_.setRowHidden(r, hide)
            shown += not hide
        if self.report is not None and words:
            self.r_sub.setText(self._sub + f"  ·  {shown} / {len(self.report.rows)} satır gösteriliyor")
        elif self.report is not None:
            self.r_sub.setText(self._sub + f"  ·  {len(self.report.rows)} satır")

    def _open_row(self, index):
        """Double click: the product of the row (stock code column) opens in the product info page."""
        if self.report is None:
            return
        col = next((i for i, c in enumerate(self.report.columns) if c.title in ("Stok kodu", "IFS code", "Stok kodu", "Stock code")), None)
        it = self.table.item(index.row(), col) if col is not None else None
        sku = it.text().strip() if it else ""
        if not sku or sku == "—":
            return
        from ...services import catalog
        with self.ctx.scope() as s:
            prod = catalog.get_by_sku(s, sku)
            pid = prod.id if prod else None
        if pid:
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, pid, self).exec()


NUM = {"qty", "money", "pct", "int", "days"}


def save_pdf(r: rb.Report, path: str, who: str = "", company: str = "") -> str:
    """PDF with the report layout engine (page header / footer, page x / y, repeated column header)."""
    from ..report_print import save_pdf as _save
    return _save(r, path, who, company)
