# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reservations: setting parts aside for a work order. Stock does not move; a warning is shown when the reserved
quantity is about to be issued to another job."""
from datetime import datetime

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QDateEdit, QHBoxLayout, QLineEdit, QMessageBox

from ... import units
from ...i18n import t as tr
from ...services import catalog, maintenance, reservations as rs
from ...units import fmt
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ..theme import T
from ..widgets import (Card, KpiCard, Segmented, TileRow, button, flow_host, label, no_wheel, qty_spin, search_edit,
                       set_qty_unit)


class ReservationsPage(Page):
    title = "Rezervasyonlar"
    subtitle = "İş emri için parça ayır"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.edit = ctx.can("plan")                 # reservations are opened by an engineer / administrator
        self.rows_data: list[dict] = []

        self.k_open = KpiCard("Açık rezervasyon", "archive", "primary")
        self.k_late = KpiCard("Geciken", "clock", "danger")
        self.k_short = KpiCard("Stok yetersiz", "alert", "warning")
        self.body.addWidget(TileRow([self.k_open, self.k_late, self.k_short], min_w=170))

        form = Card("Parça ayır", "Planlı bakım / iş emri için gereken parçayı şimdiden ayırın", icon_name="plus")
        self._free_qty = 0.0
        r1 = flow_host(8)
        self.f_prod = QComboBox()
        self.f_prod.setEditable(True)
        self.f_prod.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.f_prod.completer().setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.f_prod.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.f_prod.lineEdit().setPlaceholderText("Ürün (Stok kodu / ad)")
        self.f_prod.lineEdit().setClearButtonEnabled(True)
        self.f_prod.setMinimumHeight(36)
        self.f_prod.setMinimumWidth(220)
        self.f_prod.setProperty("flowFill", True)
        self.f_prod.currentIndexChanged.connect(self._prod_changed)
        self.f_qty = qty_spin("adet", 0)
        self.f_qty.setMinimumHeight(36)
        self.f_qty.setMinimumWidth(115)
        self.f_wo = QLineEdit()
        self.f_wo.setMinimumHeight(36)
        self.f_wo.setMinimumWidth(140)
        self.f_wo.setPlaceholderText("İş emri no *")
        self.f_machine = QComboBox()
        self.f_machine.setMinimumHeight(36)
        self.f_machine.setMinimumWidth(170)
        self.f_machine.setProperty("flowFill", True)
        self.f_machine.setPlaceholderText("Makine (isteğe bağlı)")
        self.has_date = QCheckBox("Gerekli tarih")
        self.f_date = QDateEdit(QDate.currentDate().addDays(3))
        self.f_date.setMinimumHeight(36)
        self.f_date.setCalendarPopup(True)
        self.f_date.setDisplayFormat("dd.MM.yyyy")
        self.f_date.setEnabled(False)
        self.has_date.toggled.connect(self.f_date.setEnabled)
        self.f_note = QLineEdit()
        self.f_note.setMinimumHeight(36)
        self.f_note.setMinimumWidth(140)
        self.f_note.setPlaceholderText("Not")
        no_wheel(self.f_prod, self.f_machine, self.f_date)
        go = button("Ayır", "check", variant="primary")
        go.setMinimumHeight(36)
        go.clicked.connect(self.create)
        go.setEnabled(self.edit)
        # flow: which job (work order, machine, when) → which part, how many → reserve
        for w in (self.f_wo, self.f_machine, self.has_date, self.f_date):
            r1.layout().addWidget(w)
        for days, lbl in ((0, "Bugün"), (3, "+3 gün"), (7, "+7 gün")):
            db = button(lbl, tip="Gerekli tarihi tek tıkla ayarla")
            db.setEnabled(self.edit)
            db.clicked.connect(lambda _=False, d=days: self._pick_needed(d))
            r1.layout().addWidget(db)
        form.body.addWidget(r1)
        r2 = flow_host(8)
        r2.layout().addWidget(self.f_prod)
        r2.layout().addWidget(self.f_qty)
        for delta, lbl in ((1, "+1"), (5, "+5")):
            qb = button(lbl)
            qb.setEnabled(self.edit)
            qb.clicked.connect(lambda _=False, d=delta: self._bump_qty(d))
            r2.layout().addWidget(qb)
        self.b_qty_max = button("Tümü", tip="Ayrılabilir tüm miktarı doldur")
        self.b_qty_max.setEnabled(False)
        self.b_qty_max.clicked.connect(lambda: self.f_qty.setValue(self._free_qty) if self._free_qty > 0 else None)
        r2.layout().addWidget(self.b_qty_max)
        r2.layout().addWidget(self.f_note)
        r2.layout().addWidget(go)
        form.body.addWidget(r2)
        self.avail = label("", muted=True)
        self.avail.hide()
        form.body.addWidget(self.avail)
        self.setTabOrder(self.f_wo, self.f_machine)
        self.setTabOrder(self.f_machine, self.f_prod)
        self.setTabOrder(self.f_prod, self.f_qty)
        self.setTabOrder(self.f_qty, self.f_note)
        self.body.addWidget(form)

        card = Card("Ayrılan parçalar", "Çift tıklayarak ürün kartını açabilirsiniz", icon_name="archive")
        self.count = label("", muted=True)
        self.filter = Segmented([("open", "Açık"), ("all", "Tümü")], "open")
        self.filter.changed.connect(lambda *_: self.refresh())
        card.actions.addWidget(self.count)
        card.actions.addWidget(self.filter)
        self.search = search_edit("İş emri, ürün, stok kodu veya makine ara…")
        self.search.changed.connect(self._fill_table)
        card.body.addWidget(self.search)
        self.table = make_table(["Stok kodu", "Ürün", "Miktar", "İş emri", "Makine", "Gerekli", "Durum", "Depoda / ayrılan",
                                 "Kaydeden"], stretch=1, keep=[0, 3])
        self.table.itemSelectionChanged.connect(self._sync_buttons)
        self.table.doubleClicked.connect(lambda index: self._show_product(key_at(self.table, index.row())))
        card.body.addWidget(self.table, 1)
        bl = QHBoxLayout()
        self.b_info = button("Ürün bilgisi", "info", tip="Seçili rezervasyonun ürün kartını aç")
        self.b_info.setEnabled(False)
        self.b_info.clicked.connect(lambda: self._show_product(selected_key(self.table)))
        bl.addWidget(self.b_info)
        bl.addStretch(1)
        self.b_used = button("Kullanıldı", "check", tip="Parça çıkışı başka yoldan yapıldıysa elle kapat")
        self.b_used.clicked.connect(lambda: self._status("KULLANILDI"))
        self.b_cancel = button("Ayırmayı kaldır", "x", variant="danger")
        self.b_cancel.clicked.connect(lambda: self._status("IPTAL"))
        for b in (self.b_used, self.b_cancel):
            b.setEnabled(False)
            bl.addWidget(b)
        card.body.addLayout(bl)
        self.body.addWidget(card, 1)

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            self.products = catalog.list_products(s)
            machines = maintenance.machine_names(s)
            open_rows = rs.rows(s, open_only=True)
            data = open_rows if self.filter.current == "open" else rs.rows(s, open_only=False)
        self.rows_data = data
        late = sum(1 for r in open_rows if r["late"])
        short = sum(1 for r in open_rows if r["short"])
        self.k_open.set(str(len(open_rows)), tr("bekleyen iş emri parçası") if open_rows else tr("açık rezervasyon yok"))
        self.k_late.set(str(late), tr("tarihi geçen") if late else tr("geciken yok"), "danger" if late else "muted")
        self.k_short.set(str(short), tr("depoda eksik") if short else tr("stok yeterli"), "warning" if short else "muted")

        cur = self.f_prod.currentData()
        self.f_prod.blockSignals(True)
        self.f_prod.clear()
        for p in self.products:
            self.f_prod.addItem(catalog.product_line(p), p["id"])
        self.f_prod.setCurrentIndex(self.f_prod.findData(cur) if cur else -1)
        self.f_prod.blockSignals(False)
        m = self.f_machine.currentText()
        self.f_machine.clear()
        self.f_machine.addItems(machines)                # no empty item: the placeholder says what the box is for
        self.f_machine.setCurrentIndex(self.f_machine.findText(m) if m else -1)
        self._fill_table()
        self._prod_changed()

    def _fill_table(self, *_):
        q = self.search.text().strip().lower()
        data = [r for r in self.rows_data
                if not q or q in f"{r['sku']} {r['name']} {r['work_order']} {r['machine']} {r['user']}".lower()]
        set_rows(self.table, [[Cell(r["sku"], bold=True), r["name"], Cell(f"{fmt(r['qty'])} {r['unit']}", num=r["qty"]),
                               r["work_order"], r["machine"] or "—",
                               Cell(r["needed"].strftime("%d.%m.%Y") if r["needed"] else "—",
                                    tone="danger" if r["late"] else None),
                               Cell(r["status_text"], tone="primary" if r["status"] == "ACIK" else "muted"),
                               Cell(f"{fmt(r['on_hand'])} / {fmt(r['reserved'])}",
                                    tone="danger" if r["short"] else None),
                               r["user"]] for r in data], [r["id"] for r in data], preserve_selection=True)
        self.table.empty_text = ("Bu aramaya uyan rezervasyon yok" if q else
                                 "Açık rezervasyon yok" if self.filter.current == "open" else "Rezervasyon yok")
        self.count.setText(f"{len(data)} {tr('kayıt')}")
        self._sync_buttons()

    def _selected_row(self):
        rid = selected_key(self.table)
        return next((r for r in self.rows_data if r["id"] == rid), None)

    def _sync_buttons(self):
        row = self._selected_row()
        self.b_info.setEnabled(row is not None)
        is_open = bool(row) and row["status"] == "ACIK"
        for b in (self.b_used, self.b_cancel):
            b.setEnabled(self.edit and is_open)

    def _show_product(self, rid):
        row = next((r for r in self.rows_data if r["id"] == rid), None)
        if row:
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, row["product_id"], self).exec()

    def _pick_needed(self, days: int):
        self.has_date.setChecked(True)
        self.f_date.setDate(QDate.currentDate().addDays(days))

    def _bump_qty(self, delta: float):
        new_val = units.norm(self.f_qty.value() + delta)
        if self._free_qty > 0:
            new_val = min(new_val, self._free_qty)
        self.f_qty.setValue(max(0, new_val))

    def _prod_changed(self, *_):
        pid = self.f_prod.currentData()
        if not pid:
            self._free_qty = 0.0
            self.b_qty_max.setEnabled(False)
            self.avail.setText("")
            self.avail.hide()
            return
        p = next((x for x in self.products if x["id"] == pid), None)
        with self.ctx.scope() as s:
            hand = rs.on_hand(s, pid).get(pid, 0)
            res = rs.reserved(s, pid).get(pid, 0)
        set_qty_unit(self.f_qty, p["unit"] if p else "adet")
        free = max(0, hand - res)
        self._free_qty = float(free)
        self.b_qty_max.setEnabled(self.edit and free > 0)
        unit = p["unit"] if p else ""
        self.avail.setText(f"{tr('Depoda')} {fmt(hand)} · {tr('ayrılmış')} {fmt(res)} · "
                           f"{tr('ayrılabilir')} {fmt(free)} {unit}".strip())
        tone = "success" if free > 0 else "danger"
        self.avail.setStyleSheet(f"color:{T.tone(tone)[0]}; font-weight:600;")
        self.avail.show()

    def create(self):
        idx = self.f_prod.findText(self.f_prod.currentText().strip())
        pid = self.f_prod.itemData(idx) if idx >= 0 else None
        if not pid:
            return self.ctx.fail("Listeden bir ürün seçin")
        needed = datetime.combine(self.f_date.date().toPyDate(), datetime.min.time()) if self.has_date.isChecked() else None
        try:
            with self.ctx.scope() as s:
                rs.create(s, pid, units.norm(self.f_qty.value()), self.f_wo.text(), self.ctx.username,
                          self.f_machine.currentText(), needed, self.f_note.text())
        except rs.ReservationError as e:
            return self.ctx.fail(str(e), "Ayrılamadı")
        self.ctx.ok(f"{fmt(self.f_qty.value())} ayrıldı · iş emri {self.f_wo.text().strip().upper()}")
        self.f_qty.setValue(0)
        self.f_note.clear()
        self.ctx.data_changed.emit()

    def _status(self, st):
        rid = selected_key(self.table)
        if rid is None:
            return self.ctx.fail("Listeden bir satır seçin")
        if QMessageBox.question(self, "Rezervasyon", "Kullanıldı olarak kapatılsın mı?" if st == "KULLANILDI"
                                else "Ayırma kaldırılsın mı?") != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                rs.set_status(s, rid, st, self.ctx.username)
        except rs.ReservationError as e:
            return self.ctx.fail(str(e))
        self.ctx.data_changed.emit()
