# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Lists → Kategoriler ve özellikler: categories with their technical properties, edited row by row (name, type,
unit) instead of a coded text box. What a category defines shows up in the product form."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QFormLayout, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
                             QMessageBox, QVBoxLayout, QWidget)

from ..services import catalog, picklists, spec_presets
from .widgets import Card, button, label

TYPES = [("text", "Metin (listeden)"), ("number", "Sayı (birimli)")]
COMMON_UNITS = ["mm", "cm", "m", "inç", "kg", "g", "l", "ml", "V", "A", "W", "kW", "Hz", "bar", "°C", "Nm", "rpm",
                "dk", "saat", "adet"]


class _FieldRow(QWidget):
    def __init__(self, names: list[str], units: list[str], field: dict | None, on_change, on_remove):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        self.name = QComboBox()
        self.name.setEditable(True)                 # a known property name, or a new one
        self.name.addItems(names)
        self.name.setCurrentText(field["label"] if field else "")
        self.name.lineEdit().setPlaceholderText("Özellik adı (ör. İç çap, Malzeme)")
        self.type = QComboBox()
        for k, t in TYPES:
            self.type.addItem(t, k)
        self.type.setCurrentIndex(1 if field and field.get("type") == "number" else 0)
        self.unit = QComboBox()
        self.unit.setEditable(True)
        self.unit.addItems([""] + units)
        self.unit.setCurrentText(field.get("unit", "") if field else "")
        self.unit.lineEdit().setPlaceholderText("birim")
        self.unit.setFixedWidth(110)
        rm = button("", "trash", variant="ghost", tip="Özelliği kaldır")
        rm.setFixedWidth(36)
        rm.clicked.connect(lambda: on_remove(self))
        h.addWidget(self.name, 3)
        h.addWidget(self.type, 3)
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
        left = Card("Kategoriler", "Bir kategori seçin ya da yeni ekleyin")
        self.list = QListWidget()
        self.list.setObjectName("settingsNav")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list.currentRowChanged.connect(self._pick)
        left.body.addWidget(self.list, 1)
        add = button("Yeni kategori", "plus")
        add.clicked.connect(self._new)
        add.setEnabled(self.can_edit)
        left.body.addWidget(add)
        left.setFixedWidth(300)
        root.addWidget(left)

        card = Card()
        self.title = label("", h2=True)
        card.body.addWidget(self.title)
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        self.name = QLineEdit()
        self.name.setPlaceholderText("ör. Rulman, Pnömatik, Sensör")
        self.prefix = QLineEdit()
        self.prefix.setMaxLength(6)
        self.prefix.setPlaceholderText("ör. RLM (boşsa addan üretilir)")
        self.prefix.setFixedWidth(220)
        form.addRow("Kategori adı", self.name)
        form.addRow("Kod öneki", self.prefix)
        card.body.addLayout(form)
        card.body.addWidget(label("Kod öneki: yeni ürünlerin stok kodu bu önekle başlar "
                                  "(ör. RLM-0001). Önek değişirse yalnız yeni ürünler etkilenir.", muted=True, wrap=True))
        sec = label("Teknik özellikler")
        sec.setStyleSheet("font-weight:700;")
        card.body.addWidget(sec)
        card.body.addWidget(label("Bu kategorideki ürünlerin formunda sorulacak bilgiler. Metin: değer listeden seçilir "
                                  "(listeyi Teknik değerler bölümünde düzenlersiniz). Sayı: yalnız sayı girilir, birim "
                                  "sabittir (ör. İç çap · Sayı · mm).", muted=True, wrap=True))
        head = QHBoxLayout()
        for txt, st in (("Özellik", 3), ("Tür", 3), ("Birim", 0)):
            lb = label(txt, muted=True)
            if not st:
                lb.setFixedWidth(146)
            head.addWidget(lb, st)
        card.body.addLayout(head)
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(6)
        card.body.addLayout(self.rows_box)
        self.add_row_btn = button("Özellik ekle", "plus")
        self.add_row_btn.clicked.connect(lambda: self._add_row(None, focus=True))
        bar = QHBoxLayout()
        bar.addWidget(self.add_row_btn)
        bar.addStretch(1)
        card.body.addLayout(bar)
        self.preview = label("", muted=True, wrap=True)
        card.body.addWidget(self.preview)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        card.body.addWidget(self.err)
        card.body.addStretch(1)
        btns = QHBoxLayout()
        self.del_btn = button("Kategoriyi sil", "trash", variant="danger")
        self.del_btn.clicked.connect(self._delete)
        btns.addWidget(self.del_btn)
        btns.addStretch(1)
        self.save_btn = button("Kaydet", "check", variant="primary")
        self.save_btn.clicked.connect(self._save)
        btns.addWidget(self.save_btn)
        card.body.addLayout(btns)
        root.addWidget(card, 1)
        for w in (self.name, self.prefix, self.save_btn, self.add_row_btn):
            w.setEnabled(self.can_edit)

    # ---- data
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
            it = QListWidgetItem(f"{c['prefix'] or '—'}   {c['name']}   ·   {c['products']} ürün")
            it.setData(Qt.ItemDataRole.UserRole, c["id"])
            self.list.addItem(it)
        self.list.blockSignals(False)
        row = next((i for i, c in enumerate(self.cats) if c["id"] == keep), 0 if self.cats else -1)
        if row >= 0:
            self.list.setCurrentRow(row)
            self._pick(row)
        else:
            self._new()

    def _clear_rows(self):
        for r in self.rows:
            r.deleteLater()
        self.rows = []

    def _add_row(self, field, focus=False):
        r = _FieldRow(self.names, self.units, field, self._update_preview, self._remove_row)
        r.setEnabled(self.can_edit)
        self.rows_box.addWidget(r)
        self.rows.append(r)
        if focus:
            r.name.setFocus()
        self._update_preview()

    def _remove_row(self, r):
        self.rows.remove(r)
        r.deleteLater()
        self._update_preview()

    def _pick(self, row):
        if row < 0 or row >= len(self.cats):
            return
        c = self.cats[row]
        self.current_id = c["id"]
        self.title.setText(c["name"])
        self.name.setText(c["name"])
        self.prefix.setText(c["prefix"])
        self._clear_rows()
        for f in c["fields"]:
            self._add_row(f)
        self.err.setText("")
        self.del_btn.setEnabled(self.can_edit)

    def _new(self):
        self.current_id = None
        self.list.blockSignals(True)
        self.list.setCurrentRow(-1)
        self.list.blockSignals(False)
        self.title.setText("Yeni kategori")
        self.name.clear()
        self.prefix.clear()
        self._clear_rows()
        self._add_row(None)
        self.err.setText("")
        self.del_btn.setEnabled(False)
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

    def _save(self):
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
