# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Desktop windows of the first load, the hidden reset and the restore password."""
import pytest
from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox

from load_helpers import PASSWORD, content, database, form, sound
from wms.db import backup_database, session_scope
from wms.services import auth, full_load, reset, sessions
from wms.ui import first_load, web_control
from wms.ui.base import Context
from wms.ui.pages.settings import SettingsPage


@pytest.fixture
def e(tmp_path, monkeypatch):
    yield from database(tmp_path, monkeypatch)


def context(engine, username="yonetici"):
    with session_scope(engine) as s:
        user = auth.authenticate(s, username, PASSWORD)
    ctx = Context(engine, user)
    ctx.messages = []
    ctx.toast.connect(lambda msg, kind: ctx.messages.append((kind, msg)))
    return ctx


@pytest.fixture
def quiet(monkeypatch, tmp_path):
    """No real window stays open, the application does not quit, the user's folder is not used."""
    done = []
    monkeypatch.setattr(first_load.paths, "load_dir", lambda home: tmp_path / "load")
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: done.append("told"))
    monkeypatch.setattr(QApplication, "quit", staticmethod(lambda: done.append("quit")))
    monkeypatch.setattr(first_load.QDesktopServices, "openUrl", lambda *a: True)
    return done


def answer(monkeypatch, password=PASSWORD, word=""):
    def confirm(self):
        self.password.setText(password)
        self.typed.setText(word)
        return QDialog.DialogCode.Accepted if self.ok.isEnabled() else QDialog.DialogCode.Rejected
    monkeypatch.setattr(first_load.ConfirmDialog, "exec", confirm)


def test_load_from_the_window(e, tmp_path, monkeypatch, quiet):
    ctx = context(e)
    page = SettingsPage(ctx)
    page.refresh()
    assert page.load_btn.isEnabled()
    path = tmp_path / "x.xlsx"
    path.write_bytes(form(e, tmp_path, [{"main": "A-1", "main_qty": 5}]))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    monkeypatch.setattr(first_load.CheckDialog, "exec", lambda self: QDialog.DialogCode.Accepted if self.ok.isEnabled()
                        else QDialog.DialogCode.Rejected)
    answer(monkeypatch, "yanlis")
    first_load.run_load(page, ctx)
    assert ctx.messages[-1] == ("error", "Parola hatalı") and content(e) == {}
    answer(monkeypatch)
    first_load.run_load(page, ctx)
    assert ctx.messages[-1][0] == "success", ctx.messages
    assert list(content(e).values()) == [5]
    page.refresh()
    assert not page.load_btn.isEnabled() and "tarihinde yapıldı" in page.load_lbl.text()
    first_load.run_load(page, ctx)
    assert ctx.messages[-1][0] == "error" and list(content(e).values()) == [5]
    sound(e)


def test_the_window_says_that_no_stock_will_be_loaded(e, tmp_path, monkeypatch, quiet):
    ctx, path = context(e), tmp_path / "x.xlsx"
    page = SettingsPage(ctx)
    path.write_bytes(form(e, tmp_path, [{"main": "A-1"}]))
    with session_scope(e) as s:
        res = full_load.check(s, path.read_bytes())
    dlg = first_load.CheckDialog(res)
    assert dlg.ok.isEnabled() and "Yalnız bilgileri" in dlg.ok.text() and "YÜKLENMEZ" in first_load.scope_text(res)
    assert "2 üründe miktar boş" in first_load.scope_text({**res, "records": 3, "unknown": [1, 2]})
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    monkeypatch.setattr(first_load.CheckDialog, "exec", lambda self: QDialog.DialogCode.Accepted)
    answer(monkeypatch)
    first_load.run_load(page, ctx)
    assert ctx.messages[-1][0] == "warning" and "YÜKLENMEDİ" in ctx.messages[-1][1]
    page.refresh()
    assert page.load_btn.isEnabled() and "açık" in page.load_lbl.text()


