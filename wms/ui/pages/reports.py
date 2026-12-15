# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reports: parameterised reports, highlight values, chart, table; Excel / PDF / print."""
from dataclasses import replace
from datetime import date, datetime, timedelta

from PyQt6.QtCore import QAbstractTableModel, QDate, QEvent, QObject, QSize, Qt
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidget,
                             QListWidgetItem, QSizePolicy, QSpinBox, QVBoxLayout, QWidget)
from sqlalchemy import select

from ...i18n import t
from ...models import Category
from ...services import report_builder as rb
from ...services.report_export import cell_text, to_csv, to_excel, to_excel_pack
from .. import icons
from ..base import KEY_ROLE, Page, key_at, make_model_table, make_table
from ..theme import T, qcolor
from ..widgets import (Badge, Card, HBarChart, KpiCard, Segmented, TileRow, button, dialog_header, divider,
                       label, search_edit)

PRESETS = [("month", "Bu ay"), ("last_month", "Geçen ay"), ("30", "Son 30 gün"), ("90", "Son 90 gün"), ("year", "Bu yıl")]


# Plain-language "what to do with this report" guidance + optional quick-action target:
# key -> (guidance text, button label, target kind ("page" | "report"), target key, params, required perm | None)
REPORT_GUIDE = {
    "movement_summary": (
        "Dönemdeki mal kabul, tüketim, transfer, iade ve düzeltmeleri ürün bazında gösterir. "
        "Tarihi, partiyi ve işlemi yapan kişiyi görmek için Hareketler sayfasını açın.",
        "Hareketleri aç", "page", "movements", {}, None),
    "usage_summary": (
        "Seçili dönemde hangi parçadan ne kadar harcandığını ve mevcut stoğun kaç gün yeteceğini gösterir. "
        "14 günden az yetecek satırlara çift tıklayıp stok kurallarını kontrol edin.",
        "Eksik listesine geç", "report", "shortage", {}, None),
    "usage_by_machine": (
        "Hangi makine / hatta hangi parçanın ne sıklıkla harcandığını gösterir. Yukarıdan Hat veya Makine "
        "seçerek tek bir ekipmana odaklanabilirsiniz.",
        "Makineleri aç", "page", "machines", {}, None),
    "usage_history": (
        "Her kullanım işlemini tek tek listeler. Arıza veya bakım geçmişini incelemek için tarih, makine "
        "ya da parça süzün; Excel / PDF ile paylaşın.",
        "Hareketleri aç", "page", "movements", {}, None),
    "machine_analysis": (
        "En sık parça tüketen makineleri ve arıza / bakım dağılımını karşılaştırır. Bir makine satırına "
        "çift tıklayarak o makinenin tek tek kullanım geçmişini açabilirsiniz.",
        "Makineleri aç", "page", "machines", {}, None),
    "usage_trend": (
        "Tüketimin haftalık / aylık artış ve azalışını önceki dönemle karşılaştırır. Ani yükseliş görülen "
        "dönemlerde hangi parçaların harcandığını Kullanım özeti'nden inceleyin.",
        "Kullanım özetine geç", "report", "usage_summary", {}, None),
    "replacement_interval": (
        "GECİKTİ ve YAKLAŞIYOR satırları planlı değişim zamanı gelen parçalardır. Değişim aralığı eklemek "
        "veya güncellemek için Makineler sayfasını kullanın.",
        "Makineleri aç", "page", "machines", {}, None),
    "shortage": (
        "KRİTİK (kırmızı) ve UYARI (sarı) satırlar stok kuralının altındadır. Sağ üstten Talep listesi ile "
        "satın alma Excel'i çıkarın veya bir satıra çift tıklayıp ürün detayını açın.",
        "Stok kurallarını aç", "page", "rules", {}, "rules"),
    "lot_aging": (
        "Belirlediğiniz gün eşiğinden uzun süredir depoda bekleyen partileri listeler. Kayış, conta gibi "
        "yaşlanan malzemeleri öncelikli tüketmek için kontrol edin.",
        "Stok durumunu aç", "page", "stock", {}, None),
    "expiry": (
        "GEÇTİ (kırmızı) partileri kullanmayın; YAKLAŞTI (sarı) partileri öncelikli tüketin. Parti ve raf "
        "ayrıntısı için satıra çift tıklayın.",
        "Stok durumunu aç", "page", "stock", {}, None),
    "count_diffs": (
        "Sayımda sistemden fazla veya eksik çıkan parçaları özetler. Bekleyen sayımları onaylamak ya da "
        "yeni sayım açmak için Sayım sayfasına geçin.",
        "Sayım sayfasını aç", "page", "stock_adjust", {}, "count"),
    "cancel_reasons": (
        "Hangi işlemlerin hangi nedenle geri alındığını gösterir. Sık tekrarlanan hataları tespit edip "
        "depo akışını iyileştirmek için kullanın.",
        "Hareketleri aç", "page", "movements", {}, None),
    "cost_summary": (
        "Seçili dönemdeki parça kullanım maliyetlerini makine ve ürün bazında özetler. Birim fiyatı eksik "
        "ürünleri tamamlamak için Ürünler sayfasını kullanın.",
        "Ürünleri aç", "page", "products", {}, None),
    "price_history": (
        "Ürün birim fiyatlarının zaman içindeki değişimini listeler. Güncel fiyatı görmek veya değiştirmek "
        "için satırdaki ürüne çift tıklayın.",
        "Ürünleri aç", "page", "products", {}, None),
    "stock_value": (
        "Depodaki kullanılabilir stoğun parasal değerini ürün ve depo bazında gösterir. Envanter paylaşımı "
        "için sağ üstten Excel veya PDF alabilirsiniz.",
        "Stok durumunu aç", "page", "stock", {}, None),
}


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


