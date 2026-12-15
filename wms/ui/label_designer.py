# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Label template designer: size, layout, QR size, fields shown; live preview."""
from dataclasses import replace

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout,
                             QLabel, QLineEdit, QMessageBox, QScrollArea, QSizePolicy, QSlider, QSpinBox, QTabWidget,
                             QVBoxLayout, QWidget)

from ..services import label_templates as lt
from ..services.label_content import SAMPLE, calibration_items
from . import label_render as lr
from .theme import T
from .widgets import Card, button, dialog_header, divider, label


def _settings_form():
    form = QFormLayout()
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    form.setVerticalSpacing(7)
    return form


class LabelDesigner(QDialog):
    def __init__(self, ctx, template: lt.LabelTemplate, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.t = replace(template, show=dict(template.show), content=dict(template.content))
        self.saved_name: str | None = None
        self.setWindowTitle("Etiket şablonu tasarla")
        area = (parent.screen() if parent else self.screen()).availableGeometry()
        self.resize(min(1020, area.width() - 40), min(690, area.height() - 60))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(12)
        hint = "Hazır şablon: değiştirip yeni bir adla kaydedin." if template.builtin else "Kendi şablonunuz."
        outer.addWidget(dialog_header("Etiket şablonu", hint, "tag"))
        root = QHBoxLayout()
        root.setSpacing(16)
        outer.addLayout(root, 1)

        self.settings_tabs = QTabWidget()
        self.settings_tabs.setUsesScrollButtons(True)
        paper = self._settings_tab("Kâğıt")
        codes = self._settings_tab("QR ve barkod")
        appearance = self._settings_tab("Görünüm")
        self.print_tab = self.settings_tabs.count()
        printer = self._settings_tab("Baskı")
        root.addWidget(self.settings_tabs, 6)
        base_card = Card("Temel bilgiler", icon_name="tag")
        form = _settings_form()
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
        paper.addWidget(base_card)

        self.grid_box = Card("A4 yerleşimi", icon_name="layers")
        g = _settings_form()
        self.cols, self.rows = QSpinBox(), QSpinBox()
        self.cols.setRange(1, 10)
        self.rows.setRange(1, 30)
        self.cols.setValue(template.cols)
        self.rows.setValue(template.rows)
        self.ml, self.mt = self._mm(template.margin_left_mm, 0, 100), self._mm(template.margin_top_mm, 0, 100)
        self.gx, self.gy = self._mm(template.gap_x_mm, 0, 50), self._mm(template.gap_y_mm, 0, 50)
        cr = QHBoxLayout()
        cr.addWidget(self.cols)
        cr.addWidget(QLabel("×"))
        cr.addWidget(self.rows)
        g.addRow("Izgara (sütun × satır)", cr)
        mg = QHBoxLayout()
        mg.addWidget(self.ml)
        mg.addWidget(self.mt)
        g.addRow("Kenar (sol, üst)", mg)
        gp = QHBoxLayout()
        gp.addWidget(self.gx)
        gp.addWidget(self.gy)
        g.addRow("Aralık (yatay, dikey)", gp)
        auto = button("Ortala", tip="Kenar boşluklarını etiketler sayfaya ortalanacak şekilde hesapla")
        auto.clicked.connect(self._center)
        g.addRow("", auto)
        self.grid_box.body.addLayout(g)
        paper.addWidget(self.grid_box)

        code_card = Card("QR ve barkod", icon_name="tag")
        cf = _settings_form()
        self.qr = QSlider(Qt.Orientation.Horizontal)
        self.qr.setRange(40, 100)
        self.qr.setValue(int(template.qr_pct))
        self.qr_mode = QComboBox()
        for key, caption in lt.QR_MODES.items():
            self.qr_mode.addItem(caption, key)
        self.qr_mode.setCurrentIndex(max(0, self.qr_mode.findData(template.qr_mode)))
        self.qr_text = QLineEdit(template.qr_text)
        self.qr_text.setMaxLength(lt.QR_MAX_BYTES)
        self.qr_text.setPlaceholderText("Özel metin veya bağlantı")
        self.bc_w = self._mm(template.barcode_w_mm, *lt.DESIGN_RANGES["barcode_w_mm"])
        self.bc_h = self._mm(template.barcode_h_mm, *lt.DESIGN_RANGES["barcode_h_mm"])
        for field in (self.bc_w, self.bc_h):
            field.setSpecialValueText("Otomatik")
        cf.addRow("Ürün / parti QR içeriği", self.qr_mode)
        cf.addRow("Özel QR içeriği", self.qr_text)
        cf.addRow("QR boyutu", self.qr)
        cf.addRow("Barkod genişliği", self.bc_w)
        cf.addRow("Barkod yüksekliği", self.bc_h)
        cf.addRow(label("Barkod yalnız parti kodunu içerir. Ölçüler, etikete sığacak şekilde ayarlanır.", muted=True, wrap=True))
        code_card.body.addLayout(cf)
        codes.addWidget(code_card)

        look = Card("Yazı ve firma adı", icon_name="sliders")
        lf = _settings_form()
        self.title_pt, self.text_pt = self._pt(template.title_pt), self._pt(template.text_pt)
        self.company = QLineEdit(template.company)
        self.company.setPlaceholderText("örn. ABC Makine · Ana depo")
        self.border = QCheckBox("Çerçeve çiz")
        self.border.setChecked(template.border)
        pts = QHBoxLayout()
        pts.addWidget(QLabel("başlık"))
        pts.addWidget(self.title_pt)
        pts.addWidget(QLabel("metin"))
        pts.addWidget(self.text_pt)
        lf.addRow("Yazı (punto)", pts)
        lf.addRow("Firma adı", self.company)
        lf.addRow("", self.border)
        look.body.addLayout(lf)
        appearance.addWidget(look)

        logo_card = Card("Firma logosu", icon_name="tag")
        logo_form = _settings_form()
        self.logo_png = template.logo_png
        self.logo_state = label("", muted=True, wrap=True)
        add_logo = button("Logo seç…", "upload")
        self.remove_logo = button("Logoyu kaldır", "x")
        add_logo.clicked.connect(self._choose_logo)
        self.remove_logo.clicked.connect(self._remove_logo)
        logo_actions = QVBoxLayout()
        logo_actions.addWidget(add_logo)
        logo_actions.addWidget(self.remove_logo)
        self.logo_position = QComboBox()
        for key, caption in lt.LOGO_POSITIONS.items():
            self.logo_position.addItem(caption, key)
        self.logo_position.setCurrentIndex(max(0, self.logo_position.findData(template.logo_position)))
        self.logo_width = self._mm(template.logo_w_mm, *lt.DESIGN_RANGES["logo_w_mm"])
        logo_form.addRow("Görsel (PNG veya JPEG)", logo_actions)
        logo_form.addRow(self.logo_state)
        logo_form.addRow("Üstte hizalama", self.logo_position)
        logo_form.addRow("Logo genişliği", self.logo_width)
        logo_form.addRow(label("Logo etiket alanına orantılı sığdırılır.", muted=True, wrap=True))
        logo_card.body.addLayout(logo_form)
        appearance.addWidget(logo_card)

        # ---- label printer (roll) ----
        from ..services import rawprint
        self.pbox = Card("Etiket yazıcısı", icon_name="printer")
        pf = _settings_form()
        self.dpi = QComboBox()
        for v, txt in ((203, "203 dpi (8 nokta/mm) — çoğu masaüstü termal"), (300, "300 dpi (12 nokta/mm)"),
                       (600, "600 dpi (24 nokta/mm)")):
            self.dpi.addItem(txt, v)
        self.dpi.setCurrentIndex(max(0, self.dpi.findData(template.dpi)))
        self.thermal = QCheckBox("Termal mod")
        self.thermal.setToolTip("Termal mod (yalnız siyah, keskin kenar)")
        self.thermal.setChecked(bool(template.thermal))
        self.rotate = QComboBox()
        for v in (0, 90, 180, 270):
            self.rotate.addItem(f"{v}°", v)
        self.rotate.setCurrentIndex(max(0, self.rotate.findData(template.rotate)))
        self.ox, self.oy = self._mm(template.offset_x_mm, -20, 20), self._mm(template.offset_y_mm, -20, 20)
        off = QHBoxLayout()
        off.addWidget(self.ox)
        off.addWidget(self.oy)
        self.method = QComboBox()
        self.method.addItem("Windows yazıcı sürücüsü", "driver")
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
        pf.addRow("Kaydırma (sağa, aşağı)", off)
        pf.addRow("Yöntem", self.method)
        pf.addRow("ZPL yazıcısı", self.printer)
        tools = QVBoxLayout()
        cal = button("Ayar etiketi bas", "printer", tip="Çerçeveli test etiketi: kayma / dönme / boyut kontrolü")
        cal.clicked.connect(self._calibrate)
        zs = button("ZPL kaydet…", "download", tip="Örnek etiketin ZPL komutları (.zpl) — yazıcıya elle gönderilebilir")
        zs.clicked.connect(self._save_zpl)
        tools.addWidget(cal)
        tools.addWidget(zs)
        pf.addRow("", tools)
        self.pbox.body.addLayout(pf)
        printer.addWidget(self.pbox)

        fields = Card("Parti etiketi alanları", icon_name="list")
        self.checks = {}
        for k, text in lt.FIELDS.items():
            if k == "barcode":
                continue
            cb = QCheckBox(text)
            cb.setChecked(k in template.fields("lot"))
            if k == "company":
                cb.setText("Etikette göster")
                cb.setToolTip("Firma adını etikette göster")
                lf.addRow(cb)
            else:
                fields.body.addWidget(cb)
            self.checks[k] = cb
        appearance.addWidget(fields)

        pcard = Card("Önizleme", icon_name="search")
        self.preview_tabs = QTabWidget()
        self.pic = self._preview_surface()
        self.sheet_pic = self._preview_surface()
        self.sheet_pic.setToolTip("A4 tabakada yerleşim")
        self.preview_tabs.addTab(self.pic, "Etiket")
        self.preview_tabs.addTab(self.sheet_pic, "A4 tabaka")
        pcard.body.addWidget(self.preview_tabs)
        self.info = label("", muted=True, wrap=True)
        pcard.body.addWidget(self.info)
        self.warn = label("", wrap=True)
        self.warn.setProperty("error", True)
        pcard.body.addWidget(self.warn)
        pcard.body.addStretch(1)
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

        for w in (self.w, self.h, self.ml, self.mt, self.gx, self.gy, self.title_pt, self.text_pt, self.bc_w, self.bc_h):
            w.valueChanged.connect(self._update)
        for w in (self.cols, self.rows, self.qr):
            w.valueChanged.connect(self._update)
        self.sheet.currentIndexChanged.connect(self._update)
        self.company.textChanged.connect(self._update)
        self.qr_mode.currentIndexChanged.connect(self._update)
        self.qr_text.textChanged.connect(self._update)
        self.logo_position.currentIndexChanged.connect(self._update)
        self.logo_width.valueChanged.connect(self._update)
        self.border.toggled.connect(self._update)
        for w in (self.dpi, self.rotate, self.method, self.printer):
            w.currentIndexChanged.connect(self._update)
        self.thermal.toggled.connect(self._update)
        for w in (self.ox, self.oy):
            w.valueChanged.connect(self._update)
        for combo in (self.sheet, self.qr_mode, self.logo_position, self.dpi, self.rotate, self.method, self.printer):
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(10)
        for cb in self.checks.values():
            cb.toggled.connect(self._update)
        self._update()

    def _settings_tab(self, title):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        host = QWidget()
        host.setObjectName("page")
        scroll.setWidget(host)
        layout = QVBoxLayout(host)
        layout.setContentsMargins(0, 8, 8, 0)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.settings_tabs.addTab(scroll, title)
        return layout

    @staticmethod
    def _preview_surface():
        surface = QLabel()
        surface.setAlignment(Qt.AlignmentFlag.AlignCenter)
        surface.setMinimumWidth(220)
        surface.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        surface.setFixedHeight(226)
        surface.setStyleSheet(f"background:{T.c['grid']}; border-radius:8px;")
        return surface

    def _choose_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Logo seç", "", "Görseller (*.png *.jpg *.jpeg)")
        if not path:
            return
        try:
            with open(path, "rb") as image:
                self.logo_png = lt.make_logo(image.read(lt.LOGO_MAX_BYTES + 1))
        except (OSError, ValueError) as error:
            QMessageBox.information(self, "Firma logosu", str(error))
            return
        self._update()

    def _remove_logo(self):
        self.logo_png = ""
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
            printer=self.printer.currentData() or "", qr_mode=self.qr_mode.currentData(), qr_text=self.qr_text.text().strip(),
            barcode_w_mm=self.bc_w.value(), barcode_h_mm=self.bc_h.value(),
            logo_png=self.logo_png, logo_position=self.logo_position.currentData(), logo_w_mm=self.logo_width.value())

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
        a4 = t.sheet == "A4"
        self.grid_box.setVisible(a4)
        self.pbox.setVisible(not a4)
        self.settings_tabs.setTabVisible(self.print_tab, not a4)
        self.preview_tabs.setTabVisible(1, a4)
        self.preview_tabs.tabBar().setVisible(a4)
        max_w = max(1, self.preview_tabs.width() - 18)
        max_h = self.pic.height() - 16
        scale = min(max_w / t.w_mm, max_h / t.h_mm)
        self.pic.setPixmap(QPixmap.fromImage(lr.preview(t, SAMPLE, scale)))
        if a4:
            scale = min(max_w / lt.A4_W, max_h / lt.A4_H)
            self.sheet_pic.setPixmap(QPixmap.fromImage(lr.sheet_preview(t, SAMPLE, scale)))
            self.info.setText(f"A4 sayfada {t.per_page} etiket ({t.cols} × {t.rows}). Etiket kâğıdınızın kutusundaki "
                              "ölçüleri girin; ilk baskıyı düz kâğıda alıp etiket kâğıdının üstüne tutarak kontrol edin.")
        else:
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
        self.printer.setEnabled(t.method == "zpl")
        self.qr_text.setEnabled(t.qr_mode == "custom")
        self.logo_state.setText("Logo şablona eklendi." if t.logo_png else "Logo seçilmedi.")
        for w in (self.logo_position, self.logo_width, self.remove_logo):
            w.setEnabled(bool(t.logo_png))
        warnings = t.problems()
        if t.qr_mode == "custom":
            warnings.append("Özel QR metni depo işlemlerinde ürün veya parti olarak tanınmayabilir.")
        self.warn.setText("\n".join(warnings))
        self.warn.setVisible(bool(warnings))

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
            self.warn.show()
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
