# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Machines: machine / line list, parts that fit each machine, replacement frequency; issue for consumption from here."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QScrollArea, QTabWidget, QVBoxLayout, QWidget)

from ...i18n import t as tr
from ...services import catalog, maintenance, nameplate
from ...units import fmt
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from .. import icons
from ..theme import T
from ..widgets import Card, button, dialog_header, divider, flow_host, label, no_wheel, search_edit


class MachineDialog(QDialog):
    """Machine details, nameplate and photo share the same tabbed form."""

    def __init__(self, ctx, data: dict | None = None, parent=None):
        super().__init__(parent)
        self.ctx, self.data = ctx, data
        self.setWindowTitle("Makineyi düzenle" if data else "Yeni makine / hat")
        area = (parent.screen() if parent else self.screen()).availableGeometry()
        self.resize(min(860, area.width() - 40), min(680, area.height() - 60))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(self.windowTitle(),
                                    "Kullanım geçmişinde işlem anındaki makine adı ve hat gösterilir.",
                                    "activity"))
        self.name, self.note = QLineEdit(), QLineEdit()
        self.line = QComboBox()                          # production line: pick an existing one or type a new one
        self.line.setEditable(True)
        self.line.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        with ctx.scope() as s:
            self.line.addItems(maintenance.line_names(s))
        self.line.setCurrentIndex(-1)
        self.line.completer().setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.line.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.line.lineEdit().setPlaceholderText("Hat / bölüm seçin ya da yazın, örn. Hat 1, Paketleme")
        no_wheel(self.line)
        self.info = {k: QLineEdit() for k in maintenance.MACHINE_INFO}
        for k, ph in (("station", "Hattaki yeri, örn. 2. istasyon, baskı 1"), ("maker", "örn. Örnek Makine, SMC"),
                      ("model", "Makine modeli"), ("serial", "Seri no")):
            self.info[k].setPlaceholderText(ph)
            self.info[k].setMinimumHeight(36)
        for w in (self.name, self.note, self.line):
            w.setMinimumHeight(36)
        self.name.setPlaceholderText("örn. Pres 3, Hat 1 konveyör")
        self.note.setPlaceholderText("Not (isteğe bağlı)")
        self.active = QCheckBox("Kullanımda")
        self.active.setToolTip("Kullanımda (pasif makine kullanım kaydında seçilemez)")
        self.active.setChecked(True)
        if data:
            self.name.setText(data["name"])
            self.line.setCurrentText(data["line"])
            for k, w in self.info.items():
                w.setText(data.get(k, ""))
            self.note.setText(data["note"])
            self.active.setChecked(data["active"])
        tabs = QTabWidget()
        lay.addWidget(tabs, 1)
        g1 = QWidget()
        g1.setObjectName("scrollBody")
        v1 = QVBoxLayout(g1)
        v1.setContentsMargins(2, 12, 8, 6)
        c1 = Card("Makine bilgileri", icon_name="activity")
        f1 = QFormLayout()
        f1.setVerticalSpacing(10)
        f1.setHorizontalSpacing(18)
        f1.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        for lb, w in (("Hat / bölüm", self.line), ("İstasyon", self.info["station"]), ("Makine adı *", self.name),
                      ("Üretici", self.info["maker"]), ("Model", self.info["model"]), ("Seri no", self.info["serial"]),
                      ("Not", self.note)):
            f1.addRow(lb, w)
        f1.addRow("", self.active)
        c1.body.addLayout(f1)
        v1.addWidget(c1)
        v1.addStretch(1)

        g2 = QWidget()
        g2.setObjectName("scrollBody")
        v2 = QVBoxLayout(g2)
        v2.setContentsMargins(2, 12, 8, 6)
        c2 = Card("Etiket bilgileri", icon_name="sliders")
        from ..plate_editor import PlateEditor
        self.plate = PlateEditor(ctx, data["plate"] if data else {p: "" for p in nameplate.DEFAULT})
        self.plate.setEnabled(ctx.can("catalog"))
        c2.body.addWidget(self.plate)
        v2.addWidget(c2)
        v2.addStretch(1)

        g3 = QWidget()
        g3.setObjectName("scrollBody")
        v3 = QVBoxLayout(g3)
        v3.setContentsMargins(2, 12, 8, 6)
        c3 = Card("Etiket fotoğrafı", "Etiketteki bilgiler fotoğraftan kontrol edilebilir; tıklayınca büyür.", icon_name="box")
        from ..product_parts import PhotoSlot
        path = maintenance.machine_photo_path(data) if data else None
        self.photo = PhotoSlot("Plaka okunur şekilde çekilmiş fotoğraf", path, size=(260, 196), what="Etiket fotoğrafı")
        self.photo.setEnabled(ctx.can("catalog"))
        c3.body.addWidget(self.photo)
        v3.addWidget(c3)
        v3.addStretch(1)
        for title, ic_name, page in (("Makine", "activity", g1), ("Etiket bilgileri", "sliders", g2),
                                     ("Etiket fotoğrafı", "box", g3)):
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
        ok = button("Kaydet", "check", variant="primary", tip="Makineyi kaydet  (Ctrl+S)")
        ok.clicked.connect(self.save)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.save)
        row.addWidget(c)
        row.addWidget(ok)
        lay.addLayout(row)
        self.saved_id = None

    def save(self):
        try:
            with self.ctx.scope() as s:
                m = maintenance.save_machine(s, self.data["id"] if self.data else None, self.name.text(),
                                             self.line.currentText(), self.note.text(), self.active.isChecked(),
                                             user=self.ctx.username, plate=self.plate.value(),
                                             **{k: w.text() for k, w in self.info.items()})
                if self.photo.new is not False:
                    maintenance.set_machine_photo(s, m.id, self.photo.new)
                self.saved_id = m.id
        except maintenance.MaintenanceError as e:
            self.err.setText(str(e))
            return
        self.accept()


