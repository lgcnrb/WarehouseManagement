# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Login screen, first-time setup, forgot-password recovery and change-password dialogs."""
from PyQt6.QtCore import QSettings, Qt, pyqtSlot
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import (QApplication, QCheckBox, QDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QVBoxLayout, QWidget)

from ..config import APP_NAME, APP_ORG, VERSION
from ..db import get_setting, session_scope
from ..i18n import t
from ..services import auth
from . import icons
from .theme import T
from .widgets import Card, button, dialog_header, divider, label


class BrandPanel(QFrame):
    """Left brand panel: rich Windows 11 midnight-to-sapphire gradient + subtle geometric accents."""
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        g = QLinearGradient(0, 0, self.width(), self.height())
        g.setColorAt(0.0, QColor("#051933"))
        g.setColorAt(0.55, QColor("#0A3B73"))
        g.setColorAt(1.0, QColor("#0067C0"))
        p.fillRect(self.rect(), g)
        p.setPen(Qt.PenStyle.NoPen)
        for cx, cy, r, a in ((self.width() * 0.92, self.height() * 0.06, 170, 26),
                             (self.width() * 0.08, self.height() * 0.96, 200, 20),
                             (self.width() * 0.82, self.height() * 0.84, 96, 18)):
            p.setBrush(QColor(255, 255, 255, a))
            p.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))
        p.setPen(QPen(QColor(255, 255, 255, 36), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(int(self.width() * 0.52), int(self.height() * 0.56), 240, 240)
        p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        p.drawEllipse(int(self.width() * 0.62), int(self.height() * 0.64), 160, 160)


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
            self.company = (get_setting(s, "company_name", "") or "").strip()
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        if not self.compact:
            root.addWidget(self._brand(), 5)
        root.addWidget(self._form(), 6)
        if self.compact:
            self.resize(min(480, area.width() - 24), min(490, area.height() - 24))
        else:
            self.resize(940, 600)

    # ---------- left panel ----------
    def _brand(self) -> QWidget:
        panel = BrandPanel()
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(42, 44, 36, 36)
        lay.setSpacing(0)

        logo_wrap = QFrame()
        logo_wrap.setFixedSize(72, 72)
        logo_wrap.setStyleSheet("background:rgba(255,255,255,0.13); border:1px solid rgba(255,255,255,0.22); "
                                "border-radius:16px;")
        lw = QVBoxLayout(logo_wrap)
        lw.setContentsMargins(0, 0, 0, 0)
        logo = QLabel()
        from .app_icon import pixmap as app_pixmap
        logo.setPixmap(app_pixmap(52))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("background:transparent; border:none;")
        lw.addWidget(logo)
        lay.addWidget(logo_wrap)
        lay.addSpacing(22)

        t_lbl = QLabel(APP_NAME)
        t_lbl.setStyleSheet("color:white; font-size:28px; font-weight:800; background:transparent;")
        lay.addWidget(t_lbl)
        if self.company:
            comp = QLabel(self.company)
            comp.setStyleSheet("color:rgba(255,255,255,0.88); font-size:13px; font-weight:600; "
                               "background:rgba(255,255,255,0.14); border-radius:6px; padding:3px 10px;")
            lay.addSpacing(6)
            lay.addWidget(comp, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addSpacing(10)
        sub = QLabel("Ekipman stoklarınız tek yerde:\nservo, motor, kayış, rulman ve daha fazlası.")
        sub.setStyleSheet("color:rgba(255,255,255,0.80); font-size:13.5px; line-height:1.4; background:transparent;")
        lay.addWidget(sub)
        lay.addSpacing(28)

        for ic, text in (("scan", "QR ile hızlı yerleştirme ve çıkış"), ("repeat", "Ana depo ve küçük depo transferi"),
                         ("alert", "Kritik stok uyarıları ve öneriler"), ("shield", "Rol bazlı yetki ve işlem geçmişi")):
            row = QHBoxLayout()
            row.setSpacing(12)
            ic_box = QLabel()
            ic_box.setFixedSize(30, 30)
            ic_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ic_box.setStyleSheet("background:rgba(255,255,255,0.13); border-radius:8px;")
            ic_box.setPixmap(icons.pixmap(ic, "#FFFFFF", 16))
            row.addWidget(ic_box)
            tx = QLabel(text)
            tx.setStyleSheet("color:rgba(255,255,255,0.93); font-size:13px; font-weight:500; background:transparent;")
            row.addWidget(tx, 1)
            lay.addLayout(row)
            lay.addSpacing(10)

        lay.addStretch(1)
        foot = QHBoxLayout()
        foot.setSpacing(8)
        lock_i = QLabel()
        lock_i.setPixmap(icons.pixmap("lock", "#A8C8E8", 13))
        lock_i.setStyleSheet("background:transparent;")
        foot.addWidget(lock_i)
        sec = QLabel(t("Güvenli yerel oturum"))
        sec.setStyleSheet("color:rgba(255,255,255,0.65); font-size:11.5px; background:transparent;")
        foot.addWidget(sec)
        foot.addStretch(1)
        v = QLabel(f"v{VERSION}")
        v.setStyleSheet("color:rgba(255,255,255,0.55); font-size:11.5px; font-weight:600; background:transparent;")
        foot.addWidget(v)
        lay.addLayout(foot)
        return panel

    # ---------- right-hand form ----------
    def _form(self) -> QWidget:
        w = QWidget()
        w.setObjectName("page")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(*((24, 22, 24, 22) if self.compact else (48, 40, 48, 36)))
        lay.addStretch(1)

        card = Card()
        card.layout().setContentsMargins(*((20, 20, 20, 20) if self.compact else (28, 26, 28, 26)))
        card.layout().setSpacing(0)
        card.body.setSpacing(12)

        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        self._hdr_ic = QLabel()
        self._hdr_ic.setFixedSize(40, 40)
        self._hdr_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hdr.addWidget(self._hdr_ic, 0, Qt.AlignmentFlag.AlignVCenter)
        htx = QVBoxLayout()
        htx.setSpacing(2)
        htx.addWidget(label("İlk kurulum" if self.first_run else "Tekrar hoş geldiniz", h1=True))
        htx.addWidget(label("Yönetici hesabınızı oluşturun" if self.first_run
                            else "Devam etmek için hesabınızla giriş yapın", muted=True, wrap=True))
        hdr.addLayout(htx, 1)
        card.body.addLayout(hdr)
        card.body.addSpacing(4)

        self.name = QLineEdit(placeholderText="Ad soyad")
        self.user_edit = QLineEdit(placeholderText="Kullanıcı adı")
        self.pw = QLineEdit(placeholderText="Parola")
        self.pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw2 = QLineEdit(placeholderText="Parola (tekrar)")
        self.pw2.setEchoMode(QLineEdit.EchoMode.Password)
        self._field_acts: list[tuple] = []
        for field, ic_name in ((self.name, "user"), (self.user_edit, "user"), (self.pw, "lock"), (self.pw2, "lock")):
            act = field.addAction(icons.icon(ic_name, T.c["faint"], 16), QLineEdit.ActionPosition.LeadingPosition)
            self._field_acts.append((act, ic_name))

        fields = [("Kullanıcı adı", self.user_edit), ("Parola", self.pw)]
        if self.first_run:
            fields = [("Ad soyad", self.name), *fields, ("Parola tekrar", self.pw2)]
        else:
            self.user_edit.setText(QSettings(APP_ORG, "WMS").value("last_user", ""))

        for title, field in fields:
            fcol = QVBoxLayout()
            fcol.setSpacing(5)
            caption = label(title, muted=True)
            caption.setStyleSheet("font-size:12px; font-weight:600;")
            caption.setBuddy(field)
            fcol.addWidget(caption)
            fcol.addWidget(field)
            card.body.addLayout(fcol)

        for e in (self.name, self.user_edit, self.pw, self.pw2):
            e.setMinimumHeight(40)
            e.returnPressed.connect(self.submit)

        opts = QHBoxLayout()
        opts.setSpacing(8)
        show = QCheckBox("Parolayı göster")
        show.toggled.connect(lambda on: [x.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password)
                                         for x in (self.pw, self.pw2)])
        opts.addWidget(show)
        opts.addStretch(1)
        self.forgot_btn = button("Parolamı unuttum?", variant="link")
        self.forgot_btn.setDefault(False)
        self.forgot_btn.setAutoDefault(False)
        self.forgot_btn.clicked.connect(self.open_forgot_password)
        self.forgot_btn.setVisible(not self.first_run)
        opts.addWidget(self.forgot_btn)
        card.body.addLayout(opts)

        self.err = label("", wrap=True)
        self.err.setObjectName("loginErr")
        self.err.setProperty("error", True)
        self.err.hide()
        card.body.addWidget(self.err)

        self.btn = button("Yönetici hesabı oluştur" if self.first_run else "Giriş yap",
                          "shield" if self.first_run else "unlock", variant="primary")
        self.btn.setMinimumHeight(44)
        # Enter is handled by returnPressed in the fields; if the button were also default, Enter would try to sign in TWICE
        # (a wrong password would then count twice and lock the account early)
        self.btn.setDefault(False)
        self.btn.setAutoDefault(False)
        self.btn.clicked.connect(self.submit)
        card.body.addWidget(self.btn)

        lay.addWidget(card)
        lay.addStretch(1)
        self._restyle_chrome()
        T.changed.connect(self._restyle_chrome)
        (self.user_edit if not self.user_edit.text() else self.pw).setFocus()
        if self.first_run:
            self.name.setFocus()
        return w

    @pyqtSlot()
    def _restyle_chrome(self):
        fg, bg = T.tone("primary")
        self._hdr_ic.setStyleSheet(f"background:{bg}; border-radius:10px;")
        self._hdr_ic.setPixmap(icons.pixmap("shield" if self.first_run else "user", fg, 20))
        for act, ic_name in self._field_acts:
            act.setIcon(icons.icon(ic_name, T.c["faint"], 16))

    def _error(self, msg: str):
        self.err.setText(msg)
        self.err.setVisible(bool(msg))
        self.err.style().unpolish(self.err)
        self.err.style().polish(self.err)

    def open_forgot_password(self):
        dlg = ForgotPasswordDialog(self.engine, self.user_edit.text().strip(), self)
        if dlg.exec() and dlg.reset_username:
            self.user_edit.setText(dlg.reset_username)
            self.pw.clear()
            self._error("")
            self.pw.setFocus()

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


class ForgotPasswordDialog(QDialog):
    """Administrator-verified password recovery from the sign-in screen (no bypass, no user enumeration)."""

    def __init__(self, engine, username_hint: str = "", parent=None):
        super().__init__(parent)
        self.engine = engine
        self.reset_username: str | None = None
        self.setWindowTitle("Parola kurtarma")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(
            "Parola kurtarma",
            "Yönetici onayıyla geçici parola oluşturun; ilk girişte yeni parolanızı belirlersiniz",
            "lock", tone="warning"))

        card = Card("Yönetici onayı ile parola sıfırla", icon_name="shield")
        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(14)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.target = QLineEdit(username_hint)
        self.target.setPlaceholderText("Parolası sıfırlanacak kullanıcı adı")
        self.admin_user = QLineEdit()
        self.admin_user.setPlaceholderText("Yönetici kullanıcı adı")
        self.admin_pw = QLineEdit()
        self.admin_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.admin_pw.setPlaceholderText("Yönetici parolası")
        self.new_pw = QLineEdit()
        self.new_pw.setPlaceholderText("En az 8 karakter, harf + rakam")
        self.new_pw.setText(auth.generate_password())

        for e in (self.target, self.admin_user, self.admin_pw, self.new_pw):
            e.setMinimumHeight(36)

        pw_row = QHBoxLayout()
        pw_row.setSpacing(6)
        pw_row.addWidget(self.new_pw, 1)
        gen = button("Oluştur", "refresh", tip="Güçlü geçici parola üret")
        gen.clicked.connect(lambda: self.new_pw.setText(auth.generate_password()))
        pw_row.addWidget(gen)
        cp = button("", "copy", variant="ghost", tip="Geçici parolayı kopyala")
        cp.setFixedWidth(34)
        cp.clicked.connect(lambda: QApplication.clipboard().setText(self.new_pw.text()))
        pw_row.addWidget(cp)

        form.addRow("Kullanıcı adı", self.target)
        form.addRow("Yönetici kullanıcı", self.admin_user)
        form.addRow("Yönetici parolası", self.admin_pw)
        form.addRow("Geçici parola", pw_row)
        card.body.addLayout(form)
        lay.addWidget(card)

        info = Card("Yönetici yanınızda değilse", icon_name="info")
        info.body.addWidget(label(
            "Sistem yöneticiniz kendi hesabıyla giriş yapıp Kullanıcılar → Parola sıfırla ekranından "
            "sizin için geçici parola oluşturabilir.", muted=True, wrap=True))
        lay.addWidget(info)

        self.err = label("", wrap=True)
        self.err.setObjectName("loginErr")
        self.err.setProperty("error", True)
        self.err.hide()
        lay.addWidget(self.err)
        lay.addWidget(divider())

        btns = QHBoxLayout()
        btns.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        btns.addWidget(cancel)
        self.ok_btn = button("Parolayı sıfırla", "check", variant="primary")
        self.ok_btn.clicked.connect(self.submit)
        btns.addWidget(self.ok_btn)
        lay.addLayout(btns)
        (self.admin_user if username_hint else self.target).setFocus()

    def _error(self, msg: str):
        self.err.setText(msg)
        self.err.setVisible(bool(msg))
        self.err.style().unpolish(self.err)
        self.err.style().polish(self.err)

    def submit(self):
        try:
            with session_scope(self.engine) as s:
                self.reset_username = auth.admin_reset_by_username(
                    s, self.target.text(), self.admin_user.text(), self.admin_pw.text(), self.new_pw.text())
        except auth.AuthError as e:
            self._error(str(e))
            self.admin_pw.clear()
            self.admin_pw.setFocus()
            return
        QMessageBox.information(
            self, "Parola sıfırlandı",
            f"'{self.reset_username}' için geçici parola tanımlandı.\n"
            "Yeni geçici parola ile giriş yaptığınızda kendi parolanızı belirleyeceksiniz.")
        self.accept()


def _desktop_device() -> str:
    import socket
    return socket.gethostname()


class ChangePasswordDialog(QDialog):
    def __init__(self, engine, user: dict, forced: bool = False, parent=None):
        super().__init__(parent)
        self.engine, self.user, self.forced = engine, user, forced
        self.setWindowTitle("Parola değiştir")
        self.setMinimumWidth(440)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header("Parolanızı değiştirin",
                                    "Devam etmek için yeni bir parola belirlemelisiniz." if forced else "",
                                    "lock", tone="warning" if forced else "primary"))
        card = Card()
        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(14)
        self.old, self.new, self.new2 = QLineEdit(), QLineEdit(), QLineEdit()
        for e in (self.old, self.new, self.new2):
            e.setEchoMode(QLineEdit.EchoMode.Password)
            e.setMinimumHeight(36)
        form.addRow("Mevcut parola", self.old)
        form.addRow("Yeni parola", self.new)
        form.addRow("Yeni parola (tekrar)", self.new2)
        card.body.addLayout(form)
        lay.addWidget(card)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.addStretch(1)
        if not forced:
            c = button("Vazgeç")
            c.clicked.connect(self.reject)
            row.addWidget(c)
        ok = button("Kaydet", "check", variant="primary")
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
