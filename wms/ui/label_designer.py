# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Label template designer: size, layout, QR size, fields shown; live preview."""
from dataclasses import replace

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QHBoxLayout,
                             QLabel, QLineEdit, QMessageBox, QScrollArea, QSlider, QSpinBox, QVBoxLayout, QWidget)

from ..services import label_templates as lt
from ..services.label_content import SAMPLE, calibration_items
from . import label_render as lr
from .theme import T
from .widgets import Card, button, dialog_header, divider, label

class LabelDesigner(QDialog):
    def __init__(self, ctx, template: lt.LabelTemplate, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.t = replace(template, show=dict(template.show), content=dict(template.content))
        self.saved_name: str | None = None
        self.setWindowTitle("Etiket şablonu tasarla")
        area = (parent.screen() if parent else self.screen()).availableGeometry()
        self.resize(min(1060, area.width() - 40), min(700, area.height() - 60))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(12)
        hint = "Hazır şablon: değiştirip yeni bir adla kaydedin." if template.builtin else "Kendi şablonunuz."
        outer.addWidget(dialog_header("Etiket şablonu", hint, "tag"))
        root = QHBoxLayout()
        root.setSpacing(16)
        outer.addLayout(root, 1)

        scroll = QScrollArea()                 # the settings are long: reachable by scrolling on small screens too
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setMinimumWidth(380)
        host = QWidget()
        host.setObjectName("page")
        scroll.setWidget(host)
        left = QVBoxLayout(host)
        left.setContentsMargins(0, 0, 10, 0)
        left.setSpacing(12)
        base_card = Card("Temel bilgiler", icon_name="tag")
        form = QFormLayout()
        form.setVerticalSpacing(8)
        self.name = QLineEdit(template.name if not template.builtin else f"{template.name} (kopya)")
        self.sheet = QComboBox()
        self.sheet.addItem("A4 yapışkan etiket kâğıdı", "A4")
        self.sheet.addItem("Etiket yazıcısı (rulo, termal)", "roll")
        self.sheet.setCurrentIndex(self.sheet.findData(template.sheet))
        self.w, self.h = self._mm(template.w_mm, 15, 210), self._mm(template.h_mm, 10, 297)
        form.addRow("Ad", self.name)
        form.addRow("Kâğıt", self.sheet)
        size = QHBoxLayout()
        size.addWidget(self.w)
        size.addWidget(QLabel("×"))
        size.addWidget(self.h)
        form.addRow("Etiket (mm)", size)
        base_card.body.addLayout(form)
        left.addWidget(base_card)

        self.grid_box = Card("A4 yerleşimi", icon_name="layers")
        g = QFormLayout()
        g.setVerticalSpacing(8)
        self.cols, self.rows = QSpinBox(), QSpinBox()
        self.cols.setRange(1, 10)
        self.rows.setRange(1, 30)
        self.cols.setValue(template.cols)
        self.rows.setValue(template.rows)
        self.ml, self.mt = self._mm(template.margin_left_mm, 0, 100), self._mm(template.margin_top_mm, 0, 100)
        self.gx, self.gy = self._mm(template.gap_x_mm, 0, 50), self._mm(template.gap_y_mm, 0, 50)
        cr = QHBoxLayout()
        cr.addWidget(self.cols)
        cr.addWidget(QLabel("sütun ×"))
        cr.addWidget(self.rows)
        cr.addWidget(QLabel("satır"))
        g.addRow("Izgara", cr)
        mg = QHBoxLayout()
        mg.addWidget(QLabel("sol"))
        mg.addWidget(self.ml)
        mg.addWidget(QLabel("üst"))
        mg.addWidget(self.mt)
        g.addRow("Kenar (mm)", mg)
        gp = QHBoxLayout()
        gp.addWidget(QLabel("yatay"))
        gp.addWidget(self.gx)
        gp.addWidget(QLabel("dikey"))
        gp.addWidget(self.gy)
        g.addRow("Aralık (mm)", gp)
        auto = button("Ortala", tip="Kenar boşluklarını etiketler sayfaya ortalanacak şekilde hesapla")
        auto.clicked.connect(self._center)
        g.addRow("", auto)
        self.grid_box.body.addLayout(g)
        left.addWidget(self.grid_box)

        look = Card("Görünüm", icon_name="sliders")
        lf = QFormLayout()
        lf.setVerticalSpacing(8)
        self.qr = QSlider(Qt.Orientation.Horizontal)
        self.qr.setRange(40, 100)
        self.qr.setValue(int(template.qr_pct))
        self.title_pt, self.text_pt = self._pt(template.title_pt), self._pt(template.text_pt)
        self.company = QLineEdit(template.company)
        self.company.setPlaceholderText("örn. ABC Makine · Ana depo")
        self.border = QCheckBox("Çerçeve çiz")
        self.border.setChecked(template.border)
        lf.addRow("QR boyutu", self.qr)
        pts = QHBoxLayout()
        pts.addWidget(QLabel("başlık"))
        pts.addWidget(self.title_pt)
        pts.addWidget(QLabel("metin"))
        pts.addWidget(self.text_pt)
        lf.addRow("Yazı (punto)", pts)
        lf.addRow("Firma adı", self.company)
        lf.addRow("", self.border)
        look.body.addLayout(lf)
        left.addWidget(look)

        # ---- label printer (roll) ----
        from ..services import rawprint
        self.pbox = Card("Etiket yazıcısı", icon_name="printer")
        pf = QFormLayout()
        pf.setVerticalSpacing(8)
        self.dpi = QComboBox()
        for v, txt in ((203, "203 dpi (8 nokta/mm) — çoğu masaüstü termal"), (300, "300 dpi (12 nokta/mm)"),
                       (600, "600 dpi (24 nokta/mm)")):
            self.dpi.addItem(txt, v)
        self.dpi.setCurrentIndex(max(0, self.dpi.findData(template.dpi)))
        self.thermal = QCheckBox("Termal mod (yalnız siyah, keskin kenar)")
        self.thermal.setChecked(bool(template.thermal))
        self.rotate = QComboBox()
        for v in (0, 90, 180, 270):
            self.rotate.addItem(f"{v}°", v)
        self.rotate.setCurrentIndex(max(0, self.rotate.findData(template.rotate)))
        self.ox, self.oy = self._mm(template.offset_x_mm, -20, 20), self._mm(template.offset_y_mm, -20, 20)
        off = QHBoxLayout()
        off.addWidget(QLabel("sağa"))
        off.addWidget(self.ox)
        off.addWidget(QLabel("aşağı"))
        off.addWidget(self.oy)
        self.method = QComboBox()
        self.method.addItem("Windows sürücüsü (tüm yazıcılar)", "driver")
        self.method.addItem("Zebra ZPL — doğrudan, sürücüsüz (en keskin)", "zpl")
        self.method.setCurrentIndex(max(0, self.method.findData(template.method)))
        self.printer = QComboBox()
        self.printer.addItem("Varsayılan yazıcı", "")
        for name in rawprint.printers():
            self.printer.addItem(name, name)
        self.printer.setCurrentIndex(max(0, self.printer.findData(template.printer)))
        pf.addRow("Çözünürlük", self.dpi)
        pf.addRow("", self.thermal)
        pf.addRow("Döndür", self.rotate)
        pf.addRow("Kaydırma", off)
        pf.addRow("Yöntem", self.method)
        pf.addRow("ZPL yazıcısı", self.printer)
        tools = QHBoxLayout()
        cal = button("Ayar etiketi bas", "printer", tip="Çerçeveli test etiketi: kayma / dönme / boyut kontrolü")
        cal.clicked.connect(self._calibrate)
        zs = button("ZPL kaydet…", "download", tip="Örnek etiketin ZPL komutları (.zpl) — yazıcıya elle gönderilebilir")
        zs.clicked.connect(self._save_zpl)
        tools.addWidget(cal)
        tools.addWidget(zs)
        tools.addStretch(1)
        pf.addRow("", tools)
        self.pbox.body.addLayout(pf)
        left.addWidget(self.pbox)

        fields = Card("Parti etiketinde gösterilecekler (diğerleri Etiketler sayfasında seçilir)", icon_name="list")
        self.checks = {}
        for k, text in lt.FIELDS.items():
            cb = QCheckBox(text)
            cb.setChecked(k in template.fields("lot"))
            fields.body.addWidget(cb)
            self.checks[k] = cb
        left.addWidget(fields)
        left.addStretch(1)
        root.addWidget(scroll, 5)

        pcard = Card("Önizleme (gerçek orana göre)", icon_name="search")
        self.pic = QLabel()
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pic.setMinimumWidth(260)
        self.pic.setFixedHeight(260)
        self.pic.setStyleSheet(f"background:{T.c['grid']}; border-radius:8px;")
        pcard.body.addWidget(self.pic)
        self.sheet_pic = QLabel()
        self.sheet_pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sheet_pic.setFixedHeight(220)
        self.sheet_pic.setToolTip("A4 tabakada yerleşim")
        pcard.body.addWidget(self.sheet_pic)
        pcard.body.addStretch(1)
        self.info = label("", muted=True, wrap=True)
        pcard.body.addWidget(self.info)
        self.warn = label("", wrap=True)
        self.warn.setProperty("error", True)
        pcard.body.addWidget(self.warn)
        root.addWidget(pcard, 5)
        outer.addWidget(divider())
        btns = QHBoxLayout()
        if not template.builtin:
            d = button("Şablonu sil", "trash", variant="danger")
            d.clicked.connect(self._delete)
            btns.addWidget(d)
        btns.addStretch(1)
        c = button("Vazgeç")
        c.clicked.connect(self.reject)
        btns.addWidget(c)
        ok = button("Kaydet ve kullan", "check", variant="primary")
        ok.clicked.connect(self._save)
        btns.addWidget(ok)
        outer.addLayout(btns)

        for w in (self.w, self.h, self.ml, self.mt, self.gx, self.gy, self.title_pt, self.text_pt):
            w.valueChanged.connect(self._update)
        for w in (self.cols, self.rows, self.qr):
            w.valueChanged.connect(self._update)
        self.sheet.currentIndexChanged.connect(self._update)
        self.company.textChanged.connect(self._update)
        self.border.toggled.connect(self._update)
        for w in (self.dpi, self.rotate, self.method, self.printer):
            w.currentIndexChanged.connect(self._update)
        self.thermal.toggled.connect(self._update)
        for w in (self.ox, self.oy):
            w.valueChanged.connect(self._update)
        for cb in self.checks.values():
            cb.toggled.connect(self._update)
        self._update()

    @staticmethod
    def _mm(v, lo, hi) -> QDoubleSpinBox:
        sp = QDoubleSpinBox()
        sp.setRange(lo, hi)
        sp.setDecimals(1)
        sp.setSingleStep(0.5)
        sp.setValue(v)
        sp.setSuffix(" mm")
        return sp

    @staticmethod
    def _pt(v) -> QDoubleSpinBox:
        sp = QDoubleSpinBox()
        sp.setRange(5, 40)
        sp.setDecimals(1)
        sp.setSingleStep(0.5)
        sp.setValue(v)
        return sp

    def _collect(self) -> lt.LabelTemplate:
        return lt.LabelTemplate(
            name=self.name.text().strip(), sheet=self.sheet.currentData(), w_mm=self.w.value(), h_mm=self.h.value(),
            cols=self.cols.value(), rows=self.rows.value(), margin_left_mm=self.ml.value(), margin_top_mm=self.mt.value(),
            gap_x_mm=self.gx.value(), gap_y_mm=self.gy.value(), qr_pct=self.qr.value(), title_pt=self.title_pt.value(),
            text_pt=self.text_pt.value(), show={k: cb.isChecked() for k, cb in self.checks.items()},
            content={k: v for k, v in self.t.content.items() if k != "lot"},
            company=self.company.text().strip(), border=self.border.isChecked(),
            dpi=self.dpi.currentData(), thermal=self.thermal.isChecked(), rotate=self.rotate.currentData(),
            offset_x_mm=self.ox.value(), offset_y_mm=self.oy.value(), method=self.method.currentData(),
            printer=self.printer.currentData() or "")

    def _calibrate(self):
        t = self._collect()
        if t.sheet != "roll":
            return QMessageBox.information(self, "Ayar etiketi", "Ayar etiketi etiket yazıcısı (rulo) şablonları içindir.")
        try:
            if lr.print_labels(self, t, calibration_items(t)):
                self.ctx.ok("Ayar etiketi gönderildi: çerçeve dört kenarda tam görünmeli; kayıksa 'Kaydırma'yı ayarlayın")
        except Exception as e:  # noqa: BLE001 — printer error is shown to the user
            self.ctx.fail(f"Yazdırılamadı: {e}")

    def _save_zpl(self):
        from PyQt6.QtWidgets import QFileDialog
        from ..services import zpl
        t = self._collect()
        path, _ = QFileDialog.getSaveFileName(self, "ZPL kaydet", "etiket_ornek.zpl", "ZPL (*.zpl *.txt)")
        if path:
            from pathlib import Path
            self.ctx.save_file(lambda: Path(path).write_text(zpl.render(t, [SAMPLE] + calibration_items(t)),
                                                             encoding="utf-8"), "ZPL dosyası kaydedildi")

    def _center(self):
        t = self._collect()
        self.ml.setValue(max(0.0, (lt.A4_W - t.cols * t.w_mm - (t.cols - 1) * t.gap_x_mm) / 2))
        self.mt.setValue(max(0.0, (lt.A4_H - t.rows * t.h_mm - (t.rows - 1) * t.gap_y_mm) / 2))

    def showEvent(self, ev):
        super().showEvent(ev)
        self._update()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._update()

    def _update(self, *_):
        t = self._collect()
        self.grid_box.setVisible(t.sheet == "A4")
        avail_w = self.pic.width() - 16
        max_w = max(200, min(440, avail_w)) if avail_w > 180 else 300
        scale = min(max_w / t.w_mm, 240 / t.h_mm)
        pm = QPixmap.fromImage(lr.preview(t, SAMPLE, scale))
        if pm.width() > max_w or pm.height() > 244:
            pm = pm.scaled(max_w, 244, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.pic.setPixmap(pm)
        if t.sheet == "A4":
            self.sheet_pic.setPixmap(QPixmap.fromImage(lr.sheet_preview(t, SAMPLE, 0.74)))
            self.sheet_pic.setVisible(True)
            self.info.setText(f"A4 sayfada {t.per_page} etiket ({t.cols} × {t.rows}). Etiket kâğıdınızın kutusundaki "
                              "ölçüleri girin; ilk baskıyı düz kâğıda alıp etiket kâğıdının üstüne tutarak kontrol edin.")
        else:
            self.sheet_pic.setVisible(False)
            pw, ph = t.page_mm
            mod = t.qr_module_mm()
            if t.method == "zpl":
                how = ("ZPL: komutlar yazıcıya sürücüsüz gider; QR ve yazılar yazıcının kendisinde üretilir. "
                       "Zebra (ve ZPL öykünmeli TSC / Godex / Honeywell) yazıcılar içindir.")
            else:
                how = (f"Windows sürücüsü: yazıcı tercihlerinde etiket boyutunu {pw:g} × {ph:g} mm, ortamı "
                       "'aralıklı etiket (gap)' seçin.")
            mod_txt = f"{mod:.2f}".replace(".", ",")
            self.info.setText(f"Etiket yazıcısı: her etiket ayrı sayfa. {how} QR karesi ≈ {mod_txt} mm "
                              f"({t.dpi} dpi). İlk kurulumda 'Ayar etiketi bas' ile kayma ve yönü kontrol edin.")
        self.pbox.setVisible(t.sheet == "roll")
        self.printer.setEnabled(t.method == "zpl")
        self.warn.setText("\n".join(t.problems()))

    def _save(self):
        t = self._collect()
        probs = t.problems()
        if probs and QMessageBox.question(self, "Şablon", "\n".join(probs) + "\n\nYine de kaydedilsin mi?") \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                lt.save(s, t)
                lt.set_current(s, t.name)
        except ValueError as e:
            self.warn.setText(str(e))
            return
        self.saved_name = t.name
        self.accept()

    def _delete(self):
        name = self.t.name
        if QMessageBox.question(self, "Şablonu sil", f"'{name}' şablonu silinsin mi?") != QMessageBox.StandardButton.Yes:
            return
        with self.ctx.scope() as s:
            lt.delete(s, name)
        self.saved_name = lt.PRESETS[0].name
        self.accept()
