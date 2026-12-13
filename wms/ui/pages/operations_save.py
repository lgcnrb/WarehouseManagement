# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Operations page — save (service calls), undo, reload after a rejection.

Added to the OperationsPage class as a mixin; fields and other methods are in the main class (operations.py)."""
import re
from datetime import datetime


from ..theme import T

from ...i18n import t
from ...services import maintenance, reports, stock
from ...units import fmt
from ... import log as applog

_log = applog.get("işlemler")
from .operations_defs import (OPS, USE_OPS, AREA_OPS, MACHINE_OPS, DUP_TYPES)


class _OpsSave:
    def submit(self):
        """While saving the button is locked and a second press is ignored (a double click must not save twice)."""
        if getattr(self, "_saving", False):
            return
        self._saving = True
        self.go.setEnabled(False)
        try:
            self._submit()
        finally:
            self._saving = False
            self._update_summary()

    def _submit(self):
        """Save in four steps: check the form → ask for confirmation where needed → write the stock operation (one
        transaction) → update the screen. Every step returns early with a message on screen if it cannot continue."""
        pid, qty, op = self._product_id(), self._qty(), self.op
        frm, to, batch = self._from_addr(), self.f_to.currentText().strip().upper(), self._batch_value()
        problem = self._check_form(pid, op, batch)
        if problem:
            return self._error(problem)
        kw = self._save_kwargs(op, batch)
        if self._summary()[1] == "warn":   # warnings are on screen; the button says "Save despite warnings" — pressing it is the confirmation
            _log.warning("SAVED DESPITE WARNING | %s | %s | %s", self.ctx.username, OPS[op][0],
                         " / ".join(self._current_warnings))
        ask = self._needs_confirmation(op, pid, qty, frm, to, kw)
        if ask:
            return self._error(ask)
        try:
            with self.ctx.scope() as s:
                msg = self._execute(s, op, pid, qty, frm, to, kw)
        except (stock.StockError, maintenance.MaintenanceError) as e:
            self._reload_keep()        # stock may have changed through another operation / computer: refresh the numbers on screen
            return self._error(str(e))
        if msg is None:
            msg = f"{OPS[op][0]} kaydedildi" + (f" · parti {stock.batch_label(batch)}" if batch else "")
        self._after_save(op, msg)

    # ---- 1 · form check (nothing is written) ----
    def _check_form(self, pid, op: str, batch) -> str | None:
        if not pid:
            if self.f_product.currentText().strip():
                return "Yazılan metin bir ürünle eşleşmiyor; ürünü listeden seç"
            return "Önce listeden bir ürün seç"
        if pid != self.f_product.currentData():
            self.f_product.setCurrentIndex(self.f_product.findData(pid))   # fill the location lists for the new product
            return "Ürün değişti; adres ve miktarı kontrol edip tekrar kaydet"
        if op == "putaway" and not batch:
            return "Önce parti etiketini okutun veya partiyi seçin (parti kodu olmadan adresleme yok)"
        if op == "receive" and self.f_shelf.isEnabled() and not self.f_shelf.currentText().strip():
            self.f_shelf.setFocus()                    # a new product: its shelf is defined here, not at putaway
            return "Bu ürünün rafı yok: Raf listesinden boş bir raf seçin"
        if op == "putaway" and self.allowed and self._no_shelf_defined() and not self.ctx.can("catalog"):
            return ("Bu ürünün tanımlı rafı yok; mühendis Ürünler → ürün kartı → Tanımlı adresler'den "
                    "rafını tanımlamalı (yeni ürünlerde raf Stok ekle'de seçilir)")
        if self._need_machine() and not self.f_ref.text().strip():
            self.f_ref.setFocus()
            return "Makine / hat seçin: parçanın nerede kullanıldığı kullanım raporuna yazılır"
        if self._need_machine() and not self._machine_ok():
            return self._summary()[0].replace("<b>", "").replace("</b>", "").split("<br>")[0]
        return None

    def _save_kwargs(self, op: str, batch) -> dict:
        machine = " ".join(self.f_ref.text().split()) if op in MACHINE_OPS else ""
        kw = dict(ref=machine, note=self.f_note.text().strip() if op in MACHINE_OPS else "", user=self.ctx.username,
                  batch=batch)
        if op in USE_OPS:                    # receiver = the user doing the operation (not asked separately)
            kw["receiver"] = self.ctx.user.get("full_name") or self.ctx.username
        return kw

    # ---- 2 · Confirm the warnings for the exact set of form values being saved. ----
    def _needs_confirmation(self, op, pid, qty, frm, to, kw) -> str | None:
        if op not in DUP_TYPES:
            self._warning_confirmation = None
            return None
        dest = stock.receiving_address(self.f_wh.currentData()) if op == "receive" else to if OPS[op][3] else ""
        receiving = (self._expiry(), self.f_shelf.currentText().strip().upper()) if op == "receive" else ()
        key = (op, pid, qty, frm, dest, receiving, tuple(kw.items()))
        acknowledged = self._warning_confirmation
        self._warning_confirmation = None
        with self.ctx.scope() as s:
            duplicate = stock.recent_duplicate(s, self.ctx.username, DUP_TYPES[op], pid, qty,
                                               frm if OPS[op][2] else "", dest)
            duplicate_id, duplicate_time = (duplicate.id, duplicate.ts) if duplicate is not None else (None, None)
            reserved = ""
            if op in ("issue", "area_out") and not self._from_area():
                from ...services import reservations
                reserved = reservations.issue_warning(s, pid, qty, kw.get("work_order", ""))
        confirmation = (key, duplicate_id, reserved)
        if confirmation == acknowledged:
            return None
        warnings = []
        if duplicate_time is not None:
            secs = max(1, int((datetime.now() - duplicate_time).total_seconds()))
            _log.warning("SUSPECTED DUPLICATE | %s | %s", self.ctx.username, OPS[op][0])
            warnings.append(t("{} sn önce aynı ürün ve miktarla bir işlem kaydedildi.").format(secs))
        if reserved:
            warnings.append(f"Dikkat: {reserved}.")
        if warnings:
            self._warning_confirmation = confirmation
            return " ".join([*warnings, t("Devam etmek için Kaydet'e tekrar basın.")])
        return None

    # ---- 3 · the stock operation (inside one transaction; any error rolls everything back) ----
    def _execute(self, s, op, pid, qty, frm, to, kw) -> str | None:
        """Writes the operation; returns the confirmation text (None = the default text)."""
        if op in ("putaway", "transfer", "return_use") and self._new_address(to) == "new":
            stock.add_location(s, to)                    # new shelf location reported in the warning
            _log.info("NEW LOCATION | %s | %s", self.ctx.username, to)
        if op == "receive":
            return self._execute_receive(s, pid, qty, kw)
        if op == "putaway":
            m = stock.putaway(s, pid, qty, frm, to, **kw)
            return f"Adreslendi · {frm} → {to} · parti {m.batch}"
        if op == "transfer":
            stock.relocate(s, pid, qty, frm, to, warehouse_fifo=True, **kw)
        elif op == "issue" and self._from_area():        # consumed from the area
            stock.area_take(s, pid, frm, qty, consume=True, **kw)
            maintenance.learn_part(s, kw["ref"], pid)
            return f"{fmt(qty)} tüketildi · {frm}"
        elif op == "issue":
            stock.issue(s, pid, qty, frm, **kw)
            maintenance.learn_part(s, kw["ref"], pid)    # the machine–part link is learned from usage
            from ...services import reservations
            reservations.fulfill(s, pid, qty, kw.get("work_order", ""))
        elif op == "area_out":
            stock.to_area(s, pid, qty, frm, to or stock.DEFAULT_AREA, **kw)
            from ...services import reservations
            reservations.fulfill(s, pid, qty, kw.get("work_order", ""))
        elif op == "area_use":
            stock.area_take(s, pid, frm, qty, consume=True, **kw)
            return f"{fmt(qty)} tüketildi · {frm}"
        elif op == "area_close":
            stock.area_take(s, pid, frm, qty, consume=False, return_wh=self.f_wh.currentData(), **kw)
            return f"{fmt(qty)} depoya iade edildi · {stock.receiving_address(self.f_wh.currentData())}"
        elif op == "return_use":
            stock.return_from_use(s, pid, qty, to, **kw)
        return None

    def _execute_receive(self, s, pid, qty, kw) -> str:
        """Into the receiving area, the package gets a new lot code; a product without a shelf gets it defined here."""
        wh = self.f_wh.currentData()
        shelf = self._define_shelf(s, pid, wh)
        m = stock.receive(s, pid, qty, wh, **{**kw, "batch": None, "expiry": self._expiry()})
        msg = (f"Stok eklendi · {stock.receiving_address(wh)} · parti {m.batch} · etiketini basıp ürüne yapıştırın, "
               "sonra Adresleme ile rafa koyun")
        return msg + (f" · tanımlı raf: {shelf}" if shelf else "")

    def _define_shelf(self, s, pid, wh) -> str:
        """The shelf chosen for a product that had none ('' if it already has one): created if new, then assigned."""
        shelf = self.f_shelf.currentText().strip().upper() if self.f_shelf.isEnabled() else ""
        if not shelf:
            return ""
        if ":" not in shelf:
            shelf = f"{wh}:{shelf}"
        try:
            stock.get_location(s, shelf)
        except stock.StockError:
            if not re.fullmatch(r"[A-Z]+\d+-\d+", shelf.split(":", 1)[1]):
                raise stock.StockError(f"Raf kodu hatalı: {shelf} (ör. {wh}:A1-1)")
            stock.add_location(s, shelf)
            _log.info("NEW LOCATION | %s | %s", self.ctx.username, shelf)
        stock.assign_first_address(s, pid, shelf, user=self.ctx.username)
        return shelf

    # ---- 4 · after saving: confirmation banner, labels, reset for the next scan ----
    def _after_save(self, op: str, msg: str):
        self.err.setText("")
        self.ctx.ok(msg)
        with self.ctx.scope() as s:          # the operation just written: show it in the confirmation banner, undoable with one click
            last = reports.movement_rows(s, limit=1, user=self.ctx.username)
            new_lots = stock.new_lots_of_op(s, last[0]["op_id"]) if last else []
        self.label_panel.set_lots(new_lots, auto=True)     # label new lots (receipt, sub-lot…)
        if new_lots and op != "receive":
            self.ctx.warn(f"{len(new_lots)} yeni parti oluştu: etiketleri basıp kutulara yapıştırın")
        if last:
            r = last[0]
            route = " → ".join(x for x in (r["from"], r["to"]) if x != "—") or ""
            self._show_done(f"{r['type_label']} · {fmt(r['qty'])} {r['unit']} {r['sku']}"
                            + (f" · parti {r['batch']}" if r["batch"] else "") + (f" · {route}" if route else "")
                            + (f" · {msg}" if op in AREA_OPS else ""), r["id"])
        if op not in USE_OPS:            # parts are issued to the same machine in a row: keep machine / what for
            self.f_ref.setText("")
            self.f_note.setText("")
        self._scan, self._pending_batch = None, None
        self.scan_info.setText("")
        self._remember_product(last[0]["product_id"] if last else self.f_product.currentData())
        self.f_qty.setValue(max(1, self.f_qty.minimum()))
        self.ctx.data_changed.emit()
        self.scan.setFocus()                 # repeated scanning: the next label without touching the mouse

    def _reload_keep(self):
        """After a rejected save reload with current stock; the user's choices (location, lot, quantity) are kept."""
        frm, to, qty, batch = self._from_addr(), self.f_to.currentText(), self.f_qty.value(), self.f_batch.currentData()
        self.refresh()
        if frm and self.f_from.findData(frm) >= 0:
            self.f_from.setCurrentIndex(self.f_from.findData(frm))
        if to:
            self.f_to.setCurrentText(to)
        pend = self._pending_batch[1] if self._pending_batch else None
        if pend and self.f_batch.findData(pend) >= 0:
            self.f_batch.setCurrentIndex(self.f_batch.findData(pend))
        elif batch is not None and self.f_batch.findData(batch) >= 0:
            self.f_batch.setCurrentIndex(self.f_batch.findData(batch))
        if self.op == "putaway":
            self._lock_putaway_qty()
        else:
            self.f_qty.setValue(qty)
        self._update_summary()

    def _error(self, msg):
        self.err.setText(msg)
        self.err.style().unpolish(self.err)
        self.err.style().polish(self.err)

    def _show_done(self, text: str, mid: int | None):
        self._last_mid = mid
        fg, bg = T.tone("success")
        self.done.setStyleSheet(f"#doneBox {{ background:{bg}; border:1px solid {fg}; border-radius:9px; }}")
        self.done_text.setText(f"✓ Kaydedildi: {text}")
        self.done_undo.setVisible(mid is not None)
        self.done.setVisible(True)

    def _undo_last(self):
        row = next((r for r in self.recent_rows if r["id"] == self._last_mid), None)
        if row is None:
            with self.ctx.scope() as s:
                rows = reports.movement_rows(s, limit=50, user=self.ctx.username)
            row = next((r for r in rows if r["id"] == self._last_mid), None)
        if row is None:
            return
        try:                        # pressing "Undo" is an explicit request: no extra confirmation dialog (it is logged)
            with self.ctx.scope() as s:
                stock.cancel_operation(s, row["id"], self.ctx.username, any_user=self.ctx.can("cancel_any"),
                                           note=stock.QUICK_UNDO)
        except stock.StockError as e:
            return self.ctx.fail(str(e))
        self.done.setVisible(False)
        self.label_panel.set_lots([])
        self.ctx.ok(f"Geri alındı: {row['type_label']} · {fmt(row['qty'])} {row['unit']} {row['sku']}")
        self.ctx.data_changed.emit()
