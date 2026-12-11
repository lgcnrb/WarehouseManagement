# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Lists → Kategoriler ve özellikler: categories with their technical properties, edited row by row (name, type,
unit) instead of a coded text box. What a category defines shows up in the product form."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (QComboBox, QFormLayout, QFrame, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
                             QMessageBox, QScrollArea, QVBoxLayout, QWidget)

from ..services import catalog, picklists, spec_presets
from .widgets import Card, button, keep_text, label, no_wheel

TYPES = [("text", "Metin"), ("number", "Sayı")]
COMMON_UNITS = ["mm", "cm", "m", "µm", "nm", "mm²", "inç", "kg", "g", "L", "mL", "L/dk", "m³/h", "sccm",
                "V", "A", "W", "kW", "Hz", "bar", "kPa", "°C", "Nm", "rpm", "ms", "dk", "saat", "ay",
                "GB", "Shore A", "adet"]


TYPE_W, UNIT_W, REMOVE_W = 104, 102, 34

class _FieldRow(QWidget):
    def __init__(self, names: list[str], units: list[str], field: dict | None, on_change, on_remove):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        self.setMinimumHeight(38)
        self.name = QComboBox()
        self.name.setEditable(True)                 # a known property name, or a new one
        self.name.addItems(names)
        self.name.setCurrentText(field["label"] if field else "")
        self.name.lineEdit().setPlaceholderText("Özellik adı (ör. İç çap, Malzeme)")
        self.type = QComboBox()
        for k, t in TYPES:
            self.type.addItem(t, k)
        self.type.setCurrentIndex(1 if field and field.get("type") == "number" else 0)
        self.type.setFixedWidth(TYPE_W)
        self.unit = QComboBox()
        self.unit.setEditable(True)
        self.unit.addItems([""] + units)
        self.unit.setCurrentText(field.get("unit", "") if field else "")
        self.unit.lineEdit().setPlaceholderText("Birim")
        self.unit.setFixedWidth(UNIT_W)
        rm = button("", "trash", variant="ghost", tip="Özelliği kaldır")
        rm.setFixedWidth(REMOVE_W)
        rm.clicked.connect(lambda: on_remove(self))
        self.name.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.name.setMinimumContentsLength(1)
        self.name.setMinimumWidth(110)
        no_wheel(self.name, self.type, self.unit)
        h.addWidget(self.name, 1)
        h.addWidget(self.type)
        h.addWidget(self.unit)
        h.addWidget(rm)
        self.type.currentIndexChanged.connect(self._sync)
        for w in (self.name, self.unit):
            w.currentTextChanged.connect(lambda *_: on_change())
        self.type.currentIndexChanged.connect(lambda *_: on_change())
        self._sync()

    def _sync(self, *_):
        number = self.type.currentData() == "number"
        self.unit.setEnabled(number)
        if not number:
            self.unit.setCurrentText("")

    def value(self) -> dict | None:
        name = " ".join(self.name.currentText().split())
        if not name:
            return None
        return {"label": name, "type": self.type.currentData(), "unit": self.unit.currentText().strip()}


