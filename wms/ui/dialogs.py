# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product, category and user dialogs."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QFrame, QGridLayout,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit,
                             QScrollArea, QSizePolicy, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from ..config import ROLES, UNITS
from ..i18n import t
from ..services import auth, catalog, maintenance, stock
from . import icons
from .theme import T
from .widgets import Badge, Card, button, dialog_header, divider, flow_host, label, no_wheel, qty_spin, set_qty_unit


NO_PRICE = -0.01


def _err_label() -> object:
    e = label("", wrap=True)
    e.setProperty("error", True)
    return e


def _show_err(lb, msg: str):
    lb.setText(msg)
    lb.style().unpolish(lb)
    lb.style().polish(lb)


class ProductDialog(QDialog):
    """Add or edit a product in task-focused tabs with shared save actions."""

    def __init__(self, ctx, product_id: int | None = None, parent=None, prefill: dict | None = None,
                 many: bool = False):
        super().__init__(parent)
        self.ctx, self.product_id = ctx, product_id
        self.prefill = prefill or {}            # scanned barcode → maker code; or the values kept from the last product
        self.saved_id: int | None = None
        self.again = False                      # "Kaydet ve yeni" was pressed
        self._pending_ai_fields: dict[int, dict] = {}
        self.read_only = not ctx.can("catalog")
        self.setWindowTitle("Ürün bilgileri" if self.read_only else ("Ürünü düzenle" if product_id else "Yeni ürün"))
        with ctx.scope() as s:
            self.cats = catalog.list_categories(s)
            self.data = None
            self.rules = stock.get_rules(s, include_disabled=True)
            self._ifs = catalog.ifs_info(s, product_id)
            if product_id:
                from ..models import Product
                self.data = catalog.product_dict(s.get(Product, product_id))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        hero = QFrame()
        hero.setObjectName("productHero")
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(16, 12, 16, 12)
        hl.setSpacing(12)
        fg, bg = T.tone("primary")
        hero_ic = QLabel()
        hero_ic.setFixedSize(42, 42)
        hero_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_ic.setStyleSheet(f"background:{bg}; border-radius:9px;")
        hero_ic.setPixmap(icons.pixmap("box", fg, 20))
        hl.addWidget(hero_ic, 0, Qt.AlignmentFlag.AlignVCenter)
        hcol = QVBoxLayout()
        hcol.setSpacing(2)
        htop = QHBoxLayout()
        htop.setSpacing(8)
        htitle = label("Ürün bilgileri" if self.read_only else ("Ürünü düzenle" if product_id else "Yeni ürün"), h2=True)
        htop.addWidget(htitle)
        self.sku_badge = Badge(self.data["sku"] if self.data else "Otomatik kod", "primary" if self.data else "muted")
        htop.addWidget(self.sku_badge)
        htop.addStretch(1)
        hcol.addLayout(htop)
        self.sku_lbl = label(f"Stok kodu: {self.data['sku']}" if self.data else
                             "Stok kodunu kaydedince sistem verir (ör. KNV-0001).", muted=True, wrap=True)
        hcol.addWidget(self.sku_lbl)
        # data quality of this product (what is still missing) — Lists → Veri kalitesi shows it for all products
        self.quality_lbl = label("", muted=True, wrap=True)
        if product_id:
            from ..services import data_quality as dq
            with ctx.scope() as s:
                found = dq.product_issues(s, product_id, with_price=ctx.can("cost"))
            score = dq.score(found, ctx.can("cost"))
            self.quality_lbl.setText(f"Veri kalitesi %{score}" + (" — eksik: " + ", ".join(dq.TITLE[k] for k in found)
                                                                 if found else " — eksiksiz"))
            self.quality_lbl.setStyleSheet(f"color:{T.c['danger'] if any(dq.SEVERITY[k] == 'danger' for k in found) else T.c['warning'] if found else T.c['success']}; font-weight:600;")
        self.quality_lbl.setVisible(bool(product_id))
        hcol.addWidget(self.quality_lbl)
        hl.addLayout(hcol, 1)
        if not self.read_only:
            ai_btn = button("Google AI Arama", "search",
                            tip="Hazır ürün sorgusunu tarayıcıda açın ve yanıtı inceleyin.")
            ai_btn.clicked.connect(self._ai_suggest)
            hl.addWidget(ai_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        if not product_id and not self.read_only:
            like = button("Benzer üründen doldur…", "copy", tip="Kategori, marka, birim ve özellikleri seçtiğiniz üründen alır")
            like.clicked.connect(self._fill_from)
            hl.addWidget(like, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(hero)
        self.tabs = QTabWidget()
        self.tabs.tabBar().setUsesScrollButtons(False)
        self.tabs.tabBar().setStyleSheet("QTabBar::tab { padding: 8px 9px; }")
        lay.addWidget(self.tabs, 1)
        self.basic_page, basic_layout = self._add_page("Temel bilgiler", "info")
        self.spec_page, spec_layout = self._add_page("Teknik özellikler", "sliders")
        self.stock_page, stock_layout = self._add_page("Depo ve stok", "layers")
        self.supply_page, supply_layout = self._add_page("Tedarik ve kullanım", "truck")
        self.photo_page, photo_layout = self._add_page("Fotoğraflar", "box")

        from .pick_combo import PickCombo
        from .spec_editor import SpecEditor
        from ..services import picklists
        req_card = Card("Zorunlu bilgiler", "Yalnızca ad ve kategori yeterlidir", icon_name="box")
        req_card.layout().setContentsMargins(16, 12, 16, 12)
        req_card.layout().setSpacing(8)
        req_form = QFormLayout()
        req_form.setContentsMargins(0, 0, 0, 0)
        req_form.setVerticalSpacing(8)
        req_form.setHorizontalSpacing(18)
        req_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.name, self.code = QLineEdit(), QLineEdit()
        self.name.setPlaceholderText("örn. Servo motor 0,4 kW")
        self.category = QComboBox()
        self.category.setEditable(True)
        self.category.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.category.setMaxVisibleItems(20)
        self.category.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.category.completer().setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.category.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.category.lineEdit().setPlaceholderText("Kategori adı veya kodu ara (ör. 02.2, rulman)…")
        self.category.lineEdit().setClearButtonEnabled(True)
        for c in self.cats:
            self.category.addItem(c["name"], c["id"])
        self.category.setCurrentIndex(-1)
        for text, field in (("Ürün adı *", self.name), ("Kategori *", self.category)):
            lb = label(text)
            lb.setMinimumWidth(148)
            req_form.addRow(lb, field)
        self.category_hint = button("", "tag")
        self.category_hint.hide()
        self.category_hint.clicked.connect(lambda: self.category.setCurrentIndex(
            self.category.findData(self.category_hint.property("categoryId"))))
        req_form.addRow("", self.category_hint)
        req_card.body.addLayout(req_form)
        basic_layout.addWidget(req_card)

        opt_card = Card("Kimlik ve sınıflandırma", "İsteğe bağlı — sonradan da eklenebilir", icon_name="tag")
        opt_card.layout().setContentsMargins(16, 12, 16, 12)
        opt_card.layout().setSpacing(8)
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setVerticalSpacing(8)
        form.setHorizontalSpacing(18)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.brand = PickCombo(ctx, picklists.BRAND, strict=True)
        self.consumable = PickCombo(ctx, picklists.CONSUMABLE, none_text="— sarf değil —", strict=True)
        self.consumable.setToolTip("Sürekli değişen / tüketilen malzeme (kayış, bağlama plastiği, kimyasal, elektronik sarf…). "
                                   "Ürünler listesinde 'Yalnız sarf' ile süzülür.")
        self.code.setPlaceholderText("Bilmiyorsanız boş bırakın")
        self.code.setToolTip("Üreticinin parça kodu (model)")
        self.unit = QComboBox()
        self.unit.addItems(UNITS)
        self.ifs = QLineEdit()
        self.ifs.setMaxLength(40)
        from PyQt6.QtCore import QRegularExpression
        from PyQt6.QtGui import QRegularExpressionValidator
        self.ifs.setValidator(QRegularExpressionValidator(QRegularExpression(r"[0-9]+(-[0-9]*)*"), self.ifs))
        self.ifs.setPlaceholderText(f"İsteğe bağlı, örn. {catalog.IFS_EXAMPLE}")
        self.ifs_note = label("", muted=True, wrap=True)
        for w in (self.name, self.code, self.category, self.unit, self.ifs):
            w.setMinimumHeight(36)
        model_field = self.code
        if not self.read_only:
            from .catalog_lookup import open_search, search_url
            model_field = QHBoxLayout()
            model_field.addWidget(self.code, 1)
            browse = button("Tarayıcıda ara", "search")
            browse.setEnabled(bool(self.code.text().strip()))
            self.code.textChanged.connect(lambda value: browse.setEnabled(bool(value.strip())))
            browse.clicked.connect(lambda: open_search(search_url(self.brand.value(), self.code.text()), self.ctx))
            model_field.addWidget(browse)
        for title, w in (("Marka", self.brand), ("Model / üretici kodu", model_field), ("Birim", self.unit),
                         ("Sarf malzeme türü", self.consumable), ("IFS kodu", self.ifs)):
            lb = label(title)
            lb.setMinimumWidth(148)
            form.addRow(lb, w)
        form.addRow("", self.ifs_note)
        opt_card.body.addLayout(form)
        basic_layout.addWidget(opt_card)
        self._show_ifs()
        spec_card = Card("Kategori özellikleri", "Seçili kategoriye göre teknik alanlar", icon_name="sliders")
        self.specs = SpecEditor(ctx, self.cats)
        spec_card.body.addWidget(self.specs)
        spec_layout.addWidget(spec_card)

        buy_card = Card("Tedarikçi ve fiyat", icon_name="truck")
        bf = QFormLayout()
        bf.setContentsMargins(0, 0, 0, 0)
        bf.setVerticalSpacing(10)
        bf.setHorizontalSpacing(20)
        bf.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.supplier = PickCombo(ctx, picklists.SUPPLIER, strict=True)
        self.desc = QLineEdit()
        self.desc.setMinimumHeight(36)
        self.desc.setPlaceholderText("Nerede / hangi makinede kullanılır, muadili vb.")
        self.price = QDoubleSpinBox()
        self.price.setMinimumHeight(36)
        self.price.setRange(NO_PRICE, 1e9)      # the smallest value means "no price" (—); 0 is a valid price
        self.price.setDecimals(2)
        self.price.setSpecialValueText("—")
        from ..money import symbol
        self.price.setPrefix(symbol() + " ")             # the currency of the setting
        self.price.setValue(NO_PRICE)
        self.price.setToolTip("Birim fiyat: kullanım maliyeti ve stok değeri bununla hesaplanır. Değişirse yeni "
                              "kullanımlar yeni fiyatla hesaplanır; geçmiş maliyet değişmez.")
        self.can_cost = ctx.can("cost")         # price: only for the cost permission; others keep the old value
        bf.addRow("Tedarikçi", self.supplier)
        bf.addRow("Kullanım yeri", self.desc)
        if self.can_cost:
            bf.addRow("Birim fiyat", self.price)
        else:
            self.price.setParent(self)
            self.price.setVisible(False)
        for picker in (self.brand, self.supplier, self.consumable):
            picker.box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            picker.box.setMinimumContentsLength(14)
        buy_card.body.addLayout(bf)
        supply_layout.addWidget(buy_card)

        rb = Card("Kritik stok kuralları", "Min = kritik seviye · max = hedef seviye", icon_name="shield")
        rg = QGridLayout()
        rg.setHorizontalSpacing(10)
        rg.setVerticalSpacing(8)
        self.rule_spins: dict[str, tuple[QDoubleSpinBox, QDoubleSpinBox]] = {}
        for i, (code, name) in enumerate((("ANA", "Ana depo"), ("KUCUK", "Küçük depo"))):
            mn, mx = qty_spin(), qty_spin()
            for sp, tip in ((mn, "min"), (mx, "max")):
                sp.setMinimumHeight(36)
                sp.setMinimumWidth(130)
                sp.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
                sp.setSpecialValueText("—")
                sp.setPrefix(f"{tip}  ")
            rg.addWidget(label(name), i, 0)
            rg.addWidget(mn, i, 1)
            rg.addWidget(mx, i, 2)
            self.rule_spins[code] = (mn, mx)
        rb.body.addLayout(rg)
        from .product_parts import AddressPicker, AltPicker, PhotoSlot
        ab = Card("Tanımlı adresler", "Raf seçilirse ürün yalnız seçili raflara konabilir", icon_name="pin")
        with ctx.scope() as s:
            self._addr_init = stock.product_addresses(s, product_id) if product_id else []
        self.addrs = AddressPicker(ctx, self._addr_init)          # ticked, never typed
        ab.body.addWidget(self.addrs)
        ab.body.addWidget(label("Stoğu duran bir adres tanımdan çıkarılamaz.", muted=True, wrap=True))
        stock_layout.addWidget(ab)
        stock_layout.addWidget(rb)

        bb = Card("Tedarikçi barkodu ve raf ömrü", icon_name="scan")
        bg = QGridLayout()
        bg.setHorizontalSpacing(14)
        bg.setVerticalSpacing(8)
        self.barcodes = QLineEdit()
        self.barcodes.setMinimumHeight(36)
        self.barcodes.setPlaceholderText("Kutudaki üretici / tedarikçi barkodları, virgülle (okutunca bu ürün bulunur)")
        self.shelf = QSpinBox()
        self.shelf.setMinimumHeight(36)
        self.shelf.setRange(0, 240)
        self.shelf.setSpecialValueText("— tarih partide girilir")
        self.shelf.setSuffix(" ay")
        self.has_expiry = QComboBox()
        self.has_expiry.setMinimumHeight(36)
        self.has_expiry.addItem("SKT yok · SKT'siz", False)
        self.has_expiry.addItem("SKT var", True)
        with ctx.scope() as s:
            from sqlalchemy import select
            from ..models import Movement, Product as _P0
            self._bc_init = catalog.barcodes_of(s, product_id) if product_id else []
            product = s.get(_P0, product_id) if product_id else None
            months = (product.shelf_life_months or 0) if product else 0
            tracked = product.has_expiry if product else False
            if tracked is None:
                tracked = bool(months or s.scalar(select(Movement.id).where(
                    Movement.product_id == product_id, Movement.expiry.is_not(None)).limit(1)))
            self.shelf.setValue(months)
        self.has_expiry.setCurrentIndex(int(tracked))
        self.shelf.setEnabled(tracked)
        self.has_expiry.currentIndexChanged.connect(lambda _: self.shelf.setEnabled(self.has_expiry.currentData()))
        bcs = self._bc_init + ([self.prefill["barcode"]] if self.prefill.get("barcode") else [])
        self.barcodes.setText(", ".join(dict.fromkeys(bcs)))
        bg.addWidget(label("Barkodlar", muted=True), 0, 0)
        bg.addWidget(self.barcodes, 0, 1)
        bg.addWidget(label("SKT takibi", muted=True), 1, 0)
        bg.addWidget(self.has_expiry, 1, 1)
        bg.addWidget(label("Raf ömrü", muted=True), 2, 0)
        self.shelf.setToolTip("Kabulden itibaren kullanım süresi (conta, yağ, kayış…). Süresi yaklaşan partiler uyarılır.")
        bg.addWidget(self.shelf, 2, 1)
        bb.body.addLayout(bg)
        supply_layout.addWidget(bb)

        # equivalent parts (picked from the product list) — own card
        mb = Card("Muadil parçalar", icon_name="repeat")
        with ctx.scope() as s:
            self._alts_init = [a["sku"] for a in maintenance.alternatives(s, product_id)] if product_id else []
            from ..models import Product as _P
            prod = s.get(_P, product_id) if product_id else None
            photos = [maintenance.photo_path(prod, n) if prod else None for n in (1, 2, 3)]
        self.alts = AltPicker(ctx, product_id, self._alts_init)
        mb.body.addWidget(self.alts)
        supply_layout.addWidget(mb)

        photo_card = Card("Ürün fotoğrafları", "En çok 3 fotoğraf — ana görünüm, ürün etiketi ve tedarikçi etiketi",
                          icon_name="box")
        photos_host = flow_host(16)
        photo_card.body.addWidget(photos_host)
        photo_layout.addWidget(photo_card)
        self.photo1 = PhotoSlot("Ana fotoğraf", photos[0], size=(176, 110))
        self.photo2 = PhotoSlot("Ürün etiketi", photos[1], size=(176, 110))
        self.photo3 = PhotoSlot("Tedarikçi etiketi", photos[2], size=(176, 110))
        for w in (self.photo1, self.photo2, self.photo3):
            photos_host.layout().addWidget(w)
            w.setEnabled(not self.read_only)
        self.err = _err_label()
        lay.addWidget(self.err)
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.setSpacing(8)
        self.ready_lbl = label("", muted=True)
        row.addWidget(self.ready_lbl, 1)
        cancel = button("Kapat" if self.read_only else "Vazgeç")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        if not self.read_only:
            if many and not product_id:
                nxt = button("Kaydet ve yeni", "plus", tip="Kaydeder, marka, kategori ve birimi koruyarak yeni ürün açar  (Ctrl+Shift+S)")
                nxt.clicked.connect(lambda: self.save(again=True))
                row.addWidget(nxt)
                QShortcut(QKeySequence("Ctrl+Shift+S"), self, activated=lambda: self.save(again=True))
            ok = button("Kaydet", "check", variant="primary", tip="Ürünü kaydet  (Ctrl+S)")
            ok.setDefault(True)
            ok.clicked.connect(lambda: self.save())
            row.addWidget(ok)
            QShortcut(QKeySequence("Ctrl+S"), self, activated=lambda: self.save())
        no_wheel(self.category, self.unit, self.price, self.has_expiry, self.shelf,
                 *[sp for pair in self.rule_spins.values() for sp in pair])
        lay.addLayout(row)
        if (screen := parent.screen() if parent else self.screen()) is not None:
            geometry = screen.availableGeometry()
            width = max(1, geometry.width() - 40)
            self.setMinimumWidth(min(740, width))
            self.resize(min(900, width), min(740, geometry.height() - 60))

        self.name.textChanged.connect(self._update_status)
        self.category.currentIndexChanged.connect(self._change_category)
        self.category.editTextChanged.connect(self._cat_text_changed)
        self.unit.currentTextChanged.connect(self._unit_changed)
        self._load()
        if not self.data:
            self.code.setText(self.prefill.get("code", ""))
            self.brand.set_value(self.prefill.get("brand", ""))
            self.unit.setCurrentText(self.prefill.get("unit", "adet"))
            if self.prefill.get("category_id"):
                idx = self.category.findData(self.prefill["category_id"])
                if idx >= 0:
                    self.category.setCurrentIndex(idx)
            self.name.setFocus()
        self._unit_changed(self.unit.currentText())
        self._update_status()
        if self.read_only:
            for w in self.findChildren((QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox)):
                w.setEnabled(False)
            self.specs.setEnabled(False)
            self.addrs.setEnabled(False)
            self.alts.setEnabled(False)

    def _add_page(self, title: str, icon_name: str = "") -> tuple[QScrollArea, QVBoxLayout]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        body.setObjectName("scrollBody")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(2, 12, 8, 6)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(body)
        idx = self.tabs.addTab(scroll, title)
        if icon_name:
            self.tabs.setTabIcon(idx, icons.icon(icon_name, T.c["muted"], 15))
        return scroll, layout

    def _cat_id(self) -> int | None:
        txt = self.category.currentText().strip()
        if not txt:
            return None
        idx = self.category.findText(txt, Qt.MatchFlag.MatchFixedString)
        return self.category.itemData(idx) if idx >= 0 else None

    def _cat_text_changed(self, text: str):
        idx = self.category.findText(text.strip(), Qt.MatchFlag.MatchFixedString)
        if idx >= 0 and idx != self.category.currentIndex():
            self.category.setCurrentIndex(idx)
        elif idx < 0:
            self._update_status()

    def _update_status(self):
        cat_id = self._cat_id()
        if not self.data and not self.read_only:
            from ..services.spec_presets import suggested_category
            suggestion = suggested_category(self.name.text(), self.cats) if cat_id is None else None
            self.category_hint.setVisible(suggestion is not None)
            if suggestion is not None:
                self.category_hint.setProperty("categoryId", suggestion)
                self.category_hint.setText("Kategori önerisi: " + self.category.itemText(self.category.findData(suggestion)))
        if not self.data:
            cat = next((c for c in self.cats if c["id"] == cat_id), None)
            if cat and cat.get("prefix"):
                with self.ctx.scope() as s:
                    preview = catalog.next_sku(s, cat["prefix"])
                self.sku_badge.set(preview, "primary")
                self.sku_lbl.setText(f"{t('Oluşacak stok kodu')}: {preview}")
            else:
                self.sku_badge.set("Otomatik kod", "muted")
                self.sku_lbl.setText(t("Stok kodunu kaydedince sistem verir (ör. KNV-0001)."))
        if self.read_only:
            self.ready_lbl.setText("")
            return
        ready = bool(self.name.text().strip()) and cat_id is not None
        if ready:
            self.ready_lbl.setText("✓ Kaydetmeye hazır")
            self.ready_lbl.setStyleSheet(f"color:{T.c['success']}; font-weight:600;")
        else:
            self.ready_lbl.setText("* Ürün adı ve kategori gerekli")
            self.ready_lbl.setStyleSheet(f"color:{T.c['muted']};")

    def _change_category(self):
        previous = self.specs.category_id
        cid = self._cat_id()
        try:
            self.specs.set_category(cid)
        except ValueError as error:
            self.category.blockSignals(True)
            idx = self.category.findData(previous)
            self.category.setCurrentIndex(idx)
            self.category.blockSignals(False)
            self.tabs.setCurrentWidget(self.spec_page)
            _show_err(self.err, str(error))
        self._update_status()

    def _load(self):
        d = self.data
        if d:
            self.brand.set_value(d["brand"])
            self.code.setText(d["model"])
            self.name.setText(d["raw_name"])
            self.category.setCurrentIndex(self.category.findData(d["category_id"]))
            if self.unit.findText(d["unit"]) < 0:          # an old unit outside the list stays visible
                self.unit.addItem(d["unit"])
            self.unit.setCurrentText(d["unit"])
            self.price.setValue(NO_PRICE if d["price"] is None else d["price"])
            self.supplier.set_value(d["supplier"])
            self.consumable.set_value(d.get("consumable", ""))
            self.desc.setText(d["description"])
            for code, (mn, mx) in self.rule_spins.items():
                r = self.rules.get((d["id"], code))
                if r:
                    mn.setValue(r[0])
                    mx.setValue(r[1] or 0)
            self.specs.load(d["specs"])
        self.specs.set_category(self._cat_id())

    def _show_ifs(self):
        """Everyone sees the code. The administrator changes it at once; what others enter waits for approval."""
        info, admin = self._ifs, self.ctx.can("ifs")
        self._ifs_init = info["code"] if admin else info["request"] or info["code"]
        self.ifs.setText(self._ifs_init)
        if admin:
            text = f"Onay bekleyen kod: {info['request']} ({info['by'] or '—'}). Ürünler → IFS onayı" if info["request"] else ""
        else:
            text = {"pending": "Yönetici onayı bekleniyor.",
                    "approved": "IFS kodu kayıtlı. Yeni kod yazarsanız yönetici onayına gider.",
                    "none": "Yazarsanız yönetici onayına gider."}[info["state"]]
        self.ifs_note.setText(text)
        self.ifs_note.setVisible(bool(text))

    def _fill_from(self):
        """A similar product → its category, brand, unit, supplier and properties (never its name, model or codes)."""
        from .product_parts import choose_product
        pid = choose_product(self.ctx, self)
        if pid is None:
            return
        with self.ctx.scope() as s:
            from ..models import Product
            d = catalog.product_dict(s.get(Product, pid))
        self.brand.set_value(d["brand"])
        self.unit.setCurrentText(d["unit"])
        self.supplier.set_value(d["supplier"])
        self.consumable.set_value(d["consumable"])
        self.has_expiry.setCurrentIndex(int(bool(d["has_expiry"])))
        self.shelf.setValue(d["shelf_life_months"] or 0)
        self.specs.load({})
        self.category.setCurrentIndex(max(0, self.category.findData(d["category_id"])))
        self.specs.load(d["specs"])
        self.specs.set_category(self.category.currentData())
        self.tabs.setCurrentWidget(self.basic_page)
        self.name.setFocus()

    def _ai_suggest(self):
        from .product_ai_dialog import ProductAISuggestDialog

        try:
            cur_specs = self.specs.value()
        except ValueError as error:
            self.tabs.setCurrentWidget(self.spec_page)
            return _show_err(self.err, str(error))
        cur_input = {
            "name": self.name.text(), "brand": self.brand.value(), "code": self.code.text(),
            "description": self.desc.text(), "category_id": self._cat_id(), "unit": self.unit.currentText(),
            "specs": cur_specs,
        }
        dlg = ProductAISuggestDialog(self.ctx, cur_input, self)
        if not dlg.exec():
            return
        ch = dlg.accepted_changes
        if ch.get("name"):
            self.name.setText(ch["name"])
        if ch.get("brand"):
            self.brand.set_value(ch["brand"])
        if ch.get("code"):
            self.code.setText(ch["code"])
        if ch.get("description"):
            self.desc.setText(ch["description"])
        if ch.get("category_id"):
            idx = self.category.findData(ch["category_id"])
            if idx >= 0:
                self.category.setCurrentIndex(idx)
        target_cat_id = self._cat_id()
        merged = {**cur_specs, **ch.get("specs", {})}
        if dlg.add_category_fields and target_cat_id:
            pending = self._pending_ai_fields.setdefault(target_cat_id, {})
            for field in ch["new_category_fields"]:
                key = catalog.slug(field["label"])
                if key not in merged:
                    pending[key] = {"key": key, **field}
                    merged[key] = field["value"]
            self.specs.cats = [{**c, "fields": [*c["fields"], *self._pending_ai_fields.get(c["id"], {}).values()]}
                               for c in self.cats]
        self.specs.load(merged)
        self.specs.set_category(self._cat_id())
        self.ctx.ok("Önerilen bilgiler forma uygulandı — kontrol edip Kaydet'e basın")

    def next_prefill(self) -> dict:
        return {"brand": self.brand.value(), "category_id": self._cat_id(), "unit": self.unit.currentText()}

    def _unit_changed(self, unit: str):
        for mn, mx in self.rule_spins.values():
            set_qty_unit(mn, unit)
            set_qty_unit(mx, unit)

    def save(self, again: bool = False):
        if len(" ".join(self.name.text().split())) < 3:
            self.tabs.setCurrentWidget(self.basic_page)
            self.name.setFocus()
            return _show_err(self.err, "Ürün adını yazın (en az 3 harf)")
        cat_id = self._cat_id()
        if cat_id is None:
            self.tabs.setCurrentWidget(self.basic_page)
            self.category.setFocus()
            return _show_err(self.err, "Kategori seçin: stok kodu kategoriye göre verilir")
        values = []
        for picker, page in ((self.brand, self.basic_page), (self.consumable, self.basic_page),
                             (self.supplier, self.supply_page)):
            try:
                values.append(picker.checked_value())
            except ValueError as error:
                self.tabs.setCurrentWidget(page)
                picker.box.setFocus()
                return _show_err(self.err, str(error))
        brand, consumable, supplier = values
        try:
            specs = self.specs.value()
        except ValueError as e:
            self.tabs.setCurrentWidget(self.spec_page)
            return _show_err(self.err, str(e))
        for mn, mx in self.rule_spins.values():
            if mx.value() and mx.value() < mn.value():
                self.tabs.setCurrentWidget(self.stock_page)
                mx.setFocus()
                return _show_err(self.err, "Max değer min değerden küçük olamaz")
        from ..services import data_quality as dq
        with self.ctx.scope() as s:
            twins = dq.product_entry_matches(s, self.product_id, self.name.text(), self.code.text(),
                                              brand, cat_id)
        if twins:
            from PyQt6.QtWidgets import QMessageBox
            descriptions = [f"{p['sku']} · {p['title']}" + ("" if p["active"] else f" ({t('Pasif')})") for p in twins]
            if twins[0]["duplicate"]:
                self.tabs.setCurrentWidget(self.basic_page)
                self.code.setFocus()
                return _show_err(self.err, t("Bu marka ve model kayıtlı. Mevcut ürün kartını açın.") + " " + descriptions[0])
            message = t("Kayıtlı ürünleri kontrol edin. Farklı bir ürün olduğundan eminseniz devam edin.")
            ask = QMessageBox(QMessageBox.Icon.Warning, t("Benzer ürün bulundu"),
                              message + "\n\n" + "\n".join(descriptions), parent=self)
            proceed = ask.addButton(t("Farklı ürünü kaydet"), QMessageBox.ButtonRole.AcceptRole)
            back = ask.addButton(t("Forma dön"), QMessageBox.ButtonRole.RejectRole)
            ask.setDefaultButton(back)
            ask.exec()
            if ask.clickedButton() is not proceed:
                return
        data = {"brand": brand, "code": self.code.text().strip(),
                "name": " ".join(self.name.text().split()),
                "category_id": cat_id, "unit": self.unit.currentText().strip() or "adet",
                "description": self.desc.text(), "specs": specs, "price": ((None if self.price.value() <= NO_PRICE + 1e-9 else round(self.price.value(), 2))
                          if self.can_cost and not self.read_only else (self.data or {}).get("price")),
                "supplier": supplier, "consumable": consumable, "shelf_life_months": self.shelf.value(),
                "has_expiry": self.has_expiry.currentData(),
                "barcodes": [b for b in self.barcodes.text().replace(";", ",").split(",") if b.strip()]}
        if self.ifs.text().strip() != self._ifs_init:          # untouched: neither the code nor a waiting request changes
            data["ifs"] = self.ifs.text().strip()
        error_page = None
        try:
            with self.ctx.scope() as s:
                pending = self._pending_ai_fields.get(cat_id, {})
                if proposed := [field for key, field in pending.items() if key in specs]:
                    from ..services.product_ai import register_category_fields
                    register_category_fields(s, cat_id, proposed)
                p = catalog.save_product(s, self.product_id, data, actor=self.ctx.username)
                self.saved_id = p.id
                error_page = self.stock_page
                for code, (mn, mx) in self.rule_spins.items():
                    if mn.value() or mx.value():
                        stock.set_rule(s, p.id, code, mn.value(), mx.value() or None)
                    elif self.rules.get((p.id, code)) != (0, 0):
                        stock.clear_rule(s, p.id, code)
                alts = self.alts.value()
                if alts != self._alts_init:
                    error_page = self.supply_page
                    maintenance.set_alternatives(s, p.id, alts)
                for slot, ph in ((1, self.photo1), (2, self.photo2), (3, self.photo3)):
                    if ph.new is not False:
                        error_page = self.photo_page
                        maintenance.set_photo(s, p.id, ph.new, slot)
                addrs = self.addrs.value()
                if addrs != self._addr_init:
                    error_page = self.stock_page
                    stock.set_product_addresses(s, p.id, addrs, user=self.ctx.username)
                    auth.audit(s, self.ctx.username, "PRODUCT_SAVE", f"{p.sku} tanımlı adres: {', '.join(addrs) or '—'}")
                auth.audit(s, self.ctx.username, "PRODUCT_SAVE", f"{p.brand} {p.code}")
        except (catalog.CatalogError, stock.StockError, maintenance.MaintenanceError) as e:
            if error_page is not None:
                self.tabs.setCurrentWidget(error_page)
            return _show_err(self.err, str(e))
        self.again = again
        self.accept()


class CategoryDialog(QDialog):
    """Category management. Each category has its own technical-spec template."""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx, self.current_id = ctx, None
        self.setWindowTitle("Kategoriler ve özellik şablonları")
        self.setMinimumSize(820, 540)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(12)
        add = button("Yeni kategori", "plus")
        add.clicked.connect(self._new)
        outer.addWidget(dialog_header("Kategoriler ve özellik şablonları",
                                      "Her kategorinin stok kodu öneki ve teknik özellik alanları",
                                      "list", action=add))
        root = QHBoxLayout()
        root.setSpacing(14)
        lcard = Card("Kategoriler", icon_name="list")
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._pick)
        lcard.body.addWidget(self.list, 1)
        root.addWidget(lcard, 2)

        rcard = Card("Kategori bilgileri", icon_name="sliders")
        rf = QFormLayout()
        rf.setVerticalSpacing(10)
        rf.setHorizontalSpacing(14)
        rf.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.name = QLineEdit()
        self.name.setMinimumHeight(36)
        self.prefix = QLineEdit()
        self.prefix.setMinimumHeight(36)
        self.prefix.setMaxLength(16)
        self.prefix.setPlaceholderText("Boş bırakılırsa addan üretilir (Konveyör bandı → KNV)")
        self.prefix.setToolTip("Yeni ürünlere verilen stok kodunun öneki: ÖNEK-0001. Değiştirmek mevcut kodları değiştirmez.")
        rf.addRow("Ad", self.name)
        rf.addRow("Stok kodu öneki", self.prefix)
        rcard.body.addLayout(rf)
        rcard.body.addWidget(label("Teknik özellik alanları", muted=True))
        self.fields = QPlainTextEdit()
        self.fields.setPlaceholderText("Her satıra bir alan:  Etiket | tip | birim\n\nGüç | sayı | kW\nVoltaj | sayı | V\nHaberleşme | metin |")
        rcard.body.addWidget(self.fields, 1)
        rcard.body.addWidget(label("tip: sayı veya metin. Birim isteğe bağlıdır. Mevcut ürünlerin değerleri alan etiketi değişmedikçe korunur.", muted=True, wrap=True))
        root.addWidget(rcard, 3)
        outer.addLayout(root, 1)
        self.err = _err_label()
        outer.addWidget(self.err)
        outer.addWidget(divider())
        btns = QHBoxLayout()
        self.del_btn = button("Sil", "trash", variant="danger")
        self.del_btn.clicked.connect(self._delete)
        btns.addWidget(self.del_btn)
        btns.addStretch(1)
        close = button("Kapat")
        close.clicked.connect(self.accept)
        btns.addWidget(close)
        self.save_btn = button("Kaydet", "check", variant="primary")
        self.save_btn.clicked.connect(self._save)
        btns.addWidget(self.save_btn)
        outer.addLayout(btns)
        self._reload()

    def _reload(self, select_id=None):
        with self.ctx.scope() as s:
            self.cats = catalog.list_categories(s)
        self.list.blockSignals(True)
        self.list.clear()
        for c in self.cats:
            it = QListWidgetItem(f"{c['prefix'] or '—'}   {c['name']}   ·   {c['products']} ürün")
            self.list.addItem(it)
        self.list.blockSignals(False)
        idx = next((i for i, c in enumerate(self.cats) if c["id"] == select_id), 0 if self.cats else -1)
        self.list.setCurrentRow(idx)
        if idx < 0:
            self._new()

    def _pick(self, row):
        if row < 0 or row >= len(self.cats):
            return
        c = self.cats[row]
        self.current_id = c["id"]
        self.name.setText(c["name"])
        self.prefix.setText(c["prefix"])
        self.fields.setPlainText(catalog.fields_to_text(c["fields"]))
        self.del_btn.setEnabled(True)
        _show_err(self.err, "")

    def _new(self):
        self.current_id = None
        self.list.blockSignals(True)
        self.list.setCurrentRow(-1)
        self.list.blockSignals(False)
        self.name.clear()
        self.prefix.clear()
        self.fields.clear()
        self.del_btn.setEnabled(False)
        self.name.setFocus()

    def _save(self):
        try:
            with self.ctx.scope() as s:
                c = catalog.save_category(s, self.current_id, self.name.text(), catalog.parse_fields(self.fields.toPlainText()),
                                          prefix=self.prefix.text())
                cid = c.id
        except catalog.CatalogError as e:
            return _show_err(self.err, str(e))
        self.ctx.data_changed.emit()
        self._reload(cid)
        _show_err(self.err, "")

    def _delete(self):
        try:
            with self.ctx.scope() as s:
                catalog.delete_category(s, self.current_id)
        except catalog.CatalogError as e:
            return _show_err(self.err, str(e))
        self.ctx.data_changed.emit()
        self._reload()


def _password_row(edit: QLineEdit) -> QHBoxLayout:
    """Password box + Generate + Show + Copy. A temporary password may be visible so the admin can pass it on."""
    from PyQt6.QtWidgets import QApplication
    edit.setEchoMode(QLineEdit.EchoMode.Password)
    edit.setMinimumHeight(36)
    row = QHBoxLayout()
    row.addWidget(edit, 1)
    gen = button("Oluştur", "refresh", tip="Kurala uyan rastgele geçici parola üret")
    show = QCheckBox("Göster")
    copy = button("", "copy", variant="ghost", tip="Panoya kopyala")

    def make():
        edit.setText(auth.generate_password())
        show.setChecked(True)
    gen.clicked.connect(make)
    show.toggled.connect(lambda on: edit.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
    copy.clicked.connect(lambda: QApplication.clipboard().setText(edit.text()))
    for w in (gen, show, copy):
        row.addWidget(w)
    return row


class UserDialog(QDialog):
    """New user / edit. When a role is chosen, that role's permissions are explained."""

    def __init__(self, ctx, user: dict | None = None, parent=None):
        from ..config import ROLE_INFO
        super().__init__(parent)
        self.ctx, self.user = ctx, user
        self.role_info = ROLE_INFO
        self.setWindowTitle("Kullanıcıyı düzenle" if user else "Yeni kullanıcı")
        self.setMinimumSize(560, 520)
        self.resize(640, 740)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(self.windowTitle(),
                                    f"@{user['username']}" if user else "Kullanıcı ilk girişte yeni parolasını belirler",
                                    "users",
                                    badge=Badge(ROLES.get(user["role"], user["role"]), "primary") if user else None))
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        sc.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        body = QWidget()
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(0, 0, 6, 4)
        body_lay.setSpacing(12)
        acc_card = Card("Hesap bilgileri", icon_name="user")
        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(16)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.username, self.full = QLineEdit(), QLineEdit()
        self.username.setPlaceholderText("örn. ayse.k  (harf, rakam, . veya _ · en az 3)")
        self.full.setPlaceholderText("Ad soyad")
        self.role = QComboBox()
        for k, v in ROLES.items():
            self.role.addItem(v, k)
        self.role.setCurrentIndex(self.role.findData("OPERATOR"))
        self.role_desc = label("", muted=True, wrap=True)
        self.role.currentIndexChanged.connect(self._role_changed)
        self.pw = QLineEdit()
        self.active = QCheckBox("Hesap aktif (giriş yapabilir)")
        self.active.setChecked(True)
        self.must_change = QCheckBox("Bir sonraki girişte parolasını değiştirsin")
        self.web = QCheckBox("Web arayüzüne girebilir (telefon / tablet / tarayıcı)")
        self.web.setToolTip("Ayarlar → Web arayüzü açıkken bu kullanıcı tarayıcıdan aynı yetkilerle giriş yapabilir")
        for w in (self.username, self.full, self.role):
            w.setMinimumHeight(36)
        form.addRow("Kullanıcı adı", self.username)
        form.addRow("Ad soyad", self.full)
        role_col = QVBoxLayout()
        role_col.setContentsMargins(0, 0, 0, 0)
        role_col.setSpacing(6)
        role_col.addWidget(self.role)
        role_col.addWidget(self.role_desc)
        form.addRow("Rol", role_col)
        self_edit = bool(user) and user["username"] == ctx.username
        if user:
            self.username.setText(user["username"])
            self.username.setEnabled(False)
            self.full.setText(user["full_name"])
            self.role.setCurrentIndex(self.role.findData(user["role"]))
            self.active.setChecked(user["active"])
            self.must_change.setChecked(user["must_change"])
            self.web.setChecked(user.get("web_access", False))
            form.addRow("", self.active)
            form.addRow("", self.must_change)
            form.addRow("", self.web)
            if self_edit:     # so nobody locks themselves out
                self.active.setEnabled(False)
                self.role.setEnabled(user["role"] != "ADMIN")
                self.active.setToolTip("Kendi hesabınızı pasife alamazsınız")
        else:
            form.addRow("Geçici parola", _password_row(self.pw))
            form.addRow("", self.web)
        acc_card.body.addLayout(form)
        body_lay.addWidget(acc_card)
        self._pages_box(body_lay, user)
        if not user:
            body_lay.addWidget(label("Kullanıcı ilk girişte parolasını değiştirmek zorunda kalır. Geçici parolayı "
                                     "kullanıcıya güvenli bir yoldan iletin.", muted=True, wrap=True))
        body_lay.addStretch(1)
        sc.setWidget(body)
        lay.addWidget(sc, 1)
        self.err = _err_label()
        lay.addWidget(self.err)
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.addStretch(1)
        c = button("Vazgeç")
        c.clicked.connect(self.reject)
        row.addWidget(c)
        ok = button("Kaydet", "check", variant="primary")
        ok.setDefault(True)
        ok.clicked.connect(self.save)
        row.addWidget(ok)
        lay.addLayout(row)
        self._role_changed()
        (self.full if user else self.username).setFocus()

    def _role_changed(self, *_):
        self.role_desc.setText(self.role_info.get(self.role.currentData(), ""))
        if hasattr(self, "page_checks"):
            self._fill_pages(default=True)

    # ---- pages this user sees (the administrator chooses; role default otherwise)
    def _pages_box(self, lay, user):
        from ..navigation import NAV, NOT_CHOSEN
        box = Card("Açık sayfalar",
                   "Kullanıcının menüsünde görünen sayfalar. İşaretlenmeyen sayfa menüde çıkmaz ve açılamaz. "
                   "Yönetici her sayfayı görür.", icon_name="shield")
        self.page_grid = QGridLayout()
        self.page_grid.setHorizontalSpacing(18)
        self.page_checks: dict[str, QCheckBox] = {key: QCheckBox(title) for key, title, *_r in NAV
                                                  if key not in NOT_CHOSEN}      # part of Settings, not a page
        box.body.addLayout(self.page_grid)
        reset = button("Rol varsayılanına dön", "refresh", variant="ghost")
        reset.clicked.connect(lambda: self._fill_pages(default=True))
        box.actions.addWidget(reset)
        lay.addWidget(box)
        self._chosen = user.get("pages") if user else None
        self._fill_pages(default=False)

    def _fill_pages(self, default: bool):
        from ..navigation import ALWAYS, pages_for, permitted
        role = self.role.currentData()
        allowed = set(permitted(role))
        shown = set(pages_for({"role": role, "pages": None if default else self._chosen}))
        for cb in self.page_checks.values():
            self.page_grid.removeWidget(cb)
        i = 0
        for key, cb in self.page_checks.items():          # only the pages the role may open, no gaps
            cb.setVisible(key in allowed)
            if key in allowed:
                self.page_grid.addWidget(cb, i // 3, i % 3)
                i += 1
            cb.setChecked(key in shown)
            cb.setEnabled(role != "ADMIN" and key not in ALWAYS)

    def _pages_value(self):
        """None when it equals the role default (follows later default changes), else the chosen list."""
        from ..navigation import pages_for
        role = self.role.currentData()
        chosen = [k for k, cb in self.page_checks.items() if cb.isVisible() and cb.isChecked()]
        return None if set(chosen) == set(pages_for({"role": role, "pages": None})) else chosen

    def save(self):
        try:
            with self.ctx.scope() as s:
                if self.user:
                    auth.update_user(s, self.user["id"], self.full.text(), self.role.currentData(),
                                     self.active.isChecked(), self.ctx.username, must_change=self.must_change.isChecked(),
                                     web_access=self.web.isChecked())
                    uid = self.user["id"]
                else:
                    uid = auth.create_user(s, self.username.text(), self.full.text(), self.role.currentData(),
                                           self.pw.text(), actor=self.ctx.username, must_change=True,
                                           web_access=self.web.isChecked()).id
                auth.set_user_pages(s, uid, self._pages_value(), self.ctx.username)
        except auth.AuthError as e:
            return _show_err(self.err, str(e))
        self.accept()


class ResetPasswordDialog(QDialog):
    """Sets a temporary password; also unlocks. The user sets their own password at the next sign-in."""

    def __init__(self, ctx, user: dict, parent=None):
        super().__init__(parent)
        self.ctx, self.user = ctx, user
        self.setWindowTitle("Parola sıfırla")
        self.setMinimumWidth(480)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header("Parola sıfırla",
                                    f"{user['full_name']} ({user['username']}) için geçici parola",
                                    "lock", tone="warning"))
        card = Card()
        self.pw = QLineEdit()
        self.pw.setPlaceholderText("En az 8 karakter, harf ve rakam · Oluştur ile üretebilirsiniz")
        card.body.addLayout(_password_row(self.pw))
        card.body.addWidget(label("Hesap kilitliyse kilit de açılır. Kullanıcı bir sonraki girişte yeni parolasını belirler.",
                                  muted=True, wrap=True))
        lay.addWidget(card)
        self.err = _err_label()
        lay.addWidget(self.err)
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.addStretch(1)
        c = button("Vazgeç")
        c.clicked.connect(self.reject)
        row.addWidget(c)
        ok = button("Sıfırla", "lock", variant="primary")
        ok.clicked.connect(self.save)
        row.addWidget(ok)
        lay.addLayout(row)

    def save(self):
        try:
            with self.ctx.scope() as s:
                auth.reset_password(s, self.user["id"], self.pw.text(), self.ctx.username)
        except auth.AuthError as e:
            return _show_err(self.err, str(e))
        self.accept()
