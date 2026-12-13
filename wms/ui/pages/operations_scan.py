# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Operations page — QR / barcode scanning: lot code, product label, location, supplier barcode.

Added to the OperationsPage class as a mixin; fields and other methods are in the main class (operations.py)."""



from PyQt6.QtCore import Qt
from ... import units
from ...services import catalog, labels, stock
from ...units import fmt
from ... import log as applog

_log = applog.get("işlemler")
from .operations_defs import OPS, INBOUND


class _OpsScan:
    def _receive_document(self):
        from ..receiving_document import ReceiveDocumentDialog

        if self.op != "receive" or not self.ctx.can("operate"):
            return
        dialog = ReceiveDocumentDialog(self.ctx, self.document_review, self)
        dialog.exec()
        self.document_review = dialog.snapshot_review()
        if dialog.batch_result is not None:
            res = dialog.batch_result
            self.document_review = {"pages": [], "rows": [], "unmatched": [], "doc_ref": "", "doc_hash": "", "duplicate": None}
            self.ctx.ok(res["text"])
            if res.get("lots"):
                self.label_panel.set_lots(res["lots"], auto=True)
            if res.get("movement_id"):
                self._show_done(res["text"], res["movement_id"])
            self.ctx.data_changed.emit()
            return
        if dialog.choice is None:
            return
        product_id, quantity = dialog.choice
        index = self.f_product.findData(product_id)
        if index < 0:
            self.refresh()
            index = self.f_product.findData(product_id)
        if index < 0 or quantity > self.f_qty.maximum():
            self.ctx.fail("Belge satırı forma aktarılamadı.")
            return
        self.f_product.setCurrentIndex(index)
        self.f_qty.setValue(quantity)
        self.f_qty.setFocus()

    def _search_edited(self, text):
        if self.op == "receive":
            self.f_product.setCurrentIndex(-1)
            missing = text.strip() and self.f_product.findText(text, Qt.MatchFlag.MatchContains) < 0
            self.scan_info.setText("Ürün bulunamadı" if missing else "")

    def _pick_product_match(self, text):
        index = self.f_product.findText(text)
        if index < 0:
            return
        self.f_product.setCurrentIndex(index)
        self.scan.clear()
        self.scan_info.clear()
        self.f_qty.setFocus()

    def on_scan(self):
        text = labels.normalize_scan(self.scan.text())
        self.scan.clear()
        if not text:
            return
        if self.f_product.findText(text) >= 0:
            return self._pick_product_match(text)
        try:
            kind, val = labels.parse_scan(text)
        except ValueError as e:
            if "|" in text or labels.SEP in text:
                return self.ctx.fail(str(e), "QR okunamadı")
            kind, val = ("location", text.upper()) if ":" in text else (None, None)
        if kind == "location":
            to_side = OPS[self.op][3] is not None
            (self.f_to if to_side else self.f_from).setCurrentText(val)
            self._fill_batches()
            return
        if kind in ("item", "lot") and self._step_for(text):    # scan first: the lot's place picks the step
            kind, val = labels.parse_scan(text)
        if kind == "item":
            return self._apply_item(val)
        if kind == "lot":
            with self.ctx.scope() as s:          # a 14-digit supplier barcode may look like a lot code
                known_lot = stock.find_lot(s, val) is not None
            if known_lot:
                return self._apply_lot(val)
        with self.ctx.scope() as s:
            p = catalog.resolve_product(s, text)
            pid = p.id if p else None
            psku = (p.sku or p.code) if p else text          # the object cannot be read once the session closes: take it now
        if pid and self.f_product.findData(pid) >= 0:
            self.f_product.setCurrentIndex(self.f_product.findData(pid))
            self.f_qty.setFocus()
        elif pid and self.op in self.PRODUCT_SCOPE:
            self.f_product.setCurrentIndex(-1)
            self.ctx.fail(self._not_in_scope(psku), "Bu işlemde kullanılamaz")
        else:
            matches = [p for p in self.products if text.casefold() == p["name"].casefold()
                       and self.f_product.findData(p["id"]) >= 0]
            if len(matches) == 1:
                self.f_product.setCurrentIndex(self.f_product.findData(matches[0]["id"]))
                self.f_qty.setFocus()
                return
            self.f_product.setCurrentIndex(-1)
            self._pending_batch = self._scan = None
            if matches or self.f_product.findText(text, Qt.MatchFlag.MatchContains) >= 0:
                self.scan.setText(text)
                self.product_search.setCompletionPrefix(text)
                self.product_search.complete()
                self.scan_info.setText("Listeden bir ürün seçin")
            else:
                self.scan_info.setText("Ürün bulunamadı")

    def _step_for(self, text: str) -> bool:
        """Opens the step that fits the scanned lot where it is now (the current one stays when it fits).
        Returns True when the step changed."""
        from ...services import field_ops
        with self.ctx.scope() as s:
            w = field_ops.lot_step(s, text, self.op)
        if not w.get("op") or w.get("fits") or w["op"] == self.op or not self.ctx.can("operate"):
            return False
        self._select_op(w["op"])
        self._switch_note = f"{field_ops.STEP_NAMES.get(w['op'], w['op'])} açıldı · "
        self.scan_info.setText(self._switch_note + f"Parti {w['lot']} · {w['where']}")
        return True

    def _apply_lot(self, code: str):
        """Lot code only: since it is unique, product, source location, lot and quantity (the whole lot) are filled in."""
        if self.op in INBOUND:
            return self.ctx.fail("Bu işlemde parti kodu kullanılmaz (parti kodunu sistem verir)")
        with self.ctx.scope() as s:
            lot = stock.find_lot(s, code)
        if lot is None:
            return self.ctx.fail(f"{code} partisi stokta yok (tükenmiş, çıkmış veya kod hatalı)")
        self._scan = None                                  # a lot scan does not add up quantities: the whole lot
        self._apply_item({"sku": lot["sku"], "maker": None, "batch": code, "qty": None})
        if self._batch_value() == code:
            self.f_qty.setValue(min(lot["qty"], self.f_qty.maximum()))
            note, self._switch_note = getattr(self, "_switch_note", ""), ""
            self.scan_info.setText(note + f"Parti {code} · {lot['location']} · {fmt(lot['qty'])} {lot['unit']} (tamamı)")

    def _apply_item(self, it: dict):
        """Product label: select the product, set the lot, write the quantity (scanning the same label again adds up)."""
        p = next((x for x in self.products if x["sku"] == it["sku"]), None)
        if p is None and it.get("sku"):                    # an old code on an old label → the product's IFS code
            from ...services import catalog
            with self.ctx.scope() as s:
                cur = catalog.current_sku(s, it["sku"])
            p = next((x for x in self.products if x["sku"] == cur), None)
        if p is None:
            self.f_product.setCurrentIndex(-1)
            self._pending_batch = self._scan = None
            self.scan_info.setText("Ürün bulunamadı")
            return
        if self.f_product.findData(p["id"]) < 0:          # cannot be selected in this operation (e.g. not in receiving)
            return self.ctx.fail(self._not_in_scope(it["sku"]), "Bu işlemde kullanılamaz")
        if not labels.maker_matches(it.get("maker"), p.get("code", "")):
            # the stock code decides; a code mismatch means a wrong / old label or a record changed later
            self.ctx.warn(f"Etiketteki üretici kodu ({it['maker']}) bu ürünün kaydındaki koddan "
                          f"({labels.maker_code(p.get('code', '')) or '—'}) farklı. Ürün stok koduna göre seçildi: "
                          f"{it['sku']} — etiketi kontrol edin.", "Üretici kodu uyuşmuyor")
        pid, batch = p["id"], it["batch"]
        key = (pid, batch)
        if not self._scan or self._scan["key"] != key:
            self._scan = {"key": key, "count": 0, "total": 0}
        if self.op in INBOUND:          # at receipt the system assigns the lot code; the lot on the label is not used
            batch = None
        self._pending_batch = (pid, batch) if batch is not None else None
        if self.f_product.currentData() != pid:
            self.f_product.setCurrentIndex(self.f_product.findData(pid))    # on_product → location + lot list
        else:
            self._fill_batches()
        if batch is not None and self.op not in INBOUND and OPS[self.op][2] is not None:
            self._select_source_with_batch(batch)
        if it["qty"]:
            self._scan["count"] += 1
            self._scan["total"] = units.norm(self._scan["total"] + it["qty"])
            self.f_qty.setValue(self._scan["total"])
        n, tot = self._scan["count"], self._scan["total"]
        self.scan_info.setText(f"Okutulan: {p['sku']} · parti {stock.batch_label(batch) if batch is not None else '—'}"
                               + (f" · {n} etiket, toplam {fmt(tot)} {p['unit']}" if n else ""))
        self.f_qty.setFocus()

    def _select_source_with_batch(self, batch: str):
        """On issue: select the source location that holds the scanned lot (if not in the selected location, switch to the
    one with the most)."""
        here = {b for b, _ in self._lots.get(self._from_addr(), [])}
        if batch in here:
            return
        options = [self.f_from.itemData(i) for i in range(self.f_from.count())]
        cands = [(q, addr) for addr in options for b, q in self._lots.get(addr, []) if b == batch]
        if cands:
            self.f_from.setCurrentIndex(self.f_from.findData(max(cands)[1]))   # → _fill_batches
            return
        where = next((addr for addr, lots in self._lots.items() for b, _ in lots if b == batch), None)
        if where and self.op == "transfer" and where == self.f_to.currentText().strip().upper():
            self.ctx.fail(f"{batch} partisi zaten {where} adresinde; tekrar adreslenemez")
        elif where:
            self.ctx.fail(f"{batch} partisi şu an {where} adresinde; bu işlemin kaynağı olamaz")
        else:
            self.ctx.fail(f"{stock.batch_label(batch)} partisi stokta yok (tükenmiş veya çıkmış)")
