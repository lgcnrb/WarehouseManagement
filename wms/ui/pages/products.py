# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product catalogue."""
from PyQt6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLineEdit, QMessageBox, QVBoxLayout

from sqlalchemy import select

from ...config import WARNING_FACTOR
from ...db import get_setting
from ...models import Warehouse
from ...services import auth, catalog, importer, stock
from ..base import Cell, Page, make_table, selected_key, set_rows
from ..dialogs import ProductDialog
from ..widgets import Card, button, label, search_edit


class ProductsPage(Page):
    title = "Ürünler"
    subtitle = "Tüm ekipman kataloğu: servo motor, motor, kayış, rulman, sensör…"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.cat_fields = {}
        if ctx.can("catalog"):
            from ..excel_import import run_import
            b = button("Excel'den aktar", "upload", tip="Ürün bilgileri, kategoriler ve teknik özellikler; stok değişmez")
            b.clicked.connect(lambda: run_import(self, self.ctx, "products"))
            self.actions.addWidget(b)
            b = button("Kategoriler", "tag")
            b.clicked.connect(self.categories)
            self.actions.addWidget(b)
        b = button("Dışa aktar", "download")
        b.clicked.connect(self.export)
        self.actions.addWidget(b)
        self.info_btn = button("Ürün bilgisi", "info", tip="Seçili ürünün bilgi sayfası: stok, adres, parti, fotoğraf "
                                                          "(çift tıklama da açar)")
        self.info_btn.setEnabled(False)
        self.info_btn.clicked.connect(lambda: self.show_info(selected_key(self.table)))
        self.actions.addWidget(self.info_btn)          # top row: select a product, then Ürün bilgisi (or double click)
        self.toggle_btn = None
        if ctx.can("catalog"):
            self.toggle_btn = button("Pasife al", "archive", tip="Hareketi olan ürün pasife alınır, hiç hareketi yoksa silinir")
            self.toggle_btn.setEnabled(False)
            self.toggle_btn.clicked.connect(self.toggle_active)
            self.actions.addWidget(self.toggle_btn)
            b = button("Yeni ürün", "plus", variant="primary")
            b.clicked.connect(lambda: self.edit(None))
            self.actions.addWidget(b)

        bar = QHBoxLayout()
        self.search = search_edit("Stok kodu, marka, üretici kodu, ad veya açıklama ara…")
        self.search.changed.connect(self.refresh)
        self.cat = QComboBox()
        self.cat.setMinimumHeight(38)
        self.cat.setMinimumWidth(200)
        self.cat.currentIndexChanged.connect(self.refresh)
        self.show_inactive = QCheckBox("Pasifleri göster")
        self.show_inactive.toggled.connect(self.refresh)
        self.count = label("", muted=True)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.cat)
        bar.addWidget(self.show_inactive)
        self.only_sarf = QCheckBox("Yalnız sarf")
        self.only_sarf.setToolTip("Yalnızca sarf malzeme olarak işaretli ürünler (kayış, bağlama plastiği, kimyasal…)")
        self.only_sarf.toggled.connect(self.refresh)
        bar.addWidget(self.only_sarf)
        self.ifs_btn = None
        if ctx.can("ifs"):                   # only there while a code is waiting
            self.ifs_btn = button("IFS onayı", "check", tip="Yönetici onayı bekleyen IFS kodları")
            self.ifs_btn.clicked.connect(self.approve_ifs)
            bar.addWidget(self.ifs_btn)
            self.ifs_btn.setVisible(False)
        bar.addWidget(self.count)
        self.body.addLayout(bar)
        card = Card()
        self.table = make_table(["Stok kodu", "Marka", "Üretici kodu", "Ürün", "Kategori", "Özellikler", "Ana",
                                 "Küçük", "Alanda", "Durum", "SKT", "Sarf"], stretch=[3], keep=[0, 9])
        self.table.empty_text = "Eşleşen ürün yok. Aramayı temizleyin veya başka bir kategori seçin."
        for c, tip in ((6, "Ana depoda kullanılabilir"), (7, "Küçük depoda kullanılabilir"), (8, "Ekipman alanında")):
            self.table.horizontalHeaderItem(c).setToolTip(tip)
        self.table.doubleClicked.connect(lambda _: self.show_info(selected_key(self.table)))   # info page; edit from there
        self.table.itemSelectionChanged.connect(self._sync_toggle)
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)
        self._loading = False
        self.active_of: dict[int, bool] = {}

    def refresh(self, *_):
        if self._loading:
            return
        super().refresh()
        self._loading = True
        with self.ctx.scope() as s:
            cats = catalog.list_categories(s)
            cur = self.cat.currentData()
            self.cat.clear()
            self.cat.addItem("Tüm kategoriler", None)
            for c in cats:
                self.cat.addItem(f"{c['name']} ({c['products']})", c["id"])
            self.cat.setCurrentIndex(max(0, self.cat.findData(cur)))
            self.cat_fields = {c["id"]: c["fields"] for c in cats}
            prods = catalog.list_products(s, self.search.text(), self.cat.currentData(),
                                          active_only=not self.show_inactive.isChecked())
            av = stock.available_map(s)
            tot = stock.product_totals(s)
            rules = stock.get_rules(s)
            whs = {w.code: w.id for w in s.scalars(select(Warehouse))}
            factor = float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
        self._loading = False
        if self.only_sarf.isChecked():
            prods = [p for p in prods if p.get("consumable")]
        rows = []
        for p in prods:
            a, k = av.get((p["id"], whs["ANA"]), 0), av.get((p["id"], whs["KUCUK"]), 0)
            st = Cell("—", "muted")
            order = {"YETERLİ": 0, "UYARI": 1, "KRİTİK": 2}
            worst = None
            for code, q in (("ANA", a), ("KUCUK", k)):
                r = rules.get((p["id"], code))
                if r:
                    v = stock.status_for(q, r[0], factor)
                    if worst is None or order[v] > order[worst]:
                        worst = v
            if not p["active"]:
                st = Cell("Pasif" + (f" · {p['inactive_reason']}" if p.get("inactive_reason") else ""), "muted")
            elif worst:
                st = Cell({"KRİTİK": "Kritik", "UYARI": "Uyarı", "YETERLİ": "Yeterli"}[worst],
                          {"KRİTİK": "danger", "UYARI": "warning", "YETERLİ": "success"}[worst])
            ar = tot.get(p["id"], {}).get("area", 0)
            expiry = p["has_expiry"]
            expiry_status = "SKT var" if expiry is True or p["shelf_life_months"] else "SKT'siz" if expiry is False else "—"
            rows.append([Cell(p["sku"], bold=True), p["brand"], p["model"], p["name"], p["category"] or "—",
                         catalog.specs_summary(p, self.cat_fields) or "—", a, k, ar, st, expiry_status,
                         p.get("consumable") or "—"])
        self.active_of = {p["id"]: p["active"] for p in prods}
        set_rows(self.table, rows, [p["id"] for p in prods], preserve_selection=True)
        self.count.setText(f"{len(prods)} ürün")
        if self.ifs_btn is not None:
            with self.ctx.scope() as s:
                n = len(catalog.pending_ifs(s))
            self.ifs_btn.setText(f"IFS onayı ({n})")
            self.ifs_btn.setVisible(n > 0)
        self._sync_toggle()

    def _sync_toggle(self):
        pid = selected_key(self.table)
        self.info_btn.setEnabled(pid is not None)
        if not self.toggle_btn:
            return
        self.toggle_btn.setEnabled(pid is not None)
        self.toggle_btn.setText("Aktifleştir" if pid is not None and not self.active_of.get(pid, True) else "Pasife al")

    def toggle_active(self):
        pid = selected_key(self.table)
        if pid is None:
            return self.ctx.fail("Önce bir ürün seç")
        active = self.active_of.get(pid, True)
        reason = ""
        if active:                                   # why: picked from a list; "Diğer" needs an explanation
            reason = deactivate_reason(self)
            if not reason:
                return
        try:
            with self.ctx.scope() as s:
                if active:
                    res = catalog.deactivate_product(s, pid, reason)
                    msg = "Ürün silindi" if res == "deleted" else "Ürün pasife alındı"
                else:
                    catalog.reactivate_product(s, pid)
                    msg = "Ürün yeniden aktif"
                auth.audit(s, self.ctx.username, "PRODUCT_ACTIVE", f"#{pid} {msg}" + (f" — {reason}" if reason else ""))
        except catalog.CatalogError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok(msg)
        self.ctx.data_changed.emit()

    def open_with(self, new=False, ifs=False, **kw):
        super().open_with(**kw)
        if ifs and self.ctx.can("ifs"):
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, self.approve_ifs)
        if new and self.ctx.can("catalog"):
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: self.edit(None))      # window after the page has opened

    def show_info(self, pid):
        """Separate product info page: identity, photo, stock per warehouse / location / lot, rules, movements."""
        if pid is None:
            return self.ctx.fail("Önce bir ürün seç")
        from ..product_info import ProductInfoDialog
        ProductInfoDialog(self.ctx, pid, self).exec()

    def edit(self, pid):
        prefill = None
        while True:                                  # "Kaydet ve yeni": the next product with the same brand / category
            dlg = ProductDialog(self.ctx, pid, self, prefill=prefill, many=True)
            if not dlg.exec():
                return
            self.ctx.data_changed.emit()
            self.ctx.ok("Ürün kaydedildi")
            if not dlg.again:
                return
            prefill = dlg.next_prefill()

    def approve_ifs(self):
        from ..ifs_dialog import IfsDialog
        IfsDialog(self.ctx, self).exec()
        self.refresh()

    def categories(self):
        self.ctx.navigate.emit("picklists", {"section": "categories"})
        self.ctx.data_changed.emit()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Kaydet", "urunler.xlsx", "Excel (*.xlsx)")
        if not path:
            return

        def write():
            with self.ctx.scope() as s:
                importer.export_products(catalog.list_products(s, self.search.text(), self.cat.currentData(),
                                                               active_only=not self.show_inactive.isChecked()),
                                         stock.product_totals(s), path, include_price=self.ctx.can("cost"))
        self.ctx.save_file(write, "Ürün listesi kaydedildi")


