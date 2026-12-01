# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product, category and user dialogs."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLineEdit, QListWidget,
                             QListWidgetItem, QPlainTextEdit, QSpinBox, QVBoxLayout, QCheckBox, QDoubleSpinBox,
                             QWidget)

from ..config import ROLES, UNITS
from ..services import auth, catalog, maintenance, stock
from .theme import T
from .widgets import button, label, qty_spin, set_qty_unit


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
    """Add / edit product. On top what is needed (name, category; the rest is optional) and the technical properties;
    everything else (shelves, stock limits, photos…) is under "Diğer bilgiler". The system gives the stock code."""

    def __init__(self, ctx, product_id: int | None = None, parent=None, prefill: dict | None = None,
                 many: bool = False):
        super().__init__(parent)
        self.ctx, self.product_id = ctx, product_id
        self.prefill = prefill or {}            # scanned barcode → maker code; or the values kept from the last product
        self.saved_id: int | None = None
        self.again = False                      # "Kaydet ve yeni" was pressed
        self.read_only = not ctx.can("catalog")
        self.setWindowTitle("Ürün bilgileri" if self.read_only else ("Ürünü düzenle" if product_id else "Yeni ürün"))
        self.setMinimumWidth(980)
        with ctx.scope() as s:
            self.cats = catalog.list_categories(s)
            self.data = None
            self.rules = stock.get_rules(s)
            self._ifs = catalog.ifs_info(s, product_id)
            if product_id:
                from ..models import Product
                self.data = catalog.product_dict(s.get(Product, product_id))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(12)
        head = QHBoxLayout()
        head.addWidget(label(self.windowTitle(), h2=True))
        head.addStretch(1)
        if not product_id and not self.read_only:
            like = button("Benzer üründen doldur…", "copy", tip="Kategori, marka, birim ve özellikleri seçtiğiniz üründen alır")
            like.clicked.connect(self._fill_from)
            head.addWidget(like)
        lay.addLayout(head)
        self.sku_lbl = label(f"Stok kodu: {self.data['sku']}" if self.data else
                             "Stok kodunu kaydedince sistem verir (ör. KNV-0001).", muted=True, wrap=True)
        lay.addWidget(self.sku_lbl)
        # data quality of this product (what is still missing) — Lists → Veri kalitesi shows it for all products
        self.quality_lbl = label("", muted=True, wrap=True)
        if product_id:
            from ..services import data_quality as dq
            with ctx.scope() as s:
                found = dq.product_issues(s, product_id, with_price=ctx.can("cost"))
            score = dq.score(found, ctx.can("cost"))
            self.quality_lbl.setText(f"Veri kalitesi %{score}" + (" — eksik: " + ", ".join(dq.TITLE[k] for k in found)
                                                                 if found else " — eksiksiz"))
            self.quality_lbl.setStyleSheet(f"color:{T.c['danger'] if any(dq.SEVERITY[k] == 'danger' for k in found) else T.c['warning'] if found else T.c['success']};")
        self.quality_lbl.setVisible(bool(product_id))
        lay.addWidget(self.quality_lbl)
        from PyQt6.QtWidgets import QFrame, QScrollArea
        body = QWidget()                           # scrolls instead of squeezing groups on a small screen
        rows = QVBoxLayout(body)
        rows.setContentsMargins(0, 0, 6, 0)
        rows.setSpacing(12)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(body)
        lay.addWidget(scroll, 1)

        # ---- what is needed ----
        from .pick_combo import PickCombo
        from .spec_editor import SpecEditor
        from ..services import picklists
        basic = QGroupBox("Temel bilgiler")
        form = QFormLayout(basic)
        form.setVerticalSpacing(8)
        self.name, self.code = QLineEdit(), QLineEdit()
        self.name.setPlaceholderText("örn. Servo motor 0,4 kW")
        self.category = QComboBox()
        self.category.setMaxVisibleItems(20)
        self.category.addItem("— seçin —", None)
        for c in self.cats:
            self.category.addItem(c["name"], c["id"])
        self.brand = PickCombo(ctx, picklists.BRAND)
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
        for title, w in (("Ürün adı *", self.name), ("Kategori *", self.category), ("Marka", self.brand),
                         ("Model / üretici kodu", self.code), ("Birim", self.unit), ("IFS kodu", self.ifs)):
            form.addRow(title, w)
        form.addRow("", self.ifs_note)
        self._show_ifs()
        self.spec_box = QGroupBox("Teknik özellikler")
        sv = QVBoxLayout(self.spec_box)
        self.specs = SpecEditor(ctx, self.cats)
        sv.addWidget(self.specs)
        sv.addStretch(1)
        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(basic, 5)
        top.addWidget(self.spec_box, 6)
        rows.addLayout(top)

        # ---- everything else ----
        self.more_btn = button("", "list", tip="Raflar, stok sınırları, fotoğraf, tedarikçi, barkod, SKT ve muadiller")
        self.more_btn.clicked.connect(lambda: self._show_more(not self._more_open))
        rows.addWidget(self.more_btn)
        self.more = QWidget()
        cols = QHBoxLayout(self.more)
        cols.setContentsMargins(0, 0, 0, 0)
        cols.setSpacing(14)
        left, mid, right = QVBoxLayout(), QVBoxLayout(), QVBoxLayout()
        for c, stretch in ((left, 5), (mid, 5), (right, 3)):
            c.setSpacing(12)
            cols.addLayout(c, stretch)
        rows.addWidget(self.more)
        rows.addStretch(1)

        buy = QGroupBox("Tedarik ve kullanım")
        bf = QFormLayout(buy)
        self.supplier = PickCombo(ctx, picklists.SUPPLIER)
        self.consumable = PickCombo(ctx, picklists.CONSUMABLE, none_text="— sarf değil —")   # sarf: used up all the time
        self.consumable.setToolTip("Sürekli değişen / tüketilen malzeme (kayış, bağlama plastiği, kimyasal, elektronik sarf…). "
                                   "Ürünler listesinde 'Yalnız sarf' ile süzülür.")
        self.desc = QLineEdit()
        self.desc.setPlaceholderText("Nerede / hangi makinede kullanılır, muadili vb.")
        self.price = QDoubleSpinBox()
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
        bf.addRow("Sarf malzeme türü", self.consumable)
        bf.addRow("Kullanım yeri / açıklama", self.desc)
        if self.can_cost:
            bf.addRow("Birim fiyat", self.price)
        else:
            self.price.setParent(self)
            self.price.setVisible(False)
        left.addWidget(buy)

        rb = QGroupBox("Kritik stok kuralları")
        rg = QGridLayout(rb)
        rg.addWidget(label("min = kritik seviye, max = hedef seviye", muted=True), 9, 0, 1, 3)
        self.rule_spins: dict[str, tuple[QDoubleSpinBox, QDoubleSpinBox]] = {}
        for i, (code, name) in enumerate((("ANA", "Ana depo"), ("KUCUK", "Küçük depo"))):
            mn, mx = qty_spin(), qty_spin()
            for sp, tip in ((mn, "min"), (mx, "max")):
                sp.setSpecialValueText("—")
                sp.setPrefix(f"{tip}  ")
            rg.addWidget(label(name), i, 0)
            rg.addWidget(mn, i, 1)
            rg.addWidget(mx, i, 2)
            self.rule_spins[code] = (mn, mx)
        left.addWidget(rb)

        from .product_parts import AddressPicker, AltPicker, PhotoSlot
        ab = QGroupBox("Tanımlı adresler (ürün yalnız bu raflara konabilir)")
        av = QVBoxLayout(ab)
        with ctx.scope() as s:
            self._addr_init = stock.product_addresses(s, product_id) if product_id else []
        self.addrs = AddressPicker(ctx, self._addr_init)          # ticked, never typed
        av.addWidget(self.addrs)
        av.addWidget(label("Stoğu duran bir adres tanımdan çıkarılamaz.", muted=True, wrap=True))
        mid.addWidget(ab)

        bb = QGroupBox("Tedarikçi barkodu ve raf ömrü")
        bg = QGridLayout(bb)
        self.barcodes = QLineEdit()
        self.barcodes.setPlaceholderText("Kutudaki üretici / tedarikçi barkodları, virgülle (okutunca bu ürün bulunur)")
        self.shelf = QSpinBox()
        self.shelf.setRange(0, 240)
        self.shelf.setSpecialValueText("— tarih partide girilir")
        self.shelf.setSuffix(" ay")
        self.has_expiry = QComboBox()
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
        bg.addWidget(label("Raf ömrü", muted=True), 1, 0)
        self.shelf.setToolTip("Kabulden itibaren kullanım süresi (conta, yağ, kayış…). Süresi yaklaşan partiler uyarılır.")
        bg.addWidget(self.shelf, 1, 1)
        bg.addWidget(label("SKT takibi", muted=True), 2, 0)
        bg.addWidget(self.has_expiry, 2, 1)
        left.addWidget(bb)

        # equivalent parts (picked from the product list) — own group
        mb = QGroupBox("Muadil parçalar")
        mv = QVBoxLayout(mb)
        with ctx.scope() as s:
            self._alts_init = [a["sku"] for a in maintenance.alternatives(s, product_id)] if product_id else []
            from ..models import Product as _P
            prod = s.get(_P, product_id) if product_id else None
            photos = [maintenance.photo_path(prod, n) if prod else None for n in (1, 2, 3)]
        self.alts = AltPicker(ctx, product_id, self._alts_init)
        mv.addWidget(self.alts)
        mid.addWidget(mb)

        # photos (3) — own group
        fb = QGroupBox("Fotoğraflar")
        fl = QVBoxLayout(fb)
        self.photo1 = PhotoSlot("1 · Ana fotoğraf", photos[0], size=(200, 110))
        self.photo2 = PhotoSlot("2 · Ürün etiketi", photos[1], size=(200, 110))
        self.photo3 = PhotoSlot("3 · Tedarikçi etiketi", photos[2], size=(200, 110))
        fl.addWidget(self.photo1)
        fl.addWidget(self.photo2)
        fl.addWidget(self.photo3)
        fl.addStretch(1)
        for w in (self.photo1, self.photo2, self.photo3):
            w.setEnabled(not self.read_only)
        right.addWidget(fb)
        for c in (left, mid, right):
            c.addStretch(1)
        self._show_more(bool(product_id))
        self.err = _err_label()
        lay.addWidget(self.err)
        row = QHBoxLayout()
        row.addStretch(1)
        cancel = button("Kapat" if self.read_only else "Vazgeç")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        if not self.read_only:
            if many and not product_id:
                nxt = button("Kaydet ve yeni", "plus", tip="Kaydeder, marka, kategori ve birimi koruyarak yeni ürün açar")
                nxt.clicked.connect(lambda: self.save(again=True))
                row.addWidget(nxt)
            ok = button("Kaydet", "check", variant="primary")
            ok.setDefault(True)
            ok.clicked.connect(lambda: self.save())
            row.addWidget(ok)
        lay.addLayout(row)

        self.category.currentIndexChanged.connect(lambda *_: self.specs.set_category(self.category.currentData()))
        self.unit.currentTextChanged.connect(self._unit_changed)
        self._load()
        if not self.data:
            self.code.setText(self.prefill.get("code", ""))
            self.brand.set_value(self.prefill.get("brand", ""))
            self.unit.setCurrentText(self.prefill.get("unit", "adet"))
            if self.prefill.get("category_id"):
                self.category.setCurrentIndex(max(0, self.category.findData(self.prefill["category_id"])))
            self.name.setFocus()
        self._unit_changed(self.unit.currentText())
        if self.read_only:
            for w in self.findChildren((QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox)):
                w.setEnabled(False)
            self.specs.setEnabled(False)
            self.addrs.setEnabled(False)
            self.alts.setEnabled(False)

    def _load(self):
        d = self.data
        if d:
            self.brand.set_value(d["brand"])
            self.code.setText(d["model"])
            self.name.setText(d["raw_name"])
            self.category.setCurrentIndex(max(0, self.category.findData(d["category_id"])))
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
        self.specs.set_category(self.category.currentData())

    def _show_more(self, on: bool):
        self._more_open = on
        self.more.setVisible(on)
        self.more_btn.setText("Diğer bilgileri gizle" if on else "Diğer bilgiler (raf, stok sınırı, fotoğraf, barkod…)")
        scr = self.screen().availableGeometry() if self.screen() else None
        if scr is not None:                        # the window follows its content and still fits the screen
            self.resize(min(1240, scr.width() - 40), min(900 if on else 640, scr.height() - 60))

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
        self.specs.load(d["specs"])
        self.category.setCurrentIndex(max(0, self.category.findData(d["category_id"])))
        self.specs.set_category(self.category.currentData())
        self.name.setFocus()

    def next_prefill(self) -> dict:
        return {"brand": self.brand.value(), "category_id": self.category.currentData(), "unit": self.unit.currentText()}

    def _unit_changed(self, unit: str):
        for mn, mx in self.rule_spins.values():
            set_qty_unit(mn, unit)
            set_qty_unit(mx, unit)

    def save(self, again: bool = False):
        if len(" ".join(self.name.text().split())) < 3:
            self.name.setFocus()
            return _show_err(self.err, "Ürün adını yazın (en az 3 harf)")
        if self.category.currentData() is None:
            self.category.setFocus()
            return _show_err(self.err, "Kategori seçin: stok kodu kategoriye göre verilir")
        try:
            specs = self.specs.value()
        except ValueError as e:
            return _show_err(self.err, str(e))
        for code, (mn, mx) in self.rule_spins.items():
            if mx.value() and mx.value() < mn.value():
                return _show_err(self.err, "Max değer min değerden küçük olamaz")
        from ..services import data_quality as dq
        with self.ctx.scope() as s:
            twins = [f"{p.sku} · {p.brand} {p.code} — {p.title}" for p in dq.same_code(s, self.code.text(), self.product_id)] if self.code.text().strip() else []
        if twins and getattr(self, "_twins_ok", None) != self.code.text():
            from PyQt6.QtWidgets import QMessageBox
            if QMessageBox.question(self, "Aynı üretici kodu", "Bu üretici kodu başka üründe de kayıtlı:\n\n"
                                    + "\n".join(twins[:5]) + "\n\nAynı parça iki kez tanımlanmış olabilir. "
                                    "Yine de kaydedilsin mi?") != QMessageBox.StandardButton.Yes:
                return
            self._twins_ok = self.code.text()
        data = {"brand": self.brand.text(), "code": self.code.text().strip(),
                "name": " ".join(self.name.text().split()),
                "category_id": self.category.currentData(), "unit": self.unit.currentText().strip() or "adet",
                "description": self.desc.text(), "specs": specs, "price": ((None if self.price.value() <= NO_PRICE + 1e-9 else round(self.price.value(), 2))
                          if self.can_cost and not self.read_only else (self.data or {}).get("price")),
                "supplier": self.supplier.value(), "consumable": self.consumable.value(), "shelf_life_months": self.shelf.value(),
                "has_expiry": self.has_expiry.currentData(),
                "barcodes": [b for b in self.barcodes.text().replace(";", ",").split(",") if b.strip()]}
        if self.ifs.text().strip() != self._ifs_init:          # untouched: neither the code nor a waiting request changes
            data["ifs"] = self.ifs.text().strip()
        try:
            with self.ctx.scope() as s:
                p = catalog.save_product(s, self.product_id, data, actor=self.ctx.username)
                self.saved_id = p.id
                for code, (mn, mx) in self.rule_spins.items():
                    if mn.value() or mx.value():
                        stock.set_rule(s, p.id, code, mn.value(), mx.value() or None)
                    else:
                        stock.clear_rule(s, p.id, code)
                alts = self.alts.value()
                if alts != self._alts_init:
                    maintenance.set_alternatives(s, p.id, alts)
                for slot, ph in ((1, self.photo1), (2, self.photo2), (3, self.photo3)):
                    if ph.new is not False:
                        maintenance.set_photo(s, p.id, ph.new, slot)
                addrs = self.addrs.value()
                if addrs != self._addr_init:
                    stock.set_product_addresses(s, p.id, addrs, user=self.ctx.username)
                    auth.audit(s, self.ctx.username, "PRODUCT_SAVE", f"{p.sku} tanımlı adres: {', '.join(addrs) or '—'}")
                auth.audit(s, self.ctx.username, "PRODUCT_SAVE", f"{p.brand} {p.code}")
        except (catalog.CatalogError, stock.StockError, maintenance.MaintenanceError) as e:
            return _show_err(self.err, str(e))
        self.again = again
        self.accept()