def test_a_file_with_errors_cannot_be_confirmed(e, tmp_path):
    data = form(e, tmp_path, [{"main": "A-1", "main_qty": -5}])
    with session_scope(e) as s:
        bad = full_load.check(s, data)
    dlg = first_load.CheckDialog(bad)
    assert not dlg.ok.isEnabled() and dlg.table.rowCount() == 1
    with session_scope(e) as s:
        nothing = full_load.check(s, form_empty(tmp_path))
    assert not first_load.CheckDialog(nothing).ok.isEnabled()


def form_empty(tmp_path):
    return (tmp_path / "form.xlsx").read_bytes()               # the form before it was filled in


def test_the_password_window_needs_everything():
    dlg = first_load.ConfirmDialog("x", "y", "z", reset.WORD)
    dlg.password.setText("a")
    assert not dlg.ok.isEnabled()
    dlg.typed.setText("sifirla")
    assert not dlg.ok.isEnabled()
    dlg.typed.setText(reset.WORD)
    assert dlg.ok.isEnabled()


def test_download(e, tmp_path, monkeypatch, quiet):
    ctx, path = context(e), tmp_path / "out.xlsx"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(path), ""))
    first_load.save_workbook(None, ctx, True)
    assert path.is_file() and ctx.messages[-1][0] == "success"
    assert (tmp_path / "load" / "Resimler").is_dir()


def click(page, n):
    for _ in range(n):
        QApplication.sendEvent(page.version_badge, QMouseEvent(
            QEvent.Type.MouseButtonPress, QPointF(2, 2), QPointF(2, 2), Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    QApplication.processEvents()


def test_the_reset_is_hidden_and_only_for_the_administrator(e, monkeypatch):
    opened = []
    monkeypatch.setattr(first_load, "run_reset", lambda page, ctx: opened.append(ctx.username))
    page, other = SettingsPage(context(e)), SettingsPage(context(e, "operator"))
    click(other, 10)
    click(page, 6)
    assert opened == []
    click(page, 1)
    assert opened == ["yonetici"]


class Web:
    def __init__(self):
        self.calls = []

    def stop(self):
        self.calls.append("stop")

    def apply(self):
        self.calls.append("apply")


def test_reset_from_the_window(e, tmp_path, monkeypatch, quiet):
    full_load.run(e, "yonetici", PASSWORD, form(e, tmp_path, [{"main": "A-1", "main_qty": 5}]))
    ctx, web = context(e), Web()
    with session_scope(e) as s:
        ctx.session_id = sessions.start(s, ctx.user, "desktop", "PC")
    monkeypatch.setattr(web_control, "instance", lambda: web)

    def choose(self):
        assert self.undo.isEnabled() and not self.ok.isEnabled()
        self.undo.click()
        return QDialog.DialogCode.Accepted if self.ok.isEnabled() else QDialog.DialogCode.Rejected
    monkeypatch.setattr(first_load.ResetDialog, "exec", choose)
    answer(monkeypatch, "yanlis", reset.WORD)
    first_load.run_reset(None, ctx)
    assert ctx.messages[-1][0] == "error" and len(content(e)) == 1 and quiet == []
    assert web.calls == ["stop", "apply"] and not ctx.closing          # everything goes on as before
    answer(monkeypatch, PASSWORD, reset.WORD)
    first_load.run_reset(None, ctx)
    assert content(e) == {} and quiet == ["told", "quit"] and ctx.closing and web.calls[2:] == ["stop"]
    sound(e)


def test_restore_from_the_window_asks_for_the_password(e, tmp_path, monkeypatch, quiet):
    path = backup_database(e, tmp_path / "bak")
    full_load.run(e, "yonetici", PASSWORD, form(e, tmp_path, [{"main": "A-1", "main_qty": 5}]))
    ctx = context(e)
    page = SettingsPage(ctx)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(path), ""))
    answer(monkeypatch, "yanlis")
    page.restore()
    assert len(content(e)) == 1 and quiet == [] and not ctx.closing
    answer(monkeypatch)
    page.restore()
    assert content(e) == {} and quiet == ["told", "quit"]
    sound(e)
