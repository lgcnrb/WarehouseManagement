# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""IFS codes waiting for the administrator: approve or reject the selected ones."""
from PyQt6.QtWidgets import QAbstractItemView, QDialog, QHBoxLayout, QMessageBox, QVBoxLayout

from ..services import auth, catalog
from .base import Cell, key_at, make_table, set_rows
from .widgets import Card, button, dialog_header, divider, label


class IfsDialog(QDialog):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx, self.rows = ctx, []
        self.setWindowTitle("IFS onayı")
        self.resize(980, 580)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        every = button("Tümünü seç", "check")
        lay.addWidget(dialog_header("IFS onayı",
                                    "Kodları karşılaştırıp onaylayın. Onaylanan kod sipariş listesine girer. Birden çok satır seçebilirsiniz.",
                                    "shield", action=every))
        card = Card()
        self.table = make_table(["Stok kodu", "Ürün", "Marka", "Model", "Kayıtlı IFS", "Yeni IFS", "Giren"], stretch=1,
                                keep=[0, 4, 5])
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.empty_text = "Onay bekleyen IFS kodu yok"
        self.table.itemSelectionChanged.connect(self._sync)
        every.clicked.connect(self.table.selectAll)
        card.body.addWidget(self.table, 1)
        lay.addWidget(card, 1)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        lay.addWidget(divider())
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

    def _chosen(self) -> list[dict]:
        keys = {key_at(self.table, x.row()) for x in self.table.selectionModel().selectedRows()}
        return [r for r in self.rows if r["id"] in keys]

    def _sync(self):
        n = len(self._chosen())
        self.ok.setEnabled(n > 0)
        self.no.setEnabled(n > 0)
        self.ok.setText(f"Onayla ({n})" if n > 1 else "Onayla")
        self.no.setText(f"Reddet ({n})" if n > 1 else "Reddet")

    def decide(self, approve: bool):
        rows = self._chosen()
        if not rows:
            return
        if len(rows) > 1 and QMessageBox.question(
                self, "IFS onayı", f"{len(rows)} IFS kodu onaylansın mı?" if approve else
                f"{len(rows)} IFS kodu reddedilsin mi? Reddedilen kodlar silinir.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        with self.ctx.scope() as s:
            done, problems = catalog.decide_ifs_many(s, [(r["id"], r["request"]) for r in rows], approve)
            for sku in done:
                auth.audit(s, self.ctx.username, "PRODUCT_SAVE", f"{sku} IFS kodu {'onaylandı' if approve else 'reddedildi'}")
        if done:
            self.ctx.data_changed.emit()
        self.reload()
        self.err.setText("\n".join(problems[:5]) + (f"\n… (+{len(problems) - 5})" if len(problems) > 5 else ""))