def report_import(parent, ctx, res: dict):
    """Reports the import result; shows details if there are skipped / warned rows."""
    msg = f"{res['products']} ürün işlendi ({res['created']} yeni), {res['received']} adet stok girişi yapıldı"
    if res["skipped"]:
        msg += f", {res['skipped']} üründe stok zaten vardı (eklenmedi)"
    ctx.ok(msg)
    if res["warnings"]:
        QMessageBox.warning(parent, "Aktarım uyarıları", "\n".join(res["warnings"][:30]) +
                            (f"\n… ve {len(res['warnings']) - 30} satır daha" if len(res["warnings"]) > 30 else ""))


def deactivate_reason(parent) -> str:
    """One dialog: reason from the list; choosing "Diğer" shows a required explanation box. '' = cancelled."""
    from PyQt6.QtWidgets import QDialog
    from ...config import DEACTIVATE_REASONS
    dlg = QDialog(parent)
    dlg.setWindowTitle("Ürünü pasife al")
    dlg.setMinimumWidth(520)
    lay = QVBoxLayout(dlg)
    lay.addWidget(label("Neden pasife alınıyor?", h2=True))
    lay.addWidget(label("Ürün listelerden kalkar; hareketi varsa pasife alınır (geçmiş korunur), hiç hareketi yoksa "
                        "silinir.", muted=True, wrap=True))
    box = QComboBox()
    box.addItems(DEACTIVATE_REASONS)
    box.setMinimumHeight(36)
    lay.addWidget(box)
    note = QLineEdit()
    note.setPlaceholderText("Açıklama (zorunlu): neden pasife alınıyor?")
    note.setMaxLength(200)
    lay.addWidget(note)
    row = QHBoxLayout()
    row.addStretch(1)
    cancel = button("Vazgeç")
    cancel.clicked.connect(dlg.reject)
    ok = button("Pasife al", "archive", variant="primary")
    ok.clicked.connect(dlg.accept)
    row.addWidget(cancel)
    row.addWidget(ok)
    lay.addLayout(row)

    def sync(*_):
        other = box.currentText() == "Diğer"
        note.setVisible(other)
        ok.setEnabled(not other or bool(note.text().strip()))
        if other:
            note.setFocus()
    box.currentIndexChanged.connect(sync)
    note.textChanged.connect(sync)
    sync()
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return ""
    return f"Diğer: {note.text().strip()}" if box.currentText() == "Diğer" else box.currentText()
