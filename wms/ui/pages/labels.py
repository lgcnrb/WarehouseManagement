# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Label printing: choose / design a template, preview, save as PDF or print directly.

Product label QR content: STOCKCODE&MAKERCODE&LOTCODE&QTY (e.g. KNV-0002&ORNEK-480&26110401010001&20).
When scanned on the Operations page, product, lot and quantity are filled in; the maker code is compared with the
record.
"""
from datetime import date

from PyQt6.QtCore import QSignalBlocker, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QSizePolicy, QSpinBox,
                             QVBoxLayout, QWidget)

from ... import units
from ...i18n import t as tr
from ...services import label_jobs, label_templates as lt, labels
from ...services.label_content import SAMPLES, enrich, label_barcode, label_qr, label_selection
from ...units import fmt
from .. import label_render as lr
from ..base import Page, make_table, selected_key, set_rows
from ..label_designer import LabelDesigner
from ..theme import T
from ..widgets import Card, Segmented, button, flow_host, label, no_wheel, qty_spin, scroll_column, search_edit


class _Preview(QLabel):
    """Takes the height that is left (never pushes the other rows) and is drawn again in its new size."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

    def resizeEvent(self, e):                # noqa: N802 (Qt name)
        super().resizeEvent(e)
        QTimer.singleShot(0, self.page.preview)


