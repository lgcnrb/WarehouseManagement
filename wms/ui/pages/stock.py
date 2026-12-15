# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Stock view by location."""
from PyQt6.QtCore import QSettings, QSignalBlocker, QSize, Qt
from PyQt6.QtGui import QImageReader, QPixmap
from PyQt6.QtWidgets import QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from ...config import APP_ORG
from ...i18n import t
from ...services import catalog, importer, maintenance, stock
from ...units import fmt
from .. import icons
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ..catalog_lookup import open_search, search_url
from ..theme import T
from ..widgets import Card, ElideLabel, FitLabel, MultiFilterButton, QtySpin, Segmented, TileRow, button, flow_host, label, scroll_column, search_edit


class StockPage(Page):
    title = "Stok"
    subtitle = "Hangi üründen hangi adreste kaç adet var"

    def __init__(self, ctx):
        super().__init__(ctx)
        b = button("Excel'e aktar", "download", tip="Arama ve süzgeçlere uyan tüm stok satırlarını aktarır")
        b.clicked.connect(self.export)
        self.actions.addWidget(b)
        self.wh = Segmented([("", "Tümü"), ("ANA", "Ana depo"), ("KUCUK", "Küçük depo"),
                             ("EKIPMAN", "Ekipman alanı")], "")
        self.wh.changed.connect(self.refresh)
        self.search = search_edit("Stok kodu, IFS, ürün, parti veya adres ara…")
        self.search.changed.connect(self.refresh)
        self.search.setMinimumWidth(170)
        self.search.setProperty("flowFill", True)
        self.total = label("", muted=True, wrap=True)
        self.total.setProperty("flowFill", True)
        reset = button("Süzgeçleri temizle", "x", variant="ghost")
        reset.clicked.connect(self._reset_filters)
        filters = Card()
        line = flow_host(10)
        line.layout().addWidget(self.search)
        line.layout().addWidget(self.wh)
        filters.body.addWidget(line)

        fbar = flow_host(8)
        self.f_cat = MultiFilterButton("Kategori")
        self.f_cat.changed.connect(self.refresh)
        self.f_brand = MultiFilterButton("Marka")
        self.f_brand.changed.connect(self.refresh)
        self.f_kind = MultiFilterButton("Tür")
        self.f_kind.set_options([
            ("Raf", "NORMAL"),
            ("Giriş alanı", "GIRIS"),
            ("Ekipman alanı", "ALAN"),
            ("Yolda", "TRANSIT"),
            ("Karantina", "KARANTINA"),
        ])
        self.f_kind.changed.connect(self.refresh)
        fbar.layout().addWidget(self.f_cat)
        fbar.layout().addWidget(self.f_brand)
        fbar.layout().addWidget(self.f_kind)
        fbar.layout().addWidget(reset)
        fbar.layout().addWidget(self.total)
        filters.body.addWidget(fbar)
        self.body.addWidget(filters)

        card = Card()
        self.table = make_table(["Adres", "Tür", "Stok kodu", "IFS kodu", "Ürün", "Miktar", "Birim", "Parti", "Marka",
                                 "Üretici kodu", "Kategori"], stretch=[4], keep=[0, 2, 3, 5, 6, 7])
        self.table.empty_text = "Bu süzgeçlere uyan stok yok. Aramayı temizleyin veya başka bir depo seçin."
        info = button("Ürün bilgisi", "info")
        info.setEnabled(False)
        info.clicked.connect(lambda: self._show_product(selected_key(self.table)))
        self.actions.addWidget(info)
        self.table.itemSelectionChanged.connect(lambda: info.setEnabled(selected_key(self.table) is not None))
        self.table.doubleClicked.connect(lambda index: self._show_product(key_at(self.table, index.row())))
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)
        self._shown_rows: list[dict] = []

    LIMIT = 1500    # maximum number of rows on screen; use search / warehouse filter for more

    def open_with(self, search: str | None = None, wh: str | None = None, **kw):
        super().open_with(**kw)
        if wh is not None and wh in self.wh.buttons:
            self.wh.set_current(wh, emit=False)
        if search is not None:
            self.f_cat.clear()
            self.f_brand.clear()
            self.f_kind.clear()
            self.search.setText(search)

    def _reset_filters(self):
        self.wh.set_current("", emit=False)
        self.f_cat.clear()
        self.f_brand.clear()
        self.f_kind.clear()
        self.search.clear()
        self.search.apply_search()

    def refresh(self, *_):
        super().refresh()
        sel_cats = self.f_cat.selected()
        sel_brands = self.f_brand.selected()
        sel_kinds = self.f_kind.selected()
        has_multi = bool(sel_cats or sel_brands or sel_kinds)
        with self.ctx.scope() as s:
            all_rows, total_n, _ = stock.search_stock(s, self.search.text(), self.wh.current,
                                                      None if has_multi else self.LIMIT)
        cats = sorted({(r["category"] or "").strip() for r in all_rows if (r["category"] or "").strip()})
        cat_opts = [(c, c) for c in cats]
        if any(not (r["category"] or "").strip() for r in all_rows):
            cat_opts.append(("Kategorisiz", ""))
        self.f_cat.set_options(cat_opts)
        brands = sorted({(r["brand"] or "").strip() for r in all_rows if (r["brand"] or "").strip()})
        brand_opts = [(b, b) for b in brands]
        if any(not (r["brand"] or "").strip() for r in all_rows):
            brand_opts.append(("Markasız", ""))
        self.f_brand.set_options(brand_opts)

        if has_multi:
            filtered = [r for r in all_rows
                        if (not sel_cats or (r["category"] or "").strip() in sel_cats)
                        and (not sel_brands or (r["brand"] or "").strip() in sel_brands)
                        and (not sel_kinds or r["kind"] in sel_kinds)]
            n = len(filtered)
            rows = filtered[:self.LIMIT]
        else:
            n, rows = total_n, all_rows
        self._shown_rows = filtered if has_multi else rows

        kinds = {"NORMAL": ("Raf", "primary"), "GIRIS": ("Giriş alanı", "warning"), "TRANSIT": ("Yolda", "warning"),
                 "KARANTINA": ("Karantina", "danger"), "ALAN": ("Ekipman alanı", "success")}
        set_rows(self.table, [[Cell(r["location"], bold=True), Cell(*kinds[r["kind"]]), Cell(r["sku"], bold=True),
                               r["ifs"], r["name"], r["qty"], r["unit"], r["batch"] or Cell("partisiz", "muted"), r["brand"],
                               "" if r["code"] == r["sku"] else r["code"], r["category"] or "—"] for r in rows],
                 [(r["product_id"], r["location"], r["batch"]) for r in rows], preserve_selection=True)
        shown = f"{fmt(len(rows))} / {fmt(n)} kayıt gösteriliyor" if n > len(rows) else f"{fmt(n)} kayıt"
        detail = []
        if n == len(rows):
            by_unit = {}
            for row in rows:
                unit = row["unit"]
                by_unit[unit] = by_unit.get(unit, 0) + row["qty"]
            detail = [f"{fmt(qty)} {unit}" for unit, qty in sorted(by_unit.items())]
        if detail:
            shown += " · " + " / ".join(detail[:3]) + (" …" if len(detail) > 3 else "")
        self.total.setToolTip("\n".join(detail))
        self.total.setText(shown)

    def _show_product(self, key):
        if key is not None:
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, key[0], self).exec()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Kaydet", "stok.xlsx", "Excel (*.xlsx)")
        if path:
            text, warehouse = self.search.text(), self.wh.current
            has_multi = bool(self.f_cat.selected() or self.f_brand.selected() or self.f_kind.selected())
            picked = list(self._shown_rows) if has_multi else None

            def write():
                with self.ctx.scope() as s:
                    importer.export_stock(s, path, text=text, warehouse=warehouse, balances=picked)
            self.ctx.save_file(write, "Stok listesi kaydedildi")


