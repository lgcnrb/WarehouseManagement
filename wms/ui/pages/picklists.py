# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Shared lists: brands, suppliers and technical values in one place. The product form only picks from these lists, so
the same name is never written two ways. The Similar names tab merges the look-alikes already in the data."""
from PyQt6.QtCore import QSettings, QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QHBoxLayout, QInputDialog, QListWidget, QListWidgetItem, QMessageBox,
                             QStackedWidget, QVBoxLayout, QWidget)

from ...config import APP_ORG
from ...services import picklists
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ..widgets import Card, button, label, search_edit

# (key, title, icon, what it is + where it is used); key None = group heading: what the lists below are for
SECTIONS = [
    (None, "Ürün formunda seçilenler", "", ""),
    ("categories", "Kategoriler ve teknik özellikler", "layers",
     "Ürün türleri ve her türün teknik özellikleri (ör. Rulman: İç çap mm, Dış çap mm, Sızdırmazlık). "
     "Ürün formundaki Kategori listesi ve teknik bilgi alanları buradan gelir."),
    ("brand", "Markalar", "tag",
     "Ürün formundaki Marka listesi. Yeni marka eklerken benzer yazımlar (büyük / küçük harf, Türkçe "
     "harf, boşluk, nokta farkı) kontrol edilir."),
    ("supplier", "Tedarikçiler", "truck",
     "Ürün formundaki Tedarikçi listesi; eksik / sipariş listesinde tedarikçiye göre gruplanır."),
    ("consumable", "Sarf malzeme türleri", "archive",
     "Sürekli tüketilen malzeme türleri (kayış, bağlama plastiği, kimyasal…). Ürün formunda Sarf "
     "malzeme türü bu listeden seçilir; Ürünler'de Yalnız sarf süzgeci buna göredir."),
    ("spec", "Teknik değer seçenekleri", "sliders",
     "Metin türündeki teknik özelliklerin seçilebilir değerleri (ör. Malzeme: NBR, Viton). Önce "
     "özelliği seçin. Sayı türündeki özellikler (çap, gerilim…) listeye girmez."),
    (None, "Makine ve ekipmanda seçilenler", "", ""),
    ("plate", "Makine etiketi (plaka) özellikleri", "activity",
     "Makine etiket bilgilerindeki özellik adları ve her özelliğin değer listesi (ör. Frekans: 50 Hz, "
     "50/60 Hz). Makineler → makine penceresinde bu listeden seçilir."),
    ("equipment", "Ekipman türü, kişi ve yer", "tool",
     "Ekipman sayfasındaki Tür, Kimde ve Nerede listeleri. Kişilerde uygulamanın kullanıcıları hazır "
     "gelir; uygulamaya girmeyen kişiler buradan ya da ekipman penceresindeki + ile eklenir."),
    (None, "Kontrol ve düzeltme", "", ""),
    ("quality", "Eksik ürün bilgileri", "alert",
     "Eksik veya hatalı ürün bilgileri. Bir kontrolü seçin, sağdaki ürüne çift tıklayıp formda "
     "tamamlayın."),
    ("similar", "Benzer yazımları birleştir", "copy",
     "Aynı şeyin farklı yazımları (ör. 'Festo' / 'FESTO A.Ş.'). Bir grubu seçip Birleştir deyin: "
     "kalacak yazımı seçersiniz, kullanan ürünler de güncellenir."),
]
TABS = [(k, t) for k, t, _i, _d in SECTIONS if k]


class _SectionNav(QListWidget):
    """Grouped left menu (Settings look) with the Segmented API the page uses: current, set_current, changed."""
    changed = pyqtSignal(str)

    def __init__(self, current: str):
        super().__init__()
        from ..theme import T
        self.setObjectName("settingsNav")
        self.setFixedWidth(270)
        self.setIconSize(QSize(18, 18))
        for key, title, _icon, desc in SECTIONS:
            it = QListWidgetItem(title)
            if key is None:                                  # group heading: what the lists below are for; not selectable
                it.setFlags(Qt.ItemFlag.NoItemFlags)
                f = it.font()
                f.setBold(True)
                it.setFont(f)
                it.setSizeHint(QSize(0, 40))
            else:
                it.setData(Qt.ItemDataRole.UserRole, key)
                it.setToolTip(desc)
            self.addItem(it)
        self.currentItemChanged.connect(lambda it, _old: it is not None and self.changed.emit(self.current))
        self.set_current(current)
        T.changed.connect(self.restyle)
        self.restyle()

    def restyle(self, *_):
        """Icons and heading colour follow the theme."""
        from PyQt6.QtGui import QBrush
        from .. import icons
        from ..theme import T, qcolor
        for i, (key, _t, icon, _d) in enumerate(SECTIONS):
            it = self.item(i)
            if key is None:
                it.setForeground(QBrush(qcolor(T.c["muted"])))
            else:
                it.setIcon(icons.icon(icon, T.c["muted"], 18))

    @property
    def current(self) -> str:
        it = self.currentItem()
        return (it.data(Qt.ItemDataRole.UserRole) if it else None) or "categories"

    def set_current(self, key: str, emit: bool = True):
        for i in range(self.count()):
            if self.item(i).data(Qt.ItemDataRole.UserRole) == key:
                self.blockSignals(not emit)
                self.setCurrentRow(i)
                self.blockSignals(False)
                return
SEV_TEXT = {"danger": "düzeltilmeli", "warning": "tamamlanmalı", "muted": "önerilir"}


class PickListsPage(Page):
    title = "Listeler ve tanımlar"
    subtitle = "Formlarda seçilen her şey burada tanımlanır"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.can_edit = ctx.can("catalog")
        self.b_new = button("Yeni ekle", "plus", variant="primary", tip="Listeye ekle (benzer ad kontrol edilir)")
        self.b_rename = button("Düzelt", "edit", tip="Yazımı düzelt; bu adı kullanan tüm ürünler yeni yazımı gösterir")
        self.b_active = button("Pasif yap", "x", tip="Yeni ürünlerde listede çıkmaz; kullanan ürünlerde kalır")
        self.b_merge = button("Birleştir…", "check", variant="primary",
                              tip="Seçili gruptaki adları tek yazımda birleştir (ürünler de güncellenir)")
        self.b_new.clicked.connect(self.add)
        self.b_rename.clicked.connect(self.rename)
        self.b_active.clicked.connect(self.toggle)
        self.b_merge.clicked.connect(self.merge)
        for b in (self.b_new, self.b_rename, self.b_active, self.b_merge):
            b.setEnabled(self.can_edit)
        last = str(QSettings(APP_ORG, "WMS").value("lists/section", "categories"))
        self.tabs = _SectionNav(last if last in dict(TABS) else "categories")
        self.tabs.changed.connect(self._section)
        outer = QHBoxLayout()
        outer.setSpacing(18)
        self.body.addLayout(outer, 1)
        outer.addWidget(self.tabs)
        right = QVBoxLayout()
        right.setSpacing(10)
        outer.addLayout(right, 1)
        self.sec_title = label("", h2=True)
        self.sec_desc = label("", muted=True, wrap=True)
        right.addWidget(self.sec_title)
        right.addWidget(self.sec_desc)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        lists = QWidget()
        lv = QVBoxLayout(lists)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(10)
        self.stack.addWidget(lists)
        from ..category_editor import CategoryEditor
        self.categories = CategoryEditor(ctx)
        self.stack.addWidget(self.categories)
        bar = QHBoxLayout()
        self.prop = QComboBox()                      # Technical values: which property / Similar names: which list
        self.prop.setMinimumHeight(38)
        self.prop.setMinimumWidth(260)
        self.prop.setMaxVisibleItems(20)
        self.prop.currentIndexChanged.connect(lambda *_: self.refresh(keep_prop=True))
        self.search = search_edit("Ara…")
        self.search.changed.connect(lambda *_: self.refresh(keep_prop=True))
        self.prop_lbl = label("Liste", muted=True)
        bar.addWidget(self.prop_lbl)
        bar.addWidget(self.prop)
        bar.addWidget(self.search, 1)
        for b in (self.b_new, self.b_rename, self.b_active, self.b_merge):
            bar.addWidget(b)
        lv.addLayout(bar)
        self.card = Card()
        self.hint = label("", muted=True, wrap=True)
        self.card.body.addWidget(self.hint)
        split = QHBoxLayout()
        split.setSpacing(14)
        self.table = make_table(["Ad", "Kullanan ürün", "Durum"], stretch=0)
        self.table.setSortingEnabled(False)        # rows come in their meaningful order (A→Z / checks by severity)
        self.table.doubleClicked.connect(lambda *_: self.rename())
        self.table.itemSelectionChanged.connect(self._show_products)
        split.addWidget(self.table, 5)
        # right: the products of the selected value / check — double click opens the product form
        pbox = QVBoxLayout()
        pbox.setSpacing(6)
        self.p_title = label("Kullanan ürünler", h2=False)
        self.p_title.setStyleSheet("font-weight:700;")
        pbox.addWidget(self.p_title)
        self.ptable = make_table(["Stok kodu", "Marka", "Üretici kodu", "Ürün"], stretch=3, keep=[0])
        self.ptable.doubleClicked.connect(self._edit_product)
        self.ptable.setToolTip("Çift tıklayın: ürün formu açılır, eksiği tamamlayın")
        self.ptable.empty_text = "Soldan bir satır seçin"
        pbox.addWidget(self.ptable, 1)
        split.addLayout(pbox, 6)
        self.card.body.addLayout(split, 1)
        lv.addWidget(self.card, 1)
        self._rows: list[dict] = []
        self._quality: dict[str, list[dict]] = {}
        self._prods: list[dict] = []

    # ---- which list is shown
    def _kind(self) -> str:
        tab = self.tabs.current
        if tab in ("brand", "supplier", "consumable"):
            return tab
        return self.prop.currentData() or ""

    def _fill_prop(self):
        tab = self.tabs.current
        cur = self.prop.currentData() if getattr(self, "_prop_tab", None) == tab else None
        self._prop_tab = tab                         # another tab: start from its first list (Markalar / first property)
        self.prop.blockSignals(True)
        self.prop.clear()
        with self.ctx.scope() as s:
            props = picklists.spec_props(s)
        if tab == "similar":
            self.prop.addItem("Markalar", picklists.BRAND)
            self.prop.addItem("Tedarikçiler", picklists.SUPPLIER)
            self.prop.addItem("Sarf türleri", picklists.CONSUMABLE)
        if tab == "equipment":                       # equipment register lists
            self.prop.addItem("Ekipman türleri", picklists.EQ_TYPE)
            self.prop.addItem("Kişiler", picklists.PERSON)
            self.prop.addItem("Yerler", picklists.EQ_PLACE)
        elif tab == "plate":                         # nameplate: the property names, then each list property
            from ...services import nameplate
            self.prop.addItem("Özellik adları", nameplate.PROP_KIND)
            with self.ctx.scope() as s:
                for p in nameplate.list_props(s):
                    self.prop.addItem(p, nameplate.kind(p))
        else:
            for p in props:
                self.prop.addItem(("Teknik: " if tab == "similar" else "") + p, picklists.spec_kind(p))
        i = self.prop.findData(cur)
        self.prop.setCurrentIndex(max(0, i))
        self.prop.blockSignals(False)
        self.prop.setVisible(tab in ("spec", "similar", "plate", "equipment"))
        self.prop_lbl.setVisible(tab in ("spec", "similar", "plate", "equipment"))
        self.prop_lbl.setText("Özellik" if tab == "spec" else "Liste")

    def _section(self, key: str):
        QSettings(APP_ORG, "WMS").setValue("lists/section", key)
        self.refresh()

    def open_with(self, section: str | None = None, check: str | None = None, **kw):
        super().open_with(**kw)
        self._check = check                              # the data quality check to show (once)
        if section:
            self.tabs.set_current(section)
        if check and self.tabs.current == "quality":
            self.search.clear()
            self.refresh()
            self._check = None

    def refresh(self, *_, keep_prop: bool = False):
        super().refresh()
        tab = self.tabs.current
        info = next((s for s in SECTIONS if s[0] == tab), None)
        self.sec_title.setText(info[1] if info else "")
        self.sec_desc.setText(info[3] if info else "")
        cats = tab == "categories"
        self.stack.setCurrentIndex(1 if cats else 0)
        if cats:                                     # own editor (row-based properties), own buttons
            for b in (self.b_new, self.b_rename, self.b_active, self.b_merge):
                b.setVisible(False)
            self.categories.reload()
            return
        if not keep_prop:
            self._fill_prop()
        kind, q = self._kind(), picklists.key(self.search.text())
        similar = tab == "similar"
        quality = tab == "quality"
        self.b_new.setVisible(not similar and not quality)
        self.b_rename.setVisible(not similar and not quality)
        self.b_active.setVisible(not similar and not quality)
        self.b_merge.setVisible(similar)
        if quality:
            return self._fill_quality(q)
        if not kind:
            self._rows = []
            set_rows(self.table, [])
            return
        with self.ctx.scope() as s:
            if similar:
                groups = picklists.similar_groups(s, kind)
            else:
                rows = picklists.rows(s, kind)
        if similar:
            self.table.setHorizontalHeaderLabels(["Ad", "Kullanan ürün", "Grup"])
            self._rows = [dict(r, group=g) for g, grp in enumerate(groups, 1) for r in grp
                          if not q or any(q in picklists.key(x["name"]) for x in grp)]
            self.hint.show()
            self.hint.setText(f"{len(groups)} grup benzer ad bulundu. Bir satır seçip <b>Birleştir…</b> deyin: hangi "
                              "yazımın kalacağını seçersiniz, o gruptaki ürünlerin hepsi o yazıma geçer."
                              if groups else "Benzer ad yok — liste temiz.")
            set_rows(self.table, [[Cell(r["name"], bold=True), r["uses"], Cell(f"Grup {r['group']}", num=r["group"])]
                                  for r in self._rows], keys=list(range(len(self._rows))))
            return
        self.table.setHorizontalHeaderLabels(["Ad", "Kullanan ürün", "Durum"])
        self._rows = [r for r in rows if not q or q in picklists.key(r["name"])]
        self.hint.setText("")
        self.hint.hide()
        set_rows(self.table, [[r["name"], r["uses"],
                               Cell("hazır seçenek" if r["builtin"] else ("aktif" if r["active"] else "pasif"),
                                    tone=None if r["active"] else "muted")] for r in self._rows],
                 keys=list(range(len(self._rows))))
        self.table.empty_text = "Listede kayıt yok — Yeni ekle ile ekleyin"

    # ---- data quality
    def _fill_quality(self, q: str):
        from ...services import data_quality as dq
        cost = self.ctx.can("cost")
        with self.ctx.scope() as s:
            self._quality = dq.scan(s, with_price=cost)
            total = dq.active_count(s)
        checks = [c for c in dq.CHECKS if cost or c[0] != "price"]
        bad = {d["id"] for k, items in self._quality.items() for d in items if dq.SEVERITY[k] in ("danger", "warning")}
        found = sum(len(v) for k, v in self._quality.items() if cost or k != "price")
        pct = round(100 * (1 - found / (total * len(checks)))) if total else 100
        self.table.setHorizontalHeaderLabels(["Kontrol", "Ürün sayısı", "Önem"])
        self._rows = [{"key": k, "name": title, "uses": len(self._quality.get(k, [])), "sev": sev}
                      for k, title, sev, _ in checks if not q or q in picklists.key(title)]
        self.hint.show()
        self.hint.setText(f"Veri kalitesi <b>%{pct}</b> · {total} üründen <b>{total - len(bad)}</b> tanesi eksiksiz.")
        set_rows(self.table, [[Cell(r["name"], bold=bool(r["uses"])),
                               Cell(str(r["uses"]), tone=(r["sev"] if r["uses"] else "success"), num=r["uses"]),
                               Cell(SEV_TEXT[r["sev"]] if r["uses"] else "tamam", tone=r["sev"] if r["uses"] else "success")]
                              for r in self._rows], keys=list(range(len(self._rows))))
        self.table.empty_text = "Kontrol yok"
        if self._rows:
            first = next((i for i, r in enumerate(self._rows) if r["uses"]), 0)
            want = next((i for i, r in enumerate(self._rows) if r["key"] == getattr(self, "_check", None)), first)
            self.table.selectRow(next((n for n in range(self.table.rowCount()) if key_at(self.table, n) == want), 0))
        self._show_products()

    def _show_products(self):
        """Right side: the products of the selected value (lists) or of the selected check (data quality)."""
        r = self._selected()
        tab = self.tabs.current
        if r is None or tab == "similar":
            self._prods = []
            self.p_title.setText("Kullanan ürünler")
        elif tab == "quality":
            from ...services import data_quality as dq
            self._prods = self._quality.get(r["key"], [])
            self.p_title.setText(f"{r['name']} · {len(self._prods)} ürün — {dq.HINT[r['key']]}")
        else:
            with self.ctx.scope() as s:
                self._prods = picklists.products_using(s, self._kind(), r["name"])
            self.p_title.setText(f"'{r['name']}' kullanan makineler · {len(self._prods)}" if tab == "plate"
                                 else f"'{r['name']}' olan ekipman · {len(self._prods)}" if tab == "equipment"
                                 else f"'{r['name']}' kullanan ürünler · {len(self._prods)}")
        self.ptable.setHorizontalHeaderLabels(["Kod", "Marka", "Model", "Ekipman"] if tab == "equipment"
                                              else ["Stok kodu", "Marka", "Üretici kodu", "Ürün"])
        set_rows(self.ptable, [[Cell(d["sku"], bold=True), d["brand"] or "—", "" if d["code"] == d["sku"] else d["code"], d["name"]]
                               for d in self._prods], keys=[d["id"] for d in self._prods])
        self.ptable.empty_text = "Ürün yok" if r is not None else "Soldan bir satır seçin"

    def _edit_product(self, *_):
        if self.tabs.current == "plate":             # the right side lists machines there, not products
            return
        pid = selected_key(self.ptable)
        if self.tabs.current == "equipment":         # equipment: open it on its page
            if pid is not None:
                self.ctx.navigate.emit("equipment", {"id": pid})
            return
        if pid is None:
            return
        from ..dialogs import ProductDialog
        if ProductDialog(self.ctx, pid, self).exec():
            self.ctx.data_changed.emit()
            self.refresh(keep_prop=True)

    def _selected(self) -> dict | None:
        i = selected_key(self.table)
        return self._rows[i] if i is not None and i < len(self._rows) else None

    # ---- actions
    def add(self):
        kind = self._kind()
        if not kind:
            return
        text, ok = QInputDialog.getText(self, "Listeye ekle", "Yeni ad:")
        if not ok or not text.strip():
            return
        try:
            with self.ctx.scope() as s:
                name = picklists.add(s, kind, text, self.ctx.username)
        except picklists.SimilarExists as e:
            if QMessageBox.question(self, "Benzer kayıt var",
                                    f"Listede benzer kayıt var: {', '.join(e.similar)}\n\nAynı şeyse eklemeyin. "
                                    f"'{text.strip()}' gerçekten farklı mı, yine de eklensin mi?") \
                    != QMessageBox.StandardButton.Yes:
                return
            with self.ctx.scope() as s:
                name = picklists.add(s, kind, text, self.ctx.username, confirm_similar=True)
        except picklists.PickListError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok(f"'{name}' listeye eklendi")
        self.refresh(keep_prop=True)

    def rename(self):
        r = self._selected()
        if not r or self.tabs.current in ("similar", "quality") or not self.can_edit:
            return
        new, ok = QInputDialog.getText(self, "Yazımı düzelt", f"'{r['name']}' için doğru yazım "
                                       f"({r['uses']} ürün güncellenir):", text=r["name"])
        if not ok or new.strip() == r["name"]:
            return
        try:
            with self.ctx.scope() as s:
                picklists.rename(s, self._kind(), r["name"], new, self.ctx.username)
        except picklists.PickListError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok("Düzeltildi")
        self.ctx.data_changed.emit()
        self.refresh(keep_prop=True)

    def toggle(self):
        r = self._selected()
        if not r:
            return self.ctx.warn("Önce listeden bir satır seçin")
        try:
            with self.ctx.scope() as s:
                picklists.set_active(s, self._kind(), r["name"], not r["active"], self.ctx.username)
        except picklists.PickListError as e:
            return self.ctx.fail(str(e))
        self.refresh(keep_prop=True)

    def merge(self):
        r = self._selected()
        if not r:
            return self.ctx.warn("Önce birleştirilecek gruptan bir satır seçin")
        group = [x for x in self._rows if x["group"] == r["group"]]
        names = [x["name"] for x in group]
        keep, ok = QInputDialog.getItem(self, "Birleştir", "Hangi yazım kalsın? (diğerlerini kullanan ürünler bu "
                                        "yazıma geçer)", [f"{x['name']}   ({x['uses']} ürün)" for x in group], 0, False)
        if not ok:
            return
        keep = names[[f"{x['name']}   ({x['uses']} ürün)" for x in group].index(keep)]
        others = [n for n in names if n != keep]
        if QMessageBox.question(self, "Birleştir", f"{', '.join(others)} → {keep}\n\nBu adları kullanan ürünler "
                                f"'{keep}' olur ve diğer yazımlar listeden çıkar. Devam edilsin mi?") \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                n = picklists.merge(s, self._kind(), keep, others, self.ctx.username)
        except picklists.PickListError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok(f"Birleştirildi: {n} ürün '{keep}' yazımına geçti")
        self.ctx.data_changed.emit()
        self.refresh(keep_prop=True)
