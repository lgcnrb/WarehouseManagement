# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Critical stock rules: min / max per product and warehouse."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush
from PyQt6.QtWidgets import QAbstractItemView, QStyledItemDelegate, QTableWidgetItem
from sqlalchemy import select

from ...i18n import t as tr
from ...models import Warehouse
from ...services import catalog, stock
from ...units import fmt
from ..base import Page, make_table
from ..theme import T, qcolor
from ..widgets import (Card, MultiFilterButton, Segmented, button, dialog_header, divider, flow_host, label, no_wheel,
                       qty_spin, search_edit)

VALUE = Qt.ItemDataRole.UserRole                         # the number behind a min / max cell (0 = not set)


def _text(v: float | None) -> str:
    return fmt(v) if v is not None else "—"


class _QtyDelegate(QStyledItemDelegate):
    """A quantity box only while a cell is being edited (in the row's unit); the table itself holds plain cells — fast
    with thousands of products."""

    def __init__(self, page):
        super().__init__(page.table)
        self.page = page

    def createEditor(self, parent, option, index):
        sp = qty_spin(self.page.units[index.row()])
        sp.setParent(parent)
        sp.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return sp

    def setEditorData(self, editor, index):
        editor.setValue(float(index.data(VALUE) or 0))
        editor.selectAll()

    def setModelData(self, editor, model, index):
        v = editor.value()
        model.setData(index, v, VALUE)
        model.setData(index, _text(v), Qt.ItemDataRole.DisplayRole)
        self.page.mark_changed()


