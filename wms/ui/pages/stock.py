# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Stock view by location."""
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QWidget

from ...services import importer, stock
from ...units import fmt
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ..widgets import Card, Segmented, button, flow_host, label, search_edit


class StockPage(Page):
    title = "Stok"
    subtitle = "Hangi üründen hangi adreste kaç adet var"

    def __init__(self, ctx):
        super().__init__(ctx)
        b = button("Excel'e aktar", "download", tip="Arama ve depo süzgecine uyan tüm stok satırlarını aktarır")
        b.clicked.connect(self.export)
        self.actions.addWidget(b)
        rest = QWidget()                             # search, total and reset stay together, below the buttons if needed
        rest.setProperty("flowFill", True)
        bar = QHBoxLayout(rest)
        self.wh = Segmented([("", "Tümü"), ("ANA", "Ana depo"), ("KUCUK", "Küçük depo"),
                             ("EKIPMAN", "Ekipman alanı")], "")
        self.wh.changed.connect(self.refresh)
        self.search = search_edit("Stok kodu, parti, ürün veya adres ara…")
        self.search.changed.connect(self.refresh)
        self.search.setMinimumWidth(170)
        self.total = label("", muted=True)
        bar.setContentsMargins(0, 0, 0, 0)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.total)
        reset = button("Süzgeçleri temizle", "x", variant="ghost")
        reset.clicked.connect(self._reset_filters)
        bar.addWidget(reset)
        line = flow_host(12)
        line.layout().addWidget(self.wh)
        line.layout().addWidget(rest)
        self.body.addWidget(line)
        card = Card()
        self.table = make_table(["Adres", "Tür", "Stok kodu", "Parti", "Marka", "Üretici kodu", "Ürün", "Kategori",
                                 "Miktar", "Birim"], stretch=[6], keep=[0, 2, 3, 8])   # location / code / lot are not cut off
        self.table.empty_text = "Bu süzgeçlere uyan stok yok. Aramayı temizleyin veya başka bir depo seçin."
        info = button("Ürün bilgisi", "info")
        info.setEnabled(False)
        info.clicked.connect(lambda: self._show_product(selected_key(self.table)))
        self.actions.addWidget(info)
        self.table.itemSelectionChanged.connect(lambda: info.setEnabled(selected_key(self.table) is not None))
        self.table.doubleClicked.connect(lambda index: self._show_product(key_at(self.table, index.row())))
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)

    LIMIT = 1500    # maximum number of rows on screen; use search / warehouse filter for more

    def _reset_filters(self):
        self.wh.set_current("", emit=False)
        self.search.clear()
        self.search.apply_search()

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            rows, n, _ = stock.search_stock(s, self.search.text(), self.wh.current, self.LIMIT)
        kinds = {"NORMAL": ("Raf", "primary"), "GIRIS": ("Giriş alanı", "warning"), "TRANSIT": ("Yolda", "warning"),
                 "KARANTINA": ("Karantina", "danger"), "ALAN": ("Ekipman alanı", "success")}
        set_rows(self.table, [[Cell(r["location"], bold=True), Cell(*kinds[r["kind"]]), Cell(r["sku"], bold=True),
                               r["batch"] or Cell("partisiz", "muted"), r["brand"], "" if r["code"] == r["sku"] else r["code"], r["name"],
                               r["category"] or "—", r["qty"], r["unit"]] for r in rows],
                 [(r["product_id"], r["location"], r["batch"]) for r in rows], preserve_selection=True)
        shown = f"{fmt(len(rows))} / {fmt(n)} kayıt gösteriliyor" if n > len(rows) else f"{fmt(n)} kayıt"
        detail = []
        if n == len(rows):
            by_unit = {}
            for row in rows:
                unit = row["unit"]
                by_unit[unit] = by_unit.get(unit, 0) + row["qty"]
            detail = [f"{fmt(qty)} {unit}" for unit, qty in sorted(by_unit.items())]
        if detail:
            shown += " · " + " / ".join(detail[:3]) + (" …" if len(detail) > 3 else "")
        self.total.setToolTip("\n".join(detail))
        self.total.setText(shown)

    def _show_product(self, key):
        if key is not None:
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, key[0], self).exec()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Kaydet", "stok.xlsx", "Excel (*.xlsx)")
        if path:
            text, warehouse = self.search.text(), self.wh.current
            def write():
                with self.ctx.scope() as s:
                    importer.export_stock(s, path, text=text, warehouse=warehouse)
            self.ctx.save_file(write, "Stok listesi kaydedildi")
