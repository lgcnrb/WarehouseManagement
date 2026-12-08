# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""One shelf: change its code, the products assigned to it, or delete it."""
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLineEdit, QMessageBox, QVBoxLayout

from ..services import auth, stock
from .base import Cell, make_table, selected_key, set_rows
from .widgets import Card, button, dialog_header, divider, label


class LocationDialog(QDialog):
    def __init__(self, ctx, full: str, parent=None):
        super().__init__(parent)
        self.ctx, self.full, self.use = ctx, full, {}
        self.setWindowTitle("Adresi düzenle")
        self.resize(780, 600)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        hdr = dialog_header(full, "Raf kodunu değiştirin veya bu rafa tanımlı ürünleri yönetin", "pin")
        self.title = hdr.title
        lay.addWidget(hdr)
        code_card = Card("Raf kodu", "Stok, ürün tanımları ve geçmiş bu rafta kalır; etiketi yeniden basın", icon_name="edit")
        row = QHBoxLayout()
        self.code = QLineEdit(full.split(":", 1)[1])
        self.code.setMaxLength(30)
        self.code.setMinimumHeight(36)
        self.code.returnPressed.connect(self.rename)
        row.addWidget(self.code, 1)
        save = button("Kodu değiştir", "check", tip="Stok, ürün tanımları ve geçmiş bu rafta kalır; etiketi yeniden basın")
        save.setAutoDefault(False)
        save.clicked.connect(self.rename)
        row.addWidget(save)
        code_card.body.addLayout(row)
        lay.addWidget(code_card)

        prod_card = Card("Bu rafa tanımlı ürünler", icon_name="box")
        self.add = button("Ürün ekle…", "plus")
        self.add.clicked.connect(self.add_product)
        self.drop = button("Seçileni kaldır", "x", tip="Stoğu bu rafta olan ürün kaldırılamaz")
        self.drop.clicked.connect(self.drop_product)
        prod_card.actions.addWidget(self.add)
        prod_card.actions.addWidget(self.drop)
        self.table = make_table(["Stok kodu", "Ürün", "Raftaki miktar"], stretch=1, keep=[0])
        self.table.empty_text = "Bu rafa tanımlı ürün yok"
        self.table.itemSelectionChanged.connect(self._sync)
        prod_card.body.addWidget(self.table, 1)
        lay.addWidget(prod_card, 1)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        lay.addWidget(divider())
        row = QHBoxLayout()
        delete = button("Adresi sil", "trash", variant="danger")
        delete.setAutoDefault(False)
        delete.clicked.connect(self.delete)
        close = button("Kapat", variant="primary")
        close.clicked.connect(self.accept)
        row.addWidget(delete)
        row.addStretch(1)
        row.addWidget(close)
        lay.addLayout(row)
        self.reload()

    def reload(self):
        with self.ctx.scope() as s:
            self.use = stock.location_usage(s, self.full)
        self.title.setText(self.full)
        from ..units import fmt
        set_rows(self.table, [[Cell(p["sku"], bold=True), p["name"], f"{fmt(p['qty'])} {p['unit']}" if p["qty"] else "—"]
                              for p in self.use["products"]], [p["id"] for p in self.use["products"]])
        self._sync()

    def _sync(self):
        p = next((p for p in self.use.get("products", []) if p["id"] == selected_key(self.table)), None)
        self.drop.setEnabled(p is not None and not p["qty"])

    def _run(self, fn, action: str, detail) -> bool:
        self.err.setText("")
        try:
            with self.ctx.scope() as s:
                out = fn(s)
                auth.audit(s, self.ctx.username, action, detail(out))
        except stock.StockError as e:
            self.err.setText(str(e))
            return False
        self._out = out
        self.ctx.data_changed.emit()
        return True

    def rename(self):
        old = self.full
        if self.code.text().strip().upper() == old.split(":", 1)[1]:
            return
        if self._run(lambda s: stock.rename_location(s, old, self.code.text(), user=self.ctx.username), "LOCATION_SAVE",
                     lambda new: f"{old} → {new}"):
            self.full = self._out
            self.code.setText(self.full.split(":", 1)[1])
            self.ctx.ok(f"Adres değişti: {self.full}. Raf etiketini yeniden basın")
            self.reload()

    def add_product(self):
        from .product_parts import choose_product
        pid = choose_product(self.ctx, self, title="Rafa eklenecek ürünü seçin", ok_text="Rafa ekle")
        if pid is not None:
            self._assign(pid, True)

    def drop_product(self):
        pid = selected_key(self.table)
        if pid is not None:
            self._assign(pid, False)

    def _assign(self, pid: int, on: bool):
        if self._run(lambda s: stock.assign_product(s, self.full, pid, on, user=self.ctx.username), "PRODUCT_SAVE",
                     lambda _o: f"#{pid} tanımlı adres {'+' if on else '-'} {self.full}"):
            self.reload()

    def delete(self):
        if QMessageBox.question(self, "Adresi sil", f"{self.full} adresi silinsin mi?") != QMessageBox.StandardButton.Yes:
            return
        full = self.full
        if self._run(lambda s: stock.delete_location(s, full, user=self.ctx.username), "LOCATION_SAVE",
                     lambda d: f"{full} {'silindi' if d == 'deleted' else 'kullanımdan kaldırıldı'}"):
            self.ctx.ok(f"Adres silindi: {full}" if self._out == "deleted" else f"Adres kullanımdan kaldırıldı: {full}")
            self.accept()
