# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Location-based operations.

Address transfer: moves all or selected product × lots of a location to another location in one operation (emptying a
shelf, changing shelf, main ↔ line-side store). The source location is not in the target list: the stock is already
there and cannot be put away twice. If part of a lot is moved, a sub-lot is created and its label printed.
The counting page (pages/counting.py) uses the same location-selection base.
"""
from html import escape

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QAbstractSpinBox, QComboBox, QHBoxLayout, QLineEdit, QTableWidgetItem

from ... import units
from ...i18n import t as _tr
from ...services import labels, stock
from ...units import fmt
from ..base import Cell, Page, make_table, set_rows
from ..label_panel import LabelPanel
from ..theme import T
from ..widgets import Card, button, label, no_wheel, qty_spin, search_edit

ADDR_KINDS = {"NORMAL", "GIRIS"}


def _summary_style(w, tone: str):
    fg, bg = T.tone({"ok": "success", "need": "primary", "warn": "warning", "bad": "danger"}[tone])
    w.setStyleSheet(f"background:{bg}; color:{T.c['text']}; border:1px solid {fg}; border-radius:9px; padding:10px 12px;")


class _AddressPage(Page):
    """Shared: location selection (list / typing / QR), location contents table, undo after saving."""
    only_stocked = True          # only locations with stock in the source list

    def _address_box(self, card: Card, placeholder: str) -> QComboBox:
        row = QHBoxLayout()
        box = QComboBox()                        # pick-only (or scan): a location is never typed by hand
        box.setMinimumHeight(38)
        box.setMaxVisibleItems(20)
        box.setPlaceholderText(placeholder)
        row.addWidget(box, 1)
        self.scan = QLineEdit()
        self.scan.setPlaceholderText("Raf veya parti barkodunu okutun")
        self.scan.setMinimumWidth(150)
        self.scan.returnPressed.connect(self.on_scan)
        row.addWidget(self.scan)
        card.body.addLayout(row)
        return box

    def _fill_addresses(self, box: QComboBox, exclude: str = "", stocked_only: bool = True,
                        kinds: set[str] = ADDR_KINDS, ok=None):
        cur = box.currentText().strip()
        with self.ctx.scope() as s:
            locs = [l for l in stock.list_locations(s) if l["kind"] in kinds and (ok is None or ok(l))]
            counts = {}
            for r in stock.stock_rows(s):
                counts[r["location"]] = counts.get(r["location"], 0) + 1
        box.blockSignals(True)
        box.clear()
        for l in locs:
            if l["full"] == exclude or (stocked_only and not counts.get(l["full"])):
                continue
            n = counts.get(l["full"], 0)
            box.addItem(f"{l['full']}   ({n} kalem)" if n else f"{l['full']}   (boş)", l["full"])
        idx = self._find(box, cur.split()[0].upper() if cur else "")
        box.setCurrentIndex(idx)                  # still in the list → kept, otherwise nothing selected
        box.blockSignals(False)

    @staticmethod
    def _find(box: QComboBox, addr: str) -> int:
        return box.findData(addr) if addr else -1

    @staticmethod
    def _addr(box: QComboBox) -> str:
        txt = box.currentText().strip()
        if not txt:
            return ""
        idx = box.findText(txt)
        return box.itemData(idx) if idx >= 0 else txt.split()[0].upper()

    def _undo_action(self, first_id: int, what: str):
        def undo():
            try:
                with self.ctx.scope() as s:
                    stock.cancel_operation(s, first_id, self.ctx.username, any_user=self.ctx.can("cancel_any"),
                                           note=stock.QUICK_UNDO)
            except stock.StockError as e:
                return self.ctx.fail(str(e), "Geri alınamadı")
            self.ctx.ok(f"Geri alındı: {what}")
            self.ctx.data_changed.emit()
        return ("Geri al", undo)


# ---------------------------------------------------------------- address transfer
class AddressTransferPage(_AddressPage):
    title = "Adres transferi"
    subtitle = "Bir adresteki ürünleri toplu taşı"

    def __init__(self, ctx):
        super().__init__(ctx)
        row = QHBoxLayout()
        row.setSpacing(14)
        self.body.addLayout(row, 1)

        left = Card("1 · Kaynak adres ve taşınacaklar",
                    "Adresi seçin / okutun; taşınacak satırları işaretleyin, kısmi taşımada miktarı değiştirin",
                    icon_name="pin")
        self.f_src = self._address_box(left, "Kaynak adresi listeden seçin veya okutun")
        self.f_src.currentTextChanged.connect(self._src_changed)
        self.row_search = search_edit("Raftaki ürün, stok kodu veya parti ara…")
        self.row_search.changed.connect(self._filter_rows)
        left.body.addWidget(self.row_search)
        self.table = make_table(["", "Stok kodu", "Ürün", "Parti", "Mevcut", "Taşınacak"], stretch=2,
                                widths={0: 44, 5: 150}, keep=[1, 3])
        self.table.setSortingEnabled(False)
        self.table.itemChanged.connect(self._sel_changed)
        left.body.addWidget(self.table, 1)
        sel = QHBoxLayout()
        a = button("Tümünü seç")
        a.clicked.connect(lambda: self._check_all(True))
        n = button("Hiçbiri")
        n.clicked.connect(lambda: self._check_all(False))
        sel.addWidget(a)
        sel.addWidget(n)
        sel.addStretch(1)
        self.sel_info = label("", muted=True)
        sel.addWidget(self.sel_info)
        left.body.addLayout(sel)
        row.addWidget(left, 3)

        right = Card("2 · Hedef adres", icon_name="truck")
        right.setMinimumWidth(380)
        self.f_dst = QComboBox()
        self.f_dst.setMinimumHeight(38)
        self.f_dst.setMaxVisibleItems(20)
        self.f_dst.setPlaceholderText("Hedef adresi listeden seçin veya okutun")
        self.f_dst.currentTextChanged.connect(lambda *_: self._update())
        right.body.addWidget(self.f_dst)
        from ...config import MOVE_REASONS
        self.f_note = QComboBox()                # why (optional): from a fixed list, not typed
        self.f_note.addItems(MOVE_REASONS)
        self.f_note.setPlaceholderText("Neden (isteğe bağlı)")
        self.f_note.setCurrentIndex(-1)
        self.f_note.setMinimumHeight(38)
        no_wheel(self.f_src, self.f_dst, self.f_note)
        right.body.addWidget(self.f_note)
        self.summary = label("", wrap=True)
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        right.body.addWidget(self.summary)
        self.go = button("Taşı", "repeat", variant="primary", tip="Seçili satırları taşı  (Ctrl+Enter)")
        self.go.setMinimumHeight(42)
        self.go.clicked.connect(self.submit)
        right.body.addWidget(self.go)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=lambda: self.submit() if self.go.isEnabled() else None)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=lambda: self.submit() if self.go.isEnabled() else None)
        self.label_panel = LabelPanel(ctx)
        right.body.addWidget(self.label_panel)
        right.body.addStretch(1)
        row.addWidget(right, 2)
        self.rows: list[dict] = []
        self.spins = []

    def external_change(self):
        """Data changed elsewhere: refreshed unless rows are being ticked for a move (then when shown again)."""
        if self.rows and self.spins and self._selected():
            self._dirty = True
        else:
            self._on_change()

    # ---- veri ----
    def refresh(self, *_):
        super().refresh()
        self._fill_addresses(self.f_src, stocked_only=True)
        self._src_changed()

    def _src_changed(self, *_):
        src = self._addr(self.f_src)
        self.rows = []
        self._allowed: dict[int, dict] = {}            # product → {warehouse: assigned shelves | None (first putaway)}
        if src:
            try:
                with self.ctx.scope() as s:
                    self.rows = stock.location_contents(s, src)
                    for pid in {r["product_id"] for r in self.rows}:
                        self._allowed[pid] = {wh: stock.allowed_targets(s, pid, wh) for wh in ("ANA", "KUCUK")}
            except stock.StockError:
                self.rows = []
        self.spins = []
        self.table.blockSignals(True)
        set_rows(self.table, [["", r["sku"], r["name"], stock.batch_label(r["batch"]), Cell(f"{fmt(r['qty'])} {r['unit']}",
                                                                                         num=r["qty"])]
                              + [""] for r in self.rows])
        self.spins = []
        from_recv = self._from_receiving()          # from the receiving area to a shelf = putaway: a package (lot) moves whole; unlotted stock does not move
        for i, r in enumerate(self.rows):
            it = QTableWidgetItem()
            loose = from_recv and not r["batch"]
            it.setFlags(Qt.ItemFlag.ItemIsUserCheckable | (Qt.ItemFlag.NoItemFlags if loose else Qt.ItemFlag.ItemIsEnabled))
            it.setCheckState(Qt.CheckState.Unchecked)
            if loose:
                it.setToolTip("Partisiz stok adreslenemez: İşlemler → Adresleme → 'Parti kodu ver'")
            self.table.setItem(i, 0, it)
            sp = qty_spin(r["unit"], 0, r["qty"])
            sp.setValue(r["qty"])
            sp.setSuffix(f" {r['unit']}")
            no_wheel(sp)
            if from_recv:
                sp.setReadOnly(True)
                sp.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
                sp.setToolTip("Adreslemede parti bölünmez: partinin tamamı")
            sp.valueChanged.connect(lambda *_: self._update())
            self.table.setCellWidget(i, 5, sp)
            self.spins.append(sp)
        self.table.blockSignals(False)
        self.table.empty_text = "Adreste stok yok" if src else "Kaynak adresi seçin veya okutun"
        self.table.viewport().update()
        self._filter_rows()
        self._fill_targets()
        self._update()

    def _filter_rows(self, *_):
        q = self.row_search.text().strip().casefold()
        for i, r in enumerate(self.rows):
            hay = f"{r['sku']} {r['name']} {r.get('batch') or ''}".casefold()
            self.table.setRowHidden(i, bool(q) and q not in hay)

    def _from_receiving(self) -> bool:
        return self._addr(self.f_src).endswith(":GIRIS")

    def _sel_changed(self, *_):
        self._fill_targets()            # target shelves according to the selected products
        self._update()

    def _fill_targets(self):
        """Target: shelves only, excluding the source and only those that are an assigned location of EVERY selected product
        (in a warehouse without an assignment the first putaway creates it). So every shelf selectable in the list
        is also accepted on save."""
        src = self._addr(self.f_src)
        pids = {r["product_id"] for r, _ in self._selected()} if self.rows and self.spins else set()

        def ok(l):
            for pid in pids:
                defs = self._allowed.get(pid, {}).get(l["wh"])
                if defs is not None and l["full"] not in defs:
                    return False
            return True
        self.f_dst.blockSignals(True)
        self._fill_addresses(self.f_dst, exclude=src, stocked_only=False, kinds={"NORMAL"}, ok=ok)
        if pids and self.f_dst.currentIndex() < 0 and self.f_dst.count() == 1:
            self.f_dst.setCurrentIndex(0)            # a single possible target shelf → selected automatically
        self.f_dst.blockSignals(False)

    def _check_all(self, on: bool):
        self.table.blockSignals(True)
        for i in range(self.table.rowCount()):
            if on and self.table.isRowHidden(i):
                continue
            item = self.table.item(i, 0)
            if item and (item.flags() & Qt.ItemFlag.ItemIsEnabled):
                item.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._sel_changed()

    def _selected(self) -> list[tuple[dict, float]]:
        return [(r, units.norm(self.spins[i].value())) for i, r in enumerate(self.rows)
                if self.table.item(i, 0) and self.table.item(i, 0).checkState() == Qt.CheckState.Checked]

    # ---- summary ----
    def _state(self) -> tuple[str, str]:
        src, dst = self._addr(self.f_src), self._addr(self.f_dst)
        sel = [(r, q) for r, q in self._selected() if q > 0]
        if not src:
            return "Kaynak adresi seçin veya adres QR'ını okutun.", "need"
        if not self.rows:
            return f"{escape(src)} adresinde stok yok.", "bad"
        if not sel:
            return "Taşınacak satırları işaretleyin (veya ürün etiketini okutun).", "need"
        if not dst:
            return "Hedef adresi seçin.", "need"
        if dst == src:
            return (f"Stok zaten <b>{escape(src)}</b> adresinde; aynı adrese ikinci kez adreslenemez. "
                    "Başka bir hedef seçin."), "bad"
        if self.f_dst.findData(dst) < 0:
            return (f"'{escape(dst)}' seçili ürünlerin tanımlı adresi değil (ya da raf değil). Listede yalnız "
                    "seçili ürünlerin konabileceği raflar var."), "bad"
        if self._from_receiving() and any(not r["batch"] or q != r["qty"] for r, q in sel):
            return ("Giriş alanından rafa yalnız <b>parti kodlu stok bütün olarak</b> gider. Partisiz stoğa önce "
                    "İşlemler → Adresleme → <b>Parti kodu ver</b>."), "bad"
        partial = sum(1 for r, q in sel if q < r["qty"])
        full = len(sel) - partial
        text = (f"{escape(src)} → <b>{escape(dst)}</b>: {len(sel)} satır taşınacak"
                + (f" · {full} tam" if full else "") + (f" · {partial} kısmi (alt parti oluşur, etiket basılır)"
                                                         if partial else ""))
        if len(sel) == len(self.rows) and not partial:
            text += f" · {escape(src)} boşalacak"
        a, b = src.split(":")[0], dst.split(":")[0]
        if a != b:
            text += f"<br>Depolar arası transfer ({'ana → küçük' if a == 'ANA' else 'küçük → ana'})."
        return text, "ok"

    def _ifs_warnings(self) -> str:
        """The critical IFS warning of every selected product (the transfer is not stopped)."""
        from ...models import Product
        from ...services import catalog
        out = []
        with self.ctx.scope() as s:
            for pid in dict.fromkeys(r["product_id"] for r, q in self._selected() if q > 0):
                p = s.get(Product, pid)
                if catalog.ifs_warning(p):
                    out.append(f"<br><span style='color:{T.c['danger']}'>⚠ {escape(p.sku)} · "
                               f"{escape(_tr(catalog.ifs_warning(p)))}</span>")
        return "".join(out[:4]) + (f"<br>… (+{len(out) - 4})" if len(out) > 4 else "")

    def _update(self, *_):
        text, tone = self._state()
        if tone == "ok":
            text += self._ifs_warnings()
        n = len(self._selected())
        self.sel_info.setText(f"{n} / {len(self.rows)} satır seçili" if self.rows else "")
        self.summary.setText(text)
        _summary_style(self.summary, tone)
        self.go.setEnabled(tone == "ok" and self.ctx.can("operate"))

    # ---- QR ----
    def on_scan(self):
        text = labels.normalize_scan(self.scan.text())
        self.scan.clear()
        if not text:
            return
        try:
            kind, val = labels.parse_scan(text)
        except ValueError as e:
            if ":" in text and "|" not in text and "&" not in text:
                kind, val = "location", text.upper()
            else:
                return self.ctx.fail(str(e), "QR okunamadı")
        if kind == "location":
            # with a source selected, a scanned location is the target; otherwise the source
            box = self.f_dst if self._addr(self.f_src) and self._selected() else self.f_src
            idx = self._find(box, val)
            if box is self.f_dst and val == self._addr(self.f_src):
                return self.ctx.fail(f"Stok zaten {val} adresinde; aynı adrese ikinci kez adreslenemez")
            if idx < 0:
                return self.ctx.fail(f"{val} listede yok" + (" (stoksuz adres kaynak olamaz)" if box is self.f_src else ""))
            box.setCurrentIndex(idx)
            return
        if kind == "lot":                       # lot code: finds its source by itself and ticks the row
            with self.ctx.scope() as s:
                lot = stock.find_lot(s, val)
            if lot is None or lot["kind"] not in ADDR_KINDS:
                return self.ctx.fail(f"{val} partisi rafta / girişte yok")
            if self._addr(self.f_src) != lot["location"]:
                if self._selected():
                    return self.ctx.fail(f"{val} partisi {lot['location']} adresinde; seçili kaynak "
                                         f"{self._addr(self.f_src)}. Önce bu adresin işini bitirin.")
                self.f_src.setCurrentIndex(self._find(self.f_src, lot["location"]))
            val = {"sku": lot["sku"], "batch": val, "qty": None}
            kind = "item"
        if kind != "item":
            return self.ctx.fail("Bu sayfada adres, parti kodu veya ürün / parti etiketi okutun")
        from ...services import catalog
        with self.ctx.scope() as s:
            val["sku"] = catalog.current_sku(s, val["sku"])          # old label code → IFS code
        hits = [i for i, r in enumerate(self.rows) if r["sku"] == val["sku"]
                and (val["batch"] is None or r["batch"] == val["batch"])]
        if not hits:
            return self.ctx.fail(f"{val['sku']}" + (f" · {val['batch']}" if val["batch"] else "")
                                 + f" bu adreste yok ({self._addr(self.f_src) or 'kaynak seçilmedi'})")
        from_recv = self._from_receiving()
        if from_recv and not any(self.rows[i]["batch"] for i in hits):
            return self.ctx.fail(f"{val['sku']}: girişteki bu stok partisiz — adreslemeden önce parti kodu verilmeli "
                                 "(İşlemler → Adresleme → Parti kodu ver)")
        for i in hits:
            if from_recv and not self.rows[i]["batch"]:
                continue                                 # an unlotted row is not ticked
            self.table.item(i, 0).setCheckState(Qt.CheckState.Checked)
            if val["qty"] and len(hits) == 1 and not from_recv:      # from receiving the quantity is the whole lot (fixed)
                self.spins[i].setValue(min(val["qty"], self.rows[i]["qty"]))
        self.table.selectRow(hits[0])

    # ---- save ----
    def submit(self):
        text, tone = self._state()
        if tone != "ok":
            return self.ctx.fail(text.replace("<b>", "").replace("</b>", "").split("<br>")[0])
        src, dst = self._addr(self.f_src), self._addr(self.f_dst)
        items = [(r["product_id"], r["batch"], q) for r, q in self._selected() if q > 0]
        try:
            with self.ctx.scope() as s:
                ms = stock.move_address(s, src, dst, items, user=self.ctx.username, note=self.f_note.currentText(),
                                        ref=f"ADRES {src}")
                first, op_id = ms[0].id, ms[0].op_id
                new_lots = stock.new_lots_of_op(s, op_id)
        except stock.StockError as e:
            return self.ctx.fail(str(e), "Taşınamadı")
        what = f"{len(items)} satır {src} → {dst}"
        self.ctx.ok(f"{what} taşındı", "Adres transferi", action=self._undo_action(first, what))
        self.label_panel.set_lots(new_lots)
        if new_lots:
            self.ctx.warn(f"{len(new_lots)} alt parti oluştu: etiketleri basıp kutulara yapıştırın")
        self.f_note.setCurrentIndex(-1)
        self.f_dst.setCurrentIndex(-1)
        self.ctx.data_changed.emit()

