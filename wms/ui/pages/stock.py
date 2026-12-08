# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Stock view by location."""
from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QWidget

from ...services import importer, stock
from ...units import fmt
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ..widgets import Card, MultiFilterButton, Segmented, button, flow_host, label, search_edit


class StockPage(Page):
    title = "Stok"
    subtitle = "Hangi üründen hangi adreste kaç adet var"

    def __init__(self, ctx):
        super().__init__(ctx)
        b = button("Excel'e aktar", "download", tip="Arama ve süzgeçlere uyan tüm stok satırlarını aktarır")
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
        line = flow_host(10)
        line.layout().addWidget(self.wh)
        line.layout().addWidget(rest)
        self.body.addWidget(line)

        fbar = flow_host(8)
        self.f_cat = MultiFilterButton("Kategori")
        self.f_cat.changed.connect(self.refresh)
        self.f_brand = MultiFilterButton("Marka")
        self.f_brand.changed.connect(self.refresh)
        self.f_kind = MultiFilterButton("Tür")
        self.f_kind.set_options([
            ("Raf", "NORMAL"),
            ("Giriş alanı", "GIRIS"),
            ("Ekipman alanı", "ALAN"),
            ("Yolda", "TRANSIT"),
            ("Karantina", "KARANTINA"),
        ])
        self.f_kind.changed.connect(self.refresh)
        fbar.layout().addWidget(self.f_cat)
        fbar.layout().addWidget(self.f_brand)
        fbar.layout().addWidget(self.f_kind)
        self.body.addWidget(fbar)

        card = Card()
        self.table = make_table(["Adres", "Tür", "Stok kodu", "Ürün", "Miktar", "Birim", "Parti", "Marka",
                                 "Üretici kodu", "Kategori"], stretch=[3], keep=[0, 2, 4, 5, 6])   # location / code / qty / lot stay visible
        self.table.empty_text = "Bu süzgeçlere uyan stok yok. Aramayı temizleyin veya başka bir depo seçin."
        info = button("Ürün bilgisi", "info")
        info.setEnabled(False)
        info.clicked.connect(lambda: self._show_product(selected_key(self.table)))
        self.actions.addWidget(info)
        self.table.itemSelectionChanged.connect(lambda: info.setEnabled(selected_key(self.table) is not None))
        self.table.doubleClicked.connect(lambda index: self._show_product(key_at(self.table, index.row())))
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)
        self._shown_rows: list[dict] = []

    LIMIT = 1500    # maximum number of rows on screen; use search / warehouse filter for more

    def _reset_filters(self):
        self.wh.set_current("", emit=False)
        self.f_cat.clear()
        self.f_brand.clear()
        self.f_kind.clear()
        self.search.clear()
        self.search.apply_search()

    def refresh(self, *_):
        super().refresh()
        sel_cats = self.f_cat.selected()
        sel_brands = self.f_brand.selected()
        sel_kinds = self.f_kind.selected()
        has_multi = bool(sel_cats or sel_brands or sel_kinds)
        with self.ctx.scope() as s:
            all_rows, total_n, _ = stock.search_stock(s, self.search.text(), self.wh.current,
                                                      None if has_multi else self.LIMIT)
        cats = sorted({(r["category"] or "").strip() for r in all_rows if (r["category"] or "").strip()})
        cat_opts = [(c, c) for c in cats]
        if any(not (r["category"] or "").strip() for r in all_rows):
            cat_opts.append(("Kategorisiz", ""))
        self.f_cat.set_options(cat_opts)
        brands = sorted({(r["brand"] or "").strip() for r in all_rows if (r["brand"] or "").strip()})
        brand_opts = [(b, b) for b in brands]
        if any(not (r["brand"] or "").strip() for r in all_rows):
            brand_opts.append(("Markasız", ""))
        self.f_brand.set_options(brand_opts)

        if has_multi:
            filtered = [r for r in all_rows
                        if (not sel_cats or (r["category"] or "").strip() in sel_cats)
                        and (not sel_brands or (r["brand"] or "").strip() in sel_brands)
                        and (not sel_kinds or r["kind"] in sel_kinds)]
            n = len(filtered)
            rows = filtered[:self.LIMIT]
        else:
            n, rows = total_n, all_rows
        self._shown_rows = filtered if has_multi else rows

        kinds = {"NORMAL": ("Raf", "primary"), "GIRIS": ("Giriş alanı", "warning"), "TRANSIT": ("Yolda", "warning"),
                 "KARANTINA": ("Karantina", "danger"), "ALAN": ("Ekipman alanı", "success")}
        set_rows(self.table, [[Cell(r["location"], bold=True), Cell(*kinds[r["kind"]]), Cell(r["sku"], bold=True),
                               r["name"], r["qty"], r["unit"], r["batch"] or Cell("partisiz", "muted"), r["brand"],
                               "" if r["code"] == r["sku"] else r["code"], r["category"] or "—"] for r in rows],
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
            has_multi = bool(self.f_cat.selected() or self.f_brand.selected() or self.f_kind.selected())
            picked = list(self._shown_rows) if has_multi else None

            def write():
                with self.ctx.scope() as s:
                    importer.export_stock(s, path, text=text, warehouse=warehouse, balances=picked)
            self.ctx.save_file(write, "Stok listesi kaydedildi")


class PartQuantitiesPage(Page):
    title = "Parça stokları"
    subtitle = "Ana ve küçük depodaki kullanılabilir miktar, her parça için tek satır"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.search = search_edit("Stok kodu, parça adı, marka veya üretici kodu ara…")
        self.search.changed.connect(self.refresh)
        self.body.addWidget(self.search)
        card = Card()
        self.table = make_table(["Stok kodu", "Ürün", "Miktar", "Birim"], stretch=[1], keep=[0, 2, 3])
        self.table.empty_text = "Aramaya uyan parça yok."
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            parts = stock.part_quantities(s, self.search.text())
        set_rows(self.table, [[Cell(p["sku"], bold=True), p["name"], p["qty"], p["unit"]] for p in parts],
                 [p["id"] for p in parts])
