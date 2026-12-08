# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Counting page — count order flow: Open count → Count → Approval → History.

- Open count (engineer / administrator): selects shelves and opens a count order. A shelf without an open count
  cannot be counted.
- Count (everyone with the 'count' permission): picks one of the open counts or scans the shelf QR; enters what is
  on the shelf. Blind count: the system quantity is hidden; every row starts as "not counted" and nothing can be
  submitted until all rows are counted. Submitting does not change stock.
- Approval (engineer / administrator): sees the differences → 'Approve and apply to stock' or 'Recount'. The
  approver cannot be the counter; if stock changed after the count, that row is not applied and the shelf is
  reopened for counting.
"""
from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QValidator
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QHBoxLayout, QLineEdit, QMessageBox,
                             QStackedWidget, QVBoxLayout, QWidget)

from ... import units
from ...i18n import t
from ...services import catalog, counting, labels, stock
from ...units import fmt
from ..base import KEY_ROLE, Cell, Page, make_table, selected_key, set_rows
from ..widgets import Badge, Card, QtySpin, Segmented, button, divider, label, search_edit, set_qty_unit
from .address_ops import _summary_style

UNCOUNTED = -1


class _NoWheelCombo(QComboBox):
    """Combo box that never steals mouse-wheel scrolling from the page."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event):              # noqa: N802 (Qt name)
        event.ignore()


class _CountSpin(QtySpin):
    """Click-to-edit blind-count box: completely passive on hover and wheel; clicking unlocks it for keyboard input;
    Enter commits and locks it again until the next click; Esc or clearing resets back to '— sayılmadı'."""

    focused = pyqtSignal()

    def __init__(self, unit: str | None):
        super().__init__()
        self._editing = False
        self.setProperty("countBox", "true")
        self.setRange(UNCOUNTED, 10_000_000)
        set_qty_unit(self, unit)
        self.setSpecialValueText(t("— sayılmadı"))
        self.setSuffix(f" {unit}" if unit else "")
        self.setToolTip(t("Tıklayıp değeri yazın · Enter: kilitle · Esc: sayılmadıya al"))
        self.lineEdit().installEventFilter(self)
        self.valueChanged.connect(self._sync_visual)
        self.setValue(UNCOUNTED)
        self.end_edit()

    def _polish(self):
        self.style().unpolish(self)
        self.style().polish(self)

    def _sync_visual(self, v: float):
        want = "true" if v != UNCOUNTED else "false"
        if self.property("counted") != want:
            self.setProperty("counted", want)
            self._polish()

    def begin_edit(self):
        if self._editing:
            return
        self._editing = True
        self.setReadOnly(False)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.lineEdit().setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.lineEdit().setCursor(Qt.CursorShape.IBeamCursor)
        self.setProperty("editing", "true")
        self._polish()
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        self.focused.emit()
        QTimer.singleShot(0, self.lineEdit().selectAll)

    def end_edit(self):
        self._editing = False
        self.setReadOnly(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.lineEdit().setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.lineEdit().setCursor(Qt.CursorShape.ArrowCursor)
        self.lineEdit().deselect()
        self.setProperty("editing", "false")
        self._sync_visual(self.value())
        self._polish()
        self.clearFocus()

    def eventFilter(self, obj, event):        # noqa: N802 (Qt name)
        if obj is self.lineEdit():
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                if not self._editing:
                    self.begin_edit()
                    return True
            elif event.type() == QEvent.Type.Wheel:
                event.ignore()
                return True
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event):         # noqa: N802 (Qt name)
        if not self._editing and event.button() == Qt.MouseButton.LeftButton:
            self.begin_edit()
            event.accept()
            return
        super().mousePressEvent(event)

    def stepBy(self, steps: int):             # noqa: N802 (Qt name)
        return

    def valueFromText(self, text: str) -> float:   # noqa: N802 (Qt name)
        body = self._body(text)
        if not body or body.startswith("—"):
            return UNCOUNTED
        return super().valueFromText(text)

    def validate(self, text: str, pos: int):
        body = self._body(text)
        if not body or body == self.specialValueText():
            return QValidator.State.Acceptable, text, pos
        return super().validate(text, pos)

    def focusOutEvent(self, event):           # noqa: N802 (Qt name)
        super().focusOutEvent(event)
        if self._editing:
            self.interpretText()
            self.end_edit()

    def keyPressEvent(self, event):           # noqa: N802 (Qt name)
        if not self._editing:
            event.ignore()
            return
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.setValue(UNCOUNTED)
            self.end_edit()
            return
        if k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.interpretText()
            self.end_edit()
            return
        super().keyPressEvent(event)


