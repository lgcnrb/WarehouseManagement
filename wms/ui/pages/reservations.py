# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reservations: setting parts aside for a work order. Stock does not move; a warning is shown when the reserved
quantity is about to be issued to another job."""
from datetime import datetime

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QDateEdit, QHBoxLayout, QLineEdit, QMessageBox

from ... import units
from ...services import catalog, maintenance, reservations as rs
from ...units import fmt
from ..base import Cell, Page, make_table, selected_key, set_rows
from ..widgets import Card, Segmented, button, label, qty_spin, set_qty_unit


class ReservationsPage(Page):
    title = "Rezervasyonlar"
    subtitle = "İş emri için parça ayır"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.edit = ctx.can("plan")                 # reservations are opened by an engineer / administrator
        form = Card("Parça ayır", "Planlı bakım / iş emri için gereken parçayı şimdiden ayırın", icon_name="plus")
        r1 = QHBoxLayout()
        self.f_prod = QComboBox()
        self.f_prod.setEditable(True)
        self.f_prod.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.f_prod.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.f_prod.lineEdit().setPlaceholderText("Ürün (Stok kodu / ad)")
        self.f_prod.currentIndexChanged.connect(self._prod_changed)
        self.f_qty = qty_spin("adet", 0)
        self.f_qty.setMinimumWidth(130)
        self.f_wo = QLineEdit()
        self.f_wo.setPlaceholderText("İş emri no *")
        r2 = QHBoxLayout()
        self.f_machine = QComboBox()
        self.f_machine.setPlaceholderText("Makine (isteğe bağlı)")
        self.has_date = QCheckBox("Gerekli tarih")
        self.f_date = QDateEdit(QDate.currentDate().addDays(3))
        self.f_date.setCalendarPopup(True)
        self.f_date.setDisplayFormat("dd.MM.yyyy")
        self.f_date.setEnabled(False)
        self.has_date.toggled.connect(self.f_date.setEnabled)
        self.f_note = QLineEdit()
        self.f_note.setPlaceholderText("Not")
        go = button("Ayır", "check", variant="primary")
        go.clicked.connect(self.create)
        go.setEnabled(self.edit)
        # flow: which job (work order, machine, when) → which part, how many → reserve
        for w, k in ((self.f_wo, 1), (self.f_machine, 2), (self.has_date, 0), (self.f_date, 0)):
            r1.addWidget(w, k)
        form.body.addLayout(r1)
        for w, k in ((self.f_prod, 3), (self.f_qty, 0), (self.f_note, 2), (go, 0)):
            r2.addWidget(w, k)
        form.body.addLayout(r2)
        self.avail = label("", muted=True)
        form.body.addWidget(self.avail)
        self.setTabOrder(self.f_wo, self.f_machine)
        self.setTabOrder(self.f_machine, self.f_prod)
        self.setTabOrder(self.f_prod, self.f_qty)
        self.setTabOrder(self.f_qty, self.f_note)
        self.body.addWidget(form)

        card = Card("Ayrılan parçalar", icon_name="archive")
        self.filter = Segmented([("open", "Açık"), ("all", "Tümü")], "open")
        self.filter.changed.connect(lambda *_: self.refresh())
        card.actions.addWidget(self.filter)
        self.table = make_table(["Stok kodu", "Ürün", "Miktar", "İş emri", "Makine", "Gerekli", "Durum", "Depoda / ayrılan",
                                 "Kaydeden"], stretch=1, keep=[0, 3])
        card.body.addWidget(self.table, 1)
        bl = QHBoxLayout()
        bl.addStretch(1)
        self.b_used = button("Kullanıldı", "check", tip="Parça çıkışı başka yoldan yapıldıysa elle kapat")
        self.b_used.clicked.connect(lambda: self._status("KULLANILDI"))
        self.b_cancel = button("Ayırmayı kaldır", "x", variant="danger")
        self.b_cancel.clicked.connect(lambda: self._status("IPTAL"))
        for b in (self.b_used, self.b_cancel):
            b.setEnabled(self.edit)
            bl.addWidget(b)
        card.body.addLayout(bl)
        self.body.addWidget(card, 1)

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            self.products = catalog.list_products(s)
            machines = maintenance.machine_names(s)
            data = rs.rows(s, open_only=self.filter.current == "open")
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
        set_rows(self.table, [[r["sku"], r["name"], Cell(f"{fmt(r['qty'])} {r['unit']}", num=r["qty"]), r["work_order"],
                               r["machine"] or "—",
                               Cell(r["needed"].strftime("%d.%m.%Y") if r["needed"] else "—",
                                    tone="danger" if r["late"] else None),
                               Cell(r["status_text"], tone="primary" if r["status"] == "ACIK" else "muted"),
                               Cell(f"{fmt(r['on_hand'])} / {fmt(r['reserved'])}",
                                    tone="danger" if r["short"] else None),
                               r["user"]] for r in data], [r["id"] for r in data])
        self.table.empty_text = "Açık rezervasyon yok" if self.filter.current == "open" else "Rezervasyon yok"
        self._prod_changed()

    def _prod_changed(self, *_):
        pid = self.f_prod.currentData()
        if not pid:
            return self.avail.setText("")
        p = next((x for x in self.products if x["id"] == pid), None)
        with self.ctx.scope() as s:
            hand = rs.on_hand(s, pid).get(pid, 0)
            res = rs.reserved(s, pid).get(pid, 0)
        set_qty_unit(self.f_qty, p["unit"] if p else "adet")
        self.avail.setText(f"Depoda {fmt(hand)} · ayrılmış {fmt(res)} · ayrılabilir {fmt(max(0, hand - res))} "
                           f"{p['unit'] if p else ''}")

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
