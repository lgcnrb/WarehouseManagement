# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Direct, lot-specific stock correction from the product card."""

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QCheckBox, QComboBox, QDateEdit, QDialog, QFormLayout, QHBoxLayout, QLineEdit, QVBoxLayout

from .. import units
from ..services import stock
from .widgets import button, label, qty_spin


class StockCorrectionDialog(QDialog):
    def __init__(self, ctx, product, parent=None):
        super().__init__(parent)
        self.ctx, self.product = ctx, product
        self.setWindowTitle("Stok düzelt")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.addWidget(label(f"{product['sku']} · {product['name']}", wrap=True))
        form = QFormLayout()
        layout.addLayout(form)
        self.location = QComboBox()
        self.lot = QComboBox()
        self.quantity = qty_spin(product["unit"])
        self.reason = QLineEdit()
        self.reason.setMaxLength(200)
        self.reason.setPlaceholderText("Örn. Fiziksel kontrolde miktar farkı")
        self.diff = label("", wrap=True)
        self.error = label("", wrap=True)
        self.error.setProperty("error", True)
        self.expiry_check = QCheckBox("Son kullanım tarihi gir")
        self.expiry = QDateEdit(QDate.currentDate())
        self.expiry.setCalendarPopup(True)
        self.expiry_check.toggled.connect(self.expiry.setEnabled)
        self.expiry.setEnabled(False)
        form.addRow("Depo / raf", self.location)
        form.addRow("Parti", self.lot)
        form.addRow("Doğru miktar", self.quantity)
        form.addRow("Gerekçe", self.reason)
        form.addRow("", self.expiry_check)
        form.addRow("", self.expiry)
        layout.addWidget(self.diff)
        layout.addWidget(self.error)
        actions = QHBoxLayout()
        actions.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        self.save = button("Düzeltmeyi kaydet", "check", variant="primary")
        self.save.clicked.connect(self._save)
        actions.addWidget(cancel)
        actions.addWidget(self.save)
        layout.addLayout(actions)

        with ctx.scope() as session:
            self.rows = stock.stock_rows(session, product["id"], by_batch=True)
            shelves = stock.allowed_targets(session, product["id"], "ANA")
            main = stock.list_locations(session, "ANA", {"NORMAL", "GIRIS"})
        existing = {row["location"] for row in self.rows if row["qty"] > 0}
        for address in main:
            if address["kind"] == "GIRIS" or shelves is None or address["full"] in shelves or address["full"] in existing:
                self.location.addItem(address["full"], address["full"])
        self.location.addItem("Küçük depo", stock.SMALL_STOCK)
        self.location.setCurrentIndex(next(
            (i for i in range(self.location.count()) if self.location.itemData(i) in existing), 0))
        self.location.currentIndexChanged.connect(self._load_lots)
        self.lot.currentIndexChanged.connect(self._load_quantity)
        self.quantity.valueChanged.connect(self._update_diff)
        self.reason.textChanged.connect(self._update_diff)
        self._load_lots()

    def _load_lots(self):
        self.lot.blockSignals(True)
        self.lot.clear()
        for row in self.rows:
            if row["location"] == self.location.currentData() and row["qty"] > 0:
                self.lot.addItem(f"{stock.batch_label(row['batch'])} · {units.fmt(row['qty'])}",
                                 (row["batch"], row["qty"]))
        self.lot.addItem("Yeni parti", (None, 0))
        self.lot.blockSignals(False)
        self._load_quantity()

    def _load_quantity(self):
        batch, current = self.lot.currentData()
        self.quantity.setMaximum(max(self.quantity.maximum(), current))
        self.quantity.setValue(current)
        show_expiry = batch is None and self.product["has_expiry"] is not False
        self.expiry_check.setChecked(False)
        self.expiry_check.setVisible(show_expiry)
        self.expiry.setVisible(show_expiry)
        self._update_diff()

    def _update_diff(self):
        _, current = self.lot.currentData()
        delta = units.norm(self.quantity.value() - current)
        self.error.clear()
        sign = "+" if delta > 0 else ""
        self.diff.setText(f"Mevcut miktar {units.fmt(current)} · Fark {sign}{units.fmt(delta)}")
        self.save.setEnabled(delta != 0 and bool(self.reason.text().strip()))

    def _save(self):
        batch, current = self.lot.currentData()
        expiry = self.expiry.date().toPyDate() if self.expiry_check.isChecked() else None
        try:
            with self.ctx.scope() as session:
                movement = stock.correct_stock(session, self.product["id"], self.location.currentData(), batch,
                                               self.quantity.value(), current, self.reason.text(), expiry)
        except stock.StockError as error:
            self.error.setText(str(error))
            return
        if movement is not None:
            self.accept()