class LabelsPage(Page):
    title = "Etiketler"
    subtitle = "Ürün, parti ve adres etiketleri"

    def external_change(self):
        """Data changed elsewhere: not refreshed under the user's unsaved edits; refreshed when shown again."""
        self._dirty = True

    def __init__(self, ctx):
        super().__init__(ctx)
        self.mode = Segmented([("product", "Ürün etiketi"), ("lots", "Stoktaki partiler"),
                               ("location", "Adres etiketleri"), ("equipment", "Ekipman etiketleri")], "product")
        self.mode.changed.connect(self._mode_changed)
        self.body.addWidget(self.mode)
        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row, 1)

        left = Card("1 · Ne basılacak?", "Seçmek veya seçimi kaldırmak için satıra tıklayın.",
                    icon_name="tag")
        self.search = search_edit("Stok kodu, ürün, parti, adres veya ekipman ara…")
        self.search.changed.connect(self.refresh)
        left.body.addWidget(self.search)
        self.warehouse_filter = QComboBox()
        for text, code in (("Tüm depolar", ""), ("Ana depo", "ANA"), ("Küçük depo", "KUCUK")):
            self.warehouse_filter.addItem(text, code)
        self.warehouse_filter.setAccessibleName("Depo")
        self.warehouse_filter.hide()
        left.body.addWidget(self.warehouse_filter)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        self.list.setWordWrap(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.itemSelectionChanged.connect(self.preview)
        left.body.addWidget(self.list, 1)
        sel = QHBoxLayout()
        a = button("Sonuçları seç")
        a.clicked.connect(self.list.selectAll)
        c = button("Temizle")
        c.clicked.connect(self.list.clearSelection)
        sel.addWidget(a)
        sel.addWidget(c)
        sel.addStretch(1)
        self.list_info = label("", muted=True)
        sel.addWidget(self.list_info)
        left.body.addLayout(sel)
        row.addWidget(left, 3)

        right = Card("2 · Etiket ve şablon", icon_name="printer")
        tl = QHBoxLayout()
        self.tpl = QComboBox()
        self.tpl.setMinimumHeight(36)
        self.tpl.currentIndexChanged.connect(self._template_changed)
        design = button("Tasarla…", "edit", tip="Ölçü, yerleşim, QR boyutu ve gösterilecek bilgileri ayarla")
        design.clicked.connect(self.design)
        tl.addWidget(self.tpl, 1)
        tl.addWidget(design)
        right.body.addLayout(tl)

        area, mid = scroll_column(10)                    # a low window scrolls here; the print buttons stay in view
        self.opts = QFormLayout()
        self.f_qty = qty_spin("kg", 0)          # decimal box; integer units are checked before printing
        self.f_qty.setValue(1)
        self.f_qty.setSingleStep(1)
        self.f_qty.setSpecialValueText("— (miktarsız)")
        self.f_qty.setToolTip("Etiketteki miktar. Okutulunca işlem miktarına yazılır.")
        self.f_copies = QSpinBox()
        self.f_copies.setRange(1, 500)
        self.f_copies.setToolTip("Her öğe için kaç etiket basılacak (ör. 3 kutu → 3)")
        copies_row = QWidget()
        crl = QHBoxLayout(copies_row)
        crl.setContentsMargins(0, 0, 0, 0)
        crl.setSpacing(6)
        crl.addWidget(self.f_copies, 1)
        for n_copy in (1, 2, 5, 10):
            cb = button(f"×{n_copy}", tip=f"Kopya sayısını {n_copy} yap")
            cb.setMinimumWidth(36)
            cb.clicked.connect(lambda _=False, n=n_copy: self.f_copies.setValue(n))
            crl.addWidget(cb)
        self.f_skip = QSpinBox()
        self.f_skip.setRange(0, 99)
        self.f_skip.setToolTip("Yarım kullanılmış A4 tabakada ilk kaç etiket boş geçilsin")
        no_wheel(self.tpl, self.f_qty, self.f_copies, self.f_skip, self.warehouse_filter)
        self.opt_rows = {}
        for key, text, row_w, sig_w in (("qty", "Etiketteki miktar", self.f_qty, self.f_qty),
                                        ("copies", "Kopya", copies_row, self.f_copies),
                                        ("skip", "Tabakada boş geç", self.f_skip, self.f_skip)):
            lb = label(text, muted=True)
            self.opts.addRow(lb, row_w)
            self.opt_rows[key] = (lb, row_w)
            sig_w.valueChanged.connect(self.preview)
        mid.addLayout(self.opts)
        self.content_title = label("", muted=True)
        mid.addWidget(self.content_title)
        checks = flow_host(6)                            # as many columns as fit
        self.content_grid = checks.layout()
        mid.addWidget(checks)
        self.content_checks: dict[str, QCheckBox] = {}
        tr_ = QHBoxLayout()
        self.f_text = QLineEdit()
        self.f_text.setMaxLength(lt.MAX_TEXT)
        self.f_text.setPlaceholderText("Ek yazı (isteğe bağlı): bu tür etiketlerin hepsine basılır")
        self.f_text.editingFinished.connect(self._content_changed)
        self.content_reset = button("Varsayılan", "undo", tip="Bu etiket türünü varsayılan içeriğine döndür")
        self.content_reset.clicked.connect(lambda: self._save_content(None))
        tr_.addWidget(self.f_text, 1)
        tr_.addWidget(self.content_reset)
        mid.addLayout(tr_)
        self.pic = _Preview(self)
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pic.setMinimumHeight(120)
        self.pic.setStyleSheet(f"background:{T.c['grid']}; border-radius:8px;")
        mid.addWidget(self.pic, 1)
        right.body.addWidget(area, 1)
        self.payload_lbl = label("", muted=True, wrap=True)
        self.payload_lbl.setTextFormat(Qt.TextFormat.PlainText)
        self.payload_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        mid.addWidget(self.payload_lbl)
        self.count = label("", wrap=True)
        self.count.setStyleSheet("font-weight:600;")
        right.body.addWidget(self.count)
        out = QHBoxLayout()
        pdf = button("PDF kaydet", "download")
        pdf.clicked.connect(self.make_pdf)
        prn = button("Yazdır", "printer", variant="primary", tip="Seçili etiketleri yazdır  (Ctrl+P)")
        prn.clicked.connect(self.print_now)
        QShortcut(QKeySequence("Ctrl+P"), self, activated=self.print_now)
        hist = button("Son baskılar", "clock", tip="Baskı geçmişi: yırtılan / kaybolan etiketi aynen tekrar bas")
        hist.clicked.connect(self.history)
        out.addWidget(hist)
        out.addWidget(pdf)
        out.addWidget(prn, 1)
        right.body.addLayout(out)
        row.addWidget(right, 2)
        self.items: list[dict] = []
        self.result_total = 0
        self.list_mode = ""
        self.search_by_mode: dict[str, str] = {}
        self.template = lt.PRESETS[0]
        self.warehouse_filter.currentIndexChanged.connect(self.refresh)
        self._load_templates()

    # ---- templates ----
    def _load_templates(self, select: str | None = None):
        with self.ctx.scope() as s:
            tpls = lt.load(s)
            cur = select or lt.current(s).name
        self.tpl.blockSignals(True)
        self.tpl.clear()
        for t in tpls:
            self.tpl.addItem(t.name + ("" if t.builtin else "  ★"), t.name)
        self.tpl.setCurrentIndex(max(0, self.tpl.findData(cur)))
        self.tpl.blockSignals(False)
        self._template_changed()

    def _template_changed(self, *_):
        name = self.tpl.currentData()
        with self.ctx.scope() as s:
            self.template = lt.get(s, name)
            lt.set_current(s, name)
        self._sync_options()
        self._fill_content()
        self.preview()

    # ---- what the label shows (per kind, kept with the template) ----
    def _kind(self) -> str:
        return {"lots": "lot"}.get(self.mode.current, self.mode.current)

    def _fill_content(self):
        from ..widgets import clear_layout
        kind = self._kind()
        self.content_title.setText({"product": "Ürün etiketinde QR ile birlikte:", "lot": "Parti etiketinde QR ile birlikte:",
                                    "location": "Adres etiketinde QR ile birlikte:",
                                    "equipment": "Ekipman etiketinde QR ile birlikte:"}[kind])
        if kind == "product":
            self.content_title.setText("Ürün etiketi · Barkod için stoktaki partiyi seçin")
        elif kind == "lot":
            self.content_title.setText("Parti etiketi · Barkod parti kodunu içerir")
        for cb in self.content_checks.values():          # hidden at once: deleted a little later
            cb.hide()
        clear_layout(self.content_grid)
        self.content_checks = {}
        shown = self.template.fields(kind)
        for key, text in lt.CONTENT[kind].items():
            if key == "barcode" and kind in ("product", "lot"):
                continue
            cb = QCheckBox(text)
            cb.setChecked(key in shown)
            cb.clicked.connect(lambda *_: self._content_changed())
            self.content_grid.addWidget(cb)
            self.content_checks[key] = cb
        wide = max((cb.sizeHint().width() for cb in self.content_checks.values()), default=0)
        for cb in self.content_checks.values():          # the same width: they stand below each other
            cb.setMinimumWidth(wide)
        self.f_text.setText(self.template.text_of(kind))

    def _content_changed(self):
        fields = [k for k, cb in self.content_checks.items() if cb.isChecked()]
        if "barcode" not in self.content_checks and "barcode" in self.template.fields(self._kind()):
            fields.append("barcode")
        self._save_content(fields)

    def _save_content(self, fields: list[str] | None):
        kind, text = self._kind(), " ".join(self.f_text.text().split())
        if fields is not None and set(fields) == self.template.fields(kind) and text == self.template.text_of(kind):
            return
        with self.ctx.scope() as s:
            self.template = lt.set_content(s, self.template.name, kind, fields, text)
        if fields is None:
            self._fill_content()
        self.preview()

    def design(self):
        dlg = LabelDesigner(self.ctx, self.template, self)
        if dlg.exec() and dlg.saved_name:
            self._load_templates(dlg.saved_name)
            self.ctx.ok("Etiket şablonu kaydedildi")

    def _sync_options(self):
        prod = self.mode.current == "product"
        for w in self.opt_rows["qty"]:
            w.setVisible(prod)
        for w in self.opt_rows["skip"]:
            w.setVisible(self.template.sheet == "A4")
        self.warehouse_filter.setVisible(self.mode.current == "lots")

    # ---- list ----
    def _mode_changed(self, *_):
        mode = self.mode.current
        if self.list_mode and self.list_mode != mode:
            self.search_by_mode[self.list_mode] = self.search.text()
            with QSignalBlocker(self.search):
                self.search.setText(self.search_by_mode.get(mode, ""))
        self._sync_options()
        self._fill_content()
        self.refresh()

    def refresh(self, *_):
        super().refresh()
        mode = self.mode.current
        keep = {self._row_key(row) for row in self._selected()} if self.list_mode == mode else set()
        self.list_mode = mode
        with self.ctx.scope() as s:
            self.items, self.result_total = label_selection(s, mode, self.search.text(), self.warehouse_filter.currentData())
        self.list.blockSignals(True)
        self.list.clear()
        for it in self.items:
            item = QListWidgetItem(self._row_text(it))
            item.setToolTip(item.text())
            self.list.addItem(item)
            item.setSelected(self._row_key(it) in keep)
        self.list.blockSignals(False)
        self.preview()

    @staticmethod
    def _row_key(it: dict) -> tuple:
        return tuple(it.get(key) for key in ("kind", "sku", "batch", "location", "full", "title"))

    @staticmethod
    def _row_text(it: dict) -> str:
        if it["kind"] == "location":
            return f"{it['full']}\n{tr(it['location_kind'])}"
        if it["kind"] == "equipment":
            details = [it["title"], f"{tr('Sonraki kalibrasyon')} {it['cal']}" if it.get("cal") else ""]
        else:
            details = [f"IFS {it['ifs']}" if it.get("ifs") else "", it["sku"]]
            if it["kind"] == "lot":
                location = tr("Küçük depo") if it["location"].startswith("KUCUK:") else it["location"]
                details += [it["batch"] or tr("Partisiz"), location, f"{fmt(it['qty'])} {tr(it['unit'])}"]
            else:
                details.append(it.get("maker", ""))
        return f"{it['name']}\n" + " · ".join(filter(None, details))

    def _selected(self) -> list[dict]:
        return [self.items[i.row()] for i in sorted(self.list.selectedIndexes(), key=lambda x: x.row())]

    def _data(self, it: dict) -> dict:
        """Drawing data: QR content + what the label shows."""
        if it["kind"] == "location":
            return {"kind": "location", "payload": labels.location_payload(it["full"]), "title": it["full"]}
        if it["kind"] == "equipment":
            return {k: v for k, v in it.items() if k != "text"}
        if it["kind"] == "lot":
            batch, qty = it["batch"], it["qty"]
        else:          # product label: no lot (the system assigns it at receipt; lot labels come from 'Lots in stock')
            batch = None
            qty = units.norm(self.f_qty.value()) or None
        return {"kind": "item", "payload": labels.item_payload(it["sku"], batch, qty, maker=it.get("mcode", "")),
                "sku": it["sku"],
                "name": it["name"], "batch": batch, "qty_text": f"{fmt(qty)} {it['unit']}" if qty else "",
                "maker": it["maker"], "location": it.get("location", ""),
                "expiry": date.fromisoformat(it["expiry"]).strftime("%d.%m.%Y") if it.get("expiry") else ""}

    def _check(self, sel: list[dict]) -> str | None:
        if len(sel) * self._copies() > 10000:
            return "Bir baskıda en çok 10000 etiket seçilebilir"
        if self.mode.current != "product":
            return None
        q = self.f_qty.value()
        bad = [it["sku"] for it in sel if q and units.is_count_unit(it["unit"]) and not units.is_whole(q)]
        return f"Tam sayı ile sayılan ürünlerde küsuratlı miktar olmaz: {', '.join(bad[:5])}" if bad else None

    def _copies(self) -> int:
        return self.f_copies.value()

    def preview(self, *_):
        sel = self._selected()
        shown = f"{len(self.items)} / {self.result_total}" if len(self.items) != self.result_total else str(self.result_total)
        self.list_info.setText(f"{tr('Seçili')} {len(sel)} · {tr('Sonuç')} {shown}")
        t = self.template
        n = len(sel) * self._copies()
        skip = self.f_skip.value() if t.sheet == "A4" else 0
        pages = -(-(n + skip % t.per_page) // t.per_page) if n else 0
        kind = f"A4 · {t.per_page} etiket/sayfa" if t.sheet == "A4" else f"etiket yazıcısı · {t.w_mm:g}×{t.h_mm:g} mm"
        self.count.setText(f"{n} etiket · {pages} sayfa  ({kind})" if n else f"Şablon: {kind}")
        d = _enriched(self.ctx, [self._data(sel[0])])[0] if sel else SAMPLES[self._kind()]
        scale = min(min(400, self.pic.width() - 12) / t.w_mm, min(200, self.pic.height() - 8) / t.h_mm)
        self.pic.setPixmap(QPixmap.fromImage(lr.preview(t, d, scale)))
        err = self._check(sel)
        details = [] if sel else ["Örnek önizleme — soldan öğe seçin"]
        details.append(f"QR içeriği: {label_qr(t, d)}")
        if (barcode := label_barcode(t, d)):
            details.append(f"Barkod içeriği: {barcode}")
        elif self._kind() in ("product", "lot"):
            details.append("Parti barkodu için stoktaki bir partiyi seçin.")
        if err:
            details.append(f"⚠ {err}")
        self.payload_lbl.setText("\n".join(details))

    def _items(self) -> list[dict] | None:
        sel = self._selected()
        if not sel:
            self.ctx.fail("Önce soldan basılacak öğeleri seç")
            return None
        err = self._check(sel)
        if err:
            self.ctx.fail(err)
            return None
        return _enriched(self.ctx, [self._data(it) for it in sel for _ in range(self._copies())])

    def make_pdf(self):
        items = self._items()
        if items is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "PDF kaydet", "etiketler.pdf", "PDF (*.pdf)")
        if not path:
            return
        save_and_open_pdf(self, self.ctx, path, self.template, items, self.f_skip.value())

    def print_now(self):
        items = self._items()
        if items is None:
            return
        send_to_printer(self, self.ctx, self.template, items, self.f_skip.value())

    def history(self):
        LabelHistoryDialog(self.ctx, self).exec()


def _enriched(ctx, items: list[dict]) -> list[dict]:
    with ctx.scope() as s:
        return enrich(s, items)


def _record(ctx, t, output: str, items: list[dict]):
    try:
        with ctx.scope() as s:
            label_jobs.record(s, ctx.username, t.name, output, items)
    except Exception:                                    # a print does not count as failed just because the history could not be written
        import logging
        logging.getLogger("wms.etiket").exception("print history could not be written")


def save_and_open_pdf(parent, ctx, path: str, t, items: list[dict], skip: int = 0) -> bool:
    items = _enriched(ctx, items)
    if ctx.save_file(lambda: lr.save_pdf(path, t, items, skip), f"{len(items)} etiket PDF olarak kaydedildi"):
        _record(ctx, t, "PDF", items)
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        return True
    return False


def send_to_printer(parent, ctx, t, items: list[dict], skip: int = 0) -> bool:
    """Printer errors (no printer, offline, queue rejected) are reported with a clear message; on success the print is
    recorded in the history."""
    from ...errors import DomainError
    items = _enriched(ctx, items)
    try:
        done = lr.print_labels(parent, t, items, skip)
    except DomainError as e:
        ctx.fail(str(e), "Etiket basılamadı")
        return False
    except OSError as e:
        ctx.fail(f"Yazıcıya ulaşılamadı: {e.strerror or e}", "Etiket basılamadı")
        return False
    if done:
        zpl = t.sheet == "roll" and t.method == "zpl"
        _record(ctx, t, "ZPL" if zpl else "PRINT", items)
        ctx.ok(f"{len(items)} etiket yazıcıya gönderildi" + (f" ({t.printer})" if zpl and t.printer else ""),
               "Etiket basıldı")
    return done


class LabelHistoryDialog(QDialog):
    """Recent prints: search, select, reprint with the same template or save as PDF."""
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("Etiket baskı geçmişi")
        self.resize(920, 560)
        from ..widgets import dialog_header, divider
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header("Son baskılar",
                                    "Yırtılan, kaybolan veya okunmayan etiketleri aynı içerikle (aynı QR) tekrar basın. "
                                    "Tek satır seçip yalnız belirli etiketleri de basabilirsiniz.", "printer"))
        card = Card()
        self.search = search_edit("Stok kodu, parti veya adres ara…")
        self.search.changed.connect(self.refresh)
        card.body.addWidget(self.search)
        self.table = make_table(["Tarih", "Kullanıcı", "Şablon", "Çıktı", "Adet", "İçerik"], stretch=5, keep=[0])
        self.table.itemSelectionChanged.connect(self._sel)
        self.table.doubleClicked.connect(lambda *_: self.reprint())
        card.body.addWidget(self.table, 1)
        self.info = label("", muted=True, wrap=True)
        card.body.addWidget(self.info)
        lay.addWidget(card, 1)
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.addWidget(label("Kopya", muted=True))
        self.copies = QSpinBox()
        self.copies.setRange(1, 50)
        self.copies.setMinimumHeight(34)
        self.copies.setToolTip("Her etiket kaç kez basılsın (1 = geçmişteki gibi)")
        row.addWidget(self.copies)
        row.addStretch(1)
        self.pdf_btn = button("PDF kaydet", "download")
        self.pdf_btn.clicked.connect(self.save_pdf)
        self.print_btn = button("Tekrar bas", "printer", variant="primary")
        self.print_btn.clicked.connect(self.reprint)
        close = button("Kapat")
        close.clicked.connect(self.reject)
        for b in (self.pdf_btn, self.print_btn, close):
            row.addWidget(b)
        lay.addLayout(row)
        self.refresh()

    def refresh(self, *_):
        with self.ctx.scope() as s:
            jobs = label_jobs.recent(s, 300, self.search.text().strip())
        set_rows(self.table, [[j["ts"].strftime("%d.%m.%Y %H:%M"), j["user"], j["template"], j["output_text"],
                               j["count"], j["summary"]] for j in jobs], [j["id"] for j in jobs])
        if not jobs:
            self.table.empty_text = "Henüz etiket basılmamış" if not self.search.text() else "Eşleşen baskı yok"
        self._sel()

    def _sel(self):
        ok = selected_key(self.table) is not None
        self.pdf_btn.setEnabled(ok)
        self.print_btn.setEnabled(ok)
        self.info.setText("" if ok else "Tekrar basmak için bir baskı seçin.")

    def _job(self):
        jid = selected_key(self.table)
        if jid is None:
            return None, []
        with self.ctx.scope() as s:
            name, items = label_jobs.job_items(s, jid)
            t = lt.get(s, name)
        if t.name != name:
            self.ctx.warn(f"'{name}' şablonu artık yok; '{t.name}' ile basılacak", "Şablon değişti")
        return t, [it for it in items for _ in range(self.copies.value())]

    def reprint(self):
        t, items = self._job()
        if items and send_to_printer(self, self.ctx, t, items):
            self.refresh()

    def save_pdf(self):
        t, items = self._job()
        if not items:
            return
        path, _ = QFileDialog.getSaveFileName(self, "PDF kaydet", "etiketler_tekrar.pdf", "PDF (*.pdf)")
        if path and save_and_open_pdf(self, self.ctx, path, t, items):
            self.refresh()