class MachinesPage(Page):
    title = "Makineler"
    subtitle = "Makine / hat listesi · makineye uyan parçalar · değişim sıklığı"

    def __init__(self, ctx):
        super().__init__(ctx)
        edit = ctx.can("catalog")
        self._can_edit = edit
        self._can_operate = ctx.can("operate")
        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row, 1)

        left = Card("Makine / hat listesi", "Kullanım kayıtlarında makine yalnız bu listeden seçilir", icon_name="activity")
        self.m_count = label("", muted=True)
        left.actions.addWidget(self.m_count)
        top = QHBoxLayout()
        self.search = search_edit("Makine, hat, üretici, model ara…")
        self.search.changed.connect(self.refresh)
        top.addWidget(self.search, 1)
        self.f_line = QComboBox()                        # line filter
        self.f_line.setMinimumWidth(150)
        self.f_line.setMinimumHeight(38)
        self.f_line.currentIndexChanged.connect(lambda *_: self.refresh() if not self._filling else None)
        no_wheel(self.f_line)
        top.addWidget(self.f_line)
        left.body.addLayout(top)
        self._filling = False
        self.table = make_table(["Makine", "Hat", "İstasyon", "Parça", "Durum"], stretch=0, keep=[3, 4])
        self.table.itemSelectionChanged.connect(self._show)
        self.table.doubleClicked.connect(lambda *_: self.edit() if edit else None)
        left.body.addWidget(self.table, 1)
        actions = flow_host(8)
        bl = actions.layout()
        self.b_new = button("Yeni makine", "plus", variant="primary")
        self.b_new.clicked.connect(self.new)
        self.b_new.setEnabled(edit)
        self.b_edit = button("Makineyi düzenle", "edit")
        self.b_edit.clicked.connect(self.edit)
        self.b_edit.setEnabled(False)
        self.b_arch = button("Makineyi kaldır", "trash")
        self.b_arch.clicked.connect(self.archive)
        self.b_arch.setEnabled(False)
        for b in (self.b_new, self.b_edit, self.b_arch):
            bl.addWidget(b)
        self.include_inactive = QCheckBox("Pasifleri göster")
        self.include_inactive.toggled.connect(self.refresh)
        bl.addWidget(self.include_inactive)
        left.body.insertWidget(0, actions)
        row.addWidget(left, 2)

        right = Card("Makineye uyan parçalar", "Elle eklenir; bir parça makineye verildikçe de öğrenilir", icon_name="box")
        self.p_count = label("", muted=True)
        right.actions.addWidget(self.p_count)
        self.head = label("Soldan bir makine seçin", h2=True)
        right.body.addWidget(self.head)
        self.head_sub = label("", muted=True, wrap=True)          # line · station · maker model · serial
        hrow = QHBoxLayout()
        hrow.addWidget(self.head_sub, 1)
        self.plate_pic = QLabel()                                   # nameplate photo; click = full size
        self.plate_pic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plate_pic.setToolTip("Etiket fotoğrafı — büyütmek için tıklayın")
        self.plate_pic.mousePressEvent = lambda _e: self._zoom_plate()
        self.plate_pic.hide()
        hrow.addWidget(self.plate_pic, 0, Qt.AlignmentFlag.AlignTop)
        right.body.addLayout(hrow)
        self.parts = make_table(["Stok kodu", "Ürün", "Depoda", "Kullanım", "Son değişim", "Ort. aralık",
                                 "Değişim aralığı", "Sonraki değişim", "Kaynak"], stretch=1, keep=[0, 7])
        self.parts.itemSelectionChanged.connect(self._sync_part_btns)
        self.parts.doubleClicked.connect(lambda *_: self.issue())
        right.body.addWidget(self.parts, 1)
        add_host = flow_host(8)                      # the buttons go on below in a narrow window
        add = add_host.layout()
        self.f_part = QComboBox()
        self.f_part.setEditable(True)
        self.f_part.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.f_part.setMinimumHeight(36)
        self.f_part.completer().setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.f_part.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.f_part.lineEdit().setPlaceholderText("Makineye uyan parça ekle (Stok kodu / ad)…")
        self.f_part.lineEdit().setClearButtonEnabled(True)
        self.f_part.lineEdit().returnPressed.connect(lambda: self.add_part() if self._can_edit else None)
        self.f_part.setMinimumWidth(200)
        self.f_part.setProperty("flowFill", True)
        no_wheel(self.f_part)
        add.addWidget(self.f_part)
        self.b_add_part = button("Ekle", "plus")
        self.b_add_part.clicked.connect(self.add_part)
        self.b_add_part.setEnabled(edit)
        self.b_rm_part = button("Çıkar", "trash")
        self.b_rm_part.clicked.connect(self.remove_part)
        self.b_rm_part.setEnabled(False)
        self.b_interval = button("Değişim aralığı…", "clock")
        self.b_interval.clicked.connect(self.set_interval)
        self.b_interval.setEnabled(False)
        self.b_part_info = button("Ürün bilgisi", "info", tip="Seçili parçanın ürün kartını aç")
        self.b_part_info.clicked.connect(self._open_part_info)
        self.b_part_info.setEnabled(False)
        self.b_issue = button("Tüketime ver", "upload", variant="primary")
        self.b_issue.clicked.connect(self.issue)
        self.b_issue.setEnabled(False)
        for b in (self.b_add_part, self.b_rm_part, self.b_interval, self.b_part_info, self.b_issue):
            add.addWidget(b)
        right.body.addWidget(add_host)
        self.hint = label("Değişim aralığı: parçanın kaç günde bir değişmesi gerektiği (ya da periyodik olmadığı). "
                          "Son değişimden (hiç değişmediyse makineye bağlandığı günden) itibaren süre dolmak üzereyken "
                          "ve geçince bildirim gelir. Ort. aralık: geçmiş değişimlerin ortalaması.", muted=True, wrap=True)
        right.body.addWidget(self.hint)
        row.addWidget(right, 3)
        self.machines: list[dict] = []
        self.rows: list[dict] = []

    def refresh(self, *_):
        super().refresh()
        cur = selected_key(self.table)
        t = self.search.text().strip().casefold()
        line = self.f_line.currentData()
        with self.ctx.scope() as s:
            lines = maintenance.line_names(s)
            self.machines = [m for m in maintenance.list_machines(s, active_only=not self.include_inactive.isChecked())
                             if (not t or any(t in (m[k] or "").casefold() for k in ("name", "line", "maker", "model",
                                                                                    "station", "serial")))
                             and (not line or m["line"] == line)]
            prods = catalog.list_products(s)
        self._filling = True                             # line filter: keep the choice, refresh the list of lines
        self.f_line.clear()
        self.f_line.addItem("Tüm hatlar", "")
        for x in lines:
            self.f_line.addItem(x, x)
        self.f_line.setCurrentIndex(max(0, self.f_line.findData(line or "")))
        self._filling = False
        set_rows(self.table, [[m["name"], m["line"] or "—", m["station"] or "—", m["parts"],
                               Cell("Kullanımda" if m["active"] else "Pasif", tone="success" if m["active"] else "muted")]
                              for m in self.machines], [m["id"] for m in self.machines])
        self.m_count.setText(f"{len(self.machines)} {tr('makine')}")
        self.table.empty_text = "Makine yok — 'Yeni makine' ile ekleyin"
        self.f_part.clear()
        for p in prods:
            self.f_part.addItem(f"{p['sku']} · {p['brand']} {p['code']} — {p['name']}", p["id"])
        self.f_part.setCurrentIndex(-1)
        for r in range(self.table.rowCount()):
            if key_at(self.table, r) == cur or (cur is None and r == 0):
                self.table.selectRow(r)
                break
        self._show()

    def _machine(self) -> dict | None:
        mid = selected_key(self.table)
        return next((m for m in self.machines if m["id"] == mid), None)

    def _show(self):
        m = self._machine()
        self.rows = []
        if m:
            with self.ctx.scope() as s:
                self.rows = maintenance.machine_parts(s, m["id"])
            ident = " ".join(x for x in (m["maker"], m["model"]) if x)
            self.head.setText(m["name"])
            plate = [f"{k}: {v}" for k, v in m["plate"].items()]
            self.head_sub.setText(" · ".join(x for x in (m["line"], m["station"], ident,
                                                         f"SN {m['serial']}" if m["serial"] else "") if x)
                                  + ("\n" + " · ".join(plate) if plate else ""))
            self._plate = maintenance.machine_photo_path(m)
            pm = QPixmap(str(self._plate)) if self._plate else QPixmap()
            if not pm.isNull():
                self.plate_pic.setPixmap(pm.scaled(150, 84, Qt.AspectRatioMode.KeepAspectRatio,
                                                   Qt.TransformationMode.SmoothTransformation))
            self.plate_pic.setVisible(not pm.isNull())
        else:
            self.plate_pic.hide()
            self.head.setText("Soldan bir makine seçin")
            self.head_sub.setText("")
        set_rows(self.parts, [[r["sku"], r["name"], Cell(f"{fmt(r['available'])} {r['unit']}", num=r["available"],
                                                         tone="danger" if r["available"] <= 0 else None),
                               r["uses"], r["last"].strftime("%d.%m.%Y") if r["last"] else "—",
                               f"{r['avg_days']} gün" if r["avg_days"] else "—",
                               ("—" if r["interval"] is None else "periyodik değil" if r["interval"] == 0
                                else f"her {r['interval']} gün"),
                               self._next_cell(r),
                               "kullanımdan" if r["source"] == "kullanım" else "elle"] for r in self.rows],
                 [r["product_id"] for r in self.rows], preserve_selection=True)
        self.parts.empty_text = "Bu makineye henüz parça bağlanmadı" if m else ""
        late = sum(1 for r in self.rows if r.get("status") == "GECİKTİ")
        if m:
            self.p_count.setText(f"{len(self.rows)} {tr('parça')}"
                                 + (f" · {late} {tr('geciken')}" if late else ""))
        else:
            self.p_count.setText("")
        self.b_edit.setEnabled(self._can_edit and m is not None)
        self.b_arch.setEnabled(self._can_edit and m is not None and bool(m["active"]))
        self.b_add_part.setEnabled(self._can_edit and m is not None)
        self._sync_part_btns()

    def _sync_part_btns(self):
        m = self._machine()
        pid = selected_key(self.parts)
        has_part = m is not None and pid is not None
        self.b_rm_part.setEnabled(self._can_edit and has_part)
        self.b_interval.setEnabled(self._can_edit and has_part)
        self.b_part_info.setEnabled(has_part)
        self.b_issue.setEnabled(self._can_operate and m is not None)

    def _open_part_info(self):
        pid = selected_key(self.parts)
        if pid:
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, pid, self).exec()

    @staticmethod
    def _next_cell(r: dict):
        if not r.get("next"):
            return "—"
        left = r["days_left"]
        text = f"{r['next']:%d.%m.%Y} · " + (f"{-left} gün gecikti" if left < 0 else "bugün" if left == 0
                                             else f"{left} gün kaldı")
        return Cell(text, tone={"GECİKTİ": "danger", "YAKLAŞIYOR": "warning"}.get(r["status"]), num=left)

    def set_interval(self):
        """Planned replacement interval of the selected part: picked from a list (or a number of days)."""
        from PyQt6.QtWidgets import QInputDialog
        m, pid = self._machine(), selected_key(self.parts)
        if m is None or pid is None:
            return self.ctx.fail("Önce sağdaki listeden bir parça seçin")
        row = next(r for r in self.rows if r["product_id"] == pid)
        opts = [("Belirtilmedi", None), ("Periyodik değişim yok", 0), ("Her 30 gün", 30), ("Her 60 gün", 60),
                ("Her 90 gün", 90), ("Her 180 gün", 180), ("Her 365 gün", 365), ("Başka gün sayısı…", -1)]
        cur = next((i for i, (_, v) in enumerate(opts) if v == row["interval"]), len(opts) - 1 if row["interval"] else 0)
        text, ok = QInputDialog.getItem(self, "Değişim aralığı", f"{m['name']} · {row['sku']} {row['name']}\n\n"
                                        "Bu parça kaç günde bir değişmeli?", [o[0] for o in opts], cur, False)
        if not ok:
            return
        days = dict(opts)[text]
        if days == -1:
            days, ok = QInputDialog.getInt(self, "Değişim aralığı", "Kaç günde bir değişmeli?",
                                           row["interval"] or 120, 1, 3650)
            if not ok:
                return
        try:
            with self.ctx.scope() as s:
                maintenance.set_part_interval(s, m["id"], pid, days, self.ctx.username)
        except maintenance.MaintenanceError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok("Değişim aralığı kaydedildi", keep=False)
        self.ctx.data_changed.emit()

    def new(self):
        dlg = MachineDialog(self.ctx, None, self)
        if dlg.exec():
            self.ctx.ok("Makine eklendi")
            self.ctx.data_changed.emit()

    def edit(self):
        m = self._machine()
        if m is None:
            return self.ctx.fail("Önce bir makine seçin")
        if MachineDialog(self.ctx, m, self).exec():
            self.ctx.ok("Makine güncellendi")
            self.ctx.data_changed.emit()

    def archive(self):
        m = self._machine()
        if not m or not m["active"]:
            return self.ctx.fail("Önce aktif bir makine seçin")
        if QMessageBox.question(self, "Makineyi kaldır",
                                f"{m['name']} aktif listeden kaldırılsın mı? Geçmiş kayıtları korunur.",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                maintenance.archive_machine(s, m["id"], self.ctx.username)
        except maintenance.MaintenanceError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok("Makine pasife alındı")
        self.ctx.data_changed.emit()

    def add_part(self):
        m = self._machine()
        idx = self.f_part.findText(self.f_part.currentText().strip())
        pid = self.f_part.itemData(idx) if idx >= 0 else None
        if m is None or pid is None:
            return self.ctx.fail("Makine ve listeden bir parça seçin")
        with self.ctx.scope() as s:
            maintenance.set_machine_parts(s, m["id"], [r["product_id"] for r in self.rows] + [pid], self.ctx.username)
        self.f_part.setCurrentIndex(-1)
        self.ctx.ok("Parça makineye bağlandı", keep=False)
        self.ctx.data_changed.emit()

    def remove_part(self):
        m, pid = self._machine(), selected_key(self.parts)
        if m is None or pid is None:
            return self.ctx.fail("Çıkarılacak parçayı seçin")
        with self.ctx.scope() as s:
            maintenance.set_machine_parts(s, m["id"], [r["product_id"] for r in self.rows if r["product_id"] != pid],
                                          self.ctx.username)
        self.ctx.ok("Parça makineden çıkarıldı", keep=False)
        self.ctx.data_changed.emit()

    def issue(self):
        m, pid = self._machine(), selected_key(self.parts)
        if m is None:
            return
        self.ctx.navigate.emit("operations", {"op": "issue", "machine": m["name"], **({"product_id": pid} if pid else {})})

    def _zoom_plate(self):
        from ..product_parts import show_image
        if getattr(self, "_plate", None):
            show_image(self, str(self._plate), "Etiket fotoğrafı")