class RulesPage(Page):
    title = "Kritik stok kuralları"
    subtitle = "Min = kritik seviye, max = hedef seviye. Her iki değer 0 ise bu depoda stok hedefi izlenmez."

    def external_change(self):
        """Data changed elsewhere: not refreshed under the user's unsaved edits; refreshed when shown again."""
        self._dirty = True

    def __init__(self, ctx):
        super().__init__(ctx)
        self.can_edit = ctx.can("rules")
        self.revert_btn = button("Geri al", "undo", tip="Kaydedilmemiş değişiklikleri iptal et")
        self.revert_btn.clicked.connect(self.refresh)
        self.revert_btn.setEnabled(False)
        self.save_btn = button("Değişiklikleri kaydet", "check", variant="primary")
        self.save_btn.clicked.connect(self.save)
        self.save_btn.setEnabled(self.can_edit)
        sug = button("Kullanıma göre öner…", "trend", tip="Son 6 ayın kullanımından ana depo min / max önerisi")
        sug.clicked.connect(self.suggest)
        sug.setEnabled(self.can_edit)
        self.actions.addWidget(sug)
        self.actions.addWidget(self.revert_btn)
        self.actions.addWidget(self.save_btn)

        bar = flow_host(8)
        self.search = search_edit("Stok kodu, ürün veya marka ara…")
        self.search.setProperty("flowFill", True)
        self.search.setMinimumWidth(220)
        self.search.changed.connect(self.refresh)
        self.cat_f = MultiFilterButton("Kategori", compact=True)
        self.cat_f.setMinimumHeight(38)
        self.cat_f.changed.connect(self.refresh)
        self.state_f = Segmented([("all", "Tümü"), ("set", "Kurallı"), ("none", "Kuralsız")], "all")
        self.state_f.changed.connect(self.refresh)
        reset = button("Temizle", "x", tip="Tüm süzgeçleri temizle")
        reset.clicked.connect(self._reset_filters)
        for w in (self.search, self.cat_f, self.state_f, reset):
            bar.layout().addWidget(w)
        self.body.addWidget(bar)

        card = Card("Stok kuralı listesi",
                    "Hücreye çift tıklayarak veya sayı yazarak düzenleyin; ürün adına çift tıklayınca kart açılır",
                    icon_name="shield")
        self.count = label("", muted=True)
        card.actions.addWidget(self.count)
        self.table = make_table(["Ürün", "Ana depo min", "Ana depo max", "Küçük depo min", "Küçük depo max",
                                 "Ana stok", "Küçük stok"], stretch=[0],
                                widths={1: 112, 2: 112, 3: 118, 4: 118, 5: 90, 6: 96})
        self.table.setSortingEnabled(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        if self.can_edit:                                # type a number on a cell, or double-click it
            self.table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked
                                       | QAbstractItemView.EditTrigger.SelectedClicked
                                       | QAbstractItemView.EditTrigger.EditKeyPressed
                                       | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.table.setItemDelegate(_QtyDelegate(self))
        self.table.doubleClicked.connect(self._double_clicked)
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)
        self.pids, self.units, self.orig = [], [], []

    def _reset_filters(self):
        self.cat_f.clear(emit=False)
        self.state_f.blockSignals(True)
        self.state_f.set_current("all")
        self.state_f.blockSignals(False)
        self.search.clear()
        self.search.apply_search()

    def _double_clicked(self, index):
        if index.column() in (0, 5, 6) and 0 <= index.row() < len(self.pids):
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, self.pids[index.row()], self).exec()

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            cats = catalog.list_categories(s)
            prods = catalog.list_products(s, self.search.text())
            rules = stock.get_rules(s, include_disabled=True)
            wh_ids = {w.code: w.id for w in s.scalars(select(Warehouse))}
            avail = stock.available_map(s)
        totals = {(pid, code): avail.get((pid, wid), 0)
                  for code, wid in wh_ids.items() if code in ("ANA", "KUCUK")
                  for pid in {p["id"] for p in prods}}
        self.cat_f.set_options([(c["name"], c["id"]) for c in cats])
        sel_cats = self.cat_f.selected()
        if sel_cats:
            prods = [p for p in prods if p.get("category_id") in sel_cats]

        def has_rule(pid: int) -> bool:
            return any((pid, wh) in rules and any(v for v in rules[pid, wh]) for wh in ("ANA", "KUCUK"))

        ruled_total = sum(1 for p in prods if has_rule(p["id"]))
        mode = self.state_f.current
        if mode == "set":
            prods = [p for p in prods if has_rule(p["id"])]
        elif mode == "none":
            prods = [p for p in prods if not has_rule(p["id"])]

        self.pids, self.units = [p["id"] for p in prods], [p["unit"] for p in prods]
        self.orig = []
        t = self.table
        t.setUpdatesEnabled(False)
        t.clearContents()
        t.setRowCount(len(prods))
        editable = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | (
            Qt.ItemFlag.ItemIsEditable if self.can_edit else Qt.ItemFlag.NoItemFlags)
        muted_brush = QBrush(qcolor(T.c["muted"]))
        for r, p in enumerate(prods):
            it = QTableWidgetItem(f"{p['sku']}  ·  {' '.join(x for x in (p['brand'], p['model']) if x)}  —  {p['name']}")
            it.setFlags(Qt.ItemFlag.ItemIsEnabled)
            t.setItem(r, 0, it)
            vals = []
            for wh in ("ANA", "KUCUK"):
                vals.extend(rules.get((p["id"], wh), (None, None)))
            for c, v in enumerate(vals, 1):
                cell = QTableWidgetItem(_text(v))
                cell.setData(VALUE, v)
                cell.setFlags(editable)
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                t.setItem(r, c, cell)
            for c, wh in ((5, "ANA"), (6, "KUCUK")):
                q = totals.get((p["id"], wh), 0)
                st = QTableWidgetItem(fmt(q) if q else "0")
                st.setFlags(Qt.ItemFlag.ItemIsEnabled)
                st.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if not q:
                    st.setForeground(muted_brush)
                t.setItem(r, c, st)
            self.orig.append(vals)
        t.setUpdatesEnabled(True)
        self.table.empty_text = "Bu süzgeçlere uyan ürün yok."
        self.count.setText(f"{len(prods)} {tr('ürün')} · {ruled_total} {tr('kurallı')}")
        self.save_btn.setText("Değişiklikleri kaydet")
        self.revert_btn.setEnabled(False)

    def values(self) -> list[list[float | None]]:
        """[ANA min, ANA max, KÜÇÜK min, KÜÇÜK max] per row, as in the table now."""
        t = self.table
        return [[t.item(r, c).data(VALUE) for c in range(1, 5)] for r in range(t.rowCount())]

    def mark_changed(self):
        t = self.table
        hi = QBrush(qcolor(T.c["primary_soft"]))
        clear = QBrush()
        n = 0
        for r, (now, before) in enumerate(zip(self.values(), self.orig)):
            if now != before:
                n += 1
            for c in range(1, 5):
                it = t.item(r, c)
                changed = now[c - 1] != before[c - 1]
                it.setBackground(hi if changed else clear)
                f = it.font()
                f.setBold(changed)
                it.setFont(f)
        self.save_btn.setText(f"Değişiklikleri kaydet · {n}" if n else "Değişiklikleri kaydet")
        self.revert_btn.setEnabled(self.can_edit and n > 0)

    def save(self):
        try:
            with self.ctx.scope() as s:
                for pid, now, before in zip(self.pids, self.values(), self.orig):
                    for i, wh in enumerate(("ANA", "KUCUK")):
                        mn, mx = now[i * 2], now[i * 2 + 1]
                        if (mn, mx) == (before[i * 2], before[i * 2 + 1]):
                            continue                     # only what was changed is written
                        if mn is not None or mx is not None:
                            if mx == 0 and mn:
                                mx = None
                            stock.set_rule(s, pid, wh, mn or 0, mx)
        except stock.StockError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok("Kurallar kaydedildi")
        self.ctx.data_changed.emit()

    def suggest(self):
        dlg = SuggestDialog(self.ctx, self)
        if dlg.exec():
            self.ctx.data_changed.emit()