class _PartPhoto(QLabel):
    def __init__(self, filenames, ratio):
        super().__init__()
        self._ratio = ratio
        self._photo = QPixmap()
        self.setObjectName("partCardPhoto")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAccessibleName(t("Ürün fotoğrafı"))
        self.setFixedHeight(88)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        for slot, name in enumerate(filenames, 1):
            path = maintenance.photo_path({maintenance.PHOTO_FIELDS[slot]: name}, slot)
            if path is None:
                continue
            reader = QImageReader(str(path))
            reader.setAutoTransform(True)
            size = reader.size()
            if size.isValid() and (size.width() > 800 or size.height() > 800):
                reader.setScaledSize(size.scaled(QSize(800, 800), Qt.AspectRatioMode.KeepAspectRatio))
            image = reader.read()
            if not image.isNull():
                self._photo = QPixmap.fromImage(image)
                break
        self._fit()

    def fit_height(self, width):
        height = max(88, min(360, round(width / self._ratio)))
        if self.height() != height:
            self.setFixedHeight(height)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._fit()

    def _fit(self):
        if self._photo.isNull():
            self.setPixmap(icons.pixmap("box", T.c["muted"], 28))
        else:
            size = self.contentsRect().size() - QSize(4, 4)
            if not size.isEmpty():
                self.setPixmap(self._photo.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                                  Qt.TransformationMode.SmoothTransformation))


