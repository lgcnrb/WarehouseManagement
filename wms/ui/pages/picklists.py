# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Shared lists: brands, suppliers and technical values in one place. The product form only picks from these lists, so
the same name is never written two ways. The Similar names tab merges the look-alikes already in the data."""
from PyQt6.QtCore import QSettings, QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem, QMessageBox,
                             QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from ...config import APP_ORG
from ...services import picklists
from ..base import MIN_STRETCH_COL, Cell, Page, make_table, selected_key, set_rows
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
        self.setFixedWidth(254)
        self.setIconSize(QSize(18, 18))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)      # the whole title is above the list and in the tooltip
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


LEFT_W, RIGHT_W, GAP = 386, 200, 14      # the least width of the two tables (the left one grows with its columns)
SEV_TEXT = {"danger": "düzeltilmeli", "warning": "tamamlanmalı", "muted": "önerilir"}


class _OneLine(QLabel):
    """One line; a text that does not fit ends with … (the whole text is in the tooltip). It never asks for width."""

    def __init__(self):
        super().__init__()
        self.setStyleSheet("font-weight:700;")
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _e):                    # noqa: N802 (Qt name)
        from PyQt6.QtGui import QPainter
        from ..theme import T, qcolor
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        self.setToolTip("" if text == self.text() else self.text())
        p = QPainter(self)
        p.setPen(qcolor(T.c["text"]))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        p.end()


class _SteadyHint(QLabel):
    """As high as its longest text needs at this width, whichever text is shown: what is below never moves."""

    def __init__(self, texts: list[str]):
        super().__init__()
        self.texts = texts
        self.setProperty("muted", True)
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignTop)

    def fit(self):
        from ...i18n import t
        box = lambda x: self.fontMetrics().boundingRect(0, 0, max(1, self.width() - 4), 1000, Qt.TextFlag.TextWordWrap, t(x))
        self.setFixedHeight(max(box(x).height() for x in self.texts) + 4)

    def resizeEvent(self, e):                    # noqa: N802 (Qt name)
        super().resizeEvent(e)
        self.fit()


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
        head = QHBoxLayout()                         # the actions are here: beside the search box they overlap it
        head.addWidget(self.sec_title)
        head.addStretch(1)
        for b in (self.b_new, self.b_rename, self.b_active, self.b_merge):
            head.addWidget(b)
        right.addLayout(head)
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
        self.prop.setMinimumWidth(220)
        self.prop.setMaxVisibleItems(20)
        self.prop.currentIndexChanged.connect(lambda *_: self.refresh(keep_prop=True))
        self.search = search_edit("Ara…")
        self.search.changed.connect(lambda *_: self.refresh(keep_prop=True))
        self.prop_lbl = label("Liste", muted=True)
        bar.addWidget(self.prop_lbl)
        bar.addWidget(self.prop)
        bar.addWidget(self.search, 1)
        lv.addLayout(bar)
        self.card = Card()
        self.hint = label("", muted=True, wrap=True)
        self.card.body.addWidget(self.hint)
        split = QHBoxLayout()
        split.setSpacing(GAP)
        self.table = make_table(["Ad", "Kullanım", "Durum"], stretch=0, keep=[1, 2])      # "tamam" / "tamamlanmalı": never cut
        self.table.setSortingEnabled(False)        # rows come in their meaningful order (A→Z / checks by severity)
        self.table.doubleClicked.connect(lambda *_: self.rename())
        self.table.itemSelectionChanged.connect(self._show_products)
        split.addWidget(self.table, 1)
        # right: the products of the selected value / check — double click opens the product form
        side = QWidget()
        pbox = QVBoxLayout(side)
        pbox.setContentsMargins(0, 0, 0, 0)
        pbox.setSpacing(6)
        from ...services.data_quality import HINT
        self.p_title = _OneLine()
        self.p_hint = _SteadyHint(list(HINT.values()))
        pbox.addWidget(self.p_title)
        pbox.addWidget(self.p_hint)
        self.ptable = make_table(["Stok kodu", "Ürün", "Marka", "Üretici kodu"], stretch=1, keep=[0])
        self.ptable.doubleClicked.connect(self._edit_product)
        self.ptable.empty_text = "Soldan bir satır seçin"
        pbox.addWidget(self.ptable, 1)
        split.addWidget(side, 1)
        for w in (self.table, side):                 # the width never depends on the text: no jumping between rows
            w.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
            w.setMinimumWidth(LEFT_W if w is self.table else RIGHT_W)
        self.card.body.addLayout(split, 1)
        lv.addWidget(self.card, 1)
        self.card.installEventFilter(self)           # its width decides how much the left table may ask for
        self._rows: list[dict] = []
        self._quality: dict[str, list[dict]] = {}
        self._prods: list[dict] = []
        self._filling = False                        # the rows are being replaced: selection signals mean nothing
        self._shown: tuple | None = None             # (section, list) whose rows are in the table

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
        self.search.clear()                          # a search belongs to its own list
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
            if not self.categories.edited():         # a change made elsewhere must not throw away what is being typed
                self.categories.reload()
            return
        if not keep_prop:
            self._fill_prop()
        kind, q = self._kind(), picklists.key(self.search.text())
        similar, quality = tab == "similar", tab == "quality"
        for b in (self.b_new, self.b_rename, self.b_active):
            b.setVisible(not similar and not quality)
        self.b_merge.setVisible(similar)
        fill = (self._quality_rows if quality else self._no_rows if not kind
                else self._similar_rows if similar else self._value_rows)
        self._replace((tab, kind), *fill(kind, q))

    def _replace(self, shown: tuple, head: list[str], rows: list[dict], cells: list[list], hint: str, empty: str):
        """Puts new rows into the table. In the same list the selected value stays selected, wherever it is now; another
        list starts clean, so nothing of the previous one (products, title, hint) is left."""
        ident = lambda r: r.get("key") or r["name"]
        was = self._selected() if shown == self._shown else None
        self._filling = True
        try:
            self.table.clearSelection()
            self.table.setHorizontalHeaderLabels(head)
            self.table.empty_text = empty
            self._rows, self._shown = rows, shown
            set_rows(self.table, cells, keys=list(range(len(rows))))
            self._fit_left()
            self.table.setCurrentItem(None)          # Qt selects a neighbour when the selected row disappears: a
            self.table.clearSelection()              # button would then change something nobody has chosen
            want = getattr(self, "_check", None) or (ident(was) if was else None)
            row = next((i for i, r in enumerate(rows) if ident(r) == want), None)
            if row is None and shown[0] == "quality" and rows:
                row = next((i for i, r in enumerate(rows) if r["uses"]), 0)
            if row is not None:
                self.table.selectRow(row)            # not sorted: the table's row is the row of the list
                self.table.scrollToItem(self.table.item(row, 0))
        finally:
            self._filling = False
        self.hint.setText(hint)
        self.hint.setVisible(bool(hint))
        self._show_products()

    def _fit_left(self):
        """Room for the name, the two whole columns and the scroll bar, in every language and font."""
        t = self.table
        need = sum(max(t.sizeHintForColumn(c), t.horizontalHeader().sectionSizeHint(c)) for c in (1, 2))
        want = max(LEFT_W, MIN_STRETCH_COL + need + t.verticalScrollBar().sizeHint().width() + 2 * t.frameWidth() + 4)
        m = self.card.body.parentWidget().layout().contentsMargins()
        room = self.card.width() - m.left() - m.right() - GAP - RIGHT_W
        t.setMinimumWidth(min(want, max(RIGHT_W, room)))     # in a very small window it scrolls; it never lies under the other

    def eventFilter(self, obj, event):               # noqa: N802 (Qt name)
        from PyQt6.QtCore import QEvent
        if obj is getattr(self, "card", None) and event.type() == QEvent.Type.Resize:
            self._fit_left()
        return super().eventFilter(obj, event)

    def _no_rows(self, _kind: str, _q: str):
        return (["Ad", "Kullanım", "Durum"], [], [], "",
                "Metin türünde teknik özellik yok. Önce Kategoriler bölümünde ekleyin")

    def _value_rows(self, kind: str, q: str):
        with self.ctx.scope() as s:
            rows = [r for r in picklists.rows(s, kind) if not q or q in picklists.key(r["name"])]
        return (["Ad", "Kullanım", "Durum"], rows,
                [[r["name"], r["uses"], Cell("hazır seçenek" if r["builtin"] else ("aktif" if r["active"] else "pasif"),
                                             tone=None if r["active"] else "muted")] for r in rows],
                "", "Aramaya uyan kayıt yok" if q else "Listede kayıt yok — Yeni ekle ile ekleyin")

    def _similar_rows(self, kind: str, q: str):
        with self.ctx.scope() as s:
            groups = picklists.similar_groups(s, kind)
        rows = [dict(r, group=g) for g, grp in enumerate(groups, 1) for r in grp
                if not q or any(q in picklists.key(x["name"]) for x in grp)]
        hint = (f"{len(groups)} grup benzer ad bulundu. Bir satır seçip <b>Birleştir…</b> deyin: hangi "
                "yazımın kalacağını seçersiniz, o gruptaki ürünlerin hepsi o yazıma geçer."
                if groups else "Benzer ad yok — liste temiz.")
        return (["Ad", "Kullanım", "Grup"], rows,
                [[Cell(r["name"], bold=True), r["uses"], Cell(f"Grup {r['group']}", num=r["group"])] for r in rows],
                hint, "Aramaya uyan kayıt yok" if q and groups else "Benzer ad yok")

    # ---- data quality
    def _quality_rows(self, _kind: str, q: str):
        from ...services import data_quality as dq
        cost = self.ctx.can("cost")
        with self.ctx.scope() as s:
            self._quality = dq.scan(s, with_price=cost)
            total = dq.active_count(s)
        checks = [c for c in dq.CHECKS if cost or c[0] != "price"]
        bad = {d["id"] for k, items in self._quality.items() for d in items if dq.SEVERITY[k] in ("danger", "warning")}
        found = sum(len(v) for k, v in self._quality.items() if cost or k != "price")
        pct = round(100 * (1 - found / (total * len(checks)))) if total else 100
        rows = [{"key": k, "name": title, "uses": len(self._quality.get(k, [])), "sev": sev}
                for k, title, sev, _ in checks if not q or q in picklists.key(title)]
        return (["Kontrol", "Ürün", "Önem"], rows,
                [[Cell(r["name"], bold=bool(r["uses"])),
                  Cell(str(r["uses"]), tone=(r["sev"] if r["uses"] else "success"), num=r["uses"]),
                  Cell(SEV_TEXT[r["sev"]] if r["uses"] else "tamam", tone=r["sev"] if r["uses"] else "success")]
                 for r in rows],
                f"Veri kalitesi <b>%{pct}</b> · {total} üründen <b>{total - len(bad)}</b> tanesi eksiksiz.",
                "Aramaya uyan kayıt yok")

    def _show_products(self):
        """Right side: the products of the selected value (lists) or of the selected check (data quality)."""
        if self._filling:
            return
        r = self._selected()
        tab, kind = self._shown or (self.tabs.current, self._kind())
        what = kind if tab == "similar" else tab
        self.b_rename.setEnabled(self.can_edit and r is not None)
        self.b_active.setEnabled(self.can_edit and r is not None)
        self.b_merge.setEnabled(self.can_edit and r is not None)
        self.b_active.setText("Aktif yap" if r is not None and r.get("active") is False else "Pasif yap")
        head = (["Hat / bölüm", "Makine", "Üretici", "Model"] if what == "plate" else
                ["Kod", "Ekipman", "Marka", "Model"] if what == "equipment" else
                ["Stok kodu", "Ürün", "Marka", "Üretici kodu"])
        hint, empty = "", "Ürün yok"
        if r is None:
            self._prods, title, empty = [], "", "Soldan bir satır seçin"
        elif tab == "quality":
            from ...services import data_quality as dq
            self._prods = self._quality.get(r["key"], [])
            title, hint = f"{r['name']} · {len(self._prods)} ürün", dq.HINT[r["key"]]
            empty = "Bu kontrolde eksik ürün yok"
        else:
            with self.ctx.scope() as s:
                self._prods = picklists.products_using(s, kind, r["name"])
            title = (f"'{r['name']}' kullanan makineler · {len(self._prods)}" if tab == "plate"
                     else f"'{r['name']}' olan ekipman · {len(self._prods)}" if tab == "equipment"
                     else f"'{r['name']}' kullanan ürünler · {len(self._prods)}")
            empty = "Makine yok" if tab == "plate" else "Ekipman yok" if tab == "equipment" else "Ürün yok"
        self.p_title.setText(title or ("Makineler" if what == "plate" else "Ekipman" if what == "equipment"
                                       else "Kullanan ürünler"))
        self.p_hint.setText(hint)
        self.p_hint.setVisible(tab == "quality")
        self.ptable.setToolTip("" if what == "plate" else "Çift tıklayın: ekipman açılır" if what == "equipment"
                               else "Çift tıklayın: ürün formu açılır, eksiği tamamlayın")
        self.ptable.setHorizontalHeaderLabels(head)
        self.ptable.empty_text = empty
        same = (tab, kind, r and (r.get("key") or r["name"]))
        set_rows(self.ptable, [[Cell(d["sku"], bold=True), d["name"], d["brand"] or "—",
                                "" if d["code"] == d["sku"] else d["code"]] for d in self._prods],
                 keys=[d["id"] for d in self._prods], preserve_selection=same == getattr(self, "_shown_value", None))
        if same != getattr(self, "_shown_value", None):
            self.ptable.clearSelection()
            self.ptable.scrollToTop()
        self._shown_value = same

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