class CategoryDialog(QDialog):
    """Category management. Each category has its own technical-spec template."""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx, self.current_id = ctx, None
        self.setWindowTitle("Kategoriler ve özellik şablonları")
        self.setMinimumSize(760, 480)
        root = QHBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(18)
        left = QVBoxLayout()
        left.addWidget(label("Kategoriler", h2=True))
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._pick)
        left.addWidget(self.list, 1)
        add = button("Yeni kategori", "plus")
        add.clicked.connect(self._new)
        left.addWidget(add)
        root.addLayout(left, 2)
        right = QVBoxLayout()
        right.setSpacing(8)
        right.addWidget(label("Ad", muted=True))
        self.name = QLineEdit()
        right.addWidget(self.name)
        right.addWidget(label("Stok kodu öneki", muted=True))
        self.prefix = QLineEdit()
        self.prefix.setMaxLength(6)
        self.prefix.setPlaceholderText("Boş bırakılırsa addan üretilir (Konveyör bandı → KNV)")
        self.prefix.setToolTip("Yeni ürünlere verilen stok kodunun öneki: ÖNEK-0001. Değiştirmek mevcut kodları değiştirmez.")
        right.addWidget(self.prefix)
        right.addWidget(label("Teknik özellik alanları", muted=True))
        self.fields = QPlainTextEdit()
        self.fields.setPlaceholderText("Her satıra bir alan:  Etiket | tip | birim\n\nGüç | sayı | kW\nVoltaj | sayı | V\nHaberleşme | metin |")
        right.addWidget(self.fields, 1)
        right.addWidget(label("tip: sayı veya metin. Birim isteğe bağlıdır. Mevcut ürünlerin değerleri alan etiketi değişmedikçe korunur.", muted=True, wrap=True))
        self.err = _err_label()
        right.addWidget(self.err)
        btns = QHBoxLayout()
        self.del_btn = button("Sil", variant="danger")
        self.del_btn.clicked.connect(self._delete)
        btns.addWidget(self.del_btn)
        btns.addStretch(1)
        close = button("Kapat")
        close.clicked.connect(self.accept)
        btns.addWidget(close)
        self.save_btn = button("Kaydet", "check", variant="primary")
        self.save_btn.clicked.connect(self._save)
        btns.addWidget(self.save_btn)
        right.addLayout(btns)
        root.addLayout(right, 3)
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
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(10)
        lay.addWidget(label(self.windowTitle(), h2=True))
        form = QFormLayout()
        form.setVerticalSpacing(10)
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
        form.addRow("Rol", self.role)
        form.addRow("", self.role_desc)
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
        lay.addLayout(form)
        self._pages_box(lay, user)
        if not user:
            lay.addWidget(label("Kullanıcı ilk girişte parolasını değiştirmek zorunda kalır. Geçici parolayı "
                                "kullanıcıya güvenli bir yoldan iletin.", muted=True, wrap=True))
        self.err = _err_label()
        lay.addWidget(self.err)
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
        from PyQt6.QtWidgets import QGridLayout, QGroupBox
        from ..navigation import NAV
        box = QGroupBox("Açık sayfalar")
        v = QVBoxLayout(box)
        v.addWidget(label("Kullanıcının menüsünde görünen sayfalar. İşaretlenmeyen sayfa menüde çıkmaz ve açılamaz. "
                          "Yönetici her sayfayı görür.", muted=True, wrap=True))
        self.page_grid = QGridLayout()
        self.page_grid.setHorizontalSpacing(18)
        from ..navigation import NOT_CHOSEN
        self.page_checks: dict[str, QCheckBox] = {key: QCheckBox(title) for key, title, *_r in NAV
                                                  if key not in NOT_CHOSEN}      # part of Settings, not a page
        v.addLayout(self.page_grid)
        reset = button("Rol varsayılanına dön", "refresh", variant="ghost")
        reset.clicked.connect(lambda: self._fill_pages(default=True))
        v.addWidget(reset)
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
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(10)
        lay.addWidget(label(f"{user['full_name']} ({user['username']}) için geçici parola", h2=True))
        self.pw = QLineEdit()
        self.pw.setPlaceholderText("En az 8 karakter, harf ve rakam · Oluştur ile üretebilirsiniz")
        lay.addLayout(_password_row(self.pw))
        lay.addWidget(label("Hesap kilitliyse kilit de açılır. Kullanıcı bir sonraki girişte yeni parolasını belirler.",
                            muted=True, wrap=True))
        self.err = _err_label()
        lay.addWidget(self.err)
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
