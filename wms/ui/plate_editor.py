# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Nameplate rows of a machine: property picked from the list + its value (list / number + unit / identifier)."""
import re
from datetime import date

from PyQt6.QtGui import QValidator
from PyQt6.QtWidgets import QDoubleSpinBox, QHBoxLayout, QLineEdit, QVBoxLayout, QWidget

from ..services import nameplate
from .pick_combo import PickCombo
from .widgets import button, label


class _NumSpin(QDoubleSpinBox):
    """Shows the value as on the plate: 7,5 kW / 80 kW (no trailing zeros, decimal comma)."""

    def textFromValue(self, v):              # noqa: N802 (Qt name)
        return nameplate.fmt_number(v, "")

    def valueFromText(self, text):           # noqa: N802
        try:
            return float(text.replace(self.suffix(), "").strip().replace(",", "."))
        except ValueError:
            return 0.0

    def validate(self, text, pos):
        t = text.replace(self.suffix(), "").strip()
        ok = t in ("", "—") or re.fullmatch(r"\d+([.,]\d*)?", t) is not None
        return (QValidator.State.Acceptable if ok else QValidator.State.Invalid, text, pos)


class PlateEditor(QWidget):
    def __init__(self, ctx, plate: dict, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.rows: dict[str, tuple] = {}             # property → (row widget, getter)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.box = QVBoxLayout()
        self.box.setSpacing(6)
        lay.addLayout(self.box)
        bar = QHBoxLayout()
        self.pick = PickCombo(ctx, nameplate.PROP_KIND, none_text="— özellik seçin —")
        self.pick.setToolTip("Etikette yazan özelliği seçin; listede yoksa + ile ekleyin (benzer ad kontrol edilir)")
        bar.addWidget(self.pick, 1)
        add = button("Ekle", "plus")
        add.clicked.connect(self._add_picked)
        bar.addWidget(add)
        lay.addLayout(bar)
        lay.addWidget(label("Değerler listeden seçilir; ölçüler sayı olarak girilir (birim sabit), demirbaş no gibi "
                            "kodlar etiketteki gibi yazılır. Boş satır kaydedilmez.", muted=True, wrap=True))
        lay.addStretch(1)
        for prop, val in (plate or {}).items():
            self.add_row(prop, val)

    def _add_picked(self):
        prop = self.pick.value()
        if prop:
            self.add_row(prop)
            self.pick.set_value("")

    def add_row(self, prop: str, value: str = ""):
        if prop in self.rows:
            return
        u = nameplate.unit_of(prop)
        if u == nameplate.ID:
            w = QLineEdit(value)
            w.setPlaceholderText("Etiketteki gibi")
            get = w.text
        elif u is not None:
            w = _NumSpin()
            year = prop == "Üretim yılı"
            w.setRange(0, 2100 if year else 1_000_000)
            w.setDecimals(0 if year else 2)
            w.setSpecialValueText("—")
            if u:
                w.setSuffix(f" {u}")
            if year:
                w.setToolTip(f"örn. {date.today().year - 3}")
            try:
                w.setValue(float(str(value).split()[0].replace(",", ".")) if value else 0)
            except ValueError:
                w.setValue(0)
            get = (lambda w=w, u=u: nameplate.fmt_number(w.value(), u) if w.value() else "")
        else:
            w = PickCombo(self.ctx, nameplate.kind(prop))
            w.set_value(value)
            get = w.value
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        name = label(prop)
        name.setFixedWidth(150)
        name.setWordWrap(True)
        h.addWidget(name)
        h.addWidget(w, 1)
        rm = button("", "trash", variant="ghost", tip="Satırı kaldır")
        rm.setFixedWidth(36)
        rm.clicked.connect(lambda _=False, p=prop: self.remove_row(p))
        h.addWidget(rm)
        self.box.addWidget(row)
        self.rows[prop] = (row, get)

    def remove_row(self, prop: str):
        row, _ = self.rows.pop(prop, (None, None))
        if row is not None:
            row.deleteLater()

    def value(self) -> dict:
        return {p: v for p, (_, get) in self.rows.items() if (v := get())}
