# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Shared notes and tasks next to the team's general conversation."""
from datetime import datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QPlainTextEdit, QScrollArea, QTabBar, QVBoxLayout, QWidget

from ..errors import DomainError
from ..i18n import t
from ..services import user_messages
from .widgets import button, label


class TeamBoard(QFrame):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.view = "tasks"
        self.before = 0
        self.data = None
        self.drafts = {}
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(9, 8, 9, 8)
        layout.setSpacing(5)
        layout.addWidget(label("Ekip panosu", h2=True))
        self.tabs = QTabBar()
        self.tabs.setExpanding(True)
        for caption, key in (("Görevler", "tasks"), ("Notlar", "notes"), ("Bitenler", "completed")):
            self.tabs.setTabData(self.tabs.addTab(t(caption)), key)
        layout.addWidget(self.tabs)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(self.scroll, 1)
        pages = QHBoxLayout()
        self.latest = button("En yeni", "chevrons-left", variant="ghost")
        self.latest.clicked.connect(lambda: self.load(0))
        self.older = button("Daha eski", "chevrons-right", variant="ghost")
        self.older.clicked.connect(lambda: self.load(self.data["next"]))
        pages.addWidget(self.latest)
        pages.addWidget(self.older)
        layout.addLayout(pages)
        self.input = QPlainTextEdit()
        self.input.setFixedHeight(47)
        self.input.textChanged.connect(self.update_input)
        self.status = label("", muted=True, wrap=True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.hide()
        layout.addWidget(self.status)
        self.add = button("Ekle", "plus", variant="primary")
        self.add.clicked.connect(self.add_entry)
        compose = QHBoxLayout()
        compose.setSpacing(5)
        compose.addWidget(self.input, 1)
        compose.addWidget(self.add)
        layout.addLayout(compose)
        self.tabs.currentChanged.connect(self.switch_view)
        self.update_input()

    def switch_view(self, index):
        self.drafts[self.view] = self.input.toPlainText()
        self.view = self.tabs.tabData(index)
        self.input.setPlainText(self.drafts.get(self.view, ""))
        self.update_input()
        self.data = None
        self.load(0)

    def update_input(self):
        text = t("Ekip için bir not yazın…" if self.view == "notes" else "Yapılacak işi yazın…")
        self.input.setPlaceholderText(text)
        self.input.setAccessibleName(text)
        editable = self.view != "completed"
        self.input.setVisible(editable)
        self.add.setVisible(editable)
        self.add.setEnabled(editable and 1 <= len(self.input.toPlainText().strip()) <= user_messages.MAX_ENTRY)

    def load(self, before=None):
        cursor = self.before if before is None else before
        try:
            with self.ctx.scope() as s:
                data = user_messages.board(s, self.ctx.username, self.view, cursor)
        except DomainError as error:
            self.show_error(error)
            return
        if self.data == data and self.before == cursor:
            return
        self.before, self.data = cursor, data
        self.status.hide()
        self.latest.setVisible(bool(cursor))
        self.older.setVisible(bool(data["next"]))
        content = QWidget()
        entries = QVBoxLayout(content)
        entries.setContentsMargins(2, 2, 2, 2)
        entries.setSpacing(4)
        if not data["items"]:
            entries.addWidget(label({"tasks": "Açık görev yok.", "notes": "Henüz ekip notu yok.",
                                     "completed": "Tamamlanan görev yok."}[self.view], muted=True, wrap=True))
        for entry in data["items"]:
            entries.addWidget(self.entry_card(entry))
        entries.addStretch()
        self.scroll.setWidget(content)

    def entry_card(self, entry):
        card = QFrame()
        card.setObjectName("chatBubble")
        box = QVBoxLayout(card)
        box.setContentsMargins(8, 5, 8, 5)
        box.setSpacing(1)
        body = label("", wrap=True)
        body.setTextFormat(Qt.TextFormat.PlainText)
        body.setText(entry["body"])
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(body)
        stamp = datetime.fromisoformat(entry["at"]).strftime("%d.%m %H:%M")
        caption = label("", muted=True, wrap=True)
        caption.setTextFormat(Qt.TextFormat.PlainText)
        caption.setText(f"{entry['author']} · {stamp}")
        footer = QHBoxLayout()
        footer.setSpacing(3)
        footer.addWidget(caption, 1)
        box.addLayout(footer)
        if self.view != "notes":
            done = self.view == "completed"
            if done:
                completed = label("", muted=True, wrap=True)
                completed.setTextFormat(Qt.TextFormat.PlainText)
                completed.setText(f"{t('Tamamlayan')} · {entry['completed_by']}")
                box.addWidget(completed)
            action = button("Yeniden aç" if done else "Tamamla", "undo" if done else "check", variant="ghost")
            action.clicked.connect(lambda: self.set_done(entry["id"], not done))
            footer.addWidget(action)
        return card

    def show_error(self, error):
        self.status.setText(t(str(error)))
        self.status.show()

    def add_entry(self):
        if not self.add.isEnabled():
            return
        try:
            with self.ctx.scope() as s:
                user_messages.add_board_entry(s, self.ctx.username, "note" if self.view == "notes" else "task",
                                              self.input.toPlainText())
        except DomainError as error:
            self.show_error(error)
            return
        self.input.clear()
        self.load(0)

    def set_done(self, entry_id, done):
        try:
            with self.ctx.scope() as s:
                user_messages.set_task_done(s, self.ctx.username, entry_id, done)
        except DomainError as error:
            self.show_error(error)
            return
        self.load()