class _PartGrid(TileRow):
    def reflow(self, width=None):
        width = self.width() if width is None else width
        super().reflow(width)
        if self.cols:
            card_width = (width - self.grid.spacing() * (self.cols - 1)) // self.cols
            for card in self.tiles:
                layout = card.layout()
                photo = card.findChild(_PartPhoto)
                if photo is not None:
                    margins = layout.contentsMargins()
                    photo.fit_height(card_width - margins.left() - margins.right())
                layout.invalidate()
                height = max(layout.minimumSize().height(), layout.heightForWidth(card_width))
                if card.minimumHeight() != height:
                    card.setMinimumHeight(height)
            self.grid.invalidate()
            minimum = max(self.grid.minimumSize().height(), self.grid.heightForWidth(width))
            if self.minimumHeight() != minimum:
                self.setMinimumHeight(minimum)


class PartQuantitiesPage(Page):
    title = "Parça stokları"
    PAGE_SIZE = stock.PART_STOCK_PAGE_SIZE
    PHOTO_RATIOS = {"auto": 1.8, "small": 2.6, "medium": 1.55, "large": 1.15}
    CARD_FIELDS = (("photo", "Fotoğraf"), ("sku", "Stok kodu"), ("ifs", "IFS kodu"), ("brand", "Marka"),
                   ("model", "Model / üretici kodu"), ("category", "Kategori"), ("main", "Ana depo"),
                   ("small", "Küçük depo"))

    def __init__(self, ctx):
        super().__init__(ctx)
        self.h_sub.hide()
        self.layout().setSpacing(10)
        self._page = 0
        self._total = 0
        self._parts = []
        view_settings = QSettings(APP_ORG, "WMS")
        self.columns = self._combo([("0", "Otomatik"), *((str(n), str(n)) for n in range(1, 7))], min_length=8)
        self.photo_size = self._combo(list(zip(
            self.PHOTO_RATIOS, ("Izgaraya göre", "Küçük fotoğraf", "Orta fotoğraf", "Büyük fotoğraf")
        )), min_length=12)
        view_controls = flow_host(8, align_bottom=True)
        self.actions.addWidget(view_controls)
        for key, title, control, default in (("columns", "Sütun sayısı", self.columns, "0"),
                                              ("photo_size", "Fotoğraf boyutu", self.photo_size, "auto")):
            control.setCurrentIndex(max(0, control.findData(view_settings.value(f"parts/{key}", default))))
            control.setFixedHeight(38)
            view_controls.layout().addWidget(self._field(title, control))
            control.currentIndexChanged.connect(lambda _, k=key, box=control: self._view_changed(k, box.currentData()))
        self.card_fields = MultiFilterButton("Kart alanları", compact=True)
        self.card_fields.setFixedHeight(38)
        self.card_fields.set_options([(t(title), key) for key, title in self.CARD_FIELDS])
        self.card_fields.set_selected(view_settings.value("parts/card_fields", "photo,sku,ifs,main,small").split(","))
        self.card_fields.changed.connect(
            lambda: self._view_changed("card_fields", ",".join(sorted(self.card_fields.selected()))))
        view_controls.layout().addWidget(self.card_fields)
        self.search = search_edit("Parça, stok kodu veya IFS ara…")
        self.search.setMinimumWidth(168)
        self.search.setProperty("flowFill", True)
        self.warehouse = self._combo(stock.PART_STOCK_WAREHOUSES)
        self.sort = self._combo(stock.PART_STOCK_SORTS)
        self.category = self._combo([(None, "Tüm kategoriler")])
        self.brand = self._combo([("", "Tüm markalar")])
        self.photo = self._combo(stock.PART_STOCK_PHOTOS)
        self.min_main, self.min_small = QtySpin(), QtySpin()
        for spin in (self.min_main, self.min_small):
            spin.setRange(0, 1e12)
            spin.setDecimals(3)
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(self._filter_changed)
        for combo in (self.warehouse, self.sort, self.category, self.brand, self.photo):
            combo.currentIndexChanged.connect(self._filter_changed)
        self.search.changed.connect(self._filter_changed)

        panel = Card()
        primary = flow_host(8, align_bottom=True)
        primary.layout().addWidget(self.search)
        for title, control in (("Stok filtresi", self.warehouse), ("Sıralama", self.sort)):
            primary.layout().addWidget(self._field(title, control))
        toggle = self.advanced_toggle = button("Gelişmiş filtreler", "sliders")
        toggle.setCheckable(True)
        reset = self.reset_filters_btn = button("Sıfırla", "refresh", variant="ghost")
        reset.clicked.connect(self._reset_filters)
        for control in (self.search, self.warehouse, self.sort, self.category, self.brand, self.photo,
                        self.min_main, self.min_small, toggle, reset):
            control.setFixedHeight(38)
        primary.layout().addWidget(toggle)
        primary.layout().addWidget(reset)
        panel.body.addWidget(primary)
        advanced = flow_host(8, align_bottom=True)
        for title, control in (("Kategori", self.category), ("Marka", self.brand), ("Fotoğraf durumu", self.photo),
                               ("Ana depo en az", self.min_main), ("Küçük depo en az", self.min_small)):
            advanced.layout().addWidget(self._field(title, control))
        advanced.hide()
        toggle.toggled.connect(advanced.setVisible)
        panel.body.addWidget(advanced)
        self.body.addWidget(panel)
        self._scroll, self._content = scroll_column()
        self.body.addWidget(self._scroll, 1)
        footer = QHBoxLayout()
        self._position = label(muted=True)
        self._prev = button("Önceki sayfa")
        self._next = button("Sonraki sayfa")
        self._prev.clicked.connect(lambda: self._move_page(-1))
        self._next.clicked.connect(lambda: self._move_page(1))
        footer.addWidget(self._position, 1)
        for widget in (self._prev, self._next):
            footer.addWidget(widget)
        self.body.addLayout(footer)

    @staticmethod
    def _combo(options, min_length=16):
        combo = QComboBox()
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(min_length)
        for value, title in options:
            combo.addItem(t(title), value)
        return combo

    @staticmethod
    def _field(title, control):
        field = QWidget()
        layout = QVBoxLayout(field)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        caption = label(title, muted=True)
        caption.setBuddy(control)
        control.setAccessibleName(t(title))
        layout.addWidget(caption)
        layout.addWidget(control)
        return field

    def _view_changed(self, key, value):
        QSettings(APP_ORG, "WMS").setValue(f"parts/{key}", value)
        self._render_cards()

    @staticmethod
    def _sync_options(combo, options):
        old = combo.currentData()
        if old not in {value for value, _ in options}:
            options.append((old, combo.currentText()))
        if options == [(combo.itemData(i), combo.itemText(i)) for i in range(combo.count())]:
            return
        with QSignalBlocker(combo):
            combo.clear()
            for value, title in options:
                combo.addItem(title, value)
            combo.setCurrentIndex(tuple(value for value, _ in options).index(old))

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            result = stock.part_stock_catalog(s, text=self.search.text(), warehouse=self.warehouse.currentData(),
                                              sort=self.sort.currentData(), category=self.category.currentData(),
                                              brand=self.brand.currentData(), photo=self.photo.currentData(),
                                              min_main=self.min_main.value(), min_small=self.min_small.value(),
                                              page=self._page)
        self._page, self._total, self._parts = result["page"], result["total"], result["rows"]
        self._sync_options(self.category, [(None, t("Tüm kategoriler")), *result["categories"]])
        self._sync_options(self.brand, [("", t("Tüm markalar")), *((value, value) for value in result["brands"])])
        active = sum(bool(control.currentData()) for control in (self.category, self.brand, self.photo))
        active += sum(spin.value() > 0 for spin in (self.min_main, self.min_small))
        advanced = t("Gelişmiş filtreler")
        self.advanced_toggle.setText(f"{advanced} ({active})" if active else advanced)
        self.reset_filters_btn.setVisible(bool(active or self.search.text().strip()
                                              or self.warehouse.currentIndex() or self.sort.currentIndex()))
        self._render_cards()

    def _filter_changed(self, *_):
        self._page = 0
        self.refresh()
        self._scroll.verticalScrollBar().setValue(0)

    def _reset_filters(self):
        with QSignalBlocker(self.search):
            self.search.clear()
            self.search.apply_search()
        for combo in (self.warehouse, self.sort, self.category, self.brand, self.photo):
            with QSignalBlocker(combo):
                combo.setCurrentIndex(0)
        for spin in (self.min_main, self.min_small):
            with QSignalBlocker(spin):
                spin.setValue(0)
        self._filter_changed()

    def _move_page(self, offset):
        self._page += offset
        self.refresh()
        self._scroll.verticalScrollBar().setValue(0)

    def _render_cards(self):
        while self._content.count():
            item = self._content.takeAt(0)
            if item.widget() is not None:
                item.widget().hide()
                item.widget().deleteLater()
        start = self._page * self.PAGE_SIZE
        if self._parts:
            tiles = [self._card(part) for part in self._parts]
            self._content.addWidget(_PartGrid(tiles, min_w=190, spacing=10, columns=int(self.columns.currentData())))
        else:
            self._content.addWidget(label("Aramaya uyan parça yok.", muted=True))
        self._content.addStretch(1)
        self._prev.setEnabled(self._page > 0)
        end = start + len(self._parts)
        self._next.setEnabled(end < self._total)
        position = f"{fmt(start + 1)}–{fmt(end)} / {fmt(self._total)}" if self._total else "0"
        self._position.setText(f"{position} {t('kayıt')}")

    def _card(self, part):
        card = QFrame()
        card.setObjectName("card")
        content = QVBoxLayout(card)
        content.setContentsMargins(10, 10, 10, 10)
        content.setSpacing(5)
        fields = self.card_fields.selected()
        if "photo" in fields:
            content.addWidget(_PartPhoto(part["photos"], self.PHOTO_RATIOS[self.photo_size.currentData()]))
        name = label(part["name"] or "—", wrap=True)
        name.setObjectName("cardTitle")
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setMinimumHeight(name.fontMetrics().lineSpacing() * 2)
        name.setToolTip(part["name"] or "")
        name.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        info = button("", "info", variant="ghost", tip=t("Ürün bilgisi"), size=14)
        info.setAccessibleName(t("Ürün bilgisi"))
        info.clicked.connect(lambda: self._open_part(part["id"]))
        title_row = QHBoxLayout()
        title_row.setSpacing(4)
        title_row.addWidget(name, 1)
        title_row.addWidget(info)
        codes = [part["sku"] or "—"] if "sku" in fields else []
        if "ifs" in fields:
            ifs = catalog.ifs_text(part)
            codes.append(f"IFS {t(ifs)}" if ifs else t("IFS yok"))
        code_row = QHBoxLayout()
        code_row.setSpacing(4)
        if codes:
            text = " · ".join(codes)
            code = label(text, muted=True, wrap=True)
            code.setTextFormat(Qt.TextFormat.PlainText)
            code.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            code.setToolTip(text)
            code_row.addWidget(code, 1)
        url = search_url(part["brand"], part["model"], part["name"], part["sku"])
        if url:
            browse = button("", "search", variant="ghost", tip=t("Tarayıcıda ara"), size=14)
            browse.setFixedSize(28, 24)
            browse.setAccessibleName(t("Tarayıcıda ara"))
            browse.clicked.connect(lambda: open_search(url, self.ctx))
            code_row.addWidget(browse)
        content.addLayout(title_row)
        if code_row.count():
            content.addLayout(code_row)
        for key, title, value in (("brand", "Marka", part["brand"]),
                                  ("model", "Model / üretici kodu", part["model"]),
                                  ("category", "Kategori", part["category"])):
            if key in fields:
                text = f"{t(title)} · {value or '—'}"
                detail = ElideLabel(text)
                detail.setToolTip(text)
                detail.setProperty("muted", True)
                content.addWidget(detail)
        content.addStretch(1)
        counts = QHBoxLayout()
        counts.setSpacing(6)
        for key, title, quantity in (("main", "Ana depo", part["main_qty"]), ("small", "Küçük depo", part["small_qty"])):
            if key not in fields:
                continue
            cell = QFrame()
            cell.setObjectName("partQuantity")
            cell.setProperty("inStock", quantity > 0)
            col = QVBoxLayout(cell)
            col.setContentsMargins(6, 4, 6, 4)
            col.setSpacing(2)
            col.addWidget(label(title, muted=True))
            number = FitLabel(fmt(quantity))
            number.setProperty("h2", True)
            number.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            col.addWidget(number)
            counts.addWidget(cell, 1)
        if counts.count():
            content.addLayout(counts)
        return card

    def _open_part(self, pid):
        from ..product_info import ProductInfoDialog

        ProductInfoDialog(self.ctx, pid, self).exec()
