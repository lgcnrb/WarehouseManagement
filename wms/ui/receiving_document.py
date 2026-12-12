# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Goods receipt document review and single-line transfer to the normal form."""
import base64
from pathlib import Path

from PyQt6.QtCore import QEvent, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QPlainTextEdit, QScrollArea, QSizePolicy,
                             QSplitter, QTabWidget, QVBoxLayout, QWidget)

from ..i18n import t
from ..services import receiving_document
from ..units import decimals_for, fmt
from .base import make_table, set_rows
from .widgets import button, dialog_header, label, qty_spin


class _DocumentReader(QThread):
    loaded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, path, parent):
        super().__init__(parent)
        self.path = Path(path)

    def run(self):
        try:
            with self.path.open("rb") as stream:
                pages = receiving_document.read_document(stream.read(receiving_document.MAX_BYTES + 1))
            self.loaded.emit(pages)
        except receiving_document.DocumentError as error:
            self.failed.emit(str(error))
        except OSError:
            self.failed.emit("Belge açılamadı.")


class ReceiveDocumentDialog(QDialog):
    def __init__(self, ctx, review, parent=None):
        super().__init__(parent)
        self.ctx, self.review = ctx, review
        self.choice = None
        self.reader = None
        self.setWindowTitle(t("Mal kabul belgesi"))
        area = self.screen().availableGeometry()
        self.resize(min(1100, area.width() - 36), min(730, area.height() - 50))
        layout = QVBoxLayout(self)
        layout.addWidget(dialog_header("Mal kabul belgesi", "İrsaliye, packing list veya fatura", "inbox"))
        bar = QHBoxLayout()
        self.open_file = button("PDF veya fotoğraf seç…", "upload")
        self.open_file.clicked.connect(self._open)
        self.page = QComboBox()
        self.page.setAccessibleName(t("Belge sayfası"))
        self.page.currentIndexChanged.connect(self._show_page)
        bar.addWidget(self.open_file)
        bar.addStretch()
        bar.addWidget(self.page)
        layout.addLayout(bar)

        split = QSplitter()
        layout.addWidget(split, 1)
        tabs = QTabWidget()
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.preview.setAccessibleName(t("Belge önizlemesi"))
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)
        self.image = QPixmap()
        self.scroller = QScrollArea()
        self.scroller.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroller.setWidget(self.preview)
        self.scroller.setWidgetResizable(True)
        self.scroller.viewport().installEventFilter(self)
        tabs.addTab(self.scroller, t("Belge önizlemesi"))
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        tabs.addTab(self.text, t("Okunan metin"))
        split.addWidget(tabs)
        right = QWidget()
        body = QVBoxLayout(right)
        body.addWidget(label("Eşleşen ürünler", h2=True))
        self.table = make_table(["Stok kodu", "Ürün", "Miktar"], stretch=1, widths={0: 100, 2: 82})
        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.table.setSortingEnabled(False)
        self.table.itemSelectionChanged.connect(self._select)
        body.addWidget(self.table, 1)
        self.line = label("", muted=True, wrap=True)
        self.line.setTextFormat(Qt.TextFormat.PlainText)
        body.addWidget(self.line)
        self.quantity = qty_spin("adet")
        self.quantity.setAccessibleName(t("Miktar"))
        self.quantity.valueChanged.connect(self._sync)
        body.addWidget(self.quantity)
        split.addWidget(right)
        split.setSizes([530, 530])
        self.status = label("", muted=True, wrap=True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        foot = QHBoxLayout()
        foot.addStretch()
        self.close_button = button("Kapat")
        self.close_button.clicked.connect(self.reject)
        self.transfer = button("Mal Geldi formuna aktar", "check", variant="primary")
        self.transfer.clicked.connect(self._apply)
        foot.addWidget(self.close_button)
        foot.addWidget(self.transfer)
        layout.addLayout(foot)
        self._draw()

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, t("Mal kabul belgesi"), "",
                                               "PDF / JPG / PNG / WebP (*.pdf *.jpg *.jpeg *.png *.webp)")
        if not path:
            return
        self.open_file.setEnabled(False)
        self.close_button.setEnabled(False)
        self.transfer.setEnabled(False)
        self.status.setText(t("Belge okunuyor…"))
        self.reader = _DocumentReader(path, self)
        self.reader.loaded.connect(self._loaded)
        self.reader.failed.connect(lambda error: self.status.setText(t(error)))
        self.reader.finished.connect(self._finished)
        self.reader.start()

    def _finished(self):
        self.reader.deleteLater()
        self.reader = None
        self.open_file.setEnabled(True)
        self.close_button.setEnabled(True)
        self._sync()

    def reject(self):
        if self.reader is None:
            super().reject()

    def _loaded(self, pages):
        with self.ctx.scope() as s:
            self.review = receiving_document.review_document(s, pages)
        self._draw()

    def _draw(self):
        self.page.clear()
        for page in self.review["pages"]:
            self.page.addItem(str(page["number"]))
        self.page.setEnabled(self.page.count() > 1)
        set_rows(self.table, [[row["sku"], row["name"], fmt(row["qty"]) if row["qty"] else "—"]
                              for row in self.review["rows"]])
        self._select()
        if self.review["pages"] and not self.review["rows"] and not self.status.text():
            self.status.setText(t("Belgede kayıtlı bir ürün kodu bulunamadı."))

    def _show_page(self, index):
        if index < 0:
            self.image = QPixmap()
            self.preview.clear()
            self.preview.setMinimumHeight(0)
            self.text.clear()
            self.status.clear()
            return
        page = self.review["pages"][index]
        self.preview.clear()
        self.image.loadFromData(base64.b64decode(page["image"]), "JPEG")
        self._fit_image()
        self.text.setPlainText(page["text"])
        self.status.setText(t(page["warning"]))

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Resize and watched is self.scroller.viewport():
            self._fit_image()
        return super().eventFilter(watched, event)

    def _fit_image(self):
        if self.image.isNull():
            return
        width = min(self.scroller.viewport().width(), self.image.width())
        painted = self.preview.pixmap()
        if width > 0 and (painted is None or painted.width() != width):
            fit = self.image.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)
            self.preview.setMinimumHeight(fit.height())
            self.preview.setPixmap(fit)

    def _selected(self):
        index = self.table.currentRow()
        return self.review["rows"][index] if self.table.selectedItems() and 0 <= index < len(self.review["rows"]) else None

    def _select(self):
        row = self._selected()
        self.quantity.setEnabled(row is not None)
        self.quantity.setDecimals(decimals_for(row["unit"] if row else "adet"))
        self.quantity.setSuffix(" " + t(row["unit"]) if row else "")
        self.quantity.setValue(row["qty"] or 0 if row else 0)
        self.line.setText(row["line"] if row else "")
        if row:
            self.page.setCurrentIndex(row["page"] - 1)
        self._sync()

    def _sync(self):
        self.transfer.setEnabled(self.reader is None and self._selected() is not None and self.quantity.value() > 0)

    def _apply(self):
        self.choice = (self._selected()["id"], self.quantity.value())
        self.accept()
