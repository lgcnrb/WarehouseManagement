# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Equipment register (information only): who has what, what is where, label codes, dates, calibration, photos."""
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QDialog, QFormLayout, QGridLayout,
                             QHBoxLayout, QLabel, QLineEdit, QScrollArea, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from ...services import equipment as eq, picklists
from .. import icons
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ...i18n import t as tr
from ..theme import T
from ..widgets import Card, KpiCard, Segmented, button, dialog_header, divider, label, no_wheel, search_edit

NO_DATE = QDate(1752, 9, 14)


def date_box(tip: str = "") -> QDateEdit:
    """Optional date: '—' when empty."""
    d = QDateEdit()
    d.setCalendarPopup(True)
    d.setDisplayFormat("dd.MM.yyyy")
    d.setMinimumDate(NO_DATE)
    d.setSpecialValueText("—")
    d.setDate(NO_DATE)
    d.setMinimumHeight(36)
    if tip:
        d.setToolTip(tip)
    return d


def date_value(d: QDateEdit):
    return None if d.date() == NO_DATE else d.date().toPyDate()


def set_date(d: QDateEdit, v):
    d.setDate(QDate(v.year, v.month, v.day) if v else NO_DATE)


def cal_text(r: dict) -> str:
    if not r["cal_next"]:
        return "—"
    left = r["cal_days_left"]
    return f"{r['cal_next']:%d.%m.%Y}" + ("" if left is None else f" · {-left} gün geçti" if left < 0
                                         else " · bugün" if left == 0 else f" · {left} gün" if r["cal_status"] else "")


def cal_cell(r: dict):
    if not r["cal_next"]:
        return "—"
    left = r["cal_days_left"]
    return Cell(f"{r['cal_next']:%d.%m.%Y}", tone={"GECİKTİ": "danger", "YAKLAŞIYOR": "warning"}.get(r["cal_status"]),
                num=left if left is not None else 99999)


STATUS_TONE = {"KULLANIMDA": "success", "ARIZALI": "danger", "BAKIMDA": "warning", "HURDA": "muted"}


