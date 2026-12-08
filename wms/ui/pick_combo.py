# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Pick-only list field (brand, supplier, technical value) + "New" for the catalog permission, with a look-alike check.
Typing searches the list; only selected list values can be saved."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QCompleter, QHBoxLayout, QInputDialog, QVBoxLayout, QWidget

from ..services import picklists
from .widgets import button, label
from ..i18n import t

NONE = "— seçin —"


class PickCombo(QWidget):
    changed = pyqtSignal(str)

    def __init__(self, ctx, kind: str, optional: bool = True, parent=None, none_text: str = NONE, *, strict: bool = False):
        super().__init__(parent)
        self.none_text = none_text
        self.strict = strict
        self.ctx, self.kind, self.optional = ctx, kind, optional
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        lay = QHBoxLayout()
        layout.addLayout(lay)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.box = QComboBox()
        self.box.setMaxVisibleItems(20)
        self.box.setEditable(True)
        self.box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.box.completer().setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.box.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.box.lineEdit().editingFinished.connect(self._finish_search)
        self.box.setMinimumHeight(36)
        self.box.currentIndexChanged.connect(lambda *_: self.changed.emit(self.value()))
        lay.addWidget(self.box, 1)
        self.new = button("", "plus", tip="Listeye yeni ekle (benzer ad kontrol edilir)")
        self.new.setFixedWidth(40)
        self.new.clicked.connect(self.add_new)
        self.new.setVisible(ctx.can("catalog"))
        lay.addWidget(self.new)
        self.feedback = label("", wrap=True)
        self.feedback.setProperty("error", True)
        self.feedback.hide()
        if strict:
            layout.addWidget(self.feedback)
            self.box.lineEdit().textEdited.connect(lambda: self.feedback.hide())
            self.box.activated.connect(lambda: self.feedback.hide())
        self.reload()

    def _finish_search(self):
        text = self.box.currentText().strip()
        if text == self.box.itemText(self.box.currentIndex()):
            self.feedback.hide()
            return
        key = picklists.key(text)
        matches = [i for i in range(1, self.box.count()) if key and picklists.key(self.box.itemText(i)) == key]
        if len(matches) == 1:
            self.box.setCurrentIndex(matches[0])
        elif self.strict:
            self.feedback.setText(t("Listeden bir değer seçin. Boş bırakmak için ilk seçeneği kullanın."))
            self.feedback.show()
            return
        self.feedback.hide()
        self.box.setEditText(self.box.itemText(self.box.currentIndex()))

    def checked_value(self) -> str:
        self._finish_search()
        if self.strict and self.box.currentText().strip() != self.box.itemText(self.box.currentIndex()):
            self.box.setFocus()
            raise ValueError("Listeden bir değer seçin. Boş bırakmak için ilk seçeneği kullanın.")
        return self.value()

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
        self.box.setEditText(self.box.itemText(self.box.currentIndex()))
        self.feedback.hide()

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
            can_add = self.kind != picklists.BRAND or self.ctx.user["role"] == "ADMIN"
            add_distinct = t("Farklı bir kayıt oluştur")
            choices = [*e.similar, *([add_distinct] if can_add else [])]
            choice, selected = QInputDialog.getItem(self, t("Benzer kayıt var"),
                                                     t("Mevcut değeri seçin veya işlemi iptal edin."),
                                                     choices, 0, False)
            if not selected:
                return
            if choice != add_distinct:
                self.reload(choice)
                return
            try:
                with self.ctx.scope() as s:
                    name = picklists.add(s, self.kind, text, self.ctx.username, confirm_similar=True)
            except picklists.PickListError as error:
                return self.ctx.warn(str(error))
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
