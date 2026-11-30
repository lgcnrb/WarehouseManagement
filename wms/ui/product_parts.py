# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Pick-only parts of the product form: defined locations (tick the shelves), equivalent parts (pick a product) and
the two photos. Nothing here is typed by hand."""
from PyQt6.QtCore import QMargins, Qt
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QVBoxLayout,
                             QWidget)

from ..services import catalog, stock
from .theme import T
from .widgets import Segmented, button, label, search_edit

WH = [("ANA", "Ana depo"), ("KUCUK", "Küçük depo")]


def _norm(code: str) -> str:
    """'A4-1', 'a4 1', 'a41' → 'a41': search ignores case, dashes and spaces."""
    return "".join(ch for ch in code.casefold() if ch.isalnum())


class AddressPicker(QWidget):
    """Defined locations: pick the warehouse, tick its shelves. The ticked ones of both warehouses are kept."""

    def __init__(self, ctx, init: list[str], parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        with ctx.scope() as s:
            self.shelves = {w: [l["full"] for l in stock.list_locations(s, w, kinds={"NORMAL"})] for w, _ in WH}
        self.chosen = {a.upper() for a in init}
        self.wh = Segmented(WH, "ANA")
        self.wh.changed.connect(lambda *_: self._fill())
        top = QHBoxLayout()
        top.addWidget(self.wh)
        self.q = search_edit("Raf ara (ör. A4, Z1-2)")       # filters the shelves as you type; Enter ticks a single hit
        self.q.textChanged.connect(lambda *_: self._fill())
        self.q.returnPressed.connect(self._tick_single)
        top.addWidget(self.q, 1)
        lay.addLayout(top)
        self.list = QListWidget()
        self.list.setFixedHeight(128)                             # ~4 rows of shelves, scrolls beyond
        self.list.setFlow(QListWidget.Flow.LeftToRight)          # shelves side by side, wrapping (compact)
        self.list.setWrapping(True)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setGridSize(self.list.fontMetrics().boundingRect("A10-10").size().grownBy(QMargins(26, 7, 26, 7)))
        self.list.itemChanged.connect(self._ticked)
        lay.addWidget(self.list)
        self.info = label("", muted=True, wrap=True)
        lay.addWidget(self.info)
        self._fill()

    def _fill(self):
        self.list.blockSignals(True)
        self.list.clear()
        q = _norm(self.q.text())
        shelves = [a for a in self.shelves.get(self.wh.current, []) if not q or q in _norm(a.split(":", 1)[1])]
        for a in shelves:
            it = QListWidgetItem(a.split(":", 1)[1])
            it.setData(Qt.ItemDataRole.UserRole, a)
            it.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            it.setCheckState(Qt.CheckState.Checked if a in self.chosen else Qt.CheckState.Unchecked)
            self.list.addItem(it)
        if not shelves:
            it = QListWidgetItem("Aramaya uyan raf yok" if q else "Bu depoda raf yok — Adresler sayfasında oluşturun")
            it.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list.addItem(it)
        self.list.blockSignals(False)
        self._show()

    def _tick_single(self):
        hits = [self.list.item(i) for i in range(self.list.count()) if self.list.item(i).data(Qt.ItemDataRole.UserRole)]
        if len(hits) == 1:
            it = hits[0]
            it.setCheckState(Qt.CheckState.Unchecked if it.checkState() == Qt.CheckState.Checked
                             else Qt.CheckState.Checked)

    def _ticked(self, it: QListWidgetItem):
        a = it.data(Qt.ItemDataRole.UserRole)
        if a:
            (self.chosen.add if it.checkState() == Qt.CheckState.Checked else self.chosen.discard)(a)
        self._show()

    def _show(self):
        self.info.setText("Seçili: " + (", ".join(self.value()) or "yok — ilk adresleme tanımı oluşturur"))

    def value(self) -> list[str]:
        order = [a for w, _ in WH for a in self.shelves.get(w, [])]
        return [a for a in order if a in self.chosen] + sorted(self.chosen - set(order))

    def setEnabled(self, on: bool):          # noqa: N802 (Qt name)
        self.list.setEnabled(on)


class AltPicker(QWidget):
    """Equivalent parts: pick a product from the list and add it; remove the selected one. Two-way on save."""

    def __init__(self, ctx, product_id: int | None, init: list[str], parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        with ctx.scope() as s:
            prods = [p for p in catalog.list_products(s) if p["id"] != product_id and p["sku"]]
        self.names = {p["sku"]: catalog.product_line(p)
                      for p in prods}
        row = QHBoxLayout()
        self.box = QComboBox()
        self.box.setMaxVisibleItems(20)
        self.box.setMinimumHeight(36)
        self.box.setPlaceholderText("Muadil ürünü listeden seçin")
        self.box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.box.setMinimumContentsLength(12)          # long product names must not widen the form
        for sku, text in self.names.items():
            self.box.addItem(text, sku)
        self.box.setCurrentIndex(-1)
        row.addWidget(self.box, 1)
        self.add_b = button("Ekle", "plus")
        self.add_b.clicked.connect(self._add)
        row.addWidget(self.add_b)
        lay.addLayout(row)
        self.list = QListWidget()
        self.list.setFixedHeight(72)
        lay.addWidget(self.list)
        foot = QHBoxLayout()
        foot.addWidget(label("İki yönlü bağlanır: bu ürün de onun muadili olur.", muted=True, wrap=True), 1)
        self.rm_b = button("Seçiliyi kaldır", "trash", variant="ghost")
        self.rm_b.clicked.connect(lambda: [self.list.takeItem(self.list.row(i)) for i in self.list.selectedItems()])
        foot.addWidget(self.rm_b)
        lay.addLayout(foot)
        for sku in init:
            self._put(sku)

    def _put(self, sku: str):
        if sku and sku not in self.value():
            it = QListWidgetItem(self.names.get(sku, sku))
            it.setData(Qt.ItemDataRole.UserRole, sku)
            self.list.addItem(it)

    def _add(self):
        self._put(self.box.currentData())
        self.box.setCurrentIndex(-1)

    def value(self) -> list[str]:
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())]

    def setEnabled(self, on: bool):          # noqa: N802 (Qt name)
        for w in (self.box, self.add_b, self.rm_b):
            w.setEnabled(on)


class PhotoSlot(QWidget):
    """One photo: preview, choose, remove. `new`: False = unchanged, None = remove, path = new file."""

    def __init__(self, title: str, path, parent=None, size=(150, 112), what: str = "Ürün fotoğrafı"):
        super().__init__(parent)
        self.new: str | None | bool = False
        self.size_, self.what, self.path = size, what, None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.addWidget(label(title, muted=True))
        self.pic = QLabel()
        self.pic.setFixedSize(*size)
        self.pic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pic.setToolTip("Büyütmek için tıklayın")
        self.pic.mousePressEvent = lambda _e: self._zoom()
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pic.setStyleSheet(f"border:1px dashed {T.c['border2']}; border-radius:8px; color:{T.c['faint']};")
        lay.addWidget(self.pic)
        row = QHBoxLayout()
        self.pick = button("Seç…", "upload")
        self.pick.clicked.connect(self._choose)
        self.rm = button("Kaldır", "trash", variant="ghost")
        self.rm.clicked.connect(lambda: (setattr(self, "new", None), self.show_path(None)))
        row.addWidget(self.pick)
        row.addWidget(self.rm)
        row.addStretch(1)
        lay.addLayout(row)
        self.show_path(path)

    def show_path(self, path):
        from PyQt6.QtGui import QPixmap
        pm = QPixmap(str(path)) if path else QPixmap()
        self.path = str(path) if path and not pm.isNull() else None
        if pm.isNull():
            self.pic.setPixmap(QPixmap())
            self.pic.setText("fotoğraf yok")
        else:
            self.pic.setPixmap(pm.scaled(self.size_[0] - 4, self.size_[1] - 4, Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation))

    def _zoom(self):
        if self.path:
            show_image(self, self.path, self.what)

    def _choose(self):
        path, _ = QFileDialog.getOpenFileName(self, self.what, "", "Resim (*.jpg *.jpeg *.png *.bmp *.webp)")
        if path:
            self.new = path
            self.show_path(path)

    def setEnabled(self, on: bool):          # noqa: N802 (Qt name)
        self.pick.setEnabled(on)
        self.rm.setEnabled(on)


def show_image(parent, path: str, title: str):
    """Full-size view of a photo (click or Esc closes)."""
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtWidgets import QDialog, QScrollArea
    pm = QPixmap(str(path))
    if pm.isNull():
        return
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    lay = QVBoxLayout(dlg)
    lay.setContentsMargins(0, 0, 0, 0)
    scr = parent.screen().availableGeometry()
    pm = pm.scaled(min(pm.width(), scr.width() - 80), min(pm.height(), scr.height() - 100),
                   Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    lab = QLabel()
    lab.setPixmap(pm)
    lab.setCursor(Qt.CursorShape.PointingHandCursor)
    lab.mousePressEvent = lambda _e: dlg.accept()
    area = QScrollArea()
    area.setWidget(lab)
    area.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lay.addWidget(area)
    dlg.resize(pm.width() + 24, pm.height() + 24)
    dlg.exec()


def choose_product(ctx, parent, title: str = "Benzer ürünü seçin", ok_text: str = "Bilgilerini kullan") -> int | None:
    """A searchable product list (read only); the chosen product's id or None."""
    from PyQt6.QtWidgets import QDialog

    from ..services import catalog
    from .base import make_table, selected_key, set_rows
    from .widgets import search_edit
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.resize(820, 560)
    lay = QVBoxLayout(dlg)
    lay.setContentsMargins(22, 20, 22, 18)
    lay.setSpacing(12)
    search = search_edit("Stok kodu, marka, model, ürün adı ara…")
    table = make_table(["Stok kodu", "Marka", "Model", "Ürün", "Kategori"], stretch=3, keep=[0])
    ok = button(ok_text, "check", variant="primary")
    lay.addWidget(search)
    lay.addWidget(table, 1)
    lay.addWidget(ok, 0, Qt.AlignmentFlag.AlignRight)

    def fill():
        with ctx.scope() as s:
            rows = catalog.list_products(s, search.text().strip())
        set_rows(table, [[r["sku"], r["brand"], r["model"], r["name"], r["category"]] for r in rows], [r["id"] for r in rows])
        sync()

    def sync():
        ok.setEnabled(selected_key(table) is not None)
    search.changed.connect(fill)
    table.itemSelectionChanged.connect(sync)
    table.doubleClicked.connect(lambda *_: dlg.accept())
    ok.clicked.connect(dlg.accept)
    fill()
    return selected_key(table) if dlg.exec() == QDialog.DialogCode.Accepted else None
