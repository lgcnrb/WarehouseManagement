# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Goods receipt invoice / packing-list review, product matching, and single or batch import."""
from __future__ import annotations

import base64
from pathlib import Path

from PyQt6.QtCore import QEvent, Qt, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QPixmap
from PyQt6.QtWidgets import (QApplication, QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPlainTextEdit, QScrollArea, QSizePolicy, QSplitter, QTableWidgetItem, QTabWidget,
                             QVBoxLayout, QWidget)

from ..i18n import t
from ..config import UNITS
from ..models import Product
from ..services import catalog, receiving_document
from ..units import decimals_for, is_whole, norm
from .base import Cell, make_table, set_rows
from .widgets import button, dialog_header, divider, flow_host, label, no_wheel, qty_spin


class _DocumentReader(QThread):
    loaded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, path, parent):
        super().__init__(parent)
        self.path = Path(path)

    def run(self):
        try:
            with self.path.open("rb") as stream:
                pages = receiving_document.read_document(stream.read(receiving_document.MAX_BYTES + 1), self.path.name)
            self.loaded.emit(pages)
        except receiving_document.DocumentError as error:
            self.failed.emit(str(error))
        except OSError:
            self.failed.emit("Belge açılamadı.")


class _AIExtractor(QThread):
    loaded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, ctx, pages, vision, parent):
        super().__init__(parent)
        self.ctx, self.pages = ctx, pages
        self.vision = vision

    def run(self):
        try:
            reply = receiving_document.request_ai_text(self.pages, *self.vision)
            with self.ctx.scope() as s:
                res = receiving_document.parse_pasted_document(s, reply, pages=self.pages)
            self.loaded.emit(res)
        except receiving_document.DocumentError as error:
            self.failed.emit(str(error))
        except Exception as error:  # noqa: BLE001 — surfaced cleanly in the dialog
            self.failed.emit(str(error))


