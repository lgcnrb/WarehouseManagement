# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Desktop contact list and team conversations."""
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QSignalBlocker, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QListWidget, QListWidgetItem, QMessageBox,
                             QPlainTextEdit, QScrollArea, QVBoxLayout, QWidget)

from ..errors import DomainError
from ..i18n import t
from ..services import chat_attachments, user_messages
from .base import Page
from .chat_notify import sound_checkbox
from .team_board import TeamBoard
from .theme import T, qcolor
from .widgets import button, label, search_edit


class TeamMessagesPanel(QWidget):
    messages_changed = pyqtSignal()
    counts_changed = pyqtSignal(dict)

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.channel = "general"
        self.contacts = []
        self.rows = []
        self.next_id = 0
        self.reply_to = None
        self.drafts = {}
        self.counts = {"general": 0, "private": 0, "notes": 0}
        self.attachment = None
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(7)

        directory = QFrame()
        self.directory = directory
        directory.setObjectName("card")
        directory.setMinimumWidth(185)
        directory.setMaximumWidth(260)
        side = QVBoxLayout(directory)
        side.setContentsMargins(9, 8, 9, 8)
        side.setSpacing(5)
        self.general = button("Genel sohbet", "chat", variant="ghost")
        self.notes = button("Notlar ve uyarılar", "bell", variant="ghost")
        for widget, channel in ((self.general, "general"), (self.notes, "notes")):
            widget.setProperty("seg", True)
            widget.setProperty("chatChannel", True)
            widget.setCheckable(True)
            widget.clicked.connect(lambda _, channel=channel: self.open_channel(channel))
            side.addWidget(widget)
        side.addWidget(label("Kişiler", h2=True))
        self.people_search = search_edit("Kişi ara…")
        self.people_search.changed.connect(lambda *_: self.draw_contacts())
        side.addWidget(self.people_search)
        self.people = QListWidget()
        self.people.setObjectName("chatPeople")
        self.people.setIconSize(QSize(30, 30))
        self.people.setAccessibleName(t("Kişiler"))
        self.people.currentItemChanged.connect(self.select_contact)
        T.changed.connect(self.draw_contacts)
        side.addWidget(self.people, 1)
        self.no_people = label(t("Eşleşen kişi yok."), muted=True, wrap=True)
        side.addWidget(self.no_people)
        root.addWidget(directory)

        pane = QFrame()
        pane.setObjectName("card")
        column = QVBoxLayout(pane)
        column.setContentsMargins(9, 8, 9, 8)
        column.setSpacing(5)
        self.heading = label("", h2=True)
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        self.scope = label("", muted=True, wrap=True)
        title_row = QHBoxLayout()
        title_row.addWidget(self.heading, 1)
        self.board_toggle = button("Ekip panosu", "list", variant="ghost")
        self.board_toggle.setCheckable(True)
        self.board_toggle.setChecked(True)
        self.board_toggle.toggled.connect(self.toggle_board)
        title_row.addWidget(self.board_toggle)
        column.addLayout(title_row)
        column.addWidget(self.scope)
        self.history = QScrollArea()
        self.history.setWidgetResizable(True)
        self.history.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_restore = QTimer(self.history)
        self.scroll_restore.setSingleShot(True)
        self.scroll_restore.timeout.connect(self.restore_scroll)
        column.addWidget(self.history, 1)
        self.status = label("", muted=True, wrap=True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        column.addWidget(self.status)

        self.compose = QWidget()
        composer = QVBoxLayout(self.compose)
        composer.setContentsMargins(0, 0, 0, 0)
        reply_bar = QHBoxLayout()
        self.reply_label = label("", muted=True, wrap=True)
        self.reply_label.setTextFormat(Qt.TextFormat.PlainText)
        self.cancel_reply = button("Yanıtı iptal et", "x", variant="ghost")
        self.cancel_reply.clicked.connect(self.clear_reply)
        reply_bar.addWidget(self.reply_label, 1)
        reply_bar.addWidget(self.cancel_reply)
        composer.addLayout(reply_bar)
        self.clear_reply()
        self.body = QPlainTextEdit()
        self.body.setFixedHeight(57)
        self.body.setPlaceholderText(t("Mesajınızı yazın…"))
        self.body.setAccessibleName(t("Mesaj"))
        self.body.textChanged.connect(self.update_draft)
        composer.addWidget(self.body)
        self.kind = QComboBox()
        self.kind.setAccessibleName(t("Tür"))
        for caption, key in (("Mesaj", "chat"), ("Not", "note"), ("Uyarı", "warning")):
            self.kind.addItem(t(caption), key)
        controls = QHBoxLayout()
        self.add_attachment = button("Dosya ekle", "paperclip", variant="ghost")
        self.add_attachment.clicked.connect(self.pick_attachment)
        controls.addWidget(self.add_attachment)
        controls.addWidget(self.kind)
        controls.addStretch()
        self.count = label("", muted=True)
        controls.addWidget(self.count)
        self.send_btn = button("Gönder", "upload", variant="primary")
        self.send_btn.clicked.connect(self.send)
        controls.addWidget(self.send_btn)
        attachment_row = QHBoxLayout()
        self.attachment_name = label("", wrap=True)
        self.attachment_name.setTextFormat(Qt.TextFormat.PlainText)
        self.remove_attachment = button("Eki kaldır", "x", variant="ghost")
        self.remove_attachment.clicked.connect(lambda: self.set_attachment(None))
        attachment_row.addWidget(self.attachment_name, 1)
        attachment_row.addWidget(self.remove_attachment)
        composer.addLayout(attachment_row)
        composer.addLayout(controls)
        self.set_attachment(None)
        QShortcut(QKeySequence("Ctrl+Return"), self.body, activated=self.send)
        column.addWidget(self.compose)
        root.addWidget(pane, 1)
        self.board = TeamBoard(ctx, self)
        self.board.setMinimumWidth(235)
        self.board.setMaximumWidth(300)
        root.addWidget(self.board)

        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self.refresh_visible)
        self.timer.start()
        self.open_channel("general")

    def refresh_visible(self):
        if self.isVisible():
            self.load()

    def select_contact(self, item, _previous):
        if item is not None:
            self.open_channel(item.data(Qt.ItemDataRole.UserRole))

    def open_channel(self, channel):
        self.drafts[self.channel] = (self.body.toPlainText(), self.kind.currentData(), self.attachment)
        self.channel = channel
        body, kind, attachment = self.drafts.get(channel, ("", "chat", None))
        self.body.setPlainText(body)
        self.kind.setCurrentIndex(self.kind.findData(kind))
        self.set_attachment(attachment)
        self.clear_reply()
        self.status.clear()
        self.rows = []
        self.general.setChecked(channel == "general")
        self.notes.setChecked(channel == "notes")
        self.board_toggle.setVisible(channel == "general")
        self.toggle_board(self.board_toggle.isChecked())
        self.compose.setVisible(channel not in ("notes", "inbox"))
        self.kind.setVisible(isinstance(channel, int))
        self.update_draft()
        self.draw_contacts()
        self.load(reset=True)

    def toggle_board(self, opened):
        visible = opened and self.channel == "general"
        self.board.setVisible(visible)
        self.fit_directory()
        if visible:
            self.board.load()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self.fit_directory()

    def fit_directory(self):
        self.directory.setMaximumWidth(195 if not self.board.isHidden() and self.width() < 900 else 260)

    def draw_contacts(self):
        for widget, key, title in ((self.general, "general", "Genel sohbet"), (self.notes, "notes", "Notlar ve uyarılar")):
            count = self.counts[key]
            widget.setText(f"{t(title)} ({count})" if count else t(title))
        query = user_messages.message_search_key(self.people_search.text()).split()
        with QSignalBlocker(self.people):
            self.people.clear()
            for user in self.contacts:
                haystack = user_messages.message_search_key(f"{user['name']} {user['username']}")
                if not all(word in haystack for word in query):
                    continue
                badge = f"   ({user['unread']})" if user["unread"] else ""
                item = QListWidgetItem(self.avatar(user["name"]), f"{user['name']}{badge}")
                item.setSizeHint(QSize(0, 44))
                item.setToolTip(user["username"])
                item.setData(Qt.ItemDataRole.UserRole, user["id"])
                self.people.addItem(item)
                if user["id"] == self.channel:
                    self.people.setCurrentItem(item)
        self.no_people.setVisible(self.people.count() == 0)
        person = next((user["name"] for user in self.contacts if user["id"] == self.channel), "")
        self.heading.setText(t({"general": "Genel sohbet", "notes": "Notlar ve uyarılar", "inbox": "Gelen"}
                               .get(self.channel, "")) or person or t("Özel konuşma"))
        self.scope.setText(t({"general": "Bu sohbeti tüm ekip üyeleri görebilir.",
                              "notes": "Size gönderilen notlar ve uyarılar burada görünür."}
                             .get(self.channel, "Özel konuşma")))

    def avatar(self, name):
        pixmap = QPixmap(60, 60)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(qcolor(T.c["primary_soft"]))
        painter.drawEllipse(0, 0, 30, 30)
        painter.setPen(qcolor(T.c["text"]))
        font = self.people.font()
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(0, 0, 30, 30, int(Qt.AlignmentFlag.AlignCenter),
                         "".join(part[0].upper() for part in name.split()[:2]))
        painter.end()
        return QIcon(pixmap)

    def load(self, before=0, *, reset=False):
        if self.board.isVisible():
            self.board.load()
        private = isinstance(self.channel, int)
        try:
            with self.ctx.scope() as s:
                data = user_messages.mailbox(s, self.ctx.username, "conversation" if private else self.channel,
                                             before, partner=self.channel if private else None)
                unread = [row["id"] for row in data["items"] if private and not row["mine"] and not row["read"]]
                # Read only the messages fetched in this conversation, never a message arriving after the fetch.
                if unread and self.isVisible() and self.window().isActiveWindow():
                    user_messages.mark_conversation_read(s, self.ctx.username, self.channel, max(unread))
                    data = user_messages.mailbox(s, self.ctx.username, "conversation", before, partner=self.channel)
                else:
                    unread = []
                if (self.channel == "general" and not before and data["items"] and data["counts"]["general"]
                        and self.isVisible() and self.window().isActiveWindow()):
                    user_messages.mark_general_read(s, self.ctx.username, data["items"][0]["id"])
                    data["counts"] = user_messages.notification_counts(s, self.ctx.username)
                    unread = [data["items"][0]["id"]]
        except DomainError as error:
            self.status.setText(t(str(error)))
            return
        if self.contacts != data["recipients"] or self.counts != data["counts"]:
            self.contacts = data["recipients"]
            self.counts = data["counts"]
            self.draw_contacts()
            self.counts_changed.emit(self.counts)
        if unread:
            self.messages_changed.emit()
        rows, next_id = data["items"], data["next"]
        if before:
            rows = self.rows + data["items"]
        elif len(self.rows) > user_messages.PAGE_SIZE:
            old_tail = [row for row in self.rows if row["id"] < data["items"][-1]["id"]] if data["items"] else []
            if old_tail:
                rows += old_tail
                next_id = self.next_id
        if not reset and self.rows == rows and self.next_id == next_id:
            return
        self.rows, self.next_id = rows, next_id
        self.draw_history(older=bool(before), reset=reset)

    def draw_history(self, *, older=False, reset=False):
        scrollbar = self.history.verticalScrollBar()
        value, maximum = scrollbar.value(), scrollbar.maximum()
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)
        if self.next_id:
            more = button("Önceki mesajlar", "list")
            more.clicked.connect(lambda: self.load(self.next_id))
            layout.addWidget(more, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch()
        if not self.rows:
            layout.addWidget(label("Henüz mesaj yok.", muted=True), alignment=Qt.AlignmentFlag.AlignHCenter)
            layout.addStretch()
        day = None
        for message in reversed(self.rows):
            when = datetime.fromisoformat(message["at"])
            if day != when.date():
                day = when.date()
                layout.addWidget(label(when.strftime("%d.%m.%Y"), muted=True), alignment=Qt.AlignmentFlag.AlignHCenter)
            layout.addLayout(self.bubble(message))
        self.history.setWidget(content)
        self.scroll_position = value, maximum, older, reset
        self.scroll_restore.start(0)

    def restore_scroll(self):
        value, maximum, older, reset = self.scroll_position
        scrollbar = self.history.verticalScrollBar()
        end = scrollbar.maximum()
        if older:
            value += end - maximum
        elif reset or maximum - value < 24:
            value = end
        scrollbar.setValue(value)

    def bubble(self, message):
        mine = message["mine"]
        row = QHBoxLayout()
        if mine:
            row.addStretch(1)
        bubble = QFrame()
        bubble.setObjectName("chatBubble")
        bubble.setProperty("own", mine)
        body = QVBoxLayout(bubble)
        body.setContentsMargins(12, 8, 12, 8)
        time = datetime.fromisoformat(message["at"]).strftime("%H:%M")
        kind = {"note": "Not", "warning": "Uyarı"}.get(message.get("kind"))
        title = " · ".join([t("Sen") if mine else message["name"], *([t(kind)] if kind else []), time])
        for text, muted in ((title, True), (message.get("quote"), True), (message["body"], False)):
            if text:
                line = label("", muted=muted, wrap=True)
                line.setTextFormat(Qt.TextFormat.PlainText)
                line.setText(text)
                line.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                body.addWidget(line)
        if message.get("attachment"):
            file = message["attachment"]
            name = label("", muted=True, wrap=True)
            name.setTextFormat(Qt.TextFormat.PlainText)
            name.setText(file["name"])
            body.addWidget(name)
            files = QHBoxLayout()
            if file["image"]:
                view = button("Fotoğrafı gör", "search", variant="ghost")
                view.clicked.connect(lambda: self.open_attachment(file, preview=True))
                files.addWidget(view)
            save = button("Eki kaydet", "download", variant="ghost")
            save.clicked.connect(lambda: self.open_attachment(file))
            files.addWidget(save)
            files.addStretch()
            body.addLayout(files)
        if message.get("reply_from") or (self.channel in ("notes", "inbox") and not message["read"]):
            actions = QHBoxLayout()
            if message.get("reply_from"):
                reply = button("Yanıtla", "undo", variant="ghost")
                reply.clicked.connect(lambda: self.begin_reply(message))
                actions.addWidget(reply)
            if self.channel in ("notes", "inbox") and not message["read"]:
                read = button("Okundu işaretle", "check", variant="ghost")
                read.clicked.connect(lambda: self.mark_read(message["id"]))
                actions.addWidget(read)
            actions.addStretch()
            body.addLayout(actions)
        row.addWidget(bubble, 3)
        if not mine:
            row.addStretch(1)
        return row

    def clear_reply(self):
        self.reply_to = None
        self.reply_label.hide()
        self.cancel_reply.hide()

    def begin_reply(self, message):
        if self.channel != message["reply_from"]:
            self.open_channel(message["reply_from"])
        self.reply_to = message["id"]
        text = message["body"] or (message.get("attachment") or {}).get("name", "")
        self.reply_label.setText(f"{t('Yanıtlanan mesaj')} · {text[:100]}")
        self.reply_label.show()
        self.cancel_reply.show()
        self.body.setFocus()

    def update_draft(self):
        size = len(self.body.toPlainText().strip())
        self.count.setText(f"{size} / {user_messages.MAX_BODY}")
        self.send_btn.setEnabled(self.channel not in ("notes", "inbox") and (size > 0 or self.attachment is not None)
                                 and size <= user_messages.MAX_BODY)

    def set_attachment(self, attachment):
        self.attachment = attachment
        self.attachment_name.setText(attachment.name if attachment is not None else "")
        self.attachment_name.setVisible(attachment is not None)
        self.remove_attachment.setVisible(attachment is not None)
        self.update_draft()

    def pick_attachment(self):
        path, _ = QFileDialog.getOpenFileName(self, t("Dosya ekle"))
        if not path:
            return
        try:
            with Path(path).open("rb") as stream:
                attachment = chat_attachments.pack(Path(path).name, stream.read(chat_attachments.MAX_BYTES + 1))
        except (DomainError, OSError) as error:
            self.status.setText(t(str(error)))
            return
        self.set_attachment(attachment)

    def open_attachment(self, file, *, preview=False):
        with self.ctx.scope() as s:
            attachment = user_messages.attachment(s, self.ctx.username, file["id"])
        if attachment is None:
            self.status.setText(t("Dosya bulunamadı."))
            return
        name, _media, data = attachment
        if preview:
            picture = QPixmap()
            if picture.loadFromData(data):
                popup = QMessageBox(self)
                popup.setWindowTitle(t("Fotoğrafı gör"))
                popup.setIconPixmap(picture.scaled(650, 500, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                popup.exec()
                return
        path, _ = QFileDialog.getSaveFileName(self, t("Eki kaydet"), name)
        if path:
            self.ctx.save_file(lambda: Path(path).write_bytes(data), "Dosya kaydedildi")

    def open_unread(self):
        target = next((person["id"] for person in self.contacts if person["unread"]), None)
        if target is not None:
            self.open_channel(target)

    def mark_read(self, message_id):
        try:
            with self.ctx.scope() as s:
                user_messages.mark_read(s, self.ctx.username, message_id)
        except DomainError as error:
            self.status.setText(t(str(error)))
            return
        self.load()
        self.messages_changed.emit()

    def send(self):
        if not self.send_btn.isEnabled():
            return
        text = self.body.toPlainText()
        try:
            with self.ctx.scope() as s:
                if self.channel == "general":
                    user_messages.send_general(s, self.ctx.username, text, attachment=self.attachment)
                else:
                    user_messages.send(s, self.ctx.username, self.channel, self.kind.currentData(), text,
                                       reply_to=self.reply_to, attachment=self.attachment)
        except DomainError as error:
            self.status.setText(t(str(error)))
            return
        self.body.clear()
        self.set_attachment(None)
        self.clear_reply()
        self.status.clear()
        self.load(reset=True)
        self.messages_changed.emit()


class TeamMessagesPage(Page):
    title = "Sohbet"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.panel = TeamMessagesPanel(ctx, self)
        self.h_sub.hide()
        self.general_notice = button("Genel sohbet", "chat")
        self.private_notice = button("Özel mesajlar", "bell")
        self.general_notice.clicked.connect(lambda: self.panel.open_channel("general"))
        self.private_notice.clicked.connect(self.panel.open_unread)
        self.actions.addWidget(self.general_notice)
        self.actions.addWidget(self.private_notice)
        settings = button("", "sliders", variant="ghost", tip="Sohbet ayarları")
        settings.setAccessibleName(t("Sohbet ayarları"))
        settings.clicked.connect(self.show_chat_settings)
        self.actions.addWidget(settings)
        self.panel.counts_changed.connect(self.show_counts)
        self.show_counts(self.panel.counts)
        self.body.addWidget(self.panel, 1)

    def show_counts(self, counts):
        for widget, title, key in ((self.general_notice, "Genel sohbet", "general"), (self.private_notice, "Özel mesajlar", "private")):
            widget.setText(f"{t(title)} ({counts[key]})" if counts[key] else t(title))
        self.private_notice.setEnabled(bool(counts["private"]))

    def show_chat_settings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(t("Sohbet ayarları"))
        content = QVBoxLayout(dialog)
        content.addWidget(sound_checkbox(dialog))
        close = button("Kapat", variant="primary")
        close.clicked.connect(dialog.accept)
        content.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)
        dialog.exec()

    def open_with(self, channel=None, **_kw):
        if channel in ("general", "notes", "inbox") or isinstance(channel, int) and channel > 0:
            self.panel.open_channel(channel)

    def refresh(self):
        super().refresh()
        self.panel.load()
