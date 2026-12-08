# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Dedicated 'Alana ver' (Issue to area / Consume / Return from area) page.

Separates floor usage from warehouse receiving/putaway/transfer and puts a wide, searchable,
multi-filter (Category + Brand) product finder on the left so operators find parts in one glance.
"""
from PyQt6.QtWidgets import QSizePolicy

from ...i18n import t
from ...services.reports import tr_lower
from ...units import fmt
from ..base import KEY_ROLE, Cell, make_table, set_rows
from ..widgets import MultiFilterButton, button, flow_host
from .operations import OperationsPage
from .operations_defs import OP_ALIAS

AREA_STEPS = [("area_out", "1 · Alana ver"), ("issue", "2 · Kullanıldı"), ("area_close", "3 · Kullanılmayanı geri getir")]


class AreaOpsPage(OperationsPage):
    title = "Alana ver"
    subtitle = "Küçük depodan makine / ekipman alanına parça verin, kullanılanı düşün veya artanı geri getirin"
    finder_first = True

    def __init__(self, ctx):
        super().__init__(ctx)

        # Replace the 4-group warehouse bar with a clean 3-step floor-usage bar
        self.grp_seg.hide()
        for k, seg in self.op_segs.items():
            seg.setVisible(k == "area")
        self.step_seg = self.op_segs["area"]
        for key, text in AREA_STEPS:
            self.step_seg.set_text(key, t(text))
            self.step_seg.buttons[key].setProperty("group", True)

        # Narrow-window safety: allow both columns to share narrow screens smoothly without horizontal clipping
        for w in (self.wcard, self.card, self.pcard, self.label_panel):
            w.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.f_product.setMinimumWidth(110)

        # Upgrade the product finder with multi-select Category + Brand filters and a clean 4-column stock table
        self.wcard.body.removeWidget(self.wsearch)
        fbar = flow_host(8)
        self.wsearch.setPlaceholderText(t("Ürün, stok kodu, marka veya model ara…"))
        self.wsearch.setMinimumWidth(120)
        self.wsearch.setProperty("flowFill", True)
        self.f_cat = MultiFilterButton("Kategori")
        self.f_cat.changed.connect(self._filter_side)
        self.f_brand = MultiFilterButton("Marka")
        self.f_brand.changed.connect(self._filter_side)
        self.f_clear = button("Temizle", "x", variant="ghost", tip="Süzgeçleri temizle")
        self.f_clear.clicked.connect(self._reset_finder_filters)
        self.f_clear.hide()
        fbar.layout().addWidget(self.wsearch)
        fbar.layout().addWidget(self.f_cat)
        fbar.layout().addWidget(self.f_brand)
        fbar.layout().addWidget(self.f_clear)
        self.wcard.body.insertWidget(0, fbar)

        old_stable = self.stable
        self.stable = make_table(["Stok kodu", "Ürün", "Marka", "Küçük"], stretch=[1],
                                 min_height=420, keep=[0], widths={0: 110, 2: 76, 3: 56})
        self.stable.cellClicked.connect(self._pick_stock)
        self.wcard.body.replaceWidget(old_stable, self.stable)
        old_stable.hide()
        old_stable.setParent(None)
        old_stable.deleteLater()
        self.wtable.setMinimumHeight(420)
        self._finder_table = self.stable
        self._finder_products = {}
        self.step_seg.set_current("area_out", emit=False)
        self.set_op("area_out")

    def _reset_finder_filters(self):
        self.f_cat.clear()
        self.f_brand.clear()
        self.wsearch.clear()
        self._filter_side()

    def _set_badges(self, counts: dict[str, int]):
        base = dict(AREA_STEPS)
        for key, label_text in base.items():
            n = counts.get(key, 0)
            tr = t(label_text)
            self.step_seg.set_text(key, f"{tr} ({n})" if n else tr)

    def _show_ops(self, g):
        self.grp_seg.hide()
        for k, seg in self.op_segs.items():
            seg.setVisible(k == "area")

    def open_with(self, op: str | None = None, **kw):
        op = OP_ALIAS.get(op, op) if op else "area_out"
        if op not in ("area_out", "issue", "area_close"):
            op = "area_out"
        self.step_seg.set_current(op, emit=False)
        super().open_with(op=op, **kw)

    def _fill_waiting(self):
        spec = self.WAIT_KIND.get(self.op)
        self.wcard.setVisible(bool(spec))
        if not spec:
            return
        kind, title, empty = spec
        prods = {p["id"]: p for p in self.products}
        self.rtabs.setVisible(False)
        self.rtable.setVisible(False)
        self.b_all_lots.setVisible(False)
        self._finder_products = prods
        self._finder_table = self.stable if kind == "DEPO" else self.wtable

        if kind == "DEPO":
            srows, skeys, seen = [], [], []
            for pid, w in sorted(self._wh_qty.items(), key=lambda x: prods.get(x[0], {}).get("sku", "")):
                p = prods.get(pid)
                if not p or not w.get("KUCUK", 0) > 0:
                    continue
                cat = (p.get("category") or "").strip()
                brand = (p.get("brand") or "").strip()
                seen.append((cat, brand))
                srows.append([Cell(p["sku"], bold=True), p["name"] or p["code"], brand or "—",
                              Cell(fmt(w.get("KUCUK", 0)), num=w.get("KUCUK", 0), tone="primary")])
                skeys.append(pid)
            self._sync_finder_options(seen)
            self.wtable.setVisible(False)
            self.stable.setVisible(True)
            self.wcard.title.setText(f"{title} · {len(srows)}" if srows else title)
            self.wcard.sub.setText(t("Ürünü seçin veya kategori ve markaya göre süzün."))
            self.wcard.sub.setVisible(bool(srows))
            self.stable.empty_text = empty
            set_rows(self.stable, srows, skeys)
            self._filter_side()
            return

        self.stable.setVisible(False)
        self.wtable.setVisible(True)
        self.wtable.setColumnHidden(3, True)
        self.wtable.setColumnHidden(5, True)
        self.wtable.setColumnHidden(2, False)
        rows, keys, seen = [], [], []
        for w in sorted((w for w in self._waiting if w["kind"] == kind),
                        key=lambda w: (prods.get(w["pid"], {}).get("sku", ""), w.get("batch") or "")):
            p = prods.get(w["pid"])
            if not p:
                continue
            cat = (p.get("category") or "").strip()
            brand = (p.get("brand") or "").strip()
            seen.append((cat, brand))
            rows.append([Cell(p["sku"], bold=True), p["name"] or p["code"], w["loc"], "—",
                         f"{fmt(w['qty'])} {p['unit']}", "—"])
            keys.append((w["pid"], w["loc"], w.get("batch")))
        self._sync_finder_options(seen)
        self.wcard.title.setText(f"{title} · {len(rows)}" if rows else title)
        self.wcard.sub.setText(t("Ürünü seçin. Ekipman alanı forma aktarılır."))
        self.wcard.sub.setVisible(bool(rows))
        self.wtable.empty_text = empty
        set_rows(self.wtable, rows, keys)
        self._filter_side()

    def _sync_finder_options(self, seen: list[tuple[str, str]]):
        cats = sorted({c for c, _ in seen if c})
        cat_opts = [(c, c) for c in cats] + ([("Kategorisiz", "")] if any(not c for c, _ in seen) else [])
        self.f_cat.set_options(cat_opts)
        brands = sorted({b for _, b in seen if b})
        brand_opts = [(b, b) for b in brands] + ([("Markasız", "")] if any(not b for _, b in seen) else [])
        self.f_brand.set_options(brand_opts)

    def _filter_side(self, *_):
        q = tr_lower(self.wsearch.text().strip())
        sel_cats = self.f_cat.selected()
        sel_brands = self.f_brand.selected()
        self.f_clear.setVisible(bool(q or sel_cats or sel_brands))
        table = self._finder_table
        for r in range(table.rowCount()):
            it = table.item(r, 0)
            key = it.data(KEY_ROLE) if it is not None else None
            product = self._finder_products.get(key[0] if isinstance(key, tuple) else key, {})
            cat, brand = ((product.get(field) or "").strip() for field in ("category", "brand"))
            hide = (bool(sel_cats) and cat not in sel_cats) or (bool(sel_brands) and brand not in sel_brands)
            if not hide and q:
                hay = tr_lower(" ".join(product.get(field) or "" for field in ("sku", "name", "brand", "model", "code")))
                hide = q not in hay
            table.setRowHidden(r, hide)
        # Keep the active product highlighted in the table if visible
        pid = self.f_product.currentData()
        if pid is not None:
            for r in range(table.rowCount()):
                if table.isRowHidden(r):
                    continue
                it = table.item(r, 0)
                k = it.data(KEY_ROLE) if it is not None else None
                row_pid = k[0] if isinstance(k, tuple) else k
                if row_pid == pid:
                    table.selectRow(r)
                    return
            table.clearSelection()