class SuggestDialog:
    """Suggested min / max: parameters, list (the ticked ones are applied)."""

    def __new__(cls, ctx, parent):
        from PyQt6.QtWidgets import QDialog, QHBoxLayout, QSpinBox, QTableWidgetItem, QVBoxLayout
        from ...services import minmax
        from ...units import fmt
        from ..base import set_rows

        dlg = QDialog(parent)
        dlg.setWindowTitle("Kullanıma göre min / max önerisi")
        dlg.resize(920, 600)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(
            "Kullanıma göre min / max önerisi",
            "min = günlük ort. × (tedarik + emniyet) · max = min + günlük ort. × sipariş aralığı. "
            "Yalnız ana depo; kullanımı olmayan ürünlere dokunulmaz.",
            "trend"))

        pcard = Card("Hesaplama parametreleri", icon_name="sliders")
        pr = QHBoxLayout()
        pr.setSpacing(8)
        spins = {}
        for key, text, sfx in (("days", "Geçmiş", " gün"), ("lead", "Tedarik süresi", " gün"),
                               ("safety", "Emniyet", " gün"), ("cycle", "Sipariş aralığı", " gün")):
            sp = QSpinBox()
            sp.setRange(1, 730)
            sp.setMinimumHeight(34)
            sp.setSuffix(sfx)
            sp.setValue(minmax.DEFAULTS[key])
            pr.addWidget(label(text, muted=True))
            pr.addWidget(sp)
            spins[key] = sp
        no_wheel(*spins.values())
        calc = button("Hesapla", "refresh", variant="primary")
        pr.addWidget(calc)
        pr.addStretch(1)
        pcard.body.addLayout(pr)
        lay.addWidget(pcard)

        tcard = Card("Önerilen kurallar", icon_name="shield")
        b_all = button("Tümünü seç", variant="ghost")
        b_none = button("Temizle", variant="ghost")
        tcard.actions.addWidget(b_all)
        tcard.actions.addWidget(b_none)
        t = make_table(["", "Ürün", "Kullanım", "Günlük", "Şimdiki min / max", "Önerilen min / max"], stretch=1,
                       widths={0: 44})
        t.setSortingEnabled(False)
        tcard.body.addWidget(t, 1)
        lay.addWidget(tcard, 1)
        rows: list[dict] = []

        def set_all(checked: bool):
            state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
            for i in range(t.rowCount()):
                it = t.item(i, 0)
                if it is not None:
                    it.setCheckState(state)

        b_all.clicked.connect(lambda: set_all(True))
        b_none.clicked.connect(lambda: set_all(False))

        def load():
            nonlocal rows
            with ctx.scope() as s:
                rows = minmax.suggest(s, **{k: sp.value() for k, sp in spins.items()})
            set_rows(t, [["", f"{r['sku']} — {r['name']}", f"{fmt(r['used'])} {r['unit']}", fmt(r["avg"]),
                          "—" if r["cur_min"] is None else f"{fmt(r['cur_min'])} / {fmt(r['cur_max'] or 0)}",
                          f"{fmt(r['min'])} / {fmt(r['max'])}"] for r in rows])
            for i in range(len(rows)):
                it = QTableWidgetItem()
                it.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
                it.setCheckState(Qt.CheckState.Checked)
                t.setItem(i, 0, it)
            t.empty_text = "Öneri yok (kullanım yok ya da kurallar zaten öneriyle aynı)"
            ok.setEnabled(bool(rows))

        calc.clicked.connect(load)
        lay.addWidget(divider())
        br = QHBoxLayout()
        br.addStretch(1)
        c = button("Vazgeç")
        c.clicked.connect(dlg.reject)
        ok = button("İşaretlileri uygula", "check", variant="primary")

        def apply():
            sel = [r for i, r in enumerate(rows) if t.item(i, 0).checkState() == Qt.CheckState.Checked]
            try:
                with ctx.scope() as s:
                    minmax.apply(s, sel, ctx.username)
            except stock.StockError as e:
                return ctx.fail(str(e))
            ctx.ok(f"{len(sel)} ürünün min / max değeri güncellendi")
            dlg.accept()

        ok.clicked.connect(apply)
        br.addWidget(c)
        br.addWidget(ok)
        lay.addLayout(br)
        load()
        return dlg
