# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Operations page — side list: packages waiting for putaway / items in the area / stock in the warehouse; assigning
lot codes (single and bulk).

Added to the OperationsPage class as a mixin; fields and other methods are in the main class (operations.py)."""

from sqlalchemy import select


from ... import units
from ...models import Movement
from ...services import stock
from ...units import fmt
from ..base import KEY_ROLE, Cell, set_rows
from ... import log as applog

_log = applog.get("işlemler")


class _OpsSide:
    WAIT_KIND = {"putaway": ("GIRIS", "Adresleme bekleyenler", "Giriş alanında adreslenecek ürün yok"),
                 "issue": ("ALAN", "Alanda olanlar", "Alanda parça yok — raftan da tüketebilirsiniz"),
                 "area_close": ("ALAN", "Alanda olanlar", "Alanda iade edilecek parça yok"),
                 "area_out": ("DEPO", "Küçük depodaki stok",
                              "Küçük depoda stoğu olan ürün yok — önce Taşı ile küçük depoya gönderin"),
                 "transfer": ("RAF", "Raflardaki stok", "Bu depoda rafta stok yok")}

    def _fill_waiting(self):
        spec = self.WAIT_KIND.get(self.op)
        self.wcard.setVisible(bool(spec))
        if not spec:
            return
        kind, title, empty = spec
        prods = {p["id"]: p for p in self.products}
        self.rtabs.setVisible(kind == "RAF")
        self.rtable.setVisible(kind == "RAF")
        if kind == "RAF":                                   # transfer: shelf stock of the selected warehouse, per lot
            self.wtable.setVisible(False)
            self.stable.setVisible(False)
            self.b_all_lots.setVisible(False)
            wh = self.rtabs.current
            with self.ctx.scope() as s:
                rs = [r for r in stock.stock_rows(s, wh_code=wh, by_batch=True) if r["kind"] == "NORMAL" and r["qty"] > 0]
            rs.sort(key=lambda r: (r["location"], r["sku"], r.get("batch") or ""))
            rows = [[r["location"], r["sku"], r["name"], stock.batch_label(r.get("batch") or ""),
                     Cell(f"{fmt(r['qty'])} {r['unit']}", num=r["qty"])] for r in rs]
            keys = [(r["product_id"], r["location"], r.get("batch") or "") for r in rs]
            self.wcard.title.setText(f"{title} · {len(rows)}" if rows else title)
            self.wcard.sub.setText("Satıra tıklayın: ürün, kaynak raf ve parti seçilir; sonra nereye gideceğini seçin. "
                                   "Arama yazdıkça süzer.")
            self.wcard.sub.setVisible(True)
            self.rtable.empty_text = empty
            set_rows(self.rtable, rows, keys)
            self._filter_side()
            return
        n_loose = sum(1 for w in self._waiting if w["kind"] == "GIRIS" and w.get("batch") == "") if kind == "GIRIS" else 0
        self.b_all_lots.setVisible(n_loose > 1 and self.ctx.can("operate"))
        self.b_all_lots.setText(f"Partisizlerin hepsine kod ver ({n_loose} kalem)")
        self.wtable.setVisible(kind != "DEPO")
        self.wtable.setColumnHidden(3, kind != "GIRIS")     # lot and assigned shelf: putaway only (as on the web)
        self.wtable.setColumnHidden(5, kind != "GIRIS")
        giris_locs = {w["loc"] for w in self._waiting if w["kind"] == "GIRIS"} if kind == "GIRIS" else set()
        self.wtable.setColumnHidden(2, kind == "GIRIS" and len(giris_locs) <= 1)
        self.stable.setVisible(kind == "DEPO")
        if kind == "DEPO":                                  # issue to area: main / line-side store quantities
            srows, skeys = [], []
            for pid, w in sorted(self._wh_qty.items(), key=lambda x: prods.get(x[0], {}).get("sku", "")):
                p = prods.get(pid)
                if not p or not w.get("KUCUK", 0) > 0:     # issue to area only from the line-side store
                    continue
                srows.append([p["sku"], p["name"] or p["code"],
                              Cell(fmt(w.get("ANA", 0)) if w.get("ANA") else "—", num=w.get("ANA", 0)),
                              Cell(fmt(w.get("KUCUK", 0)) if w.get("KUCUK") else "—", num=w.get("KUCUK", 0))])
                skeys.append(pid)
            self.wcard.title.setText(f"{title} · {len(srows)}" if srows else title)
            self.wcard.sub.setText("Satıra tıklayın: ürün seçilir. Alana yalnızca küçük depodan verilir; Ana sütunu "
                                   "bilgi içindir (gerekirse önce Taşı ile gönderin).")
            self.wcard.sub.setVisible(bool(srows))
            self.stable.empty_text = empty
            set_rows(self.stable, srows, skeys)
            self._filter_side()
            return
        self.wcard.sub.setText("Satıra tıklayın: ürün ve adres seçilir" if kind == "ALAN" else
                               "Her satır bir parti. Satıra tıklayın: parti seçilir, sonra rafı seçin. "
                               "Partisiz satıra önce parti kodu verilir.")
        rows, keys = [], []
        for w in sorted((w for w in self._waiting if w["kind"] == kind),
                        key=lambda w: (prods.get(w["pid"], {}).get("sku", ""), w.get("batch") or "")):
            p = prods.get(w["pid"])
            if not p:
                continue
            wh = w["loc"].split(":")[0]
            shelves = sorted(self._defs.get(w["pid"], {}).get(wh, set()))
            lot = (w["batch"] or Cell("partisiz", tone="danger")) if kind == "GIRIS" else "—"
            rows.append([p["sku"], p["name"] or p["code"], w["loc"], lot,
                         f"{fmt(w['qty'])} {p['unit']}",
                         ", ".join(s.split(":", 1)[1] for s in shelves) if shelves else "— ilk adresleme"])
            keys.append((w["pid"], w["loc"], w.get("batch")))
        self.wcard.title.setText(f"{title} · {len(rows)}" if rows else title)
        self.wcard.sub.setVisible(bool(rows))
        self.wtable.empty_text = empty
        set_rows(self.wtable, rows, keys)
        self._filter_side()
        pid, cur_b = self.f_product.currentData(), self._batch_value() if kind == "GIRIS" else None
        for r in range(self.wtable.rowCount()):            # the row of the selected product (for putaway: of the lot) is highlighted
            k = self.wtable.item(r, 0).data(KEY_ROLE)
            if k and k[0] == pid and (kind != "GIRIS" or k[2] == cur_b):
                self.wtable.selectRow(r)
                break
        else:
            self.wtable.clearSelection()

    def _pick_waiting(self, row: int, _col: int = 0):
        it = self.wtable.item(row, 0)
        key = it.data(KEY_ROLE) if it else None
        if not key:
            return
        pid, loc, batch = (tuple(key) + (None,))[:3]
        idx = self.f_product.findData(pid)
        if idx < 0:
            return
        if self.op == "putaway" and batch is not None:      # putaway: a package (lot) is selected
            self._pending_batch = (pid, batch)
        if self.f_product.currentData() != pid:
            self.f_product.setCurrentIndex(idx)            # on_product → the location and lot lists are filled
        for i in range(self.f_from.count()):               # item text in the form "ANA:GIRIS   (4 pcs)"
            if self.f_from.itemText(i).split()[0] == loc:
                self.f_from.setCurrentIndex(i)
                break
        if self.op == "putaway":
            self._fill_batches()
            if batch == "":
                self.ctx.warn("Bu stok partisiz: önce 'Parti kodu ver' ile kodu verip etiketini basın",
                              "Parti kodu yok")
                return self.b_lot.setFocus()
        self.f_to.setFocus()

    def _filter_side(self, *_):
        """Hides / shows side-list rows by the search text (Turkish case-insensitive)."""
        from ..global_search import norm
        words = norm(self.wsearch.text()).split()
        for t in (self.wtable, self.stable, self.rtable):
            for r in range(t.rowCount()):
                hay = norm(" ".join(t.item(r, c).text() for c in range(t.columnCount()) if t.item(r, c)))
                t.setRowHidden(r, bool(words) and not all(w in hay for w in words))

    def _pick_shelf(self, row: int, _col: int = 0):
        """Transfer: product, source shelf and lot from the clicked shelf-stock row."""
        it = self.rtable.item(row, 0)
        key = it.data(KEY_ROLE) if it else None
        if not key:
            return
        pid, loc, batch = key
        idx = self.f_product.findData(pid)
        if idx < 0:
            return
        self._pending_batch = (pid, batch or None)
        if self.f_product.currentData() != pid:
            self.f_product.setCurrentIndex(idx)
        i = self.f_from.findData(loc)
        if i >= 0:
            self.f_from.setCurrentIndex(i)
        self._fill_batches()
        if batch:
            j = self.f_batch.findData(batch)
            if j >= 0:
                self.f_batch.setCurrentIndex(j)
        self.f_to.setFocus()

    def _pick_stock(self, row: int, col: int = 0):
        """Issue to area: a product (and the warehouse of the clicked column) is picked from the stock list."""
        it = self.stable.item(row, 0)
        pid = it.data(KEY_ROLE) if it else None
        idx = self.f_product.findData(pid) if pid else -1
        if idx < 0:
            return
        if self.f_product.currentData() != pid:
            self.f_product.setCurrentIndex(idx)
        for i in range(self.f_from.count()):                 # issue to area: always from the line-side store
            if self.f_from.itemText(i).startswith("KUCUK:"):
                self.f_from.setCurrentIndex(i)
                break
        self.f_qty.setFocus()

    def _assign_lot(self):
        """Assigns a package lot code to unlotted (old) stock in the receiving area; the label is printed, then it is put
        away. Asks for the package quantity (default: all of the unlotted quantity) — repeat for several packages."""
        from PyQt6.QtWidgets import QInputDialog
        pid, src = self.f_product.currentData(), self._batch_source()
        loose = units.norm(sum(q for b, q in self._lots.get(src, []) if not b)) if src else 0
        if not pid or not loose:
            return
        unit = self._unit()
        whole = units.is_count_unit(unit)
        if whole:
            qty, ok = QInputDialog.getInt(self, "Parti kodu ver", f"Bu partinin miktarı ({unit}) — partisiz toplam "
                                          f"{fmt(loose)}:", int(loose), 1, int(loose))
        else:
            qty, ok = QInputDialog.getDouble(self, "Parti kodu ver", f"Bu partinin miktarı ({unit}) — partisiz toplam "
                                             f"{fmt(loose)}:", loose, 0.001, loose, 3)
        if not ok:
            return
        import uuid
        op_id = uuid.uuid4().hex
        try:
            with self.ctx.scope() as s:
                code = stock.assign_lot(s, pid, src, qty, user=self.ctx.username, op_id=op_id)
                lots = stock.new_lots_of_op(s, op_id)
        except stock.StockError as e:
            return self._error(str(e))
        self.ctx.ok(f"Parti kodu verildi: {code} · etiketini basıp ürüne yapıştırın, sonra rafı seçin")
        self._pending_batch = (pid, code)
        self.ctx.data_changed.emit()
        self._reload_keep()
        self.label_panel.set_lots(lots, auto=True)

    def _assign_all_lots(self):
        """Assigns lot codes to ALL unlotted items in the receiving area at once (each item counts as one package) and
        prepares their labels together. It is a single operation: 'Undo' in the notification cancels all of them.
        If an item consists of several packages, split it package by package with 'Assign lot code' on its row."""
        import uuid
        loose = [w for w in self._waiting if w["kind"] == "GIRIS" and w.get("batch") == ""]
        if not loose:
            return
        op_id = uuid.uuid4().hex
        try:
            with self.ctx.scope() as s:
                for w in loose:
                    stock.assign_lot(s, w["pid"], w["loc"], user=self.ctx.username, op_id=op_id)
                lots = stock.new_lots_of_op(s, op_id)
                mid = s.scalar(select(Movement.id).where(Movement.op_id == op_id).order_by(Movement.id))
        except stock.StockError as e:
            return self._error(str(e))

        def undo():
            try:
                with self.ctx.scope() as s:
                    stock.cancel_operation(s, mid, self.ctx.username, any_user=self.ctx.can("cancel_any"),
                                           note=stock.QUICK_UNDO)
            except stock.StockError as e:
                return self.ctx.fail(str(e), "Geri alınamadı")
            self.ctx.ok("Toplu parti kodu geri alındı")
            self.ctx.data_changed.emit()
        self.ctx.ok(f"{len(loose)} kaleme parti kodu verildi · etiketlerini basıp ürünlere yapıştırın",
                    "Parti kodları verildi", action=("Geri al", undo))
        self.ctx.data_changed.emit()
        self.label_panel.set_lots(lots, auto=True)
        self.f_to.setFocus()
