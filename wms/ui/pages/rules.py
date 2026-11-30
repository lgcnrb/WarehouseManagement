# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Critical stock rules: min / max per product and warehouse."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QAbstractItemView, QStyledItemDelegate, QTableWidgetItem

from ...services import catalog, stock
from ...units import fmt
from ..base import Page, make_table
from ..widgets import Card, button, qty_spin, search_edit

VALUE = Qt.ItemDataRole.UserRole                         # the number behind a min / max cell (0 = not set)


def _text(v: float) -> str:
    return fmt(v) if v else "—"


class _QtyDelegate(QStyledItemDelegate):
    """A quantity box only while a cell is being edited (in the row's unit); the table itself holds plain cells — fast
    with thousands of products."""

    def __init__(self, page):
        super().__init__(page.table)
        self.page = page

    def createEditor(self, parent, option, index):
        sp = qty_spin(self.page.units[index.row()])
        sp.setParent(parent)
        sp.setSpecialValueText("—")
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
    subtitle = "Min = kritik seviye, Max = hedef seviye (transfer önerileri bu değere göre hesaplanır)"

    def external_change(self):
        """Data changed elsewhere: not refreshed under the user's unsaved edits; refreshed when shown again."""
        self._dirty = True

    def __init__(self, ctx):
        super().__init__(ctx)
        self.can_edit = ctx.can("rules")
        self.save_btn = button("Değişiklikleri kaydet", "check", variant="primary")
        self.save_btn.clicked.connect(self.save)
        self.save_btn.setEnabled(self.can_edit)
        sug = button("Kullanıma göre öner…", "trend", tip="Son 6 ayın kullanımından ana depo min / max önerisi")
        sug.clicked.connect(self.suggest)
        sug.setEnabled(self.can_edit)
        self.actions.addWidget(sug)
        self.actions.addWidget(self.save_btn)
        self.search = search_edit("Ürün ara…")
        self.search.changed.connect(self.refresh)
        self.body.addWidget(self.search)
        card = Card()
        self.table = make_table(["Ürün", "Ana depo min", "Ana depo max", "Küçük depo min", "Küçük depo max"], stretch=[0],
                                widths={1: 130, 2: 130, 3: 130, 4: 130})
        self.table.setSortingEnabled(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        if self.can_edit:                                # type a number on a cell, or double-click it
            self.table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked
                                       | QAbstractItemView.EditTrigger.SelectedClicked
                                       | QAbstractItemView.EditTrigger.EditKeyPressed
                                       | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.table.setItemDelegate(_QtyDelegate(self))
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)
        self.pids, self.units, self.orig = [], [], []

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            prods = catalog.list_products(s, self.search.text())
            rules = stock.get_rules(s)
        self.pids, self.units = [p["id"] for p in prods], [p["unit"] for p in prods]
        self.orig = []
        t = self.table
        t.setUpdatesEnabled(False)
        t.clearContents()
        t.setRowCount(len(prods))
        editable = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | (
            Qt.ItemFlag.ItemIsEditable if self.can_edit else Qt.ItemFlag.NoItemFlags)
        for r, p in enumerate(prods):
            it = QTableWidgetItem(f"{p['sku']}  ·  {' '.join(x for x in (p['brand'], p['model']) if x)}  —  {p['name']}")
            it.setFlags(Qt.ItemFlag.ItemIsEnabled)
            t.setItem(r, 0, it)
            vals = []
            for i, wh in enumerate(("ANA", "KUCUK")):
                mn, mx = rules.get((p["id"], wh), (0, None))
                vals += [mn or 0, mx or 0]
            for c, v in enumerate(vals, 1):
                cell = QTableWidgetItem(_text(v))
                cell.setData(VALUE, v)
                cell.setFlags(editable)
                cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                t.setItem(r, c, cell)
            self.orig.append(vals)
        t.setUpdatesEnabled(True)
        self.save_btn.setText("Değişiklikleri kaydet")

    def values(self) -> list[list[float]]:
        """[ANA min, ANA max, KÜÇÜK min, KÜÇÜK max] per row, as in the table now."""
        t = self.table
        return [[float(t.item(r, c).data(VALUE) or 0) for c in range(1, 5)] for r in range(t.rowCount())]

    def mark_changed(self):
        n = sum(1 for a, b in zip(self.values(), self.orig) if a != b)
        self.save_btn.setText(f"Değişiklikleri kaydet · {n}" if n else "Değişiklikleri kaydet")

    def save(self):
        try:
            with self.ctx.scope() as s:
                for pid, now, before in zip(self.pids, self.values(), self.orig):
                    for i, wh in enumerate(("ANA", "KUCUK")):
                        mn, mx = now[i * 2], now[i * 2 + 1]
                        if (mn, mx) == (before[i * 2], before[i * 2 + 1]):
                            continue                     # only what was changed is written
                        if mn or mx:
                            stock.set_rule(s, pid, wh, mn, mx or None)
                        else:
                            stock.clear_rule(s, pid, wh)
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
        from ..widgets import label

        dlg = QDialog(parent)
        dlg.setWindowTitle("Kullanıma göre min / max önerisi")
        dlg.resize(900, 560)
        lay = QVBoxLayout(dlg)
        lay.addWidget(label("min = günlük ort. × (tedarik + emniyet) · max = min + günlük ort. × sipariş aralığı. "
                            "Yalnız ana depo; kullanımı olmayan ürünlere dokunulmaz.", muted=True, wrap=True))
        pr = QHBoxLayout()
        spins = {}
        for key, text, sfx in (("days", "Geçmiş", " gün"), ("lead", "Tedarik süresi", " gün"),
                               ("safety", "Emniyet", " gün"), ("cycle", "Sipariş aralığı", " gün")):
            sp = QSpinBox()
            sp.setRange(1, 730)
            sp.setSuffix(sfx)
            sp.setValue(minmax.DEFAULTS[key])
            pr.addWidget(label(text, muted=True))
            pr.addWidget(sp)
            spins[key] = sp
        calc = button("Hesapla", "refresh")
        pr.addWidget(calc)
        pr.addStretch(1)
        lay.addLayout(pr)
        t = make_table(["", "Ürün", "Kullanım", "Günlük", "Şimdiki min / max", "Önerilen min / max"], stretch=1,
                       widths={0: 44})
        t.setSortingEnabled(False)
        lay.addWidget(t, 1)
        rows: list[dict] = []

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
        calc.clicked.connect(load)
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
