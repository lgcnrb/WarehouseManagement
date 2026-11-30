# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Pick-only list field (brand, supplier, technical value) + "New" for the catalog permission, with a look-alike check.
Nothing can be typed into the field itself, so two people cannot write the same name two ways."""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QInputDialog, QMessageBox, QWidget

from ..services import picklists
from .widgets import button

NONE = "— seçin —"


class PickCombo(QWidget):
    changed = pyqtSignal(str)

    def __init__(self, ctx, kind: str, optional: bool = True, parent=None, none_text: str = NONE):
        super().__init__(parent)
        self.none_text = none_text
        self.ctx, self.kind, self.optional = ctx, kind, optional
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.box = QComboBox()
        self.box.setMaxVisibleItems(20)
        self.box.setMinimumHeight(36)
        self.box.currentIndexChanged.connect(lambda *_: self.changed.emit(self.value()))
        lay.addWidget(self.box, 1)
        self.new = button("", "plus", tip="Listeye yeni ekle (benzer ad kontrol edilir)")
        self.new.setFixedWidth(40)
        self.new.clicked.connect(self.add_new)
        self.new.setVisible(ctx.can("catalog"))
        lay.addWidget(self.new)
        self.reload()

    def set_kind(self, kind: str):
        self.kind = kind
        self.reload()

    def reload(self, keep: str | None = None):
        cur = self.value() if keep is None else keep
        with self.ctx.scope() as s:
            names = picklists.values(s, self.kind)
        self.box.blockSignals(True)
        self.box.clear()
        self.box.addItem(self.none_text, "")
        for n in names:
            self.box.addItem(n, n)
        self.box.blockSignals(False)
        self.set_value(cur)

    def value(self) -> str:
        return self.box.currentData() or ""

    def set_value(self, v: str):
        """Selects the value; one that is no longer offered (inactive) stays visible for this product."""
        v = v or ""
        i = self.box.findData(v)
        if i < 0 and v:
            self.box.addItem(v, v)
            i = self.box.count() - 1
        self.box.setCurrentIndex(max(0, i))

    def setEnabled(self, on: bool):          # noqa: N802 (Qt name)
        self.box.setEnabled(on)
        self.new.setEnabled(on)

    def add_new(self):
        label = picklists.KIND_LABELS.get(self.kind) or self.kind.split(":", 1)[-1]
        text, ok = QInputDialog.getText(self, "Listeye ekle", f"Yeni {label.lower()}:")
        if not ok or not text.strip():
            return
        try:
            with self.ctx.scope() as s:
                name = picklists.add(s, self.kind, text, self.ctx.username)
        except picklists.SimilarExists as e:
            if QMessageBox.question(self, "Benzer kayıt var",
                                    f"Listede benzer kayıt var: {', '.join(e.similar)}\n\nAynı şeyse Hayır deyip listeden "
                                    f"onu seçin. '{text.strip()}' gerçekten farklı mı, yine de eklensin mi?") \
                    != QMessageBox.StandardButton.Yes:
                return self.set_value(e.similar[0])
            with self.ctx.scope() as s:
                name = picklists.add(s, self.kind, text, self.ctx.username, confirm_similar=True)
        except picklists.PickListError as e:
            hit = None
            with self.ctx.scope() as s:
                hit = picklists.find(s, self.kind, text)
            if hit:                               # the same name already exists: just select it
                self.reload(hit)
            return self.ctx.warn(str(e))
        self.reload(name)

    # line-edit style names, so form code can treat it like the other fields
    def text(self) -> str:
        return self.value()

    def setText(self, v: str):               # noqa: N802 (Qt name)
        self.set_value(v)