class EquipmentDialog(QDialog):
    """Wide: the equipment | who / where and calibration | photos, side by side."""

    def __init__(self, ctx, data: dict | None = None, parent=None):
        super().__init__(parent)
        from ..pick_combo import PickCombo
        from ..product_parts import PhotoSlot
        self.ctx, self.data = ctx, data
        self.setWindowTitle("Ekipmanı düzenle" if data else "Yeni ekipman")
        area = (parent.screen() if parent else self.screen()).availableGeometry()
        self.resize(min(860, area.width() - 40), min(680, area.height() - 60))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(self.windowTitle(),
                                    "Kimde, nerede, kalibrasyon tarihleri ve fotoğraflar (yalnız bilgi, stoğu etkilemez)",
                                    "tool"))
        self.code, self.name, self.model, self.serial = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.cert, self.note = QLineEdit(), QLineEdit()
        for w in (self.code, self.name, self.model, self.serial, self.cert, self.note):
            w.setMinimumHeight(36)
        self.code.setPlaceholderText("Boş bırakılırsa verilir, örn. EKP-0012")
        self.code.setToolTip("Ekipmanın üzerindeki etiketin kodu; okutunca bu kayıt bulunur")
        self.name.setPlaceholderText("örn. Dijital kumpas 150 mm, Alyan seti, Falçata")
        self.serial.setPlaceholderText("Seri no")
        self.cert.setPlaceholderText("Kalibrasyon sertifika no")
        self.note.setPlaceholderText("Not (isteğe bağlı)")
        self.type = PickCombo(ctx, picklists.EQ_TYPE)
        self.brand = PickCombo(ctx, picklists.BRAND)
        self.person = PickCombo(ctx, picklists.PERSON, none_text="— kimsede değil —")
        self.person.setToolTip("Kullanıcılar ve eklenen kişiler; + ile listeye yeni ad eklenir")
        self.place = PickCombo(ctx, picklists.EQ_PLACE, none_text="— seçin —")
        self.place.setToolTip("Depo, atölye, hat / makine; + ile yeni yer eklenir")
        self.qty = QSpinBox()
        self.qty.setRange(1, 100000)
        self.qty.setMinimumHeight(36)
        self.status = QComboBox()
        self.status.setMinimumHeight(36)
        for k, v in eq.STATUS.items():
            self.status.addItem(v, k)
        self.acquired = date_box("Alındığı / teslim edildiği tarih")
        self.cal_last, self.cal_next = date_box("Son kalibrasyon tarihi"), date_box("Bu tarih yaklaşınca zil uyarır")
        no_wheel(self.qty, self.status, self.acquired, self.cal_last, self.cal_next)
        self.cal_on = QCheckBox("Kalibrasyonu var")
        self.cal_on.toggled.connect(self._cal_toggle)
        if data:
            self.code.setText(data["code"])
            self.name.setText(data["name"])
            self.type.set_value(data["type"])
            self.brand.set_value(data["brand"])
            self.model.setText(data["model"])
            self.serial.setText(data["serial"])
            self.qty.setValue(data["qty"])
            self.person.set_value(data["person"])
            self.place.set_value(data["place"])
            self.status.setCurrentIndex(max(0, self.status.findData(data["status"])))
            set_date(self.acquired, data["acquired"])
            set_date(self.cal_last, data["cal_last"])
            set_date(self.cal_next, data["cal_next"])
            self.cert.setText(data["cal_cert"])
            self.note.setText(data["note"])
        self.cal_on.setChecked(bool(data and (data["cal_next"] or data["cal_last"] or data["cal_cert"])))
        self._cal_toggle(self.cal_on.isChecked())

        tabs = QTabWidget()
        lay.addWidget(tabs, 1)
        g1 = QWidget()
        g1.setObjectName("scrollBody")
        v1 = QVBoxLayout(g1)
        v1.setContentsMargins(2, 12, 8, 6)
        c1 = Card("Ekipman bilgileri", icon_name="tool")
        f1 = QFormLayout()
        f1.setVerticalSpacing(9)
        f1.setHorizontalSpacing(18)
        f1.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        for lb, w in (("Etiket kodu", self.code), ("Ad *", self.name), ("Tür", self.type), ("Marka", self.brand),
                      ("Model", self.model), ("Seri no", self.serial), ("Adet", self.qty), ("Durum", self.status),
                      ("Not", self.note)):
            f1.addRow(lb, w)
        c1.body.addLayout(f1)
        v1.addWidget(c1)
        v1.addStretch(1)

        assignment = QWidget()
        assignment.setObjectName("scrollBody")
        mid = QVBoxLayout(assignment)
        mid.setContentsMargins(2, 12, 8, 6)
        mid.setSpacing(12)
        g2 = Card("Kimde / nerede", icon_name="pin")
        f2 = QFormLayout()
        f2.setVerticalSpacing(10)
        f2.setHorizontalSpacing(18)
        f2.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        f2.addRow("Kimde", self.person)
        f2.addRow("Nerede", self.place)
        f2.addRow("Alış / teslim", self.acquired)
        g2.body.addLayout(f2)
        mid.addWidget(g2)
        g3 = Card("Kalibrasyon", icon_name="clock")
        f3 = QFormLayout()
        f3.setVerticalSpacing(10)
        f3.setHorizontalSpacing(18)
        f3.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        f3.addRow("", self.cal_on)
        f3.addRow("Yapıldığı tarih", self.cal_last)
        nrow = QHBoxLayout()
        nrow.addWidget(self.cal_next, 1)
        for text, months in (("+6 ay", 6), ("+1 yıl", 12), ("+2 yıl", 24)):
            b = button(text, tip="Son kalibrasyondan itibaren")
            b.clicked.connect(lambda _=False, m=months: self._plus(m))
            nrow.addWidget(b)
            self._cal_widgets.append(b)
        f3.addRow("Sonraki tarih", nrow)
        f3.addRow("Sertifika no", self.cert)
        self._cal_toggle(self.cal_on.isChecked())
        g3.body.addLayout(f3)
        mid.addWidget(g3)
        mid.addStretch(1)

        g4 = QWidget()
        g4.setObjectName("scrollBody")
        v4 = QVBoxLayout(g4)
        v4.setContentsMargins(2, 12, 8, 6)
        c4 = Card("Fotoğraflar", icon_name="box")
        grid = QGridLayout()
        grid.setSpacing(10)
        names = (data or {}).get("photos", [])
        self.slots = []
        for i in range(eq.MAX_PHOTOS):
            name = names[i] if i < len(names) else ""
            slot = PhotoSlot(f"Fotoğraf {i + 1}", eq.photo_path(name), size=(170, 128), what="Ekipman fotoğrafı")
            slot.name = name
            self.slots.append(slot)
            grid.addWidget(slot, i // 2, i % 2)
        c4.body.addLayout(grid)
        v4.addWidget(c4)
        v4.addStretch(1)
        for title, ic_name, page in (("Ekipman", "tool", g1), ("Takip", "pin", assignment), ("Fotoğraflar", "box", g4)):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            idx = tabs.addTab(scroll, title)
            tabs.setTabIcon(idx, icons.icon(ic_name, T.c["muted"], 15))
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.addStretch(1)
        c = button("Vazgeç")
        c.clicked.connect(self.reject)
        ok = button("Kaydet", "check", variant="primary", tip="Ekipmanı kaydet  (Ctrl+S)")
        ok.clicked.connect(self.save)
        row.addWidget(c)
        row.addWidget(ok)
        lay.addLayout(row)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.save)
        self.saved_id = None

    @property
    def _cal_widgets(self) -> list:
        if not hasattr(self, "_cw"):
            self._cw = [self.cal_last, self.cal_next, self.cert]
        return self._cw

    def _cal_toggle(self, on: bool):
        for w in self._cal_widgets:
            w.setEnabled(on)

    def _plus(self, months: int):
        base = self.cal_last.date() if self.cal_last.date() != NO_DATE else QDate.currentDate()
        self.cal_next.setDate(base.addMonths(months))

    def save(self):
        cal = self.cal_on.isChecked()
        data = {"code": self.code.text(), "name": self.name.text(), "type": self.type.value(),
                "brand": self.brand.value(), "model": self.model.text(), "serial": self.serial.text(),
                "qty": self.qty.value(), "person": self.person.value(), "place": self.place.value(),
                "status": self.status.currentData(), "acquired": date_value(self.acquired),
                "cal_last": date_value(self.cal_last) if cal else None,
                "cal_next": date_value(self.cal_next) if cal else None, "cal_cert": self.cert.text() if cal else "",
                "note": self.note.text()}
        keep = [s.name for s in self.slots if s.name and s.new is False]
        add = [s.new for s in self.slots if s.new not in (False, None)]
        try:
            with self.ctx.scope() as s:
                e = eq.save(s, self.data["id"] if self.data else None, data, self.ctx.username)
                if add or len(keep) != len((self.data or {}).get("photos", [])):
                    eq.set_photos(s, e.id, keep, add, self.ctx.username)
                self.saved_id = e.id
        except eq.EquipmentError as ex:
            self.err.setText(str(ex))
            return
        self.accept()