class _PasteTableDialog(QDialog):
    """Zero-API fallback: paste Excel rows, Markdown table, or a Gemini JSON response."""

    def __init__(self, parent=None, *, browser_mode=False):
        super().__init__(parent)
        self.setWindowTitle(t("Tablo veya Google AI yanıtı yapıştır"))
        self.resize(620, 420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(10)
        lay.addWidget(label(
            "Gemini’yi açın, belgeyi yükleyip kopyalanan istemi gönderin. Yanıtı buraya yapıştırın."
            if browser_mode else
            "Excel'den kopyaladığınız satırları veya Gemini / Google AI'dan aldığınız JSON yanıtını yapıştırın.",
            muted=True, wrap=True,
        ))
        top = QHBoxLayout()
        b_ask = button("Hazır sorguyu kopyala & Gemini'yi aç", "copy",
                       tip="Belge okuma sorgusunu panoya kopyalar ve gemini.google.com adresini açar")
        b_ask.clicked.connect(self._open_gemini)
        top.addWidget(b_ask)
        top.addStretch(1)
        lay.addLayout(top)
        self.edit = QPlainTextEdit()
        self.edit.setPlaceholderText("Model\tDescription\tQty\n6204-2RS\tRulman\t10")
        lay.addWidget(self.edit, 1)
        foot = QHBoxLayout()
        foot.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        ok = button("Satırları ayrıştır", "check", variant="primary")
        ok.clicked.connect(self.accept)
        foot.addWidget(cancel)
        foot.addWidget(ok)
        lay.addLayout(foot)

    def _open_gemini(self):
        QApplication.clipboard().setText(receiving_document.AI_DOCUMENT_PROMPT)
        QDesktopServices.openUrl(QUrl(receiving_document.AI_DOCUMENT_BROWSER_URL))


class ReceiveDocumentDialog(QDialog):
    """Review an invoice / packing list (Excel, CSV, PDF, or photo) and transfer one line or commit all in bulk."""

    def __init__(self, ctx, review, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.review = dict(review or {"pages": [], "rows": []})
        self.review.setdefault("pages", [])
        self.review.setdefault("rows", [])
        self.review.setdefault("unmatched", [])
        self.choice = None
        self.batch_result = None
        self.reader = None
        self._items: list[dict] = []
        self._spins: list = []

        self.setWindowTitle(t("Mal kabul belgesi"))
        area = self.screen().availableGeometry()
        self.resize(min(1220, area.width() - 36), min(760, area.height() - 50))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)
        layout.addWidget(dialog_header(
            "Mal kabul belgesi",
            "PDF, fotoğraf, Excel veya CSV",
            "inbox",
        ))

        bar_host = flow_host(8)
        bar = bar_host.layout()
        self.open_file = button("Belge seç…", "upload", variant="primary")
        self.open_file.clicked.connect(self._open)
        self.ai_btn = button("AI ile oku (Gemini)", "search",
                             tip="Fotoğraf veya taranmış PDF tablolarını Gemini Vision ile yüksek doğrulukla okur")
        self.ai_btn.clicked.connect(self._run_ai)
        self.paste_btn = button("Tablo / yanıt yapıştır", "copy",
                                tip="API anahtarı olmadan Excel satırlarını veya Google AI yanıtını yapıştırın")
        self.paste_btn.clicked.connect(lambda: self._paste_table())
        self.page = QComboBox()
        self.page.setAccessibleName(t("Belge sayfası"))
        self.page.setMinimumHeight(34)
        self.page.currentIndexChanged.connect(self._show_page)
        no_wheel(self.page)
        bar.addWidget(self.open_file)
        bar.addWidget(self.ai_btn)
        bar.addWidget(self.paste_btn)
        bar.addWidget(self.page)
        layout.addWidget(bar_host)

        split = QSplitter()
        layout.addWidget(split, 1)

        # Left pane: document preview + extracted text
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
        self._left_tabs = tabs
        split.addWidget(tabs)

        # Right pane: warehouse, doc ref, full checkable item table, match/new-product tools
        right = QWidget()
        body = QVBoxLayout(right)
        body.setContentsMargins(8, 0, 0, 0)
        body.setSpacing(8)

        meta = QHBoxLayout()
        meta.addWidget(label("Depo", muted=True))
        self.wh = QComboBox()
        self.wh.addItem(t("Ana depo"), "ANA")
        self.wh.addItem(t("Küçük depo"), "KUCUK")
        self.wh.setMinimumHeight(34)
        no_wheel(self.wh)
        meta.addWidget(self.wh)
        meta.addWidget(label("Belge / İrsaliye no", muted=True))
        self.doc_ref = QLineEdit()
        self.doc_ref.setPlaceholderText("İsteğe bağlı (hareket notuna yazılır)")
        self.doc_ref.setMinimumHeight(34)
        self.doc_ref.setMaxLength(80)
        self.doc_ref.textChanged.connect(lambda *_: self._sync())
        meta.addWidget(self.doc_ref, 1)
        body.addLayout(meta)

        self.dup_banner = label("", wrap=True)
        self.dup_banner.setProperty("role", "dangerBanner")
        self.dup_banner.setStyleSheet(
            "QLabel { background: #FEF2F2; color: #991B1B; border: 1px solid #FCA5A5; "
            "border-radius: 6px; padding: 8px 10px; font-weight: 600; }"
        )
        self.dup_banner.setVisible(False)
        body.addWidget(self.dup_banner)

        self.unmatched_notice = label("", wrap=True)
        self.unmatched_notice.setVisible(False)
        body.addWidget(self.unmatched_notice)

        qty_review = QHBoxLayout()
        self.qty_notice = label("", wrap=True)
        self.qty_review_btn = button("İlk eksik miktara git", "edit")
        self.qty_review_btn.clicked.connect(self._focus_missing_qty)
        qty_review.addWidget(self.qty_notice, 1)
        qty_review.addWidget(self.qty_review_btn)
        body.addLayout(qty_review)

        self.table = make_table(["", "Belge kodu / IFS", "Ürün", "Miktar", "Durum"],
                                stretch=2, widths={0: 36, 1: 155, 3: 118, 4: 96}, keep=[0, 3, 4])
        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.table.setSortingEnabled(False)
        self.table.itemChanged.connect(self._checked_changed)
        self.table.itemSelectionChanged.connect(self._select)
        body.addWidget(self.table, 1)

        tools = flow_host(6)
        tl = tools.layout()
        b_all = button("Tümünü seç")
        b_all.clicked.connect(lambda: self._check_all(True))
        b_none = button("Hiçbiri")
        b_none.clicked.connect(lambda: self._check_all(False))
        self.edit_row_btn = button("Satırı düzelt…", "edit")
        self.edit_row_btn.clicked.connect(lambda: self._edit_draft(self._selected_index()))
        self.add_row_btn = button("Belgeye satır ekle…", "plus")
        self.add_row_btn.clicked.connect(lambda: self._edit_draft(None))
        self.pick_btn = button("Ürün eşleştir…", "search",
                               tip="Seçili belge satırını katalogdaki mevcut bir ürünle eşleştir")
        self.pick_btn.clicked.connect(self._pick_product_for_row)
        self.new_btn = button("Yeni ürün oluştur…", "plus",
                              tip="Bu satırdaki bilgilerle yeni ürün oluştur ve eşleştir")
        self.new_btn.clicked.connect(self._create_product_for_row)
        self.new_btn.setVisible(ctx.can("catalog"))
        self.summary_lbl = label("", muted=True)
        for w in (b_all, b_none, self.edit_row_btn, self.add_row_btn, self.pick_btn, self.new_btn, self.summary_lbl):
            tl.addWidget(w)
        body.addWidget(tools)

        self.line = label("", muted=True, wrap=True)
        self.line.setTextFormat(Qt.TextFormat.PlainText)
        body.addWidget(self.line)

        split.addWidget(right)
        split.setSizes([430, 760])
        self._review_split = split
        self._split_sizes = {Qt.Orientation.Vertical: [180, 420], Qt.Orientation.Horizontal: [430, 760]}

        self.status = label("", muted=True, wrap=True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        layout.addWidget(divider())

        footer = flow_host(8, align_right=True)
        foot = footer.layout()
        self.close_button = button("Kapat")
        self.close_button.clicked.connect(self.reject)
        self.transfer = button("Tek satırı forma aktar", "edit",
                               tip="Yalnızca seçili satırı normal Mal Geldi formuna doldurur (özel SKT / raf seçimi için)")
        self.transfer.clicked.connect(self._apply_single)
        self.commit_btn = button("Seçilenleri toplu mal kabul yap", "check", variant="primary",
                                 tip="İşaretli tüm eşleşmiş ürünleri tek işlemde mal kabul kaydeder ve parti etiketlerini hazırlar")
        self.commit_btn.clicked.connect(self._commit_batch)
        foot.addWidget(self.close_button)
        foot.addWidget(self.transfer)
        foot.addWidget(self.commit_btn)
        layout.addWidget(footer)

        self._fit_review_split()
        self._draw()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "_review_split"):
            self._fit_review_split()

    def _fit_review_split(self):
        current = self._review_split.orientation()
        stacked = self.width() < (912 if current == Qt.Orientation.Vertical else 900)
        orientation = Qt.Orientation.Vertical if stacked else Qt.Orientation.Horizontal
        if current != orientation:
            sizes = self._review_split.sizes()
            if all(sizes):
                self._split_sizes[current] = sizes
            self._review_split.setOrientation(orientation)
            self._review_split.setSizes(self._split_sizes[orientation])

    # ---- document loading
    def _set_busy(self, busy: bool, msg: str = ""):
        self.open_file.setEnabled(not busy)
        self.paste_btn.setEnabled(not busy)
        self.close_button.setEnabled(not busy)
        self.ai_btn.setEnabled(not busy and any(p.get("image") for p in self.review.get("pages") or []))
        if busy:
            self.transfer.setEnabled(False)
            self.commit_btn.setEnabled(False)
        if msg:
            self.status.setText(t(msg))

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, t("Mal kabul belgesi"), "",
            "Excel / CSV / PDF / Fotoğraf (*.xlsx *.csv *.tsv *.pdf *.jpg *.jpeg *.png *.webp)",
        )
        if not path:
            return
        self._set_busy(True, "Belge okunuyor…")
        self.reader = _DocumentReader(path, self)
        self.reader.loaded.connect(self._loaded_pages)
        self.reader.failed.connect(lambda error: self.status.setText(t(error)))
        self.reader.finished.connect(self._finished)
        self.reader.start()

    def _run_ai(self):
        pages = self.review.get("pages") or []
        if not any(p.get("image") for p in pages):
            self.status.setText(t("AI ile okunacak belge görseli yok — PDF veya fotoğraf seçin."))
            return
        with self.ctx.scope() as s:
            vision = receiving_document.vision_config(s)
        if not vision[0]:
            self._paste_table(browser_mode=True)
            return
        self._set_busy(True, "Google AI (Gemini) belge satırlarını okuyor…")
        self.reader = _AIExtractor(self.ctx, pages, vision, self)
        self.reader.loaded.connect(self._loaded_review)
        self.reader.failed.connect(lambda error: self.status.setText(f"⚠ {error}"))
        self.reader.finished.connect(self._finished)
        self.reader.start()

    def _paste_table(self, *, browser_mode=False):
        dlg = _PasteTableDialog(self, browser_mode=browser_mode)
        if not dlg.exec():
            return
        try:
            with self.ctx.scope() as s:
                res = receiving_document.parse_pasted_document(s, dlg.edit.toPlainText(), pages=self.review.get("pages"))
        except receiving_document.DocumentError as error:
            self.status.setText(f"⚠ {error}")
            return
        self._loaded_review(res)

    def _finished(self):
        if self.reader is not None:
            self.reader.deleteLater()
            self.reader = None
        self._set_busy(False)
        self._sync()

    def reject(self):
        if self.reader is None:
            super().reject()

    def _loaded_pages(self, pages):
        with self.ctx.scope() as s:
            self.review = receiving_document.review_document(s, pages)
        self.status.clear()
        self._draw()

    def _loaded_review(self, review):
        if self.doc_ref.text().strip() and not review.get("doc_ref"):
            review["doc_ref"] = self.doc_ref.text().strip()
        self.review = review
        self.status.clear()
        self._draw()

    # ---- rendering
    def _draw(self):
        self.page.blockSignals(True)
        self.page.clear()
        for page in self.review.get("pages") or []:
            title = page.get("title") or f"{t('Sayfa')} {page['number']}"
            self.page.addItem(title)
        self.page.setEnabled(self.page.count() > 1)
        self.page.blockSignals(False)
        if self.page.count():
            self._show_page(0)
        else:
            self._show_page(-1)

        self.doc_ref.setText(self.review.get("doc_ref") or "")

        draft = self.review.get("draft_rows")
        if draft is None:
            draft = (self.review.get("rows") or []) + (self.review.get("unmatched") or [])
        self._items = [dict(row) for row in draft]
        self._rebuild_table()
        self.ai_btn.setEnabled(self.reader is None and any(p.get("image") for p in self.review.get("pages") or []))

        if self.review.get("pages") and not self._items and not self.status.text():
            has_img = any(p.get("image") for p in self.review["pages"])
            self.status.setText(t(
                "Yerel OCR kayıtlı kod bulamadı — fotoğraf/tarama için 'AI ile oku (Gemini)' deneyin."
                if has_img else "Belgede okunabilir ürün satırı bulunamadı."
            ))

    def _rebuild_table(self):
        self._spins = []
        self.table.blockSignals(True)
        rows = []
        for it in self._items:
            doc_code = " · ".join(x for x in (it.get("doc_ifs"), it.get("doc_code")) if x) or "—"
            if it.get("id"):
                prod_cell = Cell(f"{it['sku']} · {it['name']}", bold=True)
                status_cell = Cell(it.get("match_kind") or "Eşleşti", "success")
            else:
                prod_cell = Cell(it.get("doc_name") or it.get("name") or "—", "muted")
                status_cell = Cell(t(it.get("match_issue") or "Eşleşmedi"), "warning")
            rows.append(["", doc_code, prod_cell, "", status_cell])
        set_rows(self.table, rows)

        for i, it in enumerate(self._items):
            matched = bool(it.get("id"))
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemFlag.ItemIsUserCheckable | (Qt.ItemFlag.ItemIsEnabled if matched else Qt.ItemFlag.NoItemFlags))
            has_qty = bool(it.get("qty") and it["qty"] > 0)
            checked = it.setdefault("checked", matched and has_qty)
            chk.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
            self.table.setItem(i, 0, chk)

            sp = qty_spin(it.get("unit") or "adet", 0, 10_000_000)
            sp.setDecimals(decimals_for(it.get("unit") or "adet"))
            sp.setSuffix(" " + t(it.get("unit") or "adet"))
            sp.setSpecialValueText(t("—"))
            sp.setAccessibleName(t("Miktar") + ": " + (it.get("sku") or it.get("doc_code") or it.get("name", "")))
            sp.setValue(float(it.get("qty") or 0))
            no_wheel(sp)
            sp.valueChanged.connect(lambda val, row_i=i: self._qty_changed(row_i, val))
            self.table.setCellWidget(i, 3, sp)
            self._spins.append(sp)
        self.table.blockSignals(False)
        self.table.empty_text = t("Belge yükleyin (Excel, CSV, PDF veya fotoğraf)")
        self._select()
        self._sync()

    def _qty_changed(self, row_i: int, val: float):
        if 0 <= row_i < len(self._items):
            item = self._items[row_i]
            missing = not item.get("qty")
            item["qty"] = norm(val) if val > 0 else None
            if missing and item.get("id") and item["qty"]:
                self.table.item(row_i, 0).setCheckState(Qt.CheckState.Checked)
        self._sync()

    def _checked_changed(self, item):
        if item.column() == 0 and 0 <= item.row() < len(self._items):
            self._items[item.row()]["checked"] = item.checkState() == Qt.CheckState.Checked
        self._sync()

    def _focus_missing_qty(self):
        for i, item in enumerate(self._items):
            if item.get("id") and not item.get("qty"):
                self.table.selectRow(i)
                self.table.scrollToItem(self.table.item(i, 0))
                self._spins[i].setFocus()
                self._spins[i].selectAll()
                break

    def _show_page(self, index):
        pages = self.review.get("pages") or []
        if index < 0 or index >= len(pages):
            self.image = QPixmap()
            self.preview.clear()
            self.preview.setMinimumHeight(0)
            self.text.clear()
            return
        page = pages[index]
        self.preview.clear()
        if page.get("image"):
            self.image.loadFromData(base64.b64decode(page["image"]), "JPEG")
            self._fit_image()
            self._left_tabs.setCurrentIndex(0)
        else:
            self.image = QPixmap()
            self.preview.setText(t("Tablo dosyası — 'Okunan metin' sekmesinden içeriği görebilirsiniz."))
            self._left_tabs.setCurrentIndex(1)
        self.text.setPlainText(page.get("text") or "")
        if page.get("warning"):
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

    # ---- row selection & manual linking
    def snapshot_review(self):
        return {**self.review, "draft_rows": self._items,
                "doc_ref": self.doc_ref.text().strip()}

    def _edit_draft(self, index: int | None):
        if self.reader is not None or index == -1:
            return
        old = self._items[index] if index is not None else {}
        editor = QDialog(self)
        editor.setWindowTitle(t("Satırı düzelt…" if old else "Belgeye satır ekle…"))
        editor.resize(520, 330)
        layout = QVBoxLayout(editor)
        source = label("", wrap=True, muted=True)
        source.setTextFormat(Qt.TextFormat.PlainText)
        source.setText(old.get("line") or t("Önizlemedeki belgeye bakarak satırı düzenleyin."))
        layout.addWidget(source)
        form = QFormLayout()
        layout.addLayout(form)
        fields = {}
        for key, title, limit in (("name", "Belgedeki ürün adı", 240), ("code", "Model / stok kodu", 120),
                                  ("ifs", "IFS kodu", 40), ("qty", "Miktar", 14)):
            field = QLineEdit()
            field.setMaxLength(limit)
            value = old.get("doc_" + key) if key != "qty" else old.get("qty") or old.get("doc_qty")
            field.setText(str(value) if value is not None else "")
            fields[key] = field
            form.addRow(t(title), field)
        fields["ifs"].setPlaceholderText(catalog.IFS_EXAMPLE)
        unit = QComboBox()
        initial_unit = old.get("doc_unit") or old.get("unit") or ""
        unit.addItem(t("Birim belirtilmemiş"), "")
        for value in dict.fromkeys([*UNITS, initial_unit]):
            if value:
                unit.addItem(t(value), value)
        unit.setCurrentIndex(unit.findData(initial_unit))
        form.addRow(t("Belgedeki birim"), unit)
        error = label("", wrap=True)
        error.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(error)
        foot = QHBoxLayout()
        layout.addLayout(foot)
        remove = button("Taslak satırını çıkar", "trash")
        remove.clicked.connect(lambda: editor.done(2))
        if old:
            foot.addWidget(remove)
        foot.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(editor.reject)
        foot.addWidget(cancel)
        save = button("Taslağa uygula", "check", variant="primary")
        foot.addWidget(save)
        result = {}

        def apply():
            values = {key: field.text().strip() for key, field in fields.items()}
            values["unit"] = unit.currentData()
            same_identity = all(values[key] == (old.get("doc_" + key) or "") for key in ("name", "code", "ifs"))
            try:
                with self.ctx.scope() as s:
                    result.update(receiving_document.correct_draft_row(
                        s, values, old.get("id") if same_identity else None))
            except receiving_document.DocumentError as exc:
                error.setText(t(str(exc)))
                return
            editor.accept()

        save.clicked.connect(apply)
        answer = editor.exec()
        if answer == 2 and index is not None:
            self._items.pop(index)
            index = min(index, len(self._items) - 1)
        elif answer == QDialog.DialogCode.Accepted:
            result.update({
                "page": old.get("page") or max(1, self.page.currentIndex() + 1),
                "line": old.get("line") or "",
                "checked": bool(old.get("checked") and old.get("id") == result["id"] and result["qty"]),
            })
            if index is None:
                index = len(self._items)
                self._items.append(result)
            else:
                self._items[index] = result
        else:
            return
        self._rebuild_table()
        if index >= 0:
            self.table.selectRow(index)

    def _selected_index(self) -> int:
        idx = self.table.currentRow()
        return idx if self.table.selectedItems() and 0 <= idx < len(self._items) else -1

    def _selected(self) -> dict | None:
        idx = self._selected_index()
        return self._items[idx] if idx >= 0 else None

    def _select(self):
        row = self._selected()
        issue = row.get("match_issue") if row else None
        transcript = row.get("line") if row else None
        self.line.setText("\n".join(part for part in (t(issue) if issue else None, transcript) if part))
        if row and row.get("page") and 1 <= row["page"] <= self.page.count():
            self.page.setCurrentIndex(row["page"] - 1)
        self.pick_btn.setEnabled(row is not None)
        self.new_btn.setEnabled(row is not None and not row.get("id"))
        self._sync()

    def _link_product(self, row_i: int, pid: int, kind: str):
        with self.ctx.scope() as s:
            pr = s.get(Product, pid)
            if pr is None:
                return
            it = self._items[row_i]
            it["id"] = pr.id
            it["sku"] = pr.sku or ""
            it["name"] = pr.name or pr.code
            it["unit"] = pr.unit
            it["decimals"] = decimals_for(pr.unit)
            if ((it.get("doc_unit") and it["doc_unit"] != pr.unit)
                    or (not it["decimals"] and not is_whole(it.get("qty") or 0))):
                it["qty"] = None
            it["match_kind"] = kind
            it.pop("match_issue", None)
            it["checked"] = bool(it.get("qty"))
        self._rebuild_table()
        self.table.selectRow(row_i)

    def _pick_product_for_row(self):
        idx = self._selected_index()
        if idx < 0:
            return
        from .product_parts import choose_product
        pid = choose_product(self.ctx, self)
        if pid is not None:
            self._link_product(idx, pid, "Elle")

    def _create_product_for_row(self):
        idx = self._selected_index()
        if idx < 0 or not self.ctx.can("catalog") or self._items[idx].get("id"):
            return
        it = self._items[idx]
        from .dialogs import ProductDialog
        prefill = {"code": it.get("doc_code") or "", "unit": it.get("doc_unit") or "adet"}
        dlg = ProductDialog(self.ctx, None, self, prefill=prefill)
        dlg.name.setText(it.get("doc_name") or it.get("doc_code") or "")
        if it.get("doc_ifs"):
            dlg.ifs.setText(it["doc_ifs"])
        if dlg.exec() and dlg.saved_id:
            self.ctx.data_changed.emit()
            self._link_product(idx, dlg.saved_id, "Yeni ürün")

    def _check_all(self, on: bool):
        self.table.blockSignals(True)
        for i, it in enumerate(self._items):
            chk = self.table.item(i, 0)
            if chk and (chk.flags() & Qt.ItemFlag.ItemIsEnabled):
                it["checked"] = bool(on and it.get("id") and it.get("qty"))
                chk.setCheckState(Qt.CheckState.Checked if it["checked"] else Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._sync()

    def _checked_items(self) -> list[dict]:
        out = []
        for i, it in enumerate(self._items):
            chk = self.table.item(i, 0)
            qty = self._spins[i].value() if i < len(self._spins) else float(it.get("qty") or 0)
            if chk and chk.checkState() == Qt.CheckState.Checked and it.get("id") and qty > 0:
                out.append({"product_id": it["id"], "qty": norm(qty), "unit": it.get("unit") or "adet"})
        return out

    def _is_duplicate_blocked(self) -> bool:
        dup = self.review.get("duplicate")
        if not dup:
            return False
        reason = dup.get("reason")
        if reason == "file":
            return True
        if reason == "items":
            return not self.doc_ref.text().strip()
        if reason == "doc_ref":
            orig = receiving_document.norm_doc_ref(dup.get("doc_ref") or "")
            cur = receiving_document.norm_doc_ref(self.doc_ref.text())
            return bool(orig and cur == orig)
        return True

    def _sync(self):
        busy = self.reader is not None
        self.edit_row_btn.setEnabled(not busy and self._selected() is not None)
        self.add_row_btn.setEnabled(not busy and bool(
            self.review.get("pages") or self.review.get("rows") or self.review.get("unmatched")))
        dup = self.review.get("duplicate")
        blocked = self._is_duplicate_blocked()
        if dup and blocked:
            self.dup_banner.setText(f"⛔ {dup.get('message') or ''}")
            self.dup_banner.setVisible(True)
        else:
            self.dup_banner.setVisible(False)
        checked = self._checked_items()
        matched_total = sum(1 for it in self._items if it.get("id"))
        unmatched_total = len(self._items) - matched_total
        hint = ("Katalogda bulunmayan {} kalem var. Satırı seçip mevcut ürünle eşleştirin veya yeni ürün oluşturun."
                if self.ctx.can("catalog") else
                "Katalogda bulunmayan {} kalem var. Mevcut ürünle eşleştirin veya yöneticinize bildirin.")
        self.unmatched_notice.setText(t(hint).format(unmatched_total))
        self.unmatched_notice.setVisible(bool(unmatched_total))
        missing_qty = sum(1 for it in self._items if it.get("id") and not it.get("qty"))
        self.qty_notice.setText(t("{} eşleşen kalem için miktarı belgeden kontrol edip girin.").format(missing_qty))
        self.qty_notice.setVisible(bool(missing_qty))
        self.qty_review_btn.setVisible(bool(missing_qty))
        self.summary_lbl.setText(
            f"{len(checked)} / {matched_total} eşleşen seçili"
            + (f" · {unmatched_total} eşleşmedi" if unmatched_total else "")
            if self._items else ""
        )
        sel = self._selected()
        sel_idx = self._selected_index()
        sel_qty = self._spins[sel_idx].value() if 0 <= sel_idx < len(self._spins) else 0
        self.transfer.setEnabled(not busy and not blocked and sel is not None and bool(sel.get("id")) and sel_qty > 0)
        self.commit_btn.setEnabled(not busy and not blocked and bool(checked))
        self.commit_btn.setText(
            f"{t('Seçilenleri toplu mal kabul yap')} ({len(checked)})" if checked else t("Seçilenleri toplu mal kabul yap")
        )

    # ---- actions
    def _apply_single(self):
        if self.reader is not None or self._is_duplicate_blocked():
            return
        idx = self._selected_index()
        if idx < 0:
            return
        it = self._items[idx]
        qty = self._spins[idx].value()
        if not it.get("id") or qty <= 0:
            return
        self.choice = (it["id"], norm(qty))
        self.accept()

    def _commit_batch(self):
        picked = self._checked_items()
        if not picked or self.reader is not None or self._is_duplicate_blocked():
            return
        if self.review.get("doc_hash") and len(picked) < len(self._items):
            partial = QMessageBox(QMessageBox.Icon.Warning, t("Kısmi mal kabul"),
                                  t("Belgede {} kalem var. Seçili {} kalem kaydedilirse belge işlenmiş sayılır.")
                                  .format(len(self._items), len(picked)), parent=self)
            proceed = partial.addButton(t("Seçili kalemleri kaydet"), QMessageBox.ButtonRole.AcceptRole)
            review = partial.addButton(t("Belgeye dön"), QMessageBox.ButtonRole.RejectRole)
            partial.setDefaultButton(review)
            partial.exec()
            if partial.clickedButton() is not proceed:
                return
        wh = self.wh.currentData() or "ANA"
        try:
            with self.ctx.scope() as s:
                res = receiving_document.commit_batch(
                    s,
                    picked,
                    wh=wh,
                    user=self.ctx.username,
                    doc_ref=self.doc_ref.text().strip(),
                    doc_hash=str(self.review.get("doc_hash") or ""),
                )
        except (receiving_document.DocumentError, catalog.CatalogError, ValueError) as error:
            self.status.setText(f"⚠ {error}")
            return
        except Exception as error:  # noqa: BLE001 — stock errors surfaced cleanly
            self.status.setText(f"⚠ {error}")
            return
        self.batch_result = res
        self.accept()
