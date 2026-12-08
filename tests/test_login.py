"""Login window: Enter tries to sign in once (the wrong-password counter goes up by one)."""
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope
from wms.models import User
from wms.services import auth


def test_small_screen_login_validates_required_fields(engine, monkeypatch):
    from types import SimpleNamespace
    from PyQt6.QtCore import QRect
    from wms.ui.login import BrandPanel, LoginDialog

    monkeypatch.setattr(LoginDialog, "screen", lambda self: SimpleNamespace(availableGeometry=lambda: QRect(0, 0, 800, 600)))
    dialog = LoginDialog(engine)
    assert dialog.compact and dialog.width() <= 480 and not dialog.findChild(BrandPanel)
    dialog.user_edit.clear()
    dialog.submit()
    assert dialog.user is None and dialog.err.text()


def test_enter_submits_once(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from wms.ui.login import LoginDialog
    app = QApplication.instance() or QApplication([])
    e = make_engine(f"sqlite:///{tmp_path / 'l.db'}")
    init_db(e)
    with session_scope(e) as s:
        auth.create_user(s, "ali", "Ali", "ADMIN", "parola12345")
    d = LoginDialog(e)
    d.show()
    d.user_edit.setText("ali")
    d.pw.setText("yanlis12345")
    d.pw.setFocus()
    QTest.keyClick(d.pw, Qt.Key.Key_Return)                 # a single Enter
    app.processEvents()
    with session_scope(e) as s:
        assert s.scalar(select(User).where(User.username == "ali")).failed_count == 1   # not tried twice
    d.pw.setText("parola12345")
    QTest.keyClick(d.pw, Qt.Key.Key_Return)
    app.processEvents()
    assert d.user and d.user["username"] == "ali"
    d.close()
    e.dispose()


def test_forgot_password_requires_admin_and_resets_user(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from wms.ui.login import ForgotPasswordDialog, LoginDialog

    QApplication.instance() or QApplication([])
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **kw: QMessageBox.StandardButton.Ok)
    e = make_engine(f"sqlite:///{tmp_path / 'fp.db'}")
    init_db(e)
    try:
        with session_scope(e) as s:
            auth.create_user(s, "admin", "Admin", "ADMIN", "Admin1234!")
            auth.create_user(s, "ayse", "Ayse", "OPERATOR", "OldPass123!")

        login = LoginDialog(e)
        assert not (login.windowFlags() & Qt.WindowType.FramelessWindowHint)
        assert login.forgot_btn.isVisibleTo(login) or not login.first_run
        dlg = ForgotPasswordDialog(e, "ayse", login)

        # Non-admin or wrong admin password must be rejected
        dlg.admin_user.setText("ayse")
        dlg.admin_pw.setText("OldPass123!")
        dlg.submit()
        assert dlg.reset_username is None and dlg.err.isVisibleTo(dlg) or dlg.err.text()

        # Valid admin credentials reset target user & force must_change
        dlg.admin_user.setText("admin")
        dlg.admin_pw.setText("Admin1234!")
        dlg.new_pw.setText("TempPass99!")
        dlg.submit()
        assert dlg.reset_username == "ayse"

        with session_scope(e) as s:
            u = auth.authenticate(s, "ayse", "TempPass99!")
            assert u["must_change"] is True
        login.close()
    finally:
        e.dispose()
