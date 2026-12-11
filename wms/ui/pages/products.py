# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product catalogue."""
from PyQt6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QLineEdit, QVBoxLayout

from sqlalchemy import select

from ...config import WARNING_FACTOR
from ...db import get_setting
from ...models import Warehouse
from ...services import auth, catalog, importer, stock
from ..base import Cell, Page, make_table, selected_key, set_rows
from ..dialogs import ProductDialog
from ..widgets import Card, KpiCard, MultiFilterButton, Segmented, button, flow_host, label, no_wheel, search_edit


def ifs_cell(p: dict) -> Cell:
    """Red while there is no approved code."""
    return Cell(catalog.ifs_text(p) or "IFS yok", None if p["ifs_state"] == "approved" else "danger")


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
            b = button("Google AI ile araştır", "search",
                       tip="Eksik bilgisi olan ürünler için araştırma sırasını açın.")
            b.clicked.connect(self.enrich_products)
            self.actions.addWidget(b)
        b = button("Dışa aktar", "download")
        b.clicked.connect(self.export)
        self.actions.addWidget(b)
        self.info_btn = button("Ürün bilgisi", "info", tip="Seçili ürünün bilgi sayfası: stok, adres, parti, fotoğraf "
                                                          "(çift tıklama da açar)")
        self.info_btn.setEnabled(False)
        self.info_btn.clicked.connect(lambda: self.show_info(selected_key(self.table)))
        self.actions.addWidget(self.info_btn)          # top row: select a product, then Ürün bilgisi (or double click)
        self.edit_btn = None
        self.toggle_btn = None
        if ctx.can("catalog"):
            self.edit_btn = button("Düzenle", "edit", tip="Seçili ürünü doğrudan düzenle")
            self.edit_btn.setEnabled(False)
            self.edit_btn.clicked.connect(lambda: self.edit(selected_key(self.table)))
            self.actions.addWidget(self.edit_btn)
            self.toggle_btn = button("Pasife al", "archive", tip="Ürün silinmez: listeden kalkar, 'Pasife alınanlar' "
                                                                 "bölümünde bilgileriyle durur ve yeniden aktifleştirilebilir")
            self.toggle_btn.setEnabled(False)
            self.toggle_btn.clicked.connect(self.toggle_active)
            self.actions.addWidget(self.toggle_btn)
            b = button("Yeni ürün", "plus", variant="primary")
            b.clicked.connect(lambda: self.edit(None))
            self.actions.addWidget(b)

        kp = QGridLayout()
        kp.setSpacing(12)
        self.k_total = KpiCard("Toplam ürün", "box", "primary")
        self.k_total.set_clickable(self._reset_filters)
        self.k_crit = KpiCard("Kritik stok", "alert", "danger")
        self.k_crit.set_clickable(lambda: self._quick_status("KRİTİK"))
        self.k_ifs = KpiCard("IFS eksik", "tag", "warning")
        self.k_ifs.set_clickable(lambda: self._quick_status("NO_IFS"))
        self.k_inactive = KpiCard("Pasife alınan", "archive", "muted")
        self.k_inactive.set_clickable(lambda: self.view.set_current("inactive"))
        for i, k in enumerate((self.k_total, self.k_crit, self.k_ifs, self.k_inactive)):
            kp.addWidget(k, 0, i)
        self.body.addLayout(kp)

        bar_host = flow_host(8)
        bar = bar_host.layout()
        self.search = search_edit("Kod, ad veya teknik özellik ara (ör. 12,5 mm)…")
        self.search.setMinimumWidth(210)
        self.search.setProperty("flowFill", True)
        self.search.changed.connect(self.refresh)
        self.cat = MultiFilterButton("Kategori")
        self.cat.changed.connect(self.refresh)
        self.f_brand = MultiFilterButton("Marka")
        self.f_brand.changed.connect(self.refresh)
        self.f_status = MultiFilterButton("Durum")
        self.f_status.set_options([
            ("Kritik", "KRİTİK"),
            ("Uyarı", "UYARI"),
            ("Yeterli", "YETERLİ"),
            ("Kural yok", "NONE"),
            ("IFS yok / onaysız", "NO_IFS"),
        ])
        self.f_status.changed.connect(self.refresh)
        self.view = Segmented([("active", "Ürünler"), ("inactive", "Pasife alınanlar")], "active")
        self.view.changed.connect(self.refresh)
        self.count = label("", muted=True)
        bar.addWidget(self.search)
        bar.addWidget(self.cat)
        bar.addWidget(self.f_brand)
        bar.addWidget(self.f_status)
        self.only_sarf = QCheckBox("Yalnız sarf")
        self.only_sarf.setToolTip("Yalnızca sarf malzeme olarak işaretli ürünler (kayış, bağlama plastiği, kimyasal…)")
        self.only_sarf.toggled.connect(self.refresh)
        bar.addWidget(self.only_sarf)
        self.clear_btn = button("Temizle", "x", variant="ghost", tip="Tüm süzgeçleri temizle")
        self.clear_btn.clicked.connect(self._reset_filters)
        self.clear_btn.setVisible(False)
        bar.addWidget(self.clear_btn)
        self.ifs_btn = None
        if ctx.can("ifs"):                   # only there while a code is waiting
            self.ifs_btn = button("IFS onayı", "check", tip="Yönetici onayı bekleyen IFS kodları")
            self.ifs_btn.clicked.connect(self.approve_ifs)
            bar.addWidget(self.ifs_btn)
            self.ifs_btn.setVisible(False)
        bar.addWidget(self.count)
        self.body.addWidget(self.view)
        self.body.addWidget(bar_host)
        card = Card()
        self.table = make_table(["Stok kodu", "IFS kodu", "Marka", "Üretici kodu", "Ürün", "Kategori", "Özellikler",
                                 "Ana", "Küçük", "Alanda", "Durum", "SKT", "Sarf"], stretch=[4], keep=[0, 1, 10])
        self.table.empty_text = "Eşleşen ürün yok. Aramayı temizleyin veya başka bir kategori seçin."
        for c, tip in ((7, "Ana depoda kullanılabilir"), (8, "Küçük depoda kullanılabilir"), (9, "Ekipman alanında")):
            self.table.horizontalHeaderItem(c).setToolTip(tip)
        self.table.doubleClicked.connect(lambda _: self.show_info(selected_key(self.table)))   # info page; edit from there
        self.table.itemSelectionChanged.connect(self._sync_toggle)
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)
        self._loading = False
        self.active_of: dict[int, bool] = {}
        self._shown_prods: list[dict] = []

    def _reset_filters(self):
        if self.view.current != "active":
            self.view.set_current("active", emit=False)
        self.cat.clear()
        self.f_brand.clear()
        self.f_status.clear()
        self.only_sarf.blockSignals(True)
        self.only_sarf.setChecked(False)
        self.only_sarf.blockSignals(False)
        self.search.clear()
        self.refresh()

    def _quick_status(self, code: str):
        if self.view.current != "active":
            self.view.set_current("active", emit=False)
        self.f_status.set_selected({code}, emit=False)
        self.refresh()

    def refresh(self, *_):
        if self._loading:
            return
        super().refresh()
        self._loading = True
        with self.ctx.scope() as s:
            cats = catalog.list_categories(s)
            self.cat.set_options([(f"{c['name']} ({c['products']})", c["id"]) for c in cats] + [("Kategorisiz", 0)])
            self.cat_fields = {c["id"]: c["fields"] for c in cats}
            gone = self.view.current == "inactive"
            all_prods = catalog.list_products(s, self.search.text(), None, inactive_only=gone)
            n_gone = catalog.inactive_count(s)
            av = stock.available_map(s)
            tot = stock.product_totals(s)
            rules = stock.get_rules(s)
            whs = {w.code: w.id for w in s.scalars(select(Warehouse))}
            factor = float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
        brands = sorted({(p["brand"] or "").strip() for p in all_prods if (p["brand"] or "").strip()})
        brand_opts = [(b, b) for b in brands]
        if any(not (p["brand"] or "").strip() for p in all_prods):
            brand_opts.append(("Markasız", ""))
        self.f_brand.set_options(brand_opts)
        self._loading = False

        sel_cats = self.cat.selected()
        sel_brands = self.f_brand.selected()
        sel_status = self.f_status.selected()
        prods = []
        rows = []
        order = {"YETERLİ": 0, "UYARI": 1, "KRİTİK": 2}
        n_crit = n_warn = n_no_ifs = n_sarf = 0
        for p in all_prods:
            a, k = av.get((p["id"], whs["ANA"]), 0), av.get((p["id"], whs["KUCUK"]), 0)
            st = Cell("—", "muted")
            worst = None
            for code, q in (("ANA", a), ("KUCUK", k)):
                r = rules.get((p["id"], code))
                if r:
                    v = stock.status_for(q, r[0], factor)
                    if worst is None or order[v] > order[worst]:
                        worst = v
            if worst == "KRİTİK":
                n_crit += 1
            elif worst == "UYARI":
                n_warn += 1
            if p.get("ifs_state") != "approved":
                n_no_ifs += 1
            if p.get("consumable"):
                n_sarf += 1
            if self.only_sarf.isChecked() and not p.get("consumable"):
                continue
            if sel_cats and (p.get("category_id") or 0) not in sel_cats:
                continue
            if sel_brands and (p["brand"] or "").strip() not in sel_brands:
                continue
            if sel_status:
                hit = (worst in sel_status
                       or ("NONE" in sel_status and worst is None)
                       or ("NO_IFS" in sel_status and p.get("ifs_state") != "approved"))
                if not hit:
                    continue
            if not p["active"]:
                st = Cell("Pasif", "muted")
            elif worst:
                st = Cell({"KRİTİK": "Kritik", "UYARI": "Uyarı", "YETERLİ": "Yeterli"}[worst],
                          {"KRİTİK": "danger", "UYARI": "warning", "YETERLİ": "success"}[worst])
            ar = tot.get(p["id"], {}).get("area", 0)
            expiry = p["has_expiry"]
            expiry_status = "SKT var" if expiry is True or p["shelf_life_months"] else "SKT'siz" if expiry is False else "—"
            sixth = (p.get("inactive_reason") or "—") if gone else (catalog.specs_summary(p, self.cat_fields) or "—")
            prods.append(p)
            rows.append([Cell(p["sku"], bold=True), ifs_cell(p), p["brand"], p["model"], p["name"], p["category"] or "—",
                         sixth, a, k, ar, st, expiry_status,
                         p.get("consumable") or "—"])
        from ... import i18n                         # a header item is not translated by itself
        self.table.horizontalHeaderItem(6).setText(i18n.t("Pasife alma nedeni" if gone else "Özellikler"))
        self._shown_prods = prods
        self.active_of = {p["id"]: p["active"] for p in prods}
        set_rows(self.table, rows, [p["id"] for p in prods], preserve_selection=True)
        filtered = bool(sel_cats or sel_brands or sel_status or self.only_sarf.isChecked() or self.search.text().strip())
        self.clear_btn.setVisible(filtered)
        self.count.setText(f"{len(prods)} / {len(all_prods)} ürün" if filtered and len(prods) != len(all_prods)
                           else f"{len(prods)} ürün")
        self.k_total.set(str(len(all_prods)), f"{n_sarf} sarf" if n_sarf else "aktif kalem")
        self.k_crit.set(str(n_crit), f"{n_warn} uyarıda" if n_warn else ("kritik yok" if not n_crit else "sipariş / transfer"),
                        "danger" if n_crit else "warning" if n_warn else "success")
        self.k_ifs.set(str(n_no_ifs), "onaylı IFS yok" if n_no_ifs else "tümü onaylı",
                       "warning" if n_no_ifs else "success")
        self.k_inactive.set(str(n_gone), "arşivde" if n_gone else "pasif ürün yok")
        self.view.set_text("inactive", f"Pasife alınanlar ({n_gone})" if n_gone else "Pasife alınanlar")
        self.table.empty_text = ("Pasife alınmış ürün yok" if gone else
                                 "Eşleşen ürün yok. Aramayı temizleyin veya başka bir kategori seçin.")
        if self.ifs_btn is not None:
            with self.ctx.scope() as s:
                n = len(catalog.pending_ifs(s))
            self.ifs_btn.setText(f"IFS onayı ({n})")
            self.ifs_btn.setVisible(n > 0)
        self._sync_toggle()

    def _sync_toggle(self):
        pid = selected_key(self.table)
        self.info_btn.setEnabled(pid is not None)
        if self.edit_btn is not None:
            self.edit_btn.setEnabled(pid is not None)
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
                    catalog.deactivate_product(s, pid, reason)
                    msg = "Ürün pasife alındı; 'Pasife alınanlar' bölümünde duruyor"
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

    def enrich_products(self):
        from ..product_ai_dialog import BatchEnrichDialog
        dlg = BatchEnrichDialog(self.ctx, parent=self)
        if dlg.exec() and dlg.applied_count:
            self.refresh()

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Kaydet", "urunler.xlsx", "Excel (*.xlsx)")
        if not path:
            return

        def write():
            with self.ctx.scope() as s:
                importer.export_products(list(self._shown_prods), stock.product_totals(s), path,
                                         include_price=self.ctx.can("cost"))
        self.ctx.save_file(write, "Ürün listesi kaydedildi")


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
    no_wheel(box)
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
