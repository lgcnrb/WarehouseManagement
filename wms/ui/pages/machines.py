# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Machines: machine / line list, parts that fit each machine, replacement frequency; issue for consumption from here."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                             QVBoxLayout)

from ...services import catalog, maintenance, nameplate
from ...units import fmt
from ..base import Cell, Page, key_at, make_table, selected_key, set_rows
from ..widgets import Card, button, flow_host, label, search_edit


class MachineDialog(QDialog):
    """Wide: machine identity | nameplate data | nameplate photo, side by side."""

    def __init__(self, ctx, data: dict | None = None, parent=None):
        super().__init__(parent)
        self.ctx, self.data = ctx, data
        self.setWindowTitle("Makineyi düzenle" if data else "Yeni makine / hat")
        self.setMinimumWidth(1180)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(12)
        lay.addWidget(label(self.windowTitle(), h2=True))
        self.name, self.note = QLineEdit(), QLineEdit()
        self.line = QComboBox()                          # production line: pick an existing one or type a new one
        self.line.setEditable(True)
        self.line.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        with ctx.scope() as s:
            self.line.addItems(maintenance.line_names(s))
        self.line.setCurrentIndex(-1)
        self.line.lineEdit().setPlaceholderText("Hat / bölüm seçin ya da yazın, örn. Hat 1, Paketleme")
        self.info = {k: QLineEdit() for k in maintenance.MACHINE_INFO}
        for k, ph in (("station", "Hattaki yeri, örn. 2. istasyon, baskı 1"), ("maker", "örn. Örnek Makine, SMC"),
                      ("model", "Makine modeli"), ("serial", "Seri no")):
            self.info[k].setPlaceholderText(ph)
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
        cols = QHBoxLayout()
        cols.setSpacing(16)
        lay.addLayout(cols, 1)
        g1 = QGroupBox("Makine")
        f1 = QFormLayout(g1)
        for lb, w in (("Makine adı *", self.name), ("Hat / bölüm", self.line), ("İstasyon", self.info["station"]),
                      ("Üretici", self.info["maker"]), ("Model", self.info["model"]), ("Seri no", self.info["serial"]),
                      ("Not", self.note)):
            f1.addRow(lb, w)
        f1.addRow("", self.active)
        cols.addWidget(g1, 5)
        g2 = QGroupBox("Etiket bilgileri (makinenin üzerindeki plakadan)")
        v2 = QVBoxLayout(g2)
        from ..plate_editor import PlateEditor
        self.plate = PlateEditor(ctx, data["plate"] if data else {p: "" for p in nameplate.DEFAULT})
        self.plate.setEnabled(ctx.can("catalog"))
        v2.addWidget(self.plate)
        cols.addWidget(g2, 6)
        g3 = QGroupBox("Etiket fotoğrafı")
        v3 = QVBoxLayout(g3)
        from ..product_parts import PhotoSlot
        path = maintenance.machine_photo_path(data) if data else None
        self.photo = PhotoSlot("Plaka okunur şekilde çekilmiş fotoğraf", path, size=(260, 196), what="Etiket fotoğrafı")
        self.photo.setEnabled(ctx.can("catalog"))
        v3.addWidget(self.photo)
        v3.addWidget(label("Etiketteki bilgiler fotoğraftan kontrol edilebilir; tıklayınca büyür.", muted=True, wrap=True))
        v3.addStretch(1)
        cols.addWidget(g3, 3)
        lay.addWidget(label("Ad değiştirilirse eski kayıtlardaki ad değişmez; raporlarda iki ayrı ad görünür.",
                            muted=True, wrap=True))
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        row = QHBoxLayout()
        row.addStretch(1)
        c = button("Vazgeç")
        c.clicked.connect(self.reject)
        ok = button("Kaydet", "check", variant="primary")
        ok.clicked.connect(self.save)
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
        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row, 1)

        left = Card("Makine / hat listesi", "Kullanım kayıtlarında makine yalnız bu listeden seçilir")
        top = QHBoxLayout()
        self.search = search_edit("Makine, hat, üretici, model ara…")
        self.search.changed.connect(self.refresh)
        top.addWidget(self.search, 1)
        self.f_line = QComboBox()                        # line filter
        self.f_line.setMinimumWidth(150)
        self.f_line.currentIndexChanged.connect(lambda *_: self.refresh() if not self._filling else None)
        top.addWidget(self.f_line)
        left.body.addLayout(top)
        self._filling = False
        self.table = make_table(["Makine", "Hat", "İstasyon", "Parça", "Durum"], stretch=0, keep=[3, 4])
        self.table.itemSelectionChanged.connect(self._show)
        self.table.doubleClicked.connect(lambda *_: self.edit() if edit else None)
        left.body.addWidget(self.table, 1)
        bl = QHBoxLayout()
        for text, ic, fn in (("Yeni makine", "plus", self.new), ("Düzenle", "edit", self.edit)):
            b = button(text, ic, variant="primary" if text == "Yeni makine" else "")
            b.clicked.connect(fn)
            b.setEnabled(edit)
            bl.addWidget(b)
        bl.addStretch(1)
        left.body.addLayout(bl)
        row.addWidget(left, 2)

        right = Card("Makineye uyan parçalar", "Elle eklenir; bir parça makineye verildikçe de öğrenilir")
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
        self.parts.doubleClicked.connect(lambda *_: self.issue())
        right.body.addWidget(self.parts, 1)
        add_host = flow_host(8)                      # the buttons go on below in a narrow window
        add = add_host.layout()
        self.f_part = QComboBox()
        self.f_part.setEditable(True)
        self.f_part.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.f_part.lineEdit().setPlaceholderText("Makineye uyan parça ekle (Stok kodu / ad)…")
        self.f_part.setMinimumWidth(190)
        add.addWidget(self.f_part)
        for text, ic, fn, ok in (("Ekle", "plus", self.add_part, edit), ("Çıkar", "trash", self.remove_part, edit),
                                 ("Değişim aralığı…", "clock", self.set_interval, edit),
                                 ("Tüketime ver", "upload", self.issue, ctx.can("operate"))):
            b = button(text, ic, variant="primary" if text == "Tüketime ver" else "")
            b.clicked.connect(fn)
            b.setEnabled(ok)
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
            self.machines = [m for m in maintenance.list_machines(s)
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
                 [r["product_id"] for r in self.rows])
        self.parts.empty_text = "Bu makineye henüz parça bağlanmadı" if m else ""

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