class CategoryEditor(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.current_id, self.rows = ctx, None, []
        self.can_edit = ctx.can("catalog")
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)
        left = Card("Kategoriler", "Düzenlemek için kategori seçin" if self.can_edit else "Bir kategori seçin",
                    icon_name="list")
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText("Kategori veya kod ara…")
        left.body.addWidget(self.search)
        self.list = QListWidget()
        self.list.setObjectName("settingsNav")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list.currentRowChanged.connect(self._pick)
        left.body.addWidget(self.list, 1)
        self.matches = label("", muted=True)
        left.body.addWidget(self.matches)
        self.search.textChanged.connect(self._filter)
        add = button("Yeni kategori", "plus")
        add.clicked.connect(self._new)
        add.setEnabled(self.can_edit)
        left.body.addWidget(add)
        left.setMinimumWidth(204)                        # gives way to the form in a narrow window
        left.setMaximumWidth(264)
        root.addWidget(left, 2)

        card = Card()
        self.title = label("", h2=True)
        card.body.addWidget(self.title)
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        self.name = QLineEdit()
        self.name.setPlaceholderText("ör. Rulman, Pnömatik, Sensör")
        self.prefix = QLineEdit()
        self.prefix.setMaxLength(16)
        self.prefix.setPlaceholderText("ör. 01.1.01 veya RLM")
        self.prefix.setMaximumWidth(260)
        form.addRow("Kategori adı", self.name)
        if self.can_edit:
            self.list.itemDoubleClicked.connect(lambda *_: (self.name.setFocus(), self.name.selectAll()))
        form.addRow("Kod öneki", self.prefix)
        card.body.addLayout(form)
        self.prefix.setToolTip("Kod öneki: yeni ürünlerin stok kodu bu önekle başlar "
                               "(ör. RLM-0001). Önek değişirse yalnız yeni ürünler etkilenir.")
        sec = label("Teknik özellikler")
        sec.setStyleSheet("font-weight:700;")
        card.body.addWidget(sec)
        card.body.addWidget(label("Bu kategorideki ürünlerin formunda sorulacak bilgiler. Metin: değer listeden seçilir "
                                  "(listeyi Teknik değerler bölümünde düzenlersiniz). Sayı: yalnız sayı girilir, birim "
                                  "sabittir (ör. İç çap · Sayı · mm).", muted=True, wrap=True))
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 6, 0)
        head.setSpacing(6)
        lb_name = label("Özellik", muted=True)
        lb_type = label("Tür", muted=True)
        lb_type.setFixedWidth(TYPE_W)
        lb_unit = label("Birim", muted=True)
        lb_unit.setFixedWidth(UNIT_W + REMOVE_W + 6)
        head.addWidget(lb_name, 1)
        head.addWidget(lb_type)
        head.addWidget(lb_unit)
        card.body.addLayout(head)
        holder = QWidget()                           # scrolls instead of squeezing the rows of a long category
        holder.setObjectName("categoryRows")
        inner = QVBoxLayout(holder)
        inner.setContentsMargins(0, 0, 6, 0)
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(6)
        inner.addLayout(self.rows_box)
        inner.addStretch(1)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setStyleSheet("QScrollArea, #categoryRows { background: transparent; }")
        self.scroll.setMinimumHeight(46)
        self.scroll.setWidget(holder)
        card.body.addWidget(self.scroll, 1)
        self.add_row_btn = button("Özellik ekle", "plus")
        self.add_row_btn.clicked.connect(lambda: self._add_row(None, focus=True))
        bar = QHBoxLayout()
        bar.addWidget(self.add_row_btn)
        self.template = QComboBox()
        self.template.addItem("Özellik şablonu seç…", None)
        for name in sorted(spec_presets.PRESETS, key=picklists.key):
            self.template.addItem(name, name)
        self.template.setEnabled(self.can_edit)
        no_wheel(self.template)
        bar.addWidget(self.template)
        apply_template = button("Eksikleri ekle", "plus", tip="Şablondan yalnız eksik alanları ekler")
        apply_template.setEnabled(False)
        self.template.currentIndexChanged.connect(lambda index: apply_template.setEnabled(self.can_edit and index > 0))
        apply_template.clicked.connect(self._apply_template)
        bar.addWidget(apply_template)
        bar.addStretch(1)
        card.body.addLayout(bar)
        self.preview = label("", muted=True, wrap=True)
        card.body.addWidget(self.preview)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        card.body.addWidget(self.err)
        btns = QHBoxLayout()
        self.del_btn = button("Kategoriyi sil", "trash", variant="danger")
        self.del_btn.clicked.connect(self._delete)
        keep_text(self.del_btn)
        btns.addWidget(self.del_btn)
        btns.addStretch(1)
        self.save_btn = button("Kaydet", "check", variant="primary", tip="Kategoriyi kaydet  (Ctrl+S)")
        self.save_btn.clicked.connect(self._save)
        btns.addWidget(self.save_btn)
        card.body.addLayout(btns)
        root.addWidget(card, 3)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=lambda: self._save() if self.can_edit else None)
        for w in (self.name, self.prefix, self.save_btn, self.add_row_btn):
            w.setEnabled(self.can_edit)

    # ---- data
    def _filter(self, *_):
        terms = [picklists.key(word) for word in self.search.text().split()]
        count = 0
        for row, cat in enumerate(self.cats):
            values = [picklists.key(value) for value in
                      (cat["name"], cat["prefix"], *(field["label"] for field in cat["fields"]))]
            visible = all(
                any(term in value for value in values) for term in terms)
            self.list.item(row).setHidden(not visible)
            count += int(visible)
        self.matches.setText(f"{count} kategori" if count else "Eşleşen kategori yok")

    def reload(self, select_id=None):
        with self.ctx.scope() as s:
            self.cats = catalog.list_categories(s)
            text_props = picklists.spec_props(s)
        number_props = {k for fields in spec_presets.PRESETS.values() for k, u in fields.items() if u}
        self.names = sorted(set(text_props) | number_props | {f["label"] for c in self.cats for f in c["fields"]},
                            key=picklists.key)
        self.units = list(dict.fromkeys(COMMON_UNITS + sorted(set(picklists.UNITS.values()))))
        keep = select_id if select_id is not None else self.current_id
        self.list.blockSignals(True)
        self.list.clear()
        for c in self.cats:
            it = QListWidgetItem(f"{c['prefix'] or '—'}   {c['name']}   ({c['products']})")
            it.setToolTip(f"{c['name']} · {c['products']} ürün")
            it.setData(Qt.ItemDataRole.UserRole, c["id"])
            self.list.addItem(it)
        self._filter()
        self.list.blockSignals(False)
        row = next((i for i, c in enumerate(self.cats) if c["id"] == keep), 0 if self.cats else -1)
        if row >= 0:
            self.list.blockSignals(True)                     # filled once, below
            self.list.setCurrentRow(row)
            self.list.blockSignals(False)
            self._pick(row)
        else:
            self._new()

    def _apply_template(self):
        fields = spec_presets.PRESETS.get(self.template.currentData(), {})
        if fields and self.current_id is None and not self.name.text().strip():
            self.name.setText(self.template.currentData())
        existing = {picklists.key(v["label"]) for r in self.rows if (v := r.value())}
        for name, units in fields.items():
            if picklists.key(name) not in existing:
                self._add_row({"label": name, "type": "number" if units else "text", "unit": units[0] if units else ""})

    def _drop(self, r):
        """Out of the layout at once: deleteLater alone leaves the old row on the screen for a moment."""
        self.rows_box.removeWidget(r)
        r.hide()
        r.deleteLater()

    def _clear_rows(self):
        for r in self.rows:
            self._drop(r)
        self.rows = []

    def _form(self) -> tuple:
        return (self.current_id, self.name.text(), self.prefix.text(),
                tuple(tuple(v.items()) for r in self.rows if (v := r.value())))

    def edited(self) -> bool:
        """Is there something in the form that has not been saved."""
        return hasattr(self, "_loaded") and self._form() != self._loaded

    def _add_row(self, field, focus=False):
        r = _FieldRow(self.names, self.units, field, self._update_preview, self._remove_row)
        r.setEnabled(self.can_edit)
        self.rows_box.addWidget(r)
        self.rows.append(r)
        if focus:
            r.name.setFocus()
            from PyQt6 import sip
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: not sip.isdeleted(self) and r in self.rows and self.scroll.ensureWidgetVisible(r))
        self._update_preview()

    def _remove_row(self, r):
        self.rows.remove(r)
        self._drop(r)
        self._update_preview()

    def _pick(self, row):
        if row < 0 or row >= len(self.cats):
            return
        with self.ctx.scope() as s:                          # as it is now: the list may be older than the category
            self.cats[row] = next((x for x in catalog.list_categories(s) if x["id"] == self.cats[row]["id"]), self.cats[row])
        c = self.cats[row]
        self._stored = self._state(c)
        self.current_id = c["id"]
        self.title.setText(c["name"])
        self.name.setText(c["name"])
        self.template.setCurrentIndex(max(0, self.template.findData(c["name"])))
        self.prefix.setText(c["prefix"])
        self._clear_rows()
        for f in c["fields"]:
            self._add_row(f)
        self._update_preview()
        self.err.setText("")
        self.del_btn.setEnabled(self.can_edit)
        self._loaded = self._form()

    def _new(self):
        self.current_id = None
        self.list.blockSignals(True)
        self.list.setCurrentRow(-1)
        self.list.blockSignals(False)
        self.title.setText("Yeni kategori")
        self.name.clear()
        self.template.setCurrentIndex(0)
        self.prefix.clear()
        self._clear_rows()
        self._add_row(None)
        self.err.setText("")
        self.del_btn.setEnabled(False)
        self._loaded = self._form()
        self.name.setFocus()

    def _fields(self) -> list[dict]:
        vals = [v for r in self.rows if (v := r.value())]
        text = "\n".join(f"{v['label']}|{'sayı' if v['type'] == 'number' else 'metin'}|{v['unit']}" for v in vals)
        return catalog.parse_fields(text)

    def _update_preview(self, *_):
        parts = [f"{v['label']} ({v['unit']})" if v["type"] == "number" and v["unit"] else
                 f"{v['label']} (sayı)" if v["type"] == "number" else f"{v['label']} ▾"
                 for r in self.rows if (v := r.value())]
        self.preview.setText("Ürün formunda: " + (" · ".join(parts) if parts else "teknik özellik sorulmaz"))

    @staticmethod
    def _state(c: dict | None) -> tuple | None:
        return (c["name"], c["prefix"], c["fields"]) if c else None

    def _changed_elsewhere(self) -> bool:
        """The stored category is not the one that was opened: saving would undo someone else's change."""
        if self.current_id is None:
            return False
        with self.ctx.scope() as s:
            now = next((x for x in catalog.list_categories(s) if x["id"] == self.current_id), None)
        return self._state(now) != self._stored

    def _save(self):
        if self._changed_elsewhere():
            if QMessageBox.question(self, "Kategori değişmiş", "Bu kategori siz düzenlerken başka yerde değiştirildi; "
                                    "değişiklikleriniz kaydedilmedi.\n\nDeğişiklikleriniz bırakılıp yeni hâli "
                                    "yüklensin mi?") == QMessageBox.StandardButton.Yes:
                self.reload()
            return
        fields = self._fields()
        labels = [f["label"].casefold() for f in fields]
        if len(labels) != len(set(labels)):
            return self.err.setText("Aynı özellik iki kez yazılmış")
        try:
            with self.ctx.scope() as s:
                c = catalog.save_category(s, self.current_id, self.name.text(), fields, self.prefix.text())
                cid = c.id
        except catalog.CatalogError as e:
            return self.err.setText(str(e))
        self.ctx.data_changed.emit()
        self.ctx.ok("Kategori kaydedildi")
        self.reload(cid)

    def _delete(self):
        c = next((x for x in self.cats if x["id"] == self.current_id), None)
        if c is None:
            return
        if QMessageBox.question(self, "Kategoriyi sil", f"'{c['name']}' silinsin mi?") != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                catalog.delete_category(s, self.current_id)
        except catalog.CatalogError as e:
            return self.err.setText(str(e))
        self.current_id = None
        self.ctx.data_changed.emit()
        self.ctx.ok("Kategori silindi")
        self.reload()
