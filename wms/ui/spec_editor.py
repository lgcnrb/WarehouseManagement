# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Technical properties of a product in one list: the category's properties come by themselves, others are added below
them and removed with the button on their row. Values stay when the category changes. Nothing is typed as free text:
numbers, or values picked from the property's shared list."""
import math
import re
from decimal import Decimal

from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QGridLayout, QLineEdit,
                             QVBoxLayout, QWidget)

from ..services import catalog, picklists, spec_presets
from .pick_combo import PickCombo
from .widgets import button, flow_host, label


def number_edit() -> QLineEdit:
    """Keep pasted input visible so it can be corrected if it is invalid."""
    field = QLineEdit()
    field.setPlaceholderText("sayı")
    field.setMinimumHeight(36)
    return field


def known_properties(cats: list[dict]) -> dict[str, tuple]:
    """Every property that can be added: label → units (empty = value from a list, ("",) = number without a unit)."""
    out: dict[str, tuple] = {}
    seen: dict[str, str] = {}
    for name, units in [(k, u) for fields in spec_presets.PRESETS.values() for k, u in fields.items()] + [
            (f["label"], (f.get("unit", ""),) if f["type"] == "number" else ()) for c in cats for f in c["fields"]]:
        first = seen.setdefault(picklists.key(name), name)
        if first not in out:
            out[first] = tuple(units)
        elif out[first] and units:                             # the same property with other units: all of them
            out[first] = tuple(dict.fromkeys([*out[first], *units]))
    return dict(sorted(out.items(), key=lambda kv: picklists.key(kv[0])))


