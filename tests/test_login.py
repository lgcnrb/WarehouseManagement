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
