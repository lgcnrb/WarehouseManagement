# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Post-operation labelling panel: new lots (receipt, return from use, count surplus, sub-lot) are labelled with the
selected template. If a quantity per box is entered, the labels are split per box; the label quantities always add
up to the lot's real quantity (the remainder is on the last label)."""
from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel

from .. import units
from ..config import APP_ORG
from ..services import label_templates as lt, labels
from ..units import fmt
from . import label_render as lr
from .label_designer import LabelDesigner
from .theme import T
from .widgets import Card, button, label, qty_spin


AUTO_KEY = "labels/auto_print"


class LabelPanel(Card):
    def __init__(self, ctx):
        super().__init__("Etiketle", "Yeni partinin etiketlerini basıp kutulara yapıştırın — sonraki her işlem QR ile")
        self.ctx = ctx
        self.lots: list[dict] = []          # {sku, name, maker, unit, batch, qty}
        self.lots_lbl = label("", wrap=True)
        self.body.addWidget(self.lots_lbl)
        tl = QHBoxLayout()
        self.tpl = QComboBox()
        self.tpl.setMinimumHeight(34)
        self.tpl.currentIndexChanged.connect(self._tpl_changed)
        edit = button("Düzenle…", "edit", tip="Şablonun ölçü, QR ve alanlarını düzenle")
        edit.clicked.connect(self._design)
        tl.addWidget(self.tpl, 1)
        tl.addWidget(edit)
        self.body.addLayout(tl)
        f = QFormLayout()
        self.per_box = qty_spin("kg", 0)
        self.per_box.setSpecialValueText("— (tek etiket, tüm miktar)")
        self.per_box.setToolTip("Kutu / paket başına miktar. Girilirse her kutu için ayrı etiket basılır.")
        self.per_box.valueChanged.connect(self._preview)
        f.addRow(label("Kutu başına", muted=True), self.per_box)
        self.body.addLayout(f)
        self.pic = QLabel()
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pic.setMinimumHeight(150)
        self.pic.setStyleSheet(f"background:{T.c['grid']}; border-radius:8px;")
        self.body.addWidget(self.pic)
        self.count = label("", muted=True, wrap=True)
        self.body.addWidget(self.count)
        btns = QHBoxLayout()
        pdf = button("PDF", "download")
        pdf.clicked.connect(self._pdf)
        prn = button("Etiketleri yazdır", "printer", variant="primary")
        prn.clicked.connect(self._print)
        btns.addWidget(pdf)
        btns.addWidget(prn, 1)
        self.body.addLayout(btns)
        # start printing automatically when a new lot is created (goods receipt, assign lot code, sub-lot) — per computer
        self.auto = QCheckBox("Yeni parti oluşunca kendiliğinden yazdır")
        self.auto.setToolTip("Kaydettikten sonra 'Etiketleri yazdır'a basmaya gerek kalmaz. ZPL yazıcıda doğrudan "
                             "basılır; Windows yazıcısında yazdırma penceresi açılır.")
        self.auto.setChecked(str(QSettings(APP_ORG, "WMS").value(AUTO_KEY, "0")) == "1")
        self.auto.toggled.connect(lambda on: QSettings(APP_ORG, "WMS").setValue(AUTO_KEY, "1" if on else "0"))
        self.body.addWidget(self.auto)
        self.template = lt.PRESETS[0]
        self._load_templates()
        self.setVisible(False)

    # ---- template ----
    def _load_templates(self, select: str | None = None):
        with self.ctx.scope() as s:
            tpls, cur = lt.load(s), select or lt.current(s).name
        self.tpl.blockSignals(True)
        self.tpl.clear()
        for t in tpls:
            self.tpl.addItem(t.name, t.name)
        self.tpl.setCurrentIndex(max(0, self.tpl.findData(cur)))
        self.tpl.blockSignals(False)
        self._tpl_changed()

    def _tpl_changed(self, *_):
        with self.ctx.scope() as s:
            self.template = lt.get(s, self.tpl.currentData())
            lt.set_current(s, self.template.name)
        self._preview()

    def _design(self):
        dlg = LabelDesigner(self.ctx, self.template, self)
        if dlg.exec() and dlg.saved_name:
            self._load_templates(dlg.saved_name)

    # ---- veri ----
    def set_lots(self, lots: list[dict], auto: bool = False):
        """auto=True: new lots of the operation just saved — printing starts if 'print automatically' is on."""
        self.lots = lots
        self.setVisible(bool(lots))
        if not lots:
            return
        if auto and self.auto.isChecked():
            QTimer.singleShot(0, self._print)             # refresh the screen first, then print
        unit = lots[0]["unit"]
        self.per_box.blockSignals(True)
        from .widgets import set_qty_unit
        set_qty_unit(self.per_box, unit)
        self.per_box.setValue(0)
        self.per_box.setSuffix(f" {unit}")
        self.per_box.blockSignals(False)
        self.lots_lbl.setText("<br>".join(f"<b>{l['sku']}</b> · " + (f"parti <b>{l['batch']}</b>" if l['batch'] else "giriş etiketi (parti yok)") + f" · {fmt(l['qty'])} {l['unit']}"
                                          for l in lots[:6]) + (f"<br>… +{len(lots) - 6}" if len(lots) > 6 else ""))
        self._preview()

    def items(self) -> list[dict] | None:
        """Labels to print: split by quantity per box; total = lot quantity."""
        per = units.norm(self.per_box.value())
        out = []
        for l in self.lots:
            if units.is_count_unit(l["unit"]) and per and not units.is_whole(per):
                self.ctx.fail(f"{l['sku']} '{l['unit']}' ile sayılıyor; kutu başına miktar tam sayı olmalı")
                return None
            parts = []
            if per and per < l["qty"]:
                left = l["qty"]
                while left > 0:
                    parts.append(units.norm(min(per, left)))
                    left = units.norm(left - per)
            else:
                parts = [l["qty"]]
            for q in parts:
                out.append({"kind": "item", "payload": labels.item_payload(l["sku"], l["batch"], q, maker=l.get("code", "")), "sku": l["sku"],
                            "name": l["name"], "batch": l["batch"] or None, "qty_text": f"{fmt(q)} {l['unit']}",
                            "maker": l["maker"], "location": l.get("location", ""),
                            "expiry": l["expiry"].strftime("%d.%m.%Y") if l.get("expiry") else ""})
        return out

    def _preview(self, *_):
        if not self.lots:
            return
        its = self.items() or []
        t = self.template
        if its:
            scale = min(330 / t.w_mm, 140 / t.h_mm)
            from .pages.labels import _enriched
            self.pic.setPixmap(QPixmap.fromImage(lr.preview(t, _enriched(self.ctx, its[:1])[0], scale)))
        self.count.setText(f"{len(its)} etiket · şablon: {t.name}" + (f" · {t.per_page} etiket/A4" if t.sheet == "A4" else ""))

    # ---- output ----
    def _print(self):
        from .pages.labels import send_to_printer          # error message + print history shared
        its = self.items()
        if its:
            send_to_printer(self, self.ctx, self.template, its)

    def _pdf(self):
        its = self.items()
        if not its:
            return
        path, _ = QFileDialog.getSaveFileName(self, "PDF kaydet", f"etiket_{self.lots[0]['batch'] or self.lots[0]['sku']}.pdf", "PDF (*.pdf)")
        if path:
            from .pages.labels import save_and_open_pdf
            save_and_open_pdf(self, self.ctx, path, self.template, its)