class _NoWheelFilter(QObject):
    """Prevents mouse-wheel scrolling on the reports page from accidentally mutating filter combos/spinboxes."""

    def eventFilter(self, obj, event):        # noqa: N802 (Qt name)
        if event.type() == QEvent.Type.Wheel:
            event.ignore()
            return True
        return super().eventFilter(obj, event)


def _kpi_icon(title: str, tone: str) -> str:
    low = title.lower()
    if any(k in low for k in ("maliyet", "değer", "tutar", "fiyat", "cost", "value")):
        return "dollar"
    if tone in ("danger", "warning") or any(k in low for k in ("kritik", "gecik", "fark", "eksik", "iptal", "uyarı")):
        return "alert"
    if any(k in low for k in ("gün", "süre", "skt", "bekle", "day", "expir")):
        return "clock"
    if any(k in low for k in ("parça", "kalem", "çeşit", "ürün", "stok", "part", "item")):
        return "box"
    if any(k in low for k in ("işlem", "makine", "kullanım", "hareket", "machine", "usage")):
        return "activity"
    return "trend"


class ReportTableModel(QAbstractTableModel):
    """Project formatted cells on demand and retain the original row IDs for exports and drill-down."""

    def __init__(self, report):
        super().__init__()
        self.report = report
        self.visible = list(range(len(report.rows)))
        self._search_text: list[str] | None = None
        self._words: tuple[str, ...] = ()
        self._sort_column = -1
        self._sort_order = Qt.SortOrder.AscendingOrder

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.visible)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.report.columns)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole
                and 0 <= section < len(self.report.columns)):
            return self.report.columns[section].title
        return super().headerData(section, orientation, role)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row = self.visible[index.row()]
        if role == KEY_ROLE:
            return row
        col = index.column()
        kind = self.report.columns[col].kind
        value = self.report.rows[row][col]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            text = cell_text(value, kind)
            return text if role == Qt.ItemDataRole.DisplayRole or len(text) > 24 else None
        if role == Qt.ItemDataRole.UserRole and kind in NUM:
            return value
        if role == Qt.ItemDataRole.TextAlignmentRole:
            align = (Qt.AlignmentFlag.AlignRight if kind in NUM else Qt.AlignmentFlag.AlignHCenter if kind == "status"
                     else Qt.AlignmentFlag.AlignLeft)
            return align | Qt.AlignmentFlag.AlignVCenter
        if role == Qt.ItemDataRole.ForegroundRole and kind == "status" and value in rb.STATUS_TONES:
            return QBrush(qcolor(T.tone(rb.STATUS_TONES[value])[0]))
        if role == Qt.ItemDataRole.FontRole and kind == "status" and value in rb.STATUS_TONES and self.parent() is not None:
            font = self.parent().font()
            font.setBold(True)
            return font
        return None

    def _order_rows(self):
        column = self._sort_column
        if column < 0:
            self.visible.sort()
            return
        kind = self.report.columns[column].kind

        def sort_key(row):
            value = self.report.rows[row][column]
            if kind in NUM:
                return value if isinstance(value, (int, float)) else -1
            if kind in ("date", "datetime"):
                return value.isoformat() if isinstance(value, date) else ""
            return cell_text(value, kind).lower()

        self.visible.sort(key=sort_key, reverse=self._sort_order == Qt.SortOrder.DescendingOrder)

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        self._sort_column, self._sort_order = column, order
        if column < 0:
            return
        self.beginResetModel()
        self._order_rows()
        self.endResetModel()

    def filter_words(self, words):
        words = tuple(words)
        if words == self._words:
            return
        self._words = words
        from ..global_search import norm
        if words and self._search_text is None:
            columns = self.report.columns
            self._search_text = [norm(" ".join(cell_text(v, c.kind) for v, c in zip(row, columns)))
                                 for row in self.report.rows]
        visible = ([i for i, text in enumerate(self._search_text) if all(word in text for word in words)]
                   if words else list(range(len(self.report.rows))))
        self.beginResetModel()
        self.visible = visible
        self._order_rows()
        self.endResetModel()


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
        left = Card("Rapor seç", icon_name="trend")
        left.setFixedWidth(226)
        self.list = QListWidget()
        self.list.setObjectName("settingsNav")
        self.list.setProperty("flat", "true")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        reps = rb.reports_for(self.ctx.can("cost"))
        for group, keys in rb.REPORT_GROUPS:
            keys = [k for k in keys if k in reps]
            if not keys:
                continue
            head = QListWidgetItem(group)                           # section title (not selectable)
            head.setFlags(Qt.ItemFlag.NoItemFlags)
            f = head.font()
            f.setBold(True)
            f.setPointSize(max(8, f.pointSize() - 1))
            head.setFont(f)
            head.setForeground(QBrush(QColor(T.c["muted"])))
            head.setSizeHint(QSize(198, 28))
            self.list.addItem(head)
            for key in keys:
                title, desc = reps[key][0], reps[key][1]
                it = QListWidgetItem(title)   # the description appears under the title on the right
                it.setData(Qt.ItemDataRole.UserRole, key)
                it.setToolTip(desc)
                it.setSizeHint(QSize(198, 34))
                self.list.addItem(it)
        self.list.currentRowChanged.connect(self._row_changed)
        left.body.addWidget(self.list, 1)
        leftcol.addWidget(left, 3)
        self.ccard = Card("", icon_name="activity")          # chart on the left: the table uses the full width
        self.ccard.setFixedWidth(226)
        self.chart = HBarChart(0)
        self.ccard.body.addWidget(self.chart)
        self.ccard.body.addStretch(1)
        leftcol.addWidget(self.ccard, 2)
        row.addLayout(leftcol)

        from ..widgets import scroll_column
        area, right = scroll_column(12)                  # a low window scrolls here; the table keeps its rows
        row.addWidget(area, 1)

        # parameters grouped in one crisp card (row 1 dates, row 2 filters, row 3 usage filters)
        self._no_wheel = _NoWheelFilter(self)
        fcard = Card()
        fcard.layout().setContentsMargins(10, 10, 10, 10)
        fcard.layout().setSpacing(0)
        fcard.body.setSpacing(8)
        pbar = QHBoxLayout()
        pbar.setSpacing(6)
        fbar = QHBoxLayout()
        fbar.setSpacing(6)
        self.preset = Segmented(PRESETS, "30")
        self.preset.changed.connect(self._preset)
        self.d_from, self.d_to = QDateEdit(), QDateEdit()
        for d in (self.d_from, self.d_to):
            d.setCalendarPopup(True)
            d.setDisplayFormat("dd.MM.yyyy")
            d.setMinimumHeight(34)
            d.setMinimumWidth(122)          # do not cut off the year
            d.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            d.installEventFilter(self._no_wheel)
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
            w.setMinimumHeight(34)
            w.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            w.installEventFilter(self._no_wheel)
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
        fbar.addWidget(self.cat, 1)
        fbar.addWidget(self.idle)
        fbar.addStretch(1)
        self.cat.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cat.setMinimumContentsLength(14)
        self.cat.setMinimumWidth(156)
        self.cat.setMaximumWidth(280)
        fcard.body.addLayout(pbar)
        fcard.body.addLayout(fbar)
        self.ubar = QWidget()                            # usage filters (row 3, only for usage reports)
        ub = QHBoxLayout(self.ubar)
        ub.setContentsMargins(0, 0, 0, 0)
        ub.setSpacing(8)
        for text, w in (("Hat", self.f_line), ("Makine", self.f_machine), ("Parça", self.f_part)):
            ub.addWidget(label(text, muted=True))
            ub.addWidget(w, 1)
        clear = button("", "x", variant="ghost", tip="Süzgeçleri temizle")
        clear.setFixedWidth(34)
        clear.clicked.connect(self._clear_usage_filters)
        ub.addWidget(clear)
        fcard.body.addWidget(self.ubar)
        right.addWidget(fcard)

        head_row = QHBoxLayout()
        head_row.setSpacing(10)
        head = QVBoxLayout()
        head.setSpacing(2)
        self.r_title = label("", h2=True)
        self.r_sub = label("", wrap=True, muted=True)
        self.r_sub.setTextFormat(Qt.TextFormat.PlainText)
        head.addWidget(self.r_title)
        head.addWidget(self.r_sub)
        head_row.addLayout(head, 1)
        self.row_badge = Badge("", "primary")
        self.row_badge.hide()
        head_row.addWidget(self.row_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        right.addLayout(head_row)

        self.kpis = [KpiCard("", "trend", "primary") for _ in range(5)]
        for k in self.kpis:
            k.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.kpi_row = TileRow(self.kpis, min_w=172, spacing=12)
        right.addWidget(self.kpi_row)
        self.quantities = label("", wrap=True)
        self.quantities.setTextFormat(Qt.TextFormat.PlainText)
        self.quantities.setObjectName("reportTotals")
        self.quantities.hide()
        right.addWidget(self.quantities)

        self.guide_box = QFrame()
        self.guide_box.setObjectName("reportGuide")
        gl = QHBoxLayout(self.guide_box)
        gl.setContentsMargins(12, 9, 12, 9)
        gl.setSpacing(10)
        self._guide_ic = QLabel()
        self._guide_ic.setFixedSize(24, 24)
        self._guide_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gl.addWidget(self._guide_ic, 0, Qt.AlignmentFlag.AlignTop)
        self.guide_lbl = label("", wrap=True)
        self.guide_lbl.setStyleSheet("font-size:12.5px;")
        gl.addWidget(self.guide_lbl, 1)
        self.guide_btn = button("", "chevrons-right", variant="ghost")
        self.guide_btn.clicked.connect(self._run_guide_action)
        gl.addWidget(self.guide_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self._guide_action = None
        self.guide_box.hide()
        right.addWidget(self.guide_box)

        self.tcard = Card()
        self.tsearch = search_edit("Tabloda ara (yazdıkça süzer)…")
        self.tsearch.textChanged.connect(self._filter_table)
        search_row = QHBoxLayout()
        search_row.addWidget(self.tsearch, 1)
        self.visible_output = QCheckBox("Yalnız görünen satırları aktar")
        self.visible_output.setChecked(True)
        self.visible_output.hide()
        search_row.addWidget(self.visible_output)
        self.tcard.body.addLayout(search_row)
        self.table = make_table(["—"], stretch=[0])
        self.table.setMinimumHeight(280)
        self.tcard.body.addWidget(self.table, 1)
        self.foot = label("", wrap=True)
        self.foot.setObjectName("reportTotals")
        self.foot.hide()
        self.tcard.body.addWidget(self.foot)
        self.notes = label("", muted=True, wrap=True)
        self.notes.hide()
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
        if it and it.data(Qt.ItemDataRole.UserRole) != "usage_history" and isinstance(self.f_machine.currentData(), (list, tuple)):
            self._fill_machines()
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
            self._machines = maintenance.report_machines(s)
            lines = sorted({m["line"] for m in self._machines if m["line"]})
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

    def _fill_machines(self, keep=None):
        line = self.f_line.currentData()
        self.f_machine.blockSignals(True)
        self.f_machine.clear()
        self.f_machine.addItem("Tüm makineler", "")
        names = {m["name"] for m in getattr(self, "_machines", []) if not line or m["line"] == line}
        for name in sorted(names):
            self.f_machine.addItem(name, name)
        if isinstance(keep, (list, tuple)) and (not line or line == keep[2]):
            self.f_machine.addItem(f"{keep[0] or '—'} · {keep[2] or '—'}", tuple(keep))
            self.f_machine.setCurrentIndex(self.f_machine.count() - 1)
        else:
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
        machine = self.f_machine.currentData() if usage else ""
        recorded = tuple(machine) if isinstance(machine, (list, tuple)) else None
        key = self.list.currentItem().data(Qt.ItemDataRole.UserRole)
        _, _, _, dates, idle, wh = rb.reports_for(self.ctx.can("cost"))[key]
        if not dates:
            end = date.today()
            start = end - timedelta(days=29)
        return rb.Params(start, end, (self.wh.currentData() or "") if wh else "", self.cat.currentData(),
                         self.idle.value() if idle else 60,
                         line=(self.f_line.currentData() or "") if usage else "",
                         machine=(recorded[0] if recorded else machine) or "",
                         recorded_machine=recorded,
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
        self.date_box.setVisible(uses_dates)
        self.range_box.setVisible(uses_dates)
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
                k.icon_name = _kpi_icon(title, tone)
                k.set(value, "", tone if tone in ("danger", "warning") else "muted")
                k.value.setWordWrap(True)
                k.value.setToolTip(value)
                k.setVisible(True)
            else:
                k.setVisible(False)
        self.kpi_row.reflow()
        quantities = rb.quantity_summary(r)
        self.quantities.setText(f"{t('Birim bazında toplamlar')}\n" + "   |   ".join(f"{title} · {value}" for title, value in quantities))
        self.quantities.setVisible(bool(quantities))
        self._fill_table(r)
        if r.chart and r.chart[1]:
            self.ccard.title.setText(r.chart[0])
            self.ccard.title.setVisible(True)
            self.chart.set_data(r.chart[1][:10])
            self.ccard.setVisible(True)
        else:
            self.ccard.setVisible(False)
        notes_text = "\n".join(f"• {n}" for n in r.notes)
        self.notes.setText(notes_text)
        self.notes.setVisible(bool(notes_text))
        self._update_guide(key)

    def _update_guide(self, key: str):
        info = REPORT_GUIDE.get(key)
        if not info:
            self.guide_box.hide()
            self._guide_action = None
            return
        text, btn_label, kind, target, params, perm = info
        fg, bg = T.tone("primary")
        self._guide_ic.setStyleSheet(f"background:{bg}; border-radius:6px;")
        self._guide_ic.setPixmap(icons.pixmap("info", fg, 14))
        self.guide_lbl.setText(t(text))
        from ...navigation import pages_for
        mine = set(pages_for(self.ctx.user))
        can_go = kind == "report" or (target in mine and (not perm or self.ctx.can(perm)))
        self.guide_btn.setText(t(btn_label))
        self.guide_btn.setVisible(can_go)
        self._guide_action = (kind, target, params) if can_go else None
        self.guide_box.show()

    def _run_guide_action(self):
        if not self._guide_action:
            return
        kind, target, params = self._guide_action
        if kind == "report":
            self.open_with(target)
        else:
            self.ctx.navigate.emit(target, dict(params))

    def _fill_table(self, r: rb.Report):
        old = self.table
        main = next((i for i, c in enumerate(r.columns) if c.title in ("Ürün", "Kullanıcı", "Product", "User")), 0)
        kinds = ("status", "money", "date", "datetime")
        self.table = make_model_table(ReportTableModel(r), main, [i for i, c in enumerate(r.columns) if c.kind in kinds])
        self.table.setMinimumHeight(280)
        self.tcard.body.replaceWidget(old, self.table)
        self.table.doubleClicked.connect(self._open_row)
        self.table.setToolTip("Çift tıklayın: bu satırın kullanım geçmişi açılır" if r.key == "machine_analysis" else
                              "Çift tıklayın: satırdaki ürünün bilgi sayfası açılır")
        old.hide()                      # do not show above the new table while waiting for deletion
        old.setParent(None)
        old.deleteLater()
        self._filter_table()

    # ---- output ----
    def _need(self) -> bool:
        if not self.report:
            self.ctx.fail("Önce bir rapor seçin")
            return False
        return True

    def _filename(self, ext: str) -> str:
        return f"{self.report.title.lower().replace(' ', '_')}_{datetime.now():%Y%m%d}.{ext}"

    def _output_report(self):
        query = self.tsearch.text().strip()
        if not query or not self.visible_output.isChecked():
            return self.report
        rows = [self.report.rows[row] for row in self.table.model().visible]
        return replace(self.report, rows=rows, kpis=[], chart=None,
                       subtitle=f"{self.report.subtitle} · {query} · {len(rows)} / {len(self.report.rows)}",
                       notes=[])

    def export_excel(self):
        if not self._need():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Excel kaydet", self._filename("xlsx"), "Excel (*.xlsx)")
        if path:
            who, company = self.ctx.user["full_name"], self._company()
            report = self._output_report()
            self.ctx.save_file(lambda: to_excel(report, path, who, company), "Rapor Excel'e kaydedildi")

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
            report = self._output_report()
            self.ctx.save_file(lambda: to_csv(report, path), "Rapor CSV olarak kaydedildi")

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
            report = self._output_report()
            self.ctx.save_file(lambda: save_pdf(report, path, who, company), "Rapor PDF olarak kaydedildi")

    def _printer(self):
        from PyQt6.QtPrintSupport import QPrinter
        from ..report_print import ReportPrinter
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setDocName(self.report.title)
        rp = ReportPrinter(self._output_report(), self.ctx.user["full_name"], self._company())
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
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)
        layout.addWidget(dialog_header(self.report.title, rp.r.subtitle, "printer"))
        tbar_card = Card()
        tbar_card.layout().setContentsMargins(12, 8, 12, 8)
        tbar_card.layout().setSpacing(0)
        bar = QHBoxLayout()
        bar.setSpacing(6)
        tbar_card.body.addLayout(bar)
        layout.addWidget(tbar_card)
        view = QPrintPreviewWidget(printer, dlg)
        layout.addWidget(view, 1)
        page = Badge("", "muted")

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
        for title, icon, variant, callback in [("PDF kaydet", "download", "", self.export_pdf),
                                               ("Yazdır", "printer", "primary", self.print_report)]:
            action = button(title, icon, variant=variant)
            action.clicked.connect(callback)
            bar.addWidget(action)
        layout.addWidget(divider())
        close_row = QHBoxLayout()
        close_row.addStretch(1)
        cb = button("Kapat")
        cb.clicked.connect(dlg.accept)
        close_row.addWidget(cb)
        layout.addLayout(close_row)
        view.previewChanged.connect(lambda: page.set(f"{view.currentPage()} / {view.pageCount()}", "muted"))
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
        self.visible_output.setVisible(bool(words))
        model = self.table.model()
        if not isinstance(model, ReportTableModel):
            return
        model.filter_words(words)
        r = self.report
        if words:
            subset = [r.rows[row] for row in model.visible]
            self._show_totals(replace(r, rows=subset))
            self.r_sub.setText(self._sub)
            self.row_badge.set(f"{len(subset)} / {len(r.rows)} satır", "warning" if not subset else "primary")
            self.row_badge.show()
        else:
            self._show_totals(r)
            self.r_sub.setText(self._sub)
            self.row_badge.set(f"{len(r.rows)} satır", "muted" if not r.rows else "primary")
            self.row_badge.show()

    def _show_totals(self, r):
        tot = r.totals()
        if tot and r.rows:
            self.foot.setText("Toplam  ·  " + "   ·   ".join(f"{c.title}: {cell_text(v, c.kind)}"
                                                           for c, v in zip(r.columns, tot) if c.total))
            self.foot.show()
        elif not r.rows:
            self.foot.setText("Bu ölçütlere uyan kayıt yok.")
            self.foot.show()
        else:
            self.foot.clear()
            self.foot.hide()

    def _open_row(self, index):
        """Double click: the product of the row (stock code column) opens in the product info page."""
        if self.report is None:
            return
        if self.report.key == "machine_analysis":
            group = self.report.machine_groups[key_at(self.table, index.row())]
            self.tsearch.clear()
            self._fill_machines(group)
            self.open_with("usage_history")
            return
        col = next((i for i, c in enumerate(self.report.columns) if c.title in ("Stok kodu", "IFS code", "Stok kodu", "Stock code")), None)
        sku = str(index.siblingAtColumn(col).data() or "").strip() if col is not None else ""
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