def _d(ts, hm=False) -> str:
    return ts.strftime("%d.%m.%Y %H:%M" if hm else "%d.%m.%Y") if ts else "—"


class CountPage(Page):
    title = "Sayım"
    subtitle = "Rafta gördüğünüzü yazın; farkı yönetici onaylar"

    def external_change(self):
        """Data changed elsewhere: not refreshed under the user's unsaved edits; refreshed when shown again."""
        self._dirty = True

    def __init__(self, ctx):
        super().__init__(ctx)
        self.staff = ctx.can("approve")
        tabs = ([("ac", "Sayım aç")] if self.staff else []) + [("say", "Say")] + \
               ([("onay", "Onay")] if self.staff else []) + [("gecmis", "Geçmiş")]
        self.tabs = Segmented(tabs, "say")
        self.tabs.changed.connect(self._tab)
        self.body.addWidget(self.tabs)
        self.stack = QStackedWidget()
        self.body.addWidget(self.stack, 1)
        self._pages = {}
        for key, _ in tabs:
            w = QWidget()
            lay = QVBoxLayout(w)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(14)
            getattr(self, f"_build_{key}")(lay)
            self._pages[key] = w
            self.stack.addWidget(w)
        self.stack.setCurrentWidget(self._pages[self.tabs.current])   # keep the selected tab and the shown content in sync
        self.count_id: int | None = None
        self.rows: list[dict] = []
        self.spins = []
        self._scanned: dict[int, float] = {}
        self.products = []

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            self.products = catalog.list_products(s)
            self._defs = stock.all_definitions(s)
            self._kinds = {l["full"]: l["kind"] for l in stock.list_locations(s)}
            cs = counting.counts_summary(s)
        self.tabs.set_text("say", f"Say ({cs['open']})" if cs["open"] else "Say")
        if self.staff:
            self.tabs.set_text("onay", f"Onay ({cs['review']})" if cs["review"] else "Onay")
        self._refresh_tab()

    def open_with(self, **kw):
        super().open_with(**kw)
        tab = {"plan": "ac"}.get(kw.get("tab"), kw.get("tab"))
        if tab in self._pages:
            self.tabs.set_current(tab)
        if kw.get("addr"):
            self.tabs.set_current("say")
            self._dirty = True

    def _tab(self, key: str):
        self.stack.setCurrentWidget(self._pages[key])
        self._refresh_tab()

    def _refresh_tab(self):
        {"ac": self._load_open, "say": self._load_tasks, "onay": self._load_review,
         "gecmis": self._load_history}[self.tabs.current]()

    # ================================================================ tab: open count
    def _build_ac(self, lay):
        card = Card("Sayılacak rafları seçin",
                    "Ctrl / Shift ile birden çok raf seçin. Hiç sayılmamış ve en uzun süredir sayılmayan raflar üstte.",
                    icon_name="pin")
        self.f_filter = QLineEdit()
        self.f_filter.setPlaceholderText("Raf ara (ör. ANA:A, KUCUK)…")
        self.f_filter.textChanged.connect(self._load_open)
        card.actions.addWidget(self.f_filter)
        self.t_shelves = make_table(["Raf", "Kalem", "Son sayım", "Durum"], stretch=0, sort=(2, Qt.SortOrder.AscendingOrder))
        self.t_shelves.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.t_shelves.itemSelectionChanged.connect(self._sel_changed)
        card.body.addWidget(self.t_shelves, 1)
        row = QHBoxLayout()
        self.f_open_note = QLineEdit()
        self.f_open_note.setPlaceholderText("Not (isteğe bağlı): ör. ay sonu sayımı")
        row.addWidget(self.f_open_note, 1)
        self.b_close = button("Sayımı kapat", "x", tip="Seçili raflardaki açık sayımı kapatır; stok değişmez")
        self.b_close.clicked.connect(self._close_selected)
        row.addWidget(self.b_close)
        self.b_open = button("Seçili rafları sayıma aç", "edit", variant="primary")
        self.b_open.clicked.connect(self._open_selected)
        row.addWidget(self.b_open)
        card.body.addLayout(row)
        lay.addWidget(card, 1)

    def _load_open(self, *_):
        with self.ctx.scope() as s:
            rows = counting.shelf_overview(s)
        q = self.f_filter.text().strip().upper()
        rows = [r for r in rows if q in r["location"]]
        self._count_of = {r["location"]: (r["count_id"], r["state"]) for r in rows if r["count_id"]}
        state = {"OPEN": ("Sayılmayı bekliyor", "primary"), "COUNTED": ("Onay bekliyor", "warning")}
        set_rows(self.t_shelves, [[r["location"], r["items"],
                                   Cell(_d(r["last"]) if r["last"] else "Hiç sayılmadı",
                                        num=r["last"].timestamp() if r["last"] else 0,
                                        tone=None if r["last"] else "warning"),
                                   Cell(*state[r["state"]]) if r["state"] else ""] for r in rows],
                 keys=[r["location"] for r in rows])
        self.t_shelves.empty_text = "Stoklu raf yok"
        self._sel_changed()

    def _selected_shelves(self) -> list[str]:
        out = []
        for ix in self.t_shelves.selectionModel().selectedRows():
            it = self.t_shelves.item(ix.row(), 0)
            if it is not None:
                out.append(it.data(KEY_ROLE))
        return out

    def _sel_changed(self):
        sel = self._selected_shelves()
        busy = [a for a in sel if a in getattr(self, "_count_of", {})]
        n = len(sel) - len(busy)
        self.b_open.setText(f"{n} rafı sayıma aç" if n else "Seçili rafları sayıma aç")
        self.b_open.setEnabled(n > 0)
        self.b_close.setText(f"{len(busy)} sayımı kapat" if len(busy) > 1 else "Sayımı kapat")
        self.b_close.setEnabled(bool(busy))

    def _close_selected(self):
        """Closes the open counts of the selected shelves: stock does not change, the shelves are free again."""
        picked = [(a, *self._count_of[a]) for a in self._selected_shelves() if a in self._count_of]
        if not picked:
            return self.ctx.fail("Açık sayımı olan bir raf seçin")
        waiting = [a for a, _cid, st in picked if st == "COUNTED"]
        text = f"{len(picked)} rafın sayımı kapatılsın mı? Stok değişmez."
        if waiting:
            text += f"\n\nSayılmış ve onay bekleyen {len(waiting)} rafın farkları işlenmez: {', '.join(waiting[:6])}"
        if QMessageBox.question(self, "Sayımı kapat", text) != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                for _a, cid, _st in picked:
                    counting.cancel(s, cid, self.ctx.username)
        except counting.CountError as e:
            return self.ctx.fail(str(e), "Sayım kapatılamadı")
        self.ctx.ok(f"{len(picked)} sayım kapatıldı; stok değişmedi", "Sayım")
        self.ctx.data_changed.emit()

    def _open_selected(self):
        addrs = self._selected_shelves()
        if not addrs:
            return self.ctx.fail("Listeden en az bir raf seçin")
        try:
            with self.ctx.scope() as s:
                ids = counting.open_counts(s, addrs, self.ctx.username, self.f_open_note.text())
        except (stock.StockError, counting.CountError) as e:
            return self.ctx.fail(str(e), "Sayım açılamadı")
        skipped = len(addrs) - len(ids)
        self.ctx.ok(f"{len(ids)} raf sayıma açıldı" + (f" · {skipped} rafın zaten açık sayımı var" if skipped else ""),
                    "Sayım")
        self.f_open_note.clear()
        self.ctx.data_changed.emit()

    # ================================================================ sekme: say
    def _build_say(self, lay):
        top = QHBoxLayout()
        top.setSpacing(14)
        left = Card("Sayılacak raflar", "Birini seçin veya rafın QR'ını okutun", icon_name="list")
        self.t_tasks = make_table(["No", "Raf", "Kalem", "Açan"], stretch=1, widths={0: 42, 2: 52, 3: 64},
                                  sort=(0, Qt.SortOrder.AscendingOrder))
        self.t_tasks.itemSelectionChanged.connect(self._task_selected)
        left.body.addWidget(self.t_tasks, 1)
        left.setMinimumWidth(308)
        left.setMaximumWidth(350)
        top.addWidget(left)

        right = Card("Rafta ne görüyorsanız yazın", "Sistem miktarı gösterilmez. Rafta yoksa 0 yazın.", icon_name="edit")
        self.count_title = label("", h2=True)
        self.progress_badge = Badge("", "primary")
        self.progress_badge.hide()
        right.actions.addWidget(self.count_title)
        right.actions.addWidget(self.progress_badge)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.scan = QLineEdit()
        self.scan.setPlaceholderText("Raf veya parti barkodunu okutun (her okutma +1 kutu)")
        self.scan.returnPressed.connect(self.on_scan)
        bar.addWidget(self.scan, 3)
        self.f_row_search = search_edit("Tabloda ara (kod, ürün, parti)…")
        self.f_row_search.textChanged.connect(self._apply_row_filter)
        bar.addWidget(self.f_row_search, 2)
        self.only_uncounted = QCheckBox("Yalnız sayılmayanlar")
        self.only_uncounted.toggled.connect(self._apply_row_filter)
        bar.addWidget(self.only_uncounted)
        right.body.addLayout(bar)

        self.table = make_table(["Stok kodu", "Ürün", "Parti", "Sayılan"], stretch=1, widths={3: 175}, keep=[0, 2])
        self.table.setObjectName("countTable")
        self.table.setSortingEnabled(False)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        right.body.addWidget(self.table, 1)
        add = QHBoxLayout()
        self.f_new = _NoWheelCombo()
        self.f_new.setEditable(True)
        self.f_new.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        add.addWidget(self.f_new, 1)
        b = button("Bulunan ürünü ekle", "plus")
        b.clicked.connect(self.add_row)
        add.addWidget(b)
        right.body.addLayout(add)
        right.body.addWidget(divider())
        foot = QHBoxLayout()
        foot.setSpacing(12)
        self.summary = label("", wrap=True)
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        foot.addWidget(self.summary, 1)
        self.go = button("Sayımı gönder", "check", variant="primary")
        self.go.setMinimumHeight(40)
        self.go.clicked.connect(self.submit)
        foot.addWidget(self.go)
        right.body.addLayout(foot)
        top.addWidget(right, 1)
        lay.addLayout(top, 1)

    def _load_tasks(self):
        with self.ctx.scope() as s:
            tasks = counting.open_list(s)
        keep = self.count_id
        self.t_tasks.blockSignals(True)
        set_rows(self.t_tasks, [[Cell(f"#{t['id']}", num=t["id"]), t["location"], t["items"], t["opened_by"]]
                                for t in tasks], keys=[t["id"] for t in tasks])
        self.t_tasks.empty_text = "Açık sayım yok — sayımı mühendis / yönetici açar"
        self.t_tasks.blockSignals(False)
        ids = [t["id"] for t in tasks]
        if keep not in ids:
            keep = ids[0] if ids else None
        self._select_task(keep)

    def _select_task(self, cid):
        for r in range(self.t_tasks.rowCount()):
            it = self.t_tasks.item(r, 0)
            if it is not None and it.data(KEY_ROLE) == cid:
                self.t_tasks.blockSignals(True)
                self.t_tasks.selectRow(r)
                self.t_tasks.blockSignals(False)
        self._load_count(cid)

    def _task_selected(self):
        cid = selected_key(self.t_tasks)
        if cid != self.count_id:
            self._load_count(cid)

    def _load_count(self, cid):
        self.count_id, self.rows, self._scanned = cid, [], {}
        self.addr = ""
        if cid:
            with self.ctx.scope() as s:
                cnt = s.get(counting.StockCount, cid)
                self.addr = s.get(counting.Location, cnt.location_id).full_code
                self.rows = [dict(r, product_id=r["pid"], counted=UNCOUNTED) for r in counting.rows_to_count(s, cid)]
        self.count_title.setText(f"#{cid} · {self.addr}" if cid else "")
        self.f_row_search.blockSignals(True)
        self.f_row_search.clear()
        self.f_row_search.blockSignals(False)
        self.only_uncounted.blockSignals(True)
        self.only_uncounted.setChecked(False)
        self.only_uncounted.blockSignals(False)
        self._fill_new_products()
        self._render()

    def _fill_new_products(self):
        here = {r["product_id"] for r in self.rows if r["batch"] is None}
        self.f_new.blockSignals(True)
        self.f_new.clear()
        for p in self.products if self.addr else []:
            if p["id"] in here or not stock.can_place(self._defs, p["id"], self.addr, self._kinds.get(self.addr, "NORMAL")):
                continue
            self.f_new.addItem(catalog.product_line(p), p["id"])
        self.f_new.setCurrentIndex(-1)
        self.f_new.lineEdit().setPlaceholderText(
            "Rafta bulunan ama listede olmayan ürün (yalnız bu rafa tanımlı olanlar)…" if self.addr else "Önce raf seçin")
        self.f_new.setEnabled(bool(self.addr))
        self.f_new.blockSignals(False)

    def _render(self):
        set_rows(self.table, [[r["sku"], r["name"], "yeni (bulunan)" if r["batch"] is None
                               else stock.batch_label(r["batch"]), ""] for r in self.rows])
        self.spins = []
        for i, r in enumerate(self.rows):
            sp = _CountSpin(r["unit"])
            sp.setValue(r["counted"])
            sp.valueChanged.connect(lambda v, i=i: self._counted(i, v))
            sp.focused.connect(lambda i=i: self.table.selectRow(i))
            self.table.setCellWidget(i, 3, sp)
            self.spins.append(sp)
        self.table.empty_text = ("Rafta sistemde stok yok — bulduğunuz ürünü aşağıdan ekleyin" if self.count_id
                                 else "Soldan sayılacak rafı seçin")
        self._apply_row_filter()
        self.table.viewport().update()
        self._update()

    def _apply_row_filter(self, *_):
        q = self.f_row_search.text().strip().lower()
        only = self.only_uncounted.isChecked()
        for i, r in enumerate(self.rows):
            hide = only and r["counted"] != UNCOUNTED
            if not hide and q:
                hay = f"{r['sku']} {r['name']} {r['batch'] or ''}".lower()
                hide = q not in hay
            self.table.setRowHidden(i, hide)

    def _counted(self, i: int, v: float):
        self.rows[i]["counted"] = UNCOUNTED if v == UNCOUNTED else units.norm(v)
        self._update()

    def add_row(self):
        idx = self.f_new.findText(self.f_new.currentText().strip())
        pid = self.f_new.itemData(idx) if idx >= 0 else None
        if pid is None:
            return self.ctx.fail("Listeden bir ürün seçin")
        p = next(x for x in self.products if x["id"] == pid)
        self.rows.append({"product_id": pid, "pid": pid, "sku": p["sku"], "name": p["name"], "unit": p["unit"],
                          "batch": None, "system": 0, "counted": UNCOUNTED})
        self._render()
        self.spins[-1].begin_edit()
        self._fill_new_products()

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
            with self.ctx.scope() as s:
                try:
                    cid = counting.open_for(s, val)
                except stock.StockError as e:
                    return self.ctx.fail(str(e))
            if not cid:
                return self.ctx.fail(f"{val} için açık sayım yok — sayımı mühendis / yönetici açar")
            return self._select_task(cid)
        if not self.count_id:
            return self.ctx.fail("Önce sayılacak rafı seçin veya rafın QR'ını okutun")
        if kind == "lot":
            hits = [i for i, r in enumerate(self.rows) if r["batch"] == val]
            if not hits:
                return self.ctx.fail(f"{val} partisi bu rafta kayıtlı değil — bulduysanız 'Bulunan ürünü ekle'")
            return self._bump(hits[0], 1)
        if kind != "item":
            return self.ctx.fail("Raf, parti kodu veya ürün / parti etiketi okutun")
        from ...services import catalog
        with self.ctx.scope() as s:
            val["sku"] = catalog.current_sku(s, val["sku"])          # old label code → IFS code
        hits = [i for i, r in enumerate(self.rows) if r["sku"] == val["sku"] and
                (val["batch"] is None or r["batch"] == val["batch"])]
        if len(hits) != 1:
            return self.ctx.fail(f"{val['sku']} bu rafta " + ("birden çok partide; parti etiketini okutun"
                                                               if hits else "yok — 'Bulunan ürünü ekle'"))
        self._bump(hits[0], val["qty"] or 1)

    def _bump(self, i: int, step: float):
        self._scanned[i] = units.norm(self._scanned.get(i, 0) + step)
        self.spins[i].setValue(self._scanned[i])
        self.table.selectRow(i)

    def _state(self) -> tuple[str, str]:
        if not self.count_id:
            return "Soldan sayılacak rafı seçin veya rafın QR'ını okutun.", "need"
        if not self.rows:
            return "Rafta sistemde stok yok. Bulduğunuz ürünü ekleyin; raf boşsa sayımı boş gönderemezsiniz.", "need"
        left = sum(1 for r in self.rows if r["counted"] == UNCOUNTED)
        if left:
            return (f"<b>{left} / {len(self.rows)} satır sayılmadı.</b> Her satırı sayın; rafta yoksa 0 yazın."), "need"
        return (f"{len(self.rows)} satır sayıldı. Gönderince stok değişmez; fark varsa mühendis / yönetici onaylar."), "ok"

    def _update(self, *_):
        text, tone = self._state()
        self.summary.setText(text)
        _summary_style(self.summary, tone)
        self.go.setEnabled(tone == "ok" and self.ctx.can("count"))
        if self.count_id and self.rows:
            done = sum(1 for r in self.rows if r["counted"] != UNCOUNTED)
            self.progress_badge.set(t("{} / {} sayıldı").format(done, len(self.rows)),
                                    "success" if done == len(self.rows) else "primary")
            self.progress_badge.show()
        else:
            self.progress_badge.hide()

    def submit(self):
        text, tone = self._state()
        if tone != "ok":
            return self.ctx.fail(text.split("<br>")[0].replace("<b>", "").replace("</b>", ""))
        if QMessageBox.question(self, "Sayım", f"{self.addr} sayımı ({len(self.rows)} satır) gönderilsin mi?") \
                != QMessageBox.StandardButton.Yes:
            return
        lines = [(r["product_id"], r["batch"], r["counted"]) for r in self.rows]
        try:
            with self.ctx.scope() as s:
                res = counting.submit(s, self.count_id, lines, self.ctx.username)
        except (stock.StockError, counting.CountError) as e:
            return self.ctx.fail(str(e), "Sayım gönderilemedi")
        if res["diff"]:
            self.ctx.ok(f"{self.addr} sayımı gönderildi: {res['diff']} satırda fark — onay bekliyor", "Sayım")
        else:
            self.ctx.ok(f"{self.addr} sayımı gönderildi: fark yok, sayım kapandı", "Sayım")
        self.count_id = None
        self.ctx.data_changed.emit()

    # ================================================================ sekme: onay
    def _build_onay(self, lay):
        row = QHBoxLayout()
        row.setSpacing(14)
        left = Card("Onay bekleyen sayımlar", "Sayılmış, farkı olan raflar", icon_name="alert")
        self.t_rev = make_table(["No", "Raf", "Sayan", "Fark"], stretch=1, widths={0: 42, 2: 68, 3: 48},
                                sort=(0, Qt.SortOrder.AscendingOrder))
        self.t_rev.itemSelectionChanged.connect(self._rev_selected)
        left.body.addWidget(self.t_rev, 1)
        left.setMinimumWidth(308)
        left.setMaximumWidth(350)
        row.addWidget(left)
        right = Card("Farklar", "Onaylanana kadar stok değişmez. Onaylayan, sayan kişi olamaz.", icon_name="sliders")
        self.t_diff = make_table(["Stok kodu", "Ürün", "Parti", "Sistem", "Sayılan", "Fark"], stretch=1, keep=[0, 2])
        right.body.addWidget(self.t_diff, 1)
        dec = QHBoxLayout()
        self.f_dec = QLineEdit()
        self.f_dec.setPlaceholderText("Not (isteğe bağlı): ör. yeniden sayıldı, doğru")
        dec.addWidget(self.f_dec, 1)
        cl = button("Farkları işlemeden kapat", "x", tip="Sayım kapanır, stok değişmez. Raf yeniden işlem görebilir")
        cl.clicked.connect(self._close_review)
        dec.addWidget(cl)
        rc = button("Yeniden saydır", "repeat")
        rc.clicked.connect(lambda: self._decide(False))
        ok = button("Onayla ve stoğa işle", "check", variant="primary")
        ok.clicked.connect(lambda: self._decide(True))
        dec.addWidget(rc)
        dec.addWidget(ok)
        right.body.addLayout(dec)
        open_card = Card("Sayılmayı bekleyenler", "Gerekmiyorsa kapatın", icon_name="clock")
        self.t_open = make_table(["No", "Raf", "Açan", "Tarih"], stretch=1, sort=(0, Qt.SortOrder.AscendingOrder),
                                 min_height=80)
        self.t_open.setMaximumHeight(220)
        open_card.body.addWidget(self.t_open)
        cb = button("Seçili sayımı kapat", "x")
        cb.clicked.connect(self._cancel_open)
        open_card.body.addWidget(cb, 0, Qt.AlignmentFlag.AlignRight)
        rcol = QVBoxLayout()
        rcol.setSpacing(14)
        rcol.addWidget(right, 1)
        rcol.addWidget(open_card)
        row.addLayout(rcol, 1)
        lay.addLayout(row, 1)
        self._review = []

    def _load_review(self):
        with self.ctx.scope() as s:
            self._review = counting.review_list(s)
            opens = counting.open_list(s)
        keep = selected_key(self.t_rev)
        self.t_rev.blockSignals(True)
        set_rows(self.t_rev, [[Cell(f"#{c['id']}", num=c["id"]), c["location"], c["user"],
                               Cell(str(len(c["lines"])), num=len(c["lines"]), tone="warning")] for c in self._review],
                 keys=[c["id"] for c in self._review])
        self.t_rev.empty_text = "Onay bekleyen sayım yok"
        self.t_rev.blockSignals(False)
        ids = [c["id"] for c in self._review]
        sel = keep if keep in ids else (ids[0] if ids else None)
        for r in range(self.t_rev.rowCount()):
            if self.t_rev.item(r, 0).data(KEY_ROLE) == sel:
                self.t_rev.selectRow(r)
        self._rev_selected()
        set_rows(self.t_open, [[Cell(f"#{t['id']}", num=t["id"]), t["location"], t["opened_by"], _d(t["ts"])]
                               for t in opens], keys=[t["id"] for t in opens])
        self.t_open.empty_text = "Sayılmayı bekleyen yok"

    def _rev_selected(self):
        cid = selected_key(self.t_rev)
        c = next((x for x in self._review if x["id"] == cid), None)
        lines = c["lines"] if c else []
        set_rows(self.t_diff, [[r["sku"], r["name"], "yeni (bulunan)" if r["is_new"] else stock.batch_label(r["batch"]),
                                Cell(f"{fmt(r['system'])} {r['unit']}", num=r["system"]),
                                Cell(f"{fmt(r['counted'])} {r['unit']}", num=r["counted"]),
                                Cell(("+" if r["diff"] > 0 else "") + fmt(r["diff"]), num=r["diff"],
                                     tone="success" if r["diff"] > 0 else "danger")] for r in lines])
        self.t_diff.empty_text = "Soldan bir sayım seçin"

    def _decide(self, approve: bool):
        cid = selected_key(self.t_rev)
        if cid is None:
            return self.ctx.fail("Soldan bir sayım seçin")
        try:
            with self.ctx.scope() as s:
                if approve:
                    res = counting.approve(s, cid, self.ctx.username, self.f_dec.text())
                else:
                    new = counting.recount(s, cid, self.ctx.username, self.f_dec.text())
        except (stock.StockError, counting.CountError) as e:
            return self.ctx.fail(str(e), "Karar verilemedi")
        self.f_dec.clear()
        if not approve:
            self.ctx.ok(f"Sayım #{cid} kapatıldı, raf yeniden sayıma açıldı (#{new}); stok değişmedi", "Sayım")
        elif res["stale"]:
            self.ctx.warn(f"{res['applied']} fark işlendi; {res['stale']} satırda sayımdan sonra stok değiştiği için "
                          "işlenmedi — raf yeniden sayıma açıldı", "Sayım onayı")
        else:
            self.ctx.ok(f"Sayım #{cid}: {res['applied']} fark stoğa işlendi", "Sayım onayı")
        self.ctx.data_changed.emit()

    def _close_review(self):
        cid = selected_key(self.t_rev)
        if cid is None:
            return self.ctx.fail("Soldan bir sayım seçin")
        if QMessageBox.question(self, "Farkları işlemeden kapat",
                                f"Sayım #{cid} kapatılsın mı? Farklar stoğa işlenmez.") != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                counting.cancel(s, cid, self.ctx.username, self.f_dec.text())
        except counting.CountError as e:
            return self.ctx.fail(str(e), "Sayım kapatılamadı")
        self.f_dec.clear()
        self.ctx.ok(f"Sayım #{cid} kapatıldı; farklar işlenmedi, stok değişmedi", "Sayım")
        self.ctx.data_changed.emit()

    def _cancel_open(self):
        cid = selected_key(self.t_open)
        if cid is None:
            return self.ctx.fail("Listeden bir sayım seçin")
        try:
            with self.ctx.scope() as s:
                counting.cancel(s, cid, self.ctx.username)
        except counting.CountError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok(f"Sayım #{cid} kapatıldı; stok değişmedi")
        self.ctx.data_changed.emit()

    # ================================================================ tab: history
    def _build_gecmis(self, lay):
        card = Card("Sayım geçmişi", "Son 90 gün", icon_name="clock")
        self.acc = label("", muted=True)
        card.actions.addWidget(self.acc)
        self.t_hist = make_table(["No", "Tarih", "Raf", "Açan", "Sayan", "Satır", "Farksız", "İşlenen fark",
                                  "Durum"], stretch=2, sort=(0, Qt.SortOrder.DescendingOrder))
        card.body.addWidget(self.t_hist, 1)
        lay.addWidget(card, 1)

    def _load_history(self):
        with self.ctx.scope() as s:
            rows = counting.history(s)
            acc = counting.accuracy(s)
        self.acc.setText(f"Son 90 gün sayım doğruluğu: %{acc['pct']} ({acc['lines']} satır)" if acc["pct"] is not None
                         else "Henüz sayım yok")

        def status(r):
            if r["status"] == "CANCELLED":
                return Cell("İptal", "muted")
            if r["stale"] or r["rejected"]:
                return Cell("Yeniden sayıldı", "warning")
            return Cell("Kapandı", "success")
        set_rows(self.t_hist, [[Cell(f"#{r['id']}", num=r["id"]), _d(r["ts"], True), r["location"], r["opened_by"],
                                r["user"], r["lines"], r["ok"], r["applied"], status(r)] for r in rows])
        self.t_hist.empty_text = "Son 90 günde sayım yok"
