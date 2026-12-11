# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Location management."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLineEdit, QSpinBox

from ...config import LOCATION_KINDS
from ...db import SMALL_STOCK
from ...i18n import t as tr
from ...services import stock
from ..base import Cell, Page, make_table, selected_key, set_rows
from ..widgets import Card, Segmented, button, flow_host, label, no_wheel, search_edit


class LocationsPage(Page):
    title = "Adresler"
    subtitle = "Ana depo rafları, küçük depo stoku ve özel alanlar"

    def __init__(self, ctx):
        super().__init__(ctx)
        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row, 1)
        left = Card("Adres listesi", icon_name="pin")
        self.count = label("", muted=True)
        left.actions.addWidget(self.count)
        self.wh = Segmented([("", "Tümü"), ("ANA", "Ana depo"), ("KUCUK", "Küçük depo"), ("EKIPMAN", "Ekipman alanı")], "")
        self.wh.changed.connect(self.refresh)
        left.body.addWidget(self.wh)
        fbar = flow_host(8)
        self.search = search_edit("Adres ara (ör. A1, V-4)…")
        self.search.setProperty("flowFill", True)
        self.search.setMinimumWidth(160)
        self.search.changed.connect(self._fill_table)
        self.occ = Segmented([("all", "Tümü"), ("full", "Dolu"), ("empty", "Boş")], "all")
        self.occ.changed.connect(self._fill_table)
        fbar.layout().addWidget(self.search)
        fbar.layout().addWidget(self.occ)
        left.body.addWidget(fbar)
        self.table = make_table(["Adres", "Depo", "Tür", "Ürün çeşidi", "Adet"], stretch=[0])
        self.table.empty_text = "Bu süzgeçlere uyan adres yok."
        left.body.addWidget(self.table, 1)
        lbtns = QHBoxLayout()
        lbtns.setSpacing(8)
        self.edit_btn = button("Düzenle / sil…", "edit", tip="Raf kodu, rafa tanımlı ürünler ve silme (çift tıklama da açar)")
        self.edit_btn.setEnabled(False)
        self.edit_btn.clicked.connect(self.edit)
        self.stock_btn = button("Stokta gör", "search", tip="Seçili adresteki ürünleri Stok sayfasında göster")
        self.stock_btn.setEnabled(False)
        self.stock_btn.clicked.connect(self._open_stock)
        self.table.itemSelectionChanged.connect(self._sync)
        self.table.doubleClicked.connect(lambda *_: self.edit())
        lbtns.addWidget(self.edit_btn)
        lbtns.addWidget(self.stock_btn)
        lbtns.addStretch(1)
        left.body.addLayout(lbtns)
        self.edit_btn.setVisible(ctx.can("catalog"))          # after placement (a parentless widget flashes as a window)
        self.kinds: dict[str, str] = {}
        self._locs: list[dict] = []
        self._agg: dict[int, list] = {}
        row.addWidget(left, 3)

        right = QVBoxLayout_()
        guide = Card("Adres nasıl oluşturulur?", icon_name="info")
        guide.body.addWidget(label("Ana depoda raf kodunu harf, bölme ve kat ile oluşturun (ör. A3-2). "
                                   "Küçük depoda ürünler raf adresi olmadan, miktarlarıyla izlenir.", muted=True, wrap=True))
        c1 = Card("Tek adres ekle", "Depoyu seçin, raf kodunu yazın", icon_name="plus")
        f1 = QFormLayout()
        self.one_wh = QComboBox()
        self.one_wh.addItem("Ana depo", "ANA")
        self.one = QLineEdit()
        self.one.setPlaceholderText("E1-1")
        self.one.setMinimumHeight(36)
        self.one.returnPressed.connect(self.add_one)
        f1.addRow("Depo", self.one_wh)
        f1.addRow("Raf kodu", self.one)
        c1.body.addLayout(f1)
        self.one_preview = label("", muted=True)
        c1.body.addWidget(self.one_preview)
        b = button("Ekle", "plus", variant="primary")
        b.clicked.connect(self.add_one)
        c1.body.addWidget(b)
        self.one.textChanged.connect(self._one_preview)
        self.one_wh.currentIndexChanged.connect(self._one_preview)
        c2 = Card("Toplu adres üret", "Raf harfi × bölme × kat", icon_name="layers")
        f = QFormLayout()
        self.g_wh = QComboBox()
        self.g_wh.addItem("Ana depo", "ANA")
        self.g_rows = QLineEdit("E,F")
        self.g_bays = QSpinBox()
        self.g_bays.setRange(1, 99)
        self.g_bays.setValue(6)
        self.g_levels = QSpinBox()
        self.g_levels.setRange(1, 20)
        self.g_levels.setValue(3)
        no_wheel(self.one_wh, self.g_wh, self.g_bays, self.g_levels)
        f.addRow("Depo", self.g_wh)
        f.addRow("Raf harfleri", self.g_rows)
        f.addRow("Bölme sayısı", self.g_bays)
        f.addRow("Kat sayısı", self.g_levels)
        c2.body.addLayout(f)
        self.preview = label("", muted=True)
        c2.body.addWidget(self.preview)
        b2 = button("Adresleri üret", "pin", variant="primary")
        b2.clicked.connect(self.generate)
        c2.body.addWidget(b2)
        for w in (self.g_rows, self.g_bays, self.g_levels):
            (w.textChanged if isinstance(w, QLineEdit) else w.valueChanged).connect(self._preview)
        self._preview()
        right.addWidget(guide)
        right.addWidget(c2)                 # the rack layout is created in bulk first; single locations are added later
        right.addWidget(c1)
        right.addStretch(1)
        from PyQt6.QtWidgets import QFrame, QScrollArea, QWidget
        host = QWidget()                     # scrolls on a small screen instead of squeezing the form boxes
        host.setObjectName("scrollBody")
        right.setContentsMargins(0, 0, 6, 0)
        host.setLayout(right)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(host)
        row.addWidget(scroll, 2)
        self.shelf_forms = (c1, c2)
        allowed = ctx.can("catalog")
        c1.setEnabled(allowed)
        c2.setEnabled(allowed)

    def _one_preview(self, *_):
        code = self.one.text().strip().upper()
        if ":" in code:                                   # a full code typed (ANA:E1-1): the warehouse follows it
            wh, code = code.split(":", 1)
            i = self.one_wh.findData(wh)
            if i < 0:
                self.one_preview.setText("Raf yalnızca ana depoda oluşturulabilir")
                return
            if i >= 0 and i != self.one_wh.currentIndex():
                self.one_wh.setCurrentIndex(i)
        self.one_preview.setText(f"Oluşacak adres: {self.one_wh.currentData()}:{code}" if code else "")

    def _preview(self, *_):
        rows = [r.strip() for r in self.g_rows.text().split(",") if r.strip()]
        n = len(rows) * self.g_bays.value() * self.g_levels.value()
        first = f"{rows[0].upper()}1-1" if rows else "—"
        last = f"{rows[-1].upper()}{self.g_bays.value()}-{self.g_levels.value()}" if rows else "—"
        self.preview.setText(f"{n} adres: {first} … {last}")

    def refresh(self, *_):
        super().refresh()
        if self.wh.current == "ANA":        # the forms follow the selected warehouse
            for combo in (self.one_wh, self.g_wh):
                combo.setCurrentIndex(max(0, combo.findData(self.wh.current)))
        with self.ctx.scope() as s:
            locs = [l for l in stock.list_locations(s, self.wh.current or None)
                    if l["wh"] != "KUCUK" or l["full"] == SMALL_STOCK]
            totals = stock.totals(s)
        agg = {}
        for (lid, pid), q in totals.items():
            a = agg.setdefault(lid, [0, 0])
            a[0] += 1
            a[1] += q
        self._locs, self._agg = locs, agg
        for form in self.shelf_forms:
            form.setVisible(self.wh.current in ("", "ANA"))
        self.kinds = {l["full"]: l["kind"] for l in locs if l["wh"] == "ANA"}
        self._fill_table()

    def _fill_table(self, *_):
        q = self.search.text().strip().lower()
        occ = self.occ.current
        tones = {"NORMAL": "primary", "GIRIS": "warning", "TRANSIT": "warning", "KARANTINA": "danger", "ALAN": "success"}
        full_cnt = sum(1 for l in self._locs if self._agg.get(l["id"], [0, 0])[1] > 0)
        empty_cnt = len(self._locs) - full_cnt
        filtered = []
        for l in self._locs:
            cnt, qty = self._agg.get(l["id"], [0, 0])
            label_addr = "Küçük depo" if l["full"] == SMALL_STOCK else l["full"]
            if q and q not in f"{label_addr} {l['full']} {l['wh']} {LOCATION_KINDS[l['kind']]}".lower():
                continue
            if occ == "full" and qty <= 0:
                continue
            if occ == "empty" and qty > 0:
                continue
            filtered.append((l, label_addr, cnt, qty))
        set_rows(self.table, [[Cell(label_addr, bold=True), l["wh"],
                               Cell("Rafsız stok alanı" if l["full"] == SMALL_STOCK else LOCATION_KINDS[l["kind"]], tones[l["kind"]]),
                               cnt, qty] for l, label_addr, cnt, qty in filtered],
                 [l["full"] for l, _, _, _ in filtered], preserve_selection=True)
        self.count.setText(f"{len(filtered)} {tr('adres')} · {full_cnt} {tr('dolu')} · {empty_cnt} {tr('boş')}")
        self._sync()

    def _sync(self):
        sel = selected_key(self.table)
        self.edit_btn.setEnabled(self.ctx.can("catalog") and self.kinds.get(sel) == "NORMAL")
        self.stock_btn.setEnabled(sel is not None)

    def _open_stock(self):
        sel = selected_key(self.table)
        if sel:
            self.ctx.navigate.emit("stock", {"search": sel, "wh": ""})

    def edit(self):
        if self.edit_btn.isEnabled():
            from ..location_dialog import LocationDialog
            LocationDialog(self.ctx, selected_key(self.table), self).exec()
            self.refresh()

    def add_one(self):
        code = self.one.text().strip().upper()
        if ":" in code:
            warehouse, code = code.split(":", 1)
            if warehouse != self.one_wh.currentData():
                return self.ctx.fail("Raf yalnızca ana depoda oluşturulabilir")
        if not code:
            return self.ctx.fail("Raf kodunu yazın (ör. E1-1)")
        addr = f"{self.one_wh.currentData()}:{code}"
        try:
            with self.ctx.scope() as s:
                try:
                    stock.get_location(s, addr)
                    exists = True
                except stock.StockError:
                    exists = False
                if not exists:
                    loc = stock.add_location(s, addr)
                    kind = loc.kind
        except stock.StockError as e:
            return self.ctx.fail(str(e))
        if exists:
            return self.ctx.fail(f"{addr} adresi zaten kayıtlı")
        self.one.clear()
        self.ctx.ok(f"Adres eklendi: {addr} ({LOCATION_KINDS.get(kind, kind)})")
        self.ctx.data_changed.emit()

    def generate(self):
        rows = [r.strip().upper() for r in self.g_rows.text().split(",") if r.strip()]
        if not rows:
            return self.ctx.fail("En az bir raf harfi gir")
        try:
            with self.ctx.scope() as s:
                n = stock.generate_locations(s, self.g_wh.currentData(), rows, self.g_bays.value(), self.g_levels.value())
        except stock.StockError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok(f"{n} yeni adres oluşturuldu")
        self.ctx.data_changed.emit()


def QVBoxLayout_():
    from PyQt6.QtWidgets import QVBoxLayout
    l = QVBoxLayout()
    l.setSpacing(14)
    return l
