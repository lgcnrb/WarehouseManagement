# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Movement history (immutable ledger)."""
from datetime import datetime, timedelta

from PyQt6.QtCore import QDate, QSignalBlocker, Qt
from PyQt6.QtWidgets import QComboBox, QDateEdit, QFileDialog, QHBoxLayout, QWidget

from ...config import MOVEMENT_LABELS
from ...i18n import t as tr
from ...services import auth, importer, reports
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ..undo import can_cancel, cancel_with_confirm
from ..widgets import Card, MultiFilterButton, Segmented, button, flow_host, label, no_wheel, search_edit

TONES = {"RECEIVE": "success", "PUTAWAY": "primary", "ISSUE": "danger", "TRANSFER_OUT": "warning", "TRANSFER_IN": "warning",
         "RETURN_OUT": "muted", "RETURN_IN": "muted", "RETURN_USE": "success", "ADJUST": "primary", "REVERSE": "danger",
         "AREA_OUT": "warning", "AREA_RETURN": "success", "TRANSIT_SPLIT": "muted"}
_IN_TYPES = {"RECEIVE", "RETURN_USE", "AREA_RETURN"}
_OUT_TYPES = {"ISSUE", "AREA_OUT"}
_MOVE_TYPES = {"PUTAWAY", "TRANSFER_OUT", "TRANSFER_IN", "RETURN_OUT", "RETURN_IN"}