class EquipmentPage(Page):
    title = "Ekipman"
    subtitle = "Kimde ne var, nerede ne var · etiket kodu, tarihler, kalibrasyon, fotoğraf (yalnız bilgi, stoğu etkilemez)"
    INFO = ("Kimde", "Nerede", "Adet", "Durum", "Alış / teslim", "Son kalibrasyon", "Sonraki kalibrasyon",
            "Sertifika no", "Not")
    VIEWS = [("all", "Tümü"), ("person", "Kimde ne var"), ("place", "Nerede ne var"), ("cal", "Kalibrasyon")]

    def __init__(self, ctx):
        super().__init__(ctx)
        edit = ctx.can("catalog")
        kp = QGridLayout()
        kp.setSpacing(12)
        self.k_total = KpiCard("Toplam ekipman", "tool", "primary")
        self.k_total.set_clickable(lambda: self.view.set_current("all"))
        self.k_person = KpiCard("Kişilerde", "users", "success")
        self.k_person.set_clickable(lambda: self.view.set_current("person"))
        self.k_broken = KpiCard("Arızalı / bakımda", "alert", "warning")
        self.k_cal = KpiCard("Kalibrasyon", "clock", "danger")
        self.k_cal.set_clickable(lambda: self.view.set_current("cal"))
        for i, k in enumerate((self.k_total, self.k_person, self.k_broken, self.k_cal)):
            kp.addWidget(k, 0, i)
        self.body.addLayout(kp)
        self.view = Segmented(self.VIEWS, "all")
        self.view.changed.connect(lambda *_: self._view_changed())
        self.body.addWidget(self.view)
        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row, 1)

        left = Card("Ekipman listesi", "Etiketi okutun ya da arayın; çift tıklayınca düzenlenir" if edit
                    else "Etiketi okutun ya da arayın", icon_name="tool")
        top = QHBoxLayout()
        self.search = search_edit("Kod, ad, seri no, model ara…")
        self.search.changed.connect(self.refresh)
        top.addWidget(self.search, 1)
        self.who = QComboBox()                          # person / place filter of the two views
        self.who.setMinimumWidth(130)
        self.who.currentIndexChanged.connect(lambda *_: self._fill() if not self._filling else None)
        top.addWidget(self.who)
        self.f_type = QComboBox()
        self.f_type.setMinimumWidth(120)
        self.f_type.currentIndexChanged.connect(lambda *_: self._fill() if not self._filling else None)
        no_wheel(self.who, self.f_type)
        top.addWidget(self.f_type)
        self.scrap = QCheckBox("Hurdalar")
        self.scrap.setToolTip("Hurdaya ayrılanları da göster")
        self.scrap.toggled.connect(lambda *_: self._fill())
        top.addWidget(self.scrap)
        left.body.addLayout(top)
        self.sum = label("", muted=True)
        left.body.addWidget(self.sum)
        self.table = make_table(["Kod", "Ekipman", "Kimde · nerede", "Kalibrasyon"], stretch=1, keep=[0, 3])
        self.table.itemSelectionChanged.connect(self._show)
        self.table.doubleClicked.connect(lambda *_: self.edit() if edit else None)
        left.body.addWidget(self.table, 1)
        bl = QHBoxLayout()
        left.body.addLayout(bl)                         # attached first: the buttons get a parent right away
        self.edit_btn = None
        for text, ic, fn in (("Yeni ekipman", "plus", self.new), ("Düzenle", "edit", self.edit)):
            if not edit:                                # viewing only: no buttons at all
                continue
            b = button(text, ic, variant="primary" if text == "Yeni ekipman" else "")
            b.clicked.connect(fn)
            if text == "Düzenle":
                b.setEnabled(False)
                self.edit_btn = b
            bl.addWidget(b)
        bl.addStretch(1)
        self.label_btn = None
        if ctx.can("labels"):
            lb = button("Etiket bas", "printer", tip="Seçili ekipmana küçük QR etiketi; içeriği Etiketler sayfasında seçilir")
            lb.setEnabled(False)
            lb.clicked.connect(self.print_label)
            self.label_btn = lb
            bl.addWidget(lb)
        row.addWidget(left, 2)

        right = Card("Ayrıntı", "Bilgiler, fotoğraflar ve geçmiş", icon_name="info")
        self.head = label("Soldan bir ekipman seçin", h2=True)
        right.body.addWidget(self.head)
        self.head_sub = label("", muted=True, wrap=True)
        right.body.addWidget(self.head_sub)
        self.pics = QHBoxLayout()
        self.pics.setSpacing(8)
        self.pic_labels = []                            # fixed labels: only the image changes (no leftovers)
        for _ in range(eq.MAX_PHOTOS):
            pic = QLabel()
            pic.setCursor(Qt.CursorShape.PointingHandCursor)
            pic.setToolTip("Büyütmek için tıklayın")
            pic.hide()
            self.pics.addWidget(pic)
            self.pic_labels.append(pic)
        self.pics.addStretch(1)
        right.body.addLayout(self.pics)
        self.info = QFormLayout()
        self.info.setVerticalSpacing(6)
        right.body.addLayout(self.info)
        self.info_rows = {}                             # fixed rows: only their text and visibility change
        for k in self.INFO:
            val = label("", wrap=True)
            val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.info.addRow(label(k, muted=True), val)
            self.info_rows[k] = val
        right.body.addWidget(label("Geçmiş", muted=True))
        from PyQt6.QtWidgets import QScrollArea
        self.hist = label("", wrap=True)               # wrapping lines: nothing is cut in a narrow panel
        self.hist.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.hist.setTextFormat(Qt.TextFormat.RichText)
        box = QScrollArea()
        box.setWidgetResizable(True)
        box.setFrameShape(QScrollArea.Shape.NoFrame)
        box.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        box.setWidget(self.hist)
        right.body.addWidget(box, 1)
        right.setMaximumWidth(380)                       # the list gets the room: its columns stay whole
        row.addWidget(right, 1)
        self._filling = False
        self.rows: list[dict] = []
        self.shown: list[dict] = []

    # ---- data
    def open_with(self, **kw):
        super().open_with(**kw)
        if kw.get("view"):
            self.view.set_current(kw["view"], emit=False)
        self._open_id = kw.get("id")
        self._dirty = True

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            self.rows = eq.list_equipment(s)
        st = eq.summary(self.rows)
        self.k_total.set(str(st["total"]), f"{st['pieces']} adet")
        self.k_person.set(str(st["person"]), "zimmetli / kişilerde" if st["person"] else "kimsede değil")
        self.k_broken.set(str(st["broken"]), "ilgilenilmeli" if st["broken"] else "tümü kullanımda",
                          "danger" if st["broken"] else "success")
        cal_alerts = st["cal_late"] + st["cal_soon"]
        cal_sub = (f"{st['cal_late']} gecikti · {st['cal_soon']} yaklaşıyor" if st["cal_late"] and st["cal_soon"]
                   else f"{st['cal_late']} gecikti" if st["cal_late"]
                   else f"{st['cal_soon']} yaklaşıyor" if st["cal_soon"] else "geciken yok")
        self.k_cal.set(str(cal_alerts), cal_sub, "danger" if st["cal_late"] else "warning" if st["cal_soon"] else "success")
        parts = [f"{st['total']} kayıt · {st['pieces']} adet", f"{st['person']} tanesi kişilerde"]
        if st["broken"]:
            parts.append(f"{st['broken']} arızalı / bakımda")
        if st["cal_late"]:
            parts.append(f"kalibrasyonu geçen {st['cal_late']}")
        if st["cal_soon"]:
            parts.append(f"kalibrasyonu yaklaşan {st['cal_soon']}")
        self.sum.setText(" · ".join(parts))
        self._view_changed(keep=True)

    def _view_changed(self, keep: bool = False):
        v = self.view.current
        cur = self.who.currentData() if keep else None
        cur_type = self.f_type.currentData()
        self._filling = True
        self.who.clear()
        if v in ("person", "place"):
            counts: dict[str, int] = {}
            for r in self.rows:
                if r["status"] != "HURDA" and r[v]:
                    counts[r[v]] = counts.get(r[v], 0) + 1
            self.who.addItem("Tüm kişiler" if v == "person" else "Tüm yerler", "")
            for n in sorted(counts, key=picklists.key):
                self.who.addItem(f"{n} ({counts[n]})", n)
            self.who.setCurrentIndex(max(0, self.who.findData(cur or "")))
        self.who.setVisible(v in ("person", "place"))
        types = sorted({r["type"] for r in self.rows if r["type"]}, key=picklists.key)
        self.f_type.clear()
        self.f_type.addItem("Tüm türler", "")
        for x in types:
            self.f_type.addItem(x, x)
        self.f_type.setCurrentIndex(max(0, self.f_type.findData(cur_type or "")))
        self._filling = False
        self._fill()

    def _fill(self):
        v, who, typ = self.view.current, self.who.currentData() or "", self.f_type.currentData() or ""
        q = picklists.key(self.search.text())
        cur = getattr(self, "_open_id", None) or selected_key(self.table)
        self._open_id = None
        out = []
        for r in self.rows:
            if r["status"] == "HURDA" and not self.scrap.isChecked():
                continue
            if v in ("person", "place") and (not r[v] or (who and r[v] != who)):
                continue
            if v == "cal" and not r["cal_next"]:
                continue
            if typ and r["type"] != typ:
                continue
            if q and not any(q in picklists.key(r[k] or "") for k in ("code", "name", "serial", "model", "brand",
                                                                     "person", "place", "type")):
                continue
            out.append(r)
        if v == "person":
            out.sort(key=lambda r: (picklists.key(r["person"]), r["code"]))
        elif v == "place":
            out.sort(key=lambda r: (picklists.key(r["place"]), r["code"]))
        elif v == "cal":
            out.sort(key=lambda r: r["cal_next"])
        self.shown = out
        set_rows(self.table, [[Cell(r["code"], bold=True), self._name_cell(r),
                               " · ".join(tr(x) for x in (r["person"], r["place"]) if x) or "—", cal_cell(r)] for r in out],
                 [r["id"] for r in out])
        self.table.empty_text = ("Ekipman yok — 'Yeni ekipman' ile ekleyin" if not self.rows
                                 else "Bu süzgece uyan ekipman yok")
        code = picklists.key(self.search.text())        # a scanned label: that one is selected
        pick = next((r["id"] for r in out if code and picklists.key(r["code"]) == code), cur)
        for i in range(self.table.rowCount()):
            if key_at(self.table, i) == pick or (pick is None and i == 0):
                self.table.selectRow(i)
                break
        self._show()

    @staticmethod
    def _name_cell(r: dict):
        """Name (× quantity); a status other than 'in use' follows the name, coloured (no column full of 'in use')."""
        text = r["name"] + (f"  ×{r['qty']}" if r["qty"] > 1 else "")
        if r["status"] == "KULLANIMDA":
            return text
        return Cell(f"{tr(r['status_text'])} — {text}", tone=STATUS_TONE.get(r["status"]))

    def _selected(self) -> dict | None:
        k = selected_key(self.table)
        return next((r for r in self.shown if r["id"] == k), None)

    def _show(self):
        r = self._selected()
        if self.edit_btn is not None:
            self.edit_btn.setEnabled(r is not None)
        if self.label_btn is not None:
            self.label_btn.setEnabled(r is not None)
        for pic in self.pic_labels:
            pic.hide()
        for k in self.INFO:
            self.info.setRowVisible(self.info_rows[k], False)
        if r is None:
            self.head.setText("Soldan bir ekipman seçin")
            self.head_sub.setText("")
            self.hist.setText("")
            return
        self.head.setText(f"{r['code']} · {r['name']}")
        self.head_sub.setText(" · ".join(x for x in (r["type"], " ".join(x for x in (r["brand"], r["model"]) if x),
                                                     f"SN {r['serial']}" if r["serial"] else "") if x))
        n = 0
        for name in r["photos"]:
            path = eq.photo_path(name)
            pm = QPixmap(str(path)) if path else QPixmap()
            if pm.isNull() or n >= len(self.pic_labels):
                continue
            pic = self.pic_labels[n]
            pic.setPixmap(pm.scaled(112, 84, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            pic.mousePressEvent = lambda _e, p=str(path), t=r["name"]: self._zoom(p, t)
            pic.show()
            n += 1
        day = lambda d: f"{d:%d.%m.%Y}" if d else "—"
        rows = [("Kimde", r["person"] or "—"), ("Nerede", r["place"] or "—"), ("Adet", str(r["qty"])),
                ("Durum", r["status_text"]), ("Alış / teslim", day(r["acquired"]))]
        if r["cal_next"] or r["cal_last"]:
            rows += [("Son kalibrasyon", day(r["cal_last"])), ("Sonraki kalibrasyon", day(r["cal_next"]))]
        if r["cal_cert"]:
            rows.append(("Sertifika no", r["cal_cert"]))
        if r["note"]:
            rows.append(("Not", r["note"]))
        for k, v in rows:
            val = self.info_rows[k]
            strong = k == "Sonraki kalibrasyon" and bool(r["cal_status"])
            val.setText(cal_text(r) if strong else v)
            val.setStyleSheet("font-weight:700;" if strong else "")
            self.info.setRowVisible(val, True)
        with self.ctx.scope() as s:
            hist = eq.history(s, r["id"])
        from html import escape
        from ..theme import T
        self.hist.setText("".join(
            f"<p style='margin:0 0 8px 0'><span style='color:{T.c['muted']}'>{h['ts']:%d.%m.%Y %H:%M}"
            f"{' · ' + escape(h['user']) if h['user'] else ''}</span><br>{escape(tr(h['text']))}</p>" for h in hist))

    def _zoom(self, path: str, title: str):
        from ..product_parts import show_image
        show_image(self, path, title)

    def print_label(self):
        """A small, simple label for the selected equipment, on the label printer when one is set up (roll), otherwise
        on an A4 sheet of small labels (3 × 8). What it shows is chosen on the Labels page."""
        from ...services import label_templates
        from ...services.label_content import equipment_label
        from ..label_render import print_labels
        r = self._selected()
        if r is None:
            return self.ctx.fail("Önce bir ekipman seçin")
        with self.ctx.scope() as s:
            t = label_templates.current(s)
        if t.sheet != "roll":
            small = next(p for p in label_templates.PRESETS if p.sheet == "A4" and p.w_mm < 100)
            t = label_templates.replace(small, content=t.content, company=t.company)
        try:
            if print_labels(self, t, [equipment_label(r)]):
                self.ctx.ok(f"Etiket yazıcıya gönderildi · {r['code']}", keep=False)
        except Exception as e:  # noqa: BLE001 — a printer error is explained, never a crash
            self.ctx.fail(f"Etiket basılamadı: {e}")

    def new(self):
        dlg = EquipmentDialog(self.ctx, None, self)
        if dlg.exec():
            self._open_id = dlg.saved_id
            self.ctx.ok("Ekipman eklendi")
            self.ctx.data_changed.emit()

    def edit(self):
        r = self._selected()
        if r is None:
            return self.ctx.fail("Önce bir ekipman seçin")
        if EquipmentDialog(self.ctx, r, self).exec():
            self.ctx.ok("Ekipman güncellendi")
            self.ctx.data_changed.emit()