class SpecEditor(QWidget):
    def __init__(self, ctx, cats: list[dict], parent=None):
        super().__init__(parent)
        self.ctx, self.cats, self.category_id = ctx, cats, None
        self.values: dict = {}                       # key → value, also of rows that are not shown now
        self.extra: dict[str, tuple] = {}            # added properties: name → units
        self.rows: dict[str, tuple] = {}             # key → (input, unit box or None, is number)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.hint = label("", muted=True, wrap=True)
        lay.addWidget(self.hint)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(10)
        self.grid.setVerticalSpacing(8)
        self.grid.setColumnStretch(1, 1)
        lay.addLayout(self.grid)
        self.bar = flow_host(8)
        bar = self.bar.layout()
        self.pick = QComboBox()
        self.pick.setMinimumHeight(36)
        self.pick.setMaxVisibleItems(20)
        self.pick.setEditable(True)
        self.pick.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.pick.setMinimumContentsLength(16)
        self.pick.setProperty("flowFill", True)
        self.pick.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QCompleter
        self.pick.completer().setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.pick.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.add_btn = button("Ürüne ekle", "plus", tip="Seçilen özelliği yalnız bu ürüne ekler")
        self.add_btn.clicked.connect(self._add_selected)
        self.new_btn = button("Kategoriye yeni özellik…", "tag", tip="Bu kategorideki bütün ürünlerde sorulur")
        self.new_btn.clicked.connect(self.new_property)
        bar.addWidget(self.pick)
        bar.addWidget(self.add_btn)
        bar.addWidget(self.new_btn)
        lay.addWidget(self.bar)
        self._draw()

    # ---- state ----
    def fields(self) -> list[dict]:
        return next((c["fields"] for c in self.cats if c["id"] == self.category_id), [])

    def load(self, specs: dict):
        """The saved properties; those outside the category get their own rows."""
        self.values = {k: v for k, v in (specs or {}).items() if v not in (None, "")}
        self.extra, self.rows = {}, {}
        self._draw()

    def set_category(self, category_id: int | None):
        self._remember(validate=True)
        destination = next((c["fields"] for c in self.cats if c["id"] == category_id), [])
        conflicts = catalog.incompatible_spec_fields(self.fields(), destination, self.values)
        if conflicts:
            raise ValueError(f"Kategori değişince şu alanların türü veya birimi değişiyor: {', '.join(conflicts)}. "
                             "Değerleri not edip bu alanları boşaltın.")
        self.category_id = category_id
        self._draw()

    def _remember(self, *, validate=False):
        for k, (w, unit, number) in self.rows.items():
            text = (w.checked_value() if validate and isinstance(w, PickCombo) else w.text()).strip()
            if not text:
                self.values.pop(k, None)
            elif unit is not None and unit.currentText():
                self.values[k] = f"{text} {unit.currentText()}"
            else:
                self.values[k] = text
            if number and text and unit is None:
                self.values[k] = _num(text)

    def value(self) -> dict:
        """{property: value}; ValueError names the property whose value is not a number."""
        self._remember(validate=True)
        out = {}
        shown = {f["key"]: f for f in self.fields()}
        for k, v in self.values.items():
            number = shown[k]["type"] == "number" if k in shown else bool(self.extra.get(k))
            pattern = r"[+-]?\d+([.,]\d+)?" + ("" if k in shown else r"( \S+)?")
            if number and isinstance(v, str) and (not re.fullmatch(pattern, v)
                                                  or not math.isfinite(float(v.split()[0].replace(",", ".")))):
                if k in self.rows:
                    self.rows[k][0].setFocus()
                raise ValueError(f"'{shown[k]['label'] if k in shown else k}' alanı sayı olmalı")
            out[k] = v
        return out

    # ---- drawing ----
    def _draw(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.rows = {}
        fields = self.fields()
        known = {f["key"] for f in fields}
        all_props = known_properties(self.cats)
        for k in self.values:                                  # values outside the category: shown, never lost
            if k not in known and k not in self.extra:
                f = next((f for c in self.cats for f in c["fields"] if f["key"] == k), None)
                self.extra[k] = all_props.get(k, ()) if f is None else (("",) if f["type"] == "number" else ())
        for name in list(self.extra):                          # an added property that the category has as well
            f = next((f for f in fields if picklists.key(f["label"]) == picklists.key(name) and f["key"] != name), None)
            if f is None:
                continue
            v = self.values.get(name)
            m = re.fullmatch(r"([+-]?\d+(?:[.,]\d+)?) ?(\S*)", str(v)) if v is not None and f["type"] == "number" else None
            if v is None or (f["key"] not in self.values and (f["type"] != "number" or (m and m.group(2) == f.get("unit", "")))):
                self.values.pop(name, None)
                del self.extra[name]
                if v is not None:
                    self.values[f["key"]] = _num(m.group(1)) if m else v
        row = 0
        for f in fields:
            number = f["type"] == "number"
            self._row(row, f["key"], f["label"] + (f"  ({f['unit']})" if f.get("unit") else ""), number, None, False)
            row += 1
        for name, units in self.extra.items():
            if name not in known:
                title = next((f["label"] + (f"  ({f['unit']})" if f.get("unit") else "") for c in self.cats
                              for f in c["fields"] if f["key"] == name), name)
                self._row(row, name, title, bool(units), [u for u in units if u] or None, True)
                row += 1
        self.hint.setText("Önce kategori seçin; özellikleri burada çıkar." if self.category_id is None and not row else
                          "Bu kategoride özellik yok. Aşağıdan ekleyebilirsiniz." if not row else
                          "Bilmediklerinizi boş bırakın.")
        taken = {picklists.key(f["label"]) for f in fields} | {picklists.key(x) for x in self.extra}
        self.pick.clear()
        self.pick.addItem("Başka özellik seçin…", "")
        for name in all_props:
            if picklists.key(name) not in taken:
                self.pick.addItem(name, name)
        self.new_btn.setEnabled(self.category_id is not None)
        self.bar.setVisible(self.category_id is not None or row > 0)

    def _row(self, row: int, key: str, title: str, number: bool, units: list[str] | None, removable: bool):
        value, unit_text = self.values.get(key, ""), ""
        text = format(Decimal(str(value)), "f").replace(".", ",") if isinstance(value, (int, float)) else str(value)
        unit = None
        if units:
            m = re.match(r"^([+-]?\d+(?:[.,]\d+)?)\s*(\S*)$", text)
            if m:
                text, unit_text = m.group(1), m.group(2)
            elif text:                                         # an old value that is not "number unit": kept as it is
                number, units = False, None
        if number:
            w = number_edit()
        else:
            w = PickCombo(self.ctx, picklists.spec_kind(key), strict=True)
        w.setText(text)
        if units:
            unit = QComboBox()
            unit.addItems(units if not unit_text or unit_text in units else [*units, unit_text])
            unit.setCurrentText(unit_text or units[0])
            unit.setMinimumHeight(36)
        self.grid.addWidget(label(title, wrap=True), row, 0)
        self.grid.addWidget(w, row, 1, 1, 1 if unit else 2)
        if unit:
            self.grid.addWidget(unit, row, 2)
        if removable:
            b = button("", "trash", variant="ghost", tip="Bu özelliği üründen kaldır")
            b.setFixedWidth(40)
            b.clicked.connect(lambda _=False, k=key: self.remove_property(k))
            self.grid.addWidget(b, row, 3)
        self.rows[key] = (w, unit, number)

    # ---- adding and removing ----
    def _add_selected(self):
        index = self.pick.findText(self.pick.currentText())
        self.add_property(self.pick.itemData(index) if index >= 0 else "")

    def add_property(self, name: str):
        if not name:
            return self.ctx.fail("Önce listeden bir özellik seçin")
        try:
            self._remember(validate=True)
        except ValueError as error:
            return self.ctx.fail(str(error))
        self.extra[name] = known_properties(self.cats)[name]
        self._draw()
        w = self.rows[name][0]
        (w.box if isinstance(w, PickCombo) else w).setFocus()

    def remove_property(self, key: str):
        self._remember()
        self.values.pop(key, None)
        self.extra.pop(key, None)
        self._draw()

    def new_property(self):
        """A new property of the category: asked for every product of the category from now on."""
        dlg = QDialog(self)
        dlg.setWindowTitle("Kategoriye yeni özellik")
        dlg.setMinimumWidth(420)
        form = QFormLayout(dlg)
        name, unit = QLineEdit(), QLineEdit()
        name.setPlaceholderText("ör. İç çap")
        name.setMaxLength(40)
        is_number = QCheckBox("Sayı (birimiyle)")
        unit.setPlaceholderText("ör. mm")
        unit.setMaxLength(12)
        unit.setEnabled(False)
        is_number.toggled.connect(unit.setEnabled)
        err = label("", wrap=True)
        err.setProperty("error", True)
        ok = button("Ekle", "check", variant="primary")
        form.addRow("Özellik", name)
        form.addRow("", is_number)
        form.addRow("Birim", unit)
        form.addRow(err)
        form.addRow(ok)

        def apply():
            try:
                self.add_to_category(name.text(), is_number.isChecked(), unit.text())
            except (catalog.CatalogError, picklists.PickListError) as e:
                err.setText(str(e))
                return
            dlg.accept()
        ok.clicked.connect(apply)
        dlg.exec()

    def add_to_category(self, name: str, number: bool, unit: str = ""):
        with self.ctx.scope() as s:
            fields = catalog.add_category_field(s, self.category_id, name, number, unit)
        self._remember()
        next(c for c in self.cats if c["id"] == self.category_id)["fields"] = fields
        self._draw()


def _num(text: str):
    if not re.fullmatch(r"[+-]?\d+(?:[.,]\d+)?", text):
        return text
    value = float(text.replace(",", "."))
    if not math.isfinite(value):
        return text
    return int(value) if value.is_integer() else value