class MovementsPage(Page):
    LIMIT = 2000
    title = "Hareketler"
    subtitle = "Her stok değişikliği; silinmez, geri alma yeni kayıttır"

    def __init__(self, ctx):
        super().__init__(ctx)
        self._all_dates = False
        self.info_btn = button("Ürün bilgisi", "info", tip="Seçili hareketin ürün kartını aç (çift tıklama da açar)")
        self.info_btn.setEnabled(False)
        self.info_btn.clicked.connect(lambda: self._show_product(selected_key(self.table)))
        self.actions.addWidget(self.info_btn)
        b = button("Excel'e aktar", "download", tip="Süzgeçlere uyan tüm hareketleri aktarır")
        b.clicked.connect(self.export)
        self.actions.addWidget(b)
        if ctx.can("operate"):
            tip = ("Hareket silinmez, ters yönü yazılır" if ctx.can("cancel_any")
                   else "Yalnızca kendi bugünkü işlemlerinizi geri alabilirsiniz")
            self.undo_btn = button("Seçili işlemi iptal et / geri al", "undo", tip=tip)
            self.undo_btn.setEnabled(False)
            self.undo_btn.clicked.connect(self.reverse)
            self.actions.addWidget(self.undo_btn)

        first, second = QWidget(), QWidget()             # search and lists | dates: the dates go below in a narrow window
        first.setProperty("flowFill", True)
        bar, dates = QHBoxLayout(first), QHBoxLayout(second)
        for lay in (bar, dates):
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(8)
        self.search = search_edit("Stok kodu, parti, ürün, adres, referans ara…")
        self.search.changed.connect(self.refresh)
        self.search.setMinimumWidth(220)                 # the dates go below before the search gets too small
        self.type = MultiFilterButton("İşlem", compact=True)
        self.type.setMinimumHeight(38)
        self.type.set_options([(tr(v), k) for k, v in MOVEMENT_LABELS.items()])
        self.type.changed.connect(self.refresh)
        self.user = QComboBox()
        self.user.setMinimumHeight(38)
        self.user.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.user.setMinimumContentsLength(11)
        self.user.setMinimumWidth(140)
        self.user.currentIndexChanged.connect(self.refresh)

        self.range_seg = Segmented([("1", "Bugün"), ("7", "7 gün"), ("30", "30 gün"), ("90", "90 gün"), ("all", "Tümü")], "30")
        self.range_seg.changed.connect(self._apply_range)
        self.since = QDateEdit(QDate.currentDate().addDays(-30))
        self.until = QDateEdit(QDate.currentDate())
        for d in (self.since, self.until):
            d.setCalendarPopup(True)
            d.setDisplayFormat("dd.MM.yyyy")
            d.setMinimumHeight(38)
            d.dateChanged.connect(self._custom_date)
        no_wheel(self.user, self.since, self.until)

        self.count = label("", muted=True)
        reset = button("Temizle", "x", tip="Son 30 güne ve tüm kullanıcılara dön")
        reset.clicked.connect(self._reset_filters)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.type)
        bar.addWidget(self.user)
        for w in (self.range_seg, self.since, label("–", muted=True), self.until, reset):
            dates.addWidget(w)
        line = flow_host(8)
        line.layout().addWidget(first)
        line.layout().addWidget(second)
        self.body.addWidget(line)

        self.card = Card("Hareket kayıtları", "Çift tıklayarak ürün kartını açabilirsiniz", icon_name="clock")
        self.card.actions.addWidget(self.count)
        self.table = make_table(["Zaman", "İşlem", "Stok kodu", "Parti", "Ürün", "Miktar", "Birim", "Nereden", "Nereye",
                                 "Referans", "Kullanıcı", "Not"], stretch=[4],
                                sort=(0, Qt.SortOrder.DescendingOrder), keep=[0, 1, 2, 3, 5])
        self.table.empty_text = "Bu süzgeçlere uyan hareket yok. Tarih aralığını genişletin veya süzgeçleri temizleyin."
        self.card.body.addWidget(self.table)
        self.body.addWidget(self.card, 1)
        self.table.itemSelectionChanged.connect(self._sync_undo)
        self.table.doubleClicked.connect(lambda index: self._show_product(key_at(self.table, index.row())))
        self.rows = []

    def _apply_range(self, key: str):
        today = QDate.currentDate()
        self._all_dates = key == "all"
        for d in (self.since, self.until):
            d.setEnabled(not self._all_dates)
        if not self._all_dates:
            days = {"1": 0, "7": 7, "30": 30, "90": 90}.get(key, 30)
            with QSignalBlocker(self.since), QSignalBlocker(self.until):
                self.since.setDate(today.addDays(-days))
                self.until.setDate(today)
        self.refresh()

    def _custom_date(self, *_):
        self._all_dates = False
        self.refresh()

    def _filters(self):
        sel_types = sorted(self.type.selected())
        if self._all_dates:
            since = until = None
        else:
            start, end = sorted((self.since.date().toPyDate(), self.until.date().toPyDate()))
            since = datetime.combine(start, datetime.min.time())
            until = datetime.combine(end + timedelta(days=1), datetime.min.time())
        return {"types": sel_types or None, "user": self.user.currentData() or "",
                "since": since, "until": until, "text": self.search.text()}

    def _reset_filters(self):
        today = QDate.currentDate()
        self._all_dates = False
        self.type.clear(emit=False)
        with QSignalBlocker(self.user), QSignalBlocker(self.since), QSignalBlocker(self.until):
            self.user.setCurrentIndex(0)
            self.since.setEnabled(True)
            self.until.setEnabled(True)
            self.since.setDate(today.addDays(-30))
            self.until.setDate(today)
        self.range_seg.blockSignals(True)
        self.range_seg.set_current("30")
        self.range_seg.blockSignals(False)
        self.search.clear()
        self.search.apply_search()

    def _query(self):
        with self.ctx.scope() as s:
            names = [x["username"] for x in auth.list_users(s)]
            if names != [self.user.itemData(i) for i in range(1, self.user.count())] or not self.user.count():
                current = self.user.currentData() or ""
                with QSignalBlocker(self.user):
                    self.user.clear()
                    self.user.addItem("Tüm kullanıcılar", "")
                    for name in names:
                        self.user.addItem(name, name)
                    self.user.setCurrentIndex(max(0, self.user.findData(current)))
            return reports.movement_rows(s, limit=self.LIMIT + 1, **self._filters())

    def refresh(self, *_):
        super().refresh()
        rows = self._query()
        self.rows = rows[:self.LIMIT]
        set_rows(self.table, [[Cell(r["ts"].strftime("%d.%m.%y %H:%M"), num=r["ts"].timestamp(), align="left"),
                               Cell(r["type_label"] + (" · geri alındı" if r["reversed"] else ""),
                                    "muted" if r["reversed"] else TONES.get(r["type"])),
                               Cell(r["sku"], bold=True), r["batch"] or Cell("—", "muted"), r["name"], r["qty"],
                               r["unit"], r["from"], r["to"], r["ref"], r["user"], r["note"]] for r in self.rows],
                 [r["id"] for r in self.rows], preserve_selection=True)
        self.table.setColumnHidden(3, not any(r["batch"] for r in self.rows))   # hide when there is no record with a lot
        self.count.setText(f"{len(self.rows)} kayıt" + (" gösteriliyor · Excel tümünü içerir" if len(rows) > self.LIMIT else ""))
        n_in = sum(1 for r in self.rows if r["type"] in _IN_TYPES and not r["reversed"])
        n_out = sum(1 for r in self.rows if r["type"] in _OUT_TYPES and not r["reversed"])
        n_mv = sum(1 for r in self.rows if r["type"] in _MOVE_TYPES and not r["reversed"])
        if self.rows:
            self.card.sub.setText(f"{n_in} {tr('giriş')} · {n_out} {tr('çıkış')} · {n_mv} {tr('transfer')} · "
                                  f"{tr('Çift tıklayarak ürün kartını açabilirsiniz')}")
        else:
            self.card.sub.setText(tr("Çift tıklayarak ürün kartını açabilirsiniz"))
        self._sync_undo()

    # ---- geri alma ----
    def _sync_undo(self):
        row = self._selected_row()
        self.info_btn.setEnabled(row is not None)
        btn = getattr(self, "undo_btn", None)
        if btn:
            btn.setEnabled(can_cancel(self.ctx, row))

    def _selected_row(self):
        mid = selected_key(self.table)
        return next((r for r in self.rows if r["id"] == mid), None)

    def _show_product(self, movement_id):
        row = next((item for item in self.rows if item["id"] == movement_id), None)
        if row:
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, row["product_id"], self).exec()

    def reverse(self):
        row = self._selected_row()
        if row is None:
            return self.ctx.fail("Önce bir hareket seç")
        cancel_with_confirm(self, self.ctx, row)

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Kaydet", "hareketler.xlsx", "Excel (*.xlsx)")
        if path:
            filters = self._filters()

            def write():
                with self.ctx.scope() as s:
                    rows = reports.movement_rows(s, limit=None, **filters)
                importer.export_movements(rows, path)

            self.ctx.save_file(write, "Hareketler kaydedildi")
