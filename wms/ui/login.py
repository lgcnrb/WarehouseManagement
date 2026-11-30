# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Login screen, first-time setup and change-password dialogs."""
from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (QCheckBox, QDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                             QVBoxLayout, QWidget)

from ..config import APP_NAME, APP_ORG, VERSION
from ..db import session_scope
from ..services import auth
from . import icons
from .widgets import button, label


class BrandPanel(QFrame):
    """Left brand panel: gradient background (Windows 11 blues, always dark) + decorative circles."""
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = QLinearGradient(0, 0, self.width(), self.height())
        g.setColorAt(0, QColor("#062A4F"))
        g.setColorAt(1, QColor("#0067C0"))
        p.fillRect(self.rect(), g)
        p.setPen(Qt.PenStyle.NoPen)
        for cx, cy, r, a in ((self.width() * 0.9, self.height() * 0.08, 150, 28), (self.width() * 0.1, self.height() * 0.95, 190, 22),
                             (self.width() * 0.8, self.height() * 0.85, 90, 20)):
            p.setBrush(QColor(255, 255, 255, a))
            p.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))
        p.setPen(QPen(QColor(255, 255, 255, 40), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(int(self.width() * 0.55), int(self.height() * 0.55), 220, 220)


class LoginDialog(QDialog):
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine, self.user = engine, None
        self.setWindowTitle(f"{APP_NAME} — Giriş")
        screen = self.screen()
        area = screen.availableGeometry() if screen is not None else None
        self.compact = bool(area is not None and (area.width() < 940 or area.height() < 620))
        with session_scope(engine) as s:
            self.first_run = auth.user_count(s) == 0
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        if not self.compact:
            root.addWidget(self._brand(), 5)
        root.addWidget(self._form(), 6)
        if self.compact:
            self.resize(min(480, area.width() - 24), min(470, area.height() - 24))
        else:
            self.resize(900, 580)

    # ---------- left panel ----------
    def _brand(self) -> QWidget:
        panel = BrandPanel()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(44, 48, 36, 40)
        logo = QLabel()
        from .app_icon import pixmap as app_pixmap
        logo.setPixmap(app_pixmap(64))
        logo.setFixedSize(64, 64)
        lay.addWidget(logo)
        lay.addSpacing(22)
        t = QLabel(APP_NAME)
        t.setStyleSheet("color:white; font-size:30px; font-weight:800; background:transparent;")
        lay.addWidget(t)
        s = QLabel("Ekipman stoklarınız tek yerde:\nservo, motor, kayış, rulman ve daha fazlası.")
        s.setStyleSheet("color:rgba(255,255,255,0.78); font-size:14px; background:transparent;")
        lay.addWidget(s)
        lay.addSpacing(26)
        for ic, text in (("scan", "QR ile hızlı yerleştirme ve çıkış"), ("repeat", "Ana depo ve küçük depo transferi"),
                         ("alert", "Kritik stok uyarıları ve öneriler"), ("shield", "Rol bazlı yetki ve işlem geçmişi")):
            row = QHBoxLayout()
            i = QLabel()
            i.setPixmap(icons.pixmap(ic, "#FFFFFF", 18))
            i.setStyleSheet("background:transparent;")
            row.addWidget(i)
            tx = QLabel(text)
            tx.setStyleSheet("color:rgba(255,255,255,0.92); font-size:13px; background:transparent;")
            row.addWidget(tx, 1)
            lay.addLayout(row)
            lay.addSpacing(6)
        lay.addStretch(1)
        v = QLabel(f"v{VERSION}")
        v.setStyleSheet("color:rgba(255,255,255,0.5); font-size:11px; background:transparent;")
        lay.addWidget(v)
        return panel

    # ---------- right-hand form ----------
    def _form(self) -> QWidget:
        w = QWidget()
        w.setObjectName("page")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(*((24, 22, 24, 22) if self.compact else (56, 48, 56, 40)))
        lay.addStretch(1)
        if self.compact:
            lay.addWidget(label(APP_NAME, h2=True))
        lay.addWidget(label("İlk kurulum" if self.first_run else "Tekrar hoş geldiniz", h1=True))
        lay.addWidget(label("Yönetici hesabınızı oluşturun" if self.first_run else "Devam etmek için hesabınızla giriş yapın", muted=True))
        lay.addSpacing(20)
        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.name = QLineEdit(placeholderText="Ad soyad")
        self.user_edit = QLineEdit(placeholderText="Kullanıcı adı")
        self.pw = QLineEdit(placeholderText="Parola")
        self.pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw2 = QLineEdit(placeholderText="Parola (tekrar)")
        self.pw2.setEchoMode(QLineEdit.EchoMode.Password)
        fields = [("Kullanıcı adı", self.user_edit), ("Parola", self.pw)]
        if self.first_run:
            fields = [("Ad soyad", self.name), *fields, ("Parola tekrar", self.pw2)]
        else:
            self.user_edit.setText(QSettings(APP_ORG, "WMS").value("last_user", ""))
        for title, field in fields:
            caption = label(title, muted=True)
            caption.setBuddy(field)
            form.addRow(caption, field)
        for e in (self.name, self.user_edit, self.pw, self.pw2):
            e.setMinimumHeight(38)
            e.returnPressed.connect(self.submit)
        lay.addLayout(form)
        show = QCheckBox("Parolayı göster")
        show.toggled.connect(lambda on: [x.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password) for x in (self.pw, self.pw2)])
        lay.addSpacing(4)
        lay.addWidget(show)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        lay.addSpacing(8)
        self.btn = button("Yönetici hesabı oluştur" if self.first_run else "Giriş yap", variant="primary")
        self.btn.setMinimumHeight(42)
        # Enter is handled by returnPressed in the fields; if the button were also default, Enter would try to sign in TWICE
        # (a wrong password would then count twice and lock the account early)
        self.btn.setDefault(False)
        self.btn.setAutoDefault(False)
        self.btn.clicked.connect(self.submit)
        lay.addWidget(self.btn)
        lay.addStretch(2)
        (self.user_edit if not self.user_edit.text() else self.pw).setFocus()
        if self.first_run:
            self.name.setFocus()
        return w

    def _error(self, msg: str):
        self.err.setText(msg)
        self.err.style().unpolish(self.err)
        self.err.style().polish(self.err)

    def submit(self):
        username, pw = self.user_edit.text().strip(), self.pw.text()
        if not username or not pw:
            self._error("Kullanıcı adı ve parola girin.")
            (self.user_edit if not username else self.pw).setFocus()
            return
        try:
            with session_scope(self.engine) as s:
                if self.first_run:
                    if pw != self.pw2.text():
                        raise auth.AuthError("Parolalar eşleşmiyor")
                    auth.create_user(s, username, self.name.text() or username, "ADMIN", pw)
                self.user = auth.authenticate(s, username, pw)
            self.session_id = self._start_session()
            if self.session_id is None:
                return
        except auth.AuthError as e:
            self._error(str(e))
            self.pw.clear()
            self.pw.setFocus()
            return
        QSettings(APP_ORG, "WMS").setValue("last_user", username)
        self.accept()

    def _start_session(self):
        """One platform at a time (not for administrators): if the user is open elsewhere, ask to close that one."""
        from ..services import sessions
        try:
            with session_scope(self.engine) as s:
                return sessions.start(s, self.user, "desktop", _desktop_device())
        except sessions.SessionBusy as e:
            ans = QMessageBox.question(self, "Başka yerde açık",
                                       f"{e}\n\nDiğer oturum kapatılıp buradan girilsin mi? (Oradaki kaydedilmemiş "
                                       "işlem kaybolur.)")
            if ans != QMessageBox.StandardButton.Yes:
                self.pw.clear()
                return None
            with session_scope(self.engine) as s:
                return sessions.start(s, self.user, "desktop", _desktop_device(), takeover=True)


def _desktop_device() -> str:
    import socket
    return socket.gethostname()


class ChangePasswordDialog(QDialog):
    def __init__(self, engine, user: dict, forced: bool = False, parent=None):
        super().__init__(parent)
        self.engine, self.user, self.forced = engine, user, forced
        self.setWindowTitle("Parola değiştir")
        self.setMinimumWidth(400)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.addWidget(label("Parolanızı değiştirin", h2=True))
        if forced:
            lay.addWidget(label("Devam etmek için yeni bir parola belirlemelisiniz.", muted=True, wrap=True))
        lay.addSpacing(8)
        form = QFormLayout()
        self.old, self.new, self.new2 = QLineEdit(), QLineEdit(), QLineEdit()
        for e in (self.old, self.new, self.new2):
            e.setEchoMode(QLineEdit.EchoMode.Password)
            e.setMinimumHeight(36)
        form.addRow("Mevcut parola", self.old)
        form.addRow("Yeni parola", self.new)
        form.addRow("Yeni parola (tekrar)", self.new2)
        lay.addLayout(form)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        row = QHBoxLayout()
        row.addStretch(1)
        if not forced:
            c = button("Vazgeç")
            c.clicked.connect(self.reject)
            row.addWidget(c)
        ok = button("Kaydet", variant="primary")
        ok.clicked.connect(self.save)
        row.addWidget(ok)
        lay.addLayout(row)

    def reject(self):
        if not self.forced:
            super().reject()

    def save(self):
        try:
            if self.new.text() != self.new2.text():
                raise auth.AuthError("Yeni parolalar eşleşmiyor")
            with session_scope(self.engine) as s:
                auth.change_password(s, self.user["id"], self.old.text(), self.new.text())
        except auth.AuthError as e:
            self.err.setText(str(e))
            self.err.style().unpolish(self.err)
            self.err.style().polish(self.err)
            return
        self.accept()
