# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""IFS codes waiting for the administrator: approve or reject the selected one."""
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout

from ..services import auth, catalog
from .base import Cell, make_table, selected_key, set_rows
from .widgets import button, label


class IfsDialog(QDialog):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx, self.rows = ctx, []
        self.setWindowTitle("IFS onayı")
        self.resize(980, 560)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(12)
        lay.addWidget(label("IFS onayı", h2=True))
        lay.addWidget(label("Onaylanan kod yalnız yöneticiye ve sipariş listesine görünür.", muted=True, wrap=True))
        self.table = make_table(["Stok kodu", "Ürün", "Marka", "Model", "Kayıtlı IFS", "Yeni IFS", "Giren"], stretch=1,
                                keep=[0, 4, 5])
        self.table.empty_text = "Onay bekleyen IFS kodu yok"
        self.table.itemSelectionChanged.connect(self._sync)
        lay.addWidget(self.table, 1)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        row = QHBoxLayout()
        close = button("Kapat")
        close.clicked.connect(self.accept)
        self.no = button("Reddet", "x")
        self.no.clicked.connect(lambda: self.decide(False))
        self.ok = button("Onayla", "check", variant="primary")
        self.ok.clicked.connect(lambda: self.decide(True))
        row.addWidget(close)
        row.addStretch(1)
        row.addWidget(self.no)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.reload()

    def reload(self):
        with self.ctx.scope() as s:
            self.rows = catalog.pending_ifs(s)
        set_rows(self.table, [[Cell(r["sku"], bold=True), r["name"], r["brand"], r["model"], r["current"] or "—",
                               Cell(r["request"], bold=True), r["by"] or "—"] for r in self.rows], [r["id"] for r in self.rows])
        if self.rows:
            self.table.selectRow(0)
        self._sync()

    def _sync(self):
        on = selected_key(self.table) is not None
        self.ok.setEnabled(on)
        self.no.setEnabled(on)

    def decide(self, approve: bool):
        r = next((r for r in self.rows if r["id"] == selected_key(self.table)), None)
        if r is None:
            return
        self.err.setText("")
        try:
            with self.ctx.scope() as s:
                p = catalog.decide_ifs(s, r["id"], r["request"], approve)
                auth.audit(s, self.ctx.username, "PRODUCT_SAVE", f"{p.sku} IFS kodu {'onaylandı' if approve else 'reddedildi'}")
        except catalog.CatalogError as e:
            self.err.setText(str(e))
        else:
            self.ctx.data_changed.emit()
        self.reload()
