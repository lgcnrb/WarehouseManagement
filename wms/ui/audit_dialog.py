# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Possible-error audit window (Settings → Data consistency, start-up notification)."""
from PyQt6.QtWidgets import QDialog, QFileDialog, QHBoxLayout, QVBoxLayout

from ..services import audit
from .base import Cell, make_table, set_rows
from .widgets import button, label

TONE = {"error": "danger", "warning": "warning", "info": "muted"}


class AuditDialog(QDialog):
    def __init__(self, ctx, parent=None, findings: list[dict] | None = None):
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("Olası hata denetimi")
        self.resize(1100, 600)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 20, 20, 16)
        lay.setSpacing(10)
        lay.addWidget(label("Olası hata denetimi", h2=True))
        lay.addWidget(label("Hareket defteri ve anlık stok taranır: girişte stok beklerken rafa yeni kabul (stok çift "
                            "sayılır), mükerrer kayıt, adreslenmemiş giriş stoğu, kapatılmamış alan, aynı partinin iki "
                            "adreste olması, defter ↔ stok farkı. Hiçbir şey değiştirilmez; geri alınmış kayıtlar "
                            "şüphe sayılmaz.", muted=True, wrap=True))
        self.head = label("", wrap=True)
        self.head.setStyleSheet("font-weight:600;")
        lay.addWidget(self.head)
        self.table = make_table(["Önem", "Konu", "Stok kodu", "Ayrıntı", "Ne yapmalı"], stretch=[3, 4], keep=[0])
        lay.addWidget(self.table, 1)
        row = QHBoxLayout()
        again = button("Yeniden denetle", "refresh")
        again.clicked.connect(lambda: self.load())
        xl = button("Excel'e aktar", "download")
        xl.clicked.connect(self.export)
        close = button("Kapat", variant="primary")
        close.clicked.connect(self.accept)
        row.addWidget(again)
        row.addWidget(xl)
        row.addStretch(1)
        row.addWidget(close)
        lay.addLayout(row)
        self.load(findings)

    def load(self, findings: list[dict] | None = None):
        self.findings = findings if findings is not None else audit.audit_database(self.ctx.engine)
        set_rows(self.table, [[Cell(f["severity_text"], tone=TONE[f["severity"]]), f["title"], f["sku"], f["detail"],
                               f["hint"]] for f in self.findings])
        self.table.empty_text = "✓ Sorun bulunmadı"
        self.head.setText(("✓ " if not self.findings else "") + audit.summary(self.findings))

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Excel'e aktar", "denetim.xlsx", "Excel (*.xlsx)")
        if path:
            self.ctx.save_file(lambda: self.table.export_excel(path), "Denetim sonucu Excel'e aktarıldı")
