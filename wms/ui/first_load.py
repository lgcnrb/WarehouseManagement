# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Windows of the first load (download the workbook → check → password → load), the reset and the restore password.
The rules are in services/full_load.py and services/reset.py."""
from pathlib import Path

from PyQt6.QtCore import QEventLoop, QObject, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFileDialog, QHBoxLayout, QLineEdit, QMessageBox,
                             QProgressDialog, QRadioButton, QVBoxLayout)

from .. import authz, paths, units
from .. import log as applog
from ..config import DATA_DIR
from ..db import session_scope
from ..errors import DomainError
from ..services import excel_setup as xs
from ..services import full_load, reset
from .base import Cell, make_table, set_rows
from .widgets import button, label

_log = applog.get("full_load")
TITLE = "Toplu yükleme"


def load_folder() -> Path:
    """The folder for the workbook and its pictures (created when it is first needed)."""
    folder = paths.load_dir(DATA_DIR)
    (folder / xs.PHOTO_DIR_NAME).mkdir(parents=True, exist_ok=True)
    return folder


def open_folder(ctx):
    try:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(load_folder())))
    except OSError as e:
        ctx.fail(f"Klasör açılamadı: {e}")


class ConfirmDialog(QDialog):
    """The administrator's password again (and a word to type, for the reset)."""

    def __init__(self, title: str, text: str, action: str, word: str = "", parent=None):
        super().__init__(parent)
        self.word = word
        self.setWindowTitle(title)
        self.setMinimumWidth(460)
        from .widgets import Card, dialog_header, divider
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(title, "", "lock", tone="danger" if word else "warning"))
        card = Card()
        card.body.addWidget(label(text, wrap=True))
        self.typed = QLineEdit()
        self.typed.setMinimumHeight(36)
        if word:
            card.body.addWidget(label(f"Onay için {word} yazın", muted=True))
            card.body.addWidget(self.typed)
        card.body.addWidget(label("Yönetici parolanız", muted=True))
        self.password = QLineEdit()
        self.password.setMinimumHeight(36)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        card.body.addWidget(self.password)
        lay.addWidget(card)
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        self.ok = button(action, "lock", variant="danger" if word else "primary")
        self.ok.clicked.connect(self.accept)
        cancel.setAutoDefault(False)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.typed.textChanged.connect(self._update)
        self.password.textChanged.connect(self._update)
        self._update()
        (self.typed if word else self.password).setFocus()

    def _update(self, *_):
        self.ok.setEnabled(bool(self.password.text()) and self.typed.text() == self.word)


def scope_text(res: dict) -> str:
    """What happens to the one stock load: said before the password is asked."""
    if not res["records"]:
        return ("Dosyada yüklenecek miktar yok: stok YÜKLENMEZ, yalnız raflar ve bilgiler kaydedilir. Toplu yükleme açık "
                "kalır; miktarları yazıp yeniden yükleyebilirsiniz.")
    if res["unknown"]:
        return (f"{res['records']} stok kaydı yüklenir. {len(res['unknown'])} üründe miktar boş: bu yüklemeden sonra "
                "onların stoğu yalnız Mal geldi ile girilebilir. Hepsini yüklemek için önce miktarları tamamlayın.")
    return f"{res['records']} stok kaydı yüklenir. Stok yalnız bir kez yüklenebilir."


class CheckDialog(QDialog):
    """What the workbook would do. Nothing has been written when it opens."""

    def __init__(self, res: dict, parent=None):
        super().__init__(parent)
        self.res = res
        self.setWindowTitle(TITLE)
        self.resize(940, 660)
        from .widgets import Card, dialog_header, divider
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(TITLE,
                                    "Dosya kontrol edildi, henüz hiçbir şey kaydedilmedi. Tek bir hata bile varsa hiçbir şey yüklenmez.",
                                    "layers"))
        sum_card = Card()
        counts = QHBoxLayout()
        counts.setSpacing(18)
        for title, n in (("Yeni ürün", res["new"]), ("Güncellenecek", res["update"]), ("Yeni raf", len(res["shelves"])),
                         ("Stok kaydı", res["records"]), ("Parti", res["lots"]), ("Miktarı boş", len(res["unknown"])),
                         ("Resim", res["photos"]), ("Makine", res["machines"]), ("Uyarı", res["warnings"]),
                         ("Hatalı", res["errors"])):
            box = QVBoxLayout()
            box.setSpacing(1)
            box.addWidget(label(title, muted=True))
            box.addWidget(label(str(n), h2=True))
            counts.addLayout(box)
        counts.addStretch(1)
        sum_card.body.addLayout(counts)
        for title, names in (("Toplam miktar", [f"{units.fmt(q)} {u}" for u, q in res["total"].items()]),
                             ("Açılacak raflar", res["shelves"]),
                             ("Ürünü bulunamayan resim dosyaları", res["unused_files"])):
            if names:
                row = QHBoxLayout()
                row.addWidget(label(title, muted=True))
                row.addWidget(label(", ".join(names[:14]) + (f" … (+{len(names) - 14})" if len(names) > 14 else ""),
                                    wrap=True), 1)
                sum_card.body.addLayout(row)
        sum_card.body.addWidget(label(scope_text(res), wrap=True))
        lay.addWidget(sum_card)
        rows = []
        for i in sorted(res["issues"], key=lambda i: (i["state"] != full_load.ERROR, i["sheet"], i["row"])):
            bad = i["state"] == full_load.ERROR
            rows.append([Cell("Hatalı" if bad else "Uyarı", "danger" if bad else "warning"), i["sheet"],
                         Cell(str(i["row"] or ""), num=i["row"]), i["title"] or "—", i["note"]])
        rows += [[Cell("Miktar boş", "muted"), xs.SHEET[xs.PRODUCTS], Cell(str(u["row"]), num=u["row"]), u["title"],
                  "Stok girilmeyecek"] for u in res["unknown"]]
        self.table = make_table(["Durum", "Sayfa", "Satır no", "Kayıt", "Açıklama"], stretch=4, min_height=200,
                                keep=[0, 1, 2], sort=(-1, Qt.SortOrder.AscendingOrder))
        set_rows(self.table, rows)
        tcard = Card()
        tcard.body.addWidget(self.table, 1)
        tcard.setVisible(bool(rows))
        self.table.setVisible(bool(rows))
        lay.addWidget(tcard, 1)
        if not rows:
            lay.addStretch(1)
        lay.addWidget(divider())
        row = QHBoxLayout()
        if rows:
            save = button("Listeyi Excel'e kaydet", "download", tip="Satır numaralarıyla; dosyayı bu listeye göre düzeltin")
            save.clicked.connect(self._save_list)
            row.addWidget(save)
        row.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        ready = not res["errors"] and bool(res["records"] or res["shelves"] or res["assigned"])
        self.ok = button("Yalnız bilgileri kaydet…" if ready and not res["records"] else "Yükle…" if ready else "Önce hataları düzeltin" if res["errors"] else "Yüklenecek raf veya stok yok",
                         "check", variant="primary")
        self.ok.setEnabled(ready)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)

    def _save_list(self):
        path, _ = QFileDialog.getSaveFileName(self, "Listeyi Excel'e kaydet",
                                              str(paths.load_dir(DATA_DIR) / "yukleme_kontrol.xlsx"), "Excel (*.xlsx)")
        if path:
            try:
                full_load.save_report(self.res, path)
            except OSError:
                QMessageBox.warning(self, self.windowTitle(), "Dosya kaydedilemedi. Excel'de açıksa kapatıp yeniden deneyin.")


class _Signals(QObject):
    progress = pyqtSignal(str, int, int)


def _wait(parent, text: str, work, can_cancel: bool = False):
    """work(progress) on a thread behind a modal window: hundreds of pictures take a while, and a window that "does
    not respond" would be closed by force. Returns the result or raises the error."""
    from .worker import run_async
    dlg = QProgressDialog(text, "Vazgeç" if can_cancel else None, 0, 0, parent)
    dlg.setWindowTitle(TITLE)
    dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
    dlg.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
    dlg.setMinimumWidth(420)
    dlg.setMinimumDuration(0)
    dlg.setAutoClose(False)
    dlg.setAutoReset(False)
    signals, loop, out, canceled = _Signals(), QEventLoop(), {}, []
    dlg.canceled.connect(lambda: canceled.append(1))

    def show(message, done, total):
        dlg.setLabelText(message)
        dlg.setMaximum(total)
        dlg.setValue(done)
    signals.progress.connect(show)

    def progress(message, done=0, total=0):
        signals.progress.emit(message, done, total)
        return not (can_cancel and canceled)

    def finished(result, error):
        out.update(result=result, error=error)
        loop.quit()
    run_async(lambda: work(progress), finished)
    dlg.show()
    if not out:
        loop.exec()
    dlg.close()
    dlg.deleteLater()
    if out["error"] is not None:
        raise out["error"]
    return out["result"]


def save_workbook(parent, ctx, pictures: bool):
    try:
        folder = load_folder()
    except OSError as e:
        return ctx.fail(f"Klasör açılamadı: {e}")
    path, _ = QFileDialog.getSaveFileName(parent, "Yükleme Excel'ini kaydet", str(folder / full_load.FILE_NAME),
                                          "Excel (*.xlsx)")
    if not path:
        return
    role, name = ctx.user.get("role"), ctx.username

    def write(_progress):
        with authz.acting(role, name), session_scope(ctx.engine) as s:
            full_load.workbook(s, path, pictures)
    if ctx.save_file(lambda: _wait(parent, "Excel hazırlanıyor…", write), "Yükleme Excel'i kaydedildi"):
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))


def run_load(parent, ctx):
    start = paths.load_dir(DATA_DIR)
    path, _ = QFileDialog.getOpenFileName(parent, "Yükleme Excel'ini seç", str(start) if start.is_dir() else "",
                                          "Excel (*.xlsx *.xlsm)")
    if not path:
        return
    role, name = ctx.user.get("role"), ctx.username
    try:
        data = xs.read_file(path)                    # the same bytes are checked and loaded
        folder = Path(path).parent / xs.PHOTO_DIR_NAME
        folder = folder if folder.is_dir() else None

        def check(_progress):
            with authz.acting(role, name), session_scope(ctx.engine) as s:
                return full_load.check(s, data, folder)
        res = _wait(parent, "Dosya kontrol ediliyor…", check)
        if CheckDialog(res, parent).exec() != QDialog.DialogCode.Accepted:
            return
        ask = ConfirmDialog(TITLE, scope_text(res) + "\n\nÖnce prova yapılır ve iki yere tam yedek alınır.",
                            "Yükle" if res["records"] else "Yalnız bilgileri kaydet", parent=parent)
        if ask.exec() != QDialog.DialogCode.Accepted:
            return
        password = ask.password.text()
        res = _wait(parent, "Prova yapılıyor…",
                    lambda progress: full_load.run(ctx.engine, name, password, data, folder, progress), can_cancel=True)
    except DomainError as e:
        return ctx.fail(str(e), "Yükleme yapılmadı")
    except Exception as e:  # noqa: BLE001 — the real state is read again: an error after the commit is not "not loaded"
        _log.exception("FIRST LOAD FAILED")
        ctx.data_changed.emit()
        return ctx.fail(f"Yükleme tamamlanamadı: {e}. Bu sayfadaki yükleme durumunu kontrol edin")
    ctx.data_changed.emit()
    if not res["records"]:
        ctx.warn("Raflar ve bilgiler kaydedildi, stok YÜKLENMEDİ. Miktarları yazıp yeniden yükleyin")
    else:
        ctx.ok(f"{res['records']} stok kaydı, {len(res['shelves'])} yeni raf, {res['new']} yeni ürün ve "
               f"{res['photos_saved']} resim yüklendi", "Yükleme tamamlandı",
               ("Etiketler", lambda: ctx.navigate.emit("labels", {})))
    if res["photo_errors"]:
        rows = ", ".join(map(str, res["photo_errors"][:20])) + (" …" if len(res["photo_errors"]) > 20 else "")
        ctx.warn(f"Açılamayan resimler alınmadı. Excel satırları: {rows}")


# ================================================================ reset and restore
def _alone(ctx, work):
    """Runs work() on the GUI thread without handling events: no timer may write while the database is replaced. The
    web server is stopped; it comes back if nothing was changed."""
    from . import web_control
    web = web_control.instance()
    if web is not None:
        web.stop()
    ctx.closing = True                               # no heartbeat: the new database does not know this session
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        return work()
    except BaseException:
        ctx.closing = False
        if web is not None:
            web.apply()
        raise
    finally:
        QApplication.restoreOverrideCursor()


class ResetDialog(QDialog):
    """Which reset, and what it removes."""

    def __init__(self, info: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sıfırlama")
        self.setMinimumWidth(580)
        from .widgets import Card, dialog_header, divider
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header("Sıfırlama",
                                    f"Şu anda: {info['products']} ürün, {info['shelves']} raf, {info['lots']} stok kaydı, "
                                    f"{info['movements']} hareket, {info['machines']} makine, {info['photos']} resim, "
                                    f"{info['users']} kullanıcı", "alert", tone="danger"))
        self.group = QButtonGroup(self)
        self.undo = QRadioButton("Yüklemeyi geri al")
        self.everything = QRadioButton("Her şeyi sıfırla")
        load = info["load"]
        text = (f"{load['ts']:%d.%m.%Y %H:%M} yüklemesinden önceki yedeğe döner. Sonradan yapılan {info['after_load']} "
                "hareket ve diğer tüm kayıtlar da silinir. Kullanıcılar kalır." if load else "Geri alınacak ilk yükleme yok")
        for radio, note in ((self.undo, text),
                            (self.everything, f"Bütün kayıtlar silinir. Yalnız {info['admins']} yönetici hesabı ve temel "
                                              "ayarlar kalır; diğer kullanıcılar da silinir.")):
            self.group.addButton(radio)
            card = Card()
            card.body.addWidget(radio)
            card.body.addWidget(label(note, muted=True, wrap=True))
            lay.addWidget(card)
        self.undo.setEnabled(load is not None)
        lay.addWidget(label("Önce veriler ve resimler iki yere yedeklenir. Sonra uygulama kapanır ve yükleme yeniden açılır.",
                            muted=True, wrap=True))
        lay.addWidget(divider())
        row = QHBoxLayout()
        row.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        self.ok = button("Devam…", "lock", variant="danger")
        self.ok.setEnabled(False)
        self.group.buttonClicked.connect(lambda *_: self.ok.setEnabled(True))
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)

    @property
    def mode(self) -> str:
        return reset.UNDO if self.undo.isChecked() else reset.EVERYTHING


def run_reset(parent, ctx):
    if not ctx.can("settings"):
        return
    try:
        with ctx.scope() as s:
            info = reset.summary(s)
        dlg = ResetDialog(info, parent)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        mode = dlg.mode
        ask = ConfirmDialog("Sıfırlama", "Yüklemeyi geri al" if mode == reset.UNDO else "Her şeyi sıfırla", "Sıfırla",
                            reset.WORD, parent)
        if ask.exec() != QDialog.DialogCode.Accepted:
            return
        out = _alone(ctx, lambda: reset.run(ctx.engine, ctx.username, ask.password.text(), ask.typed.text(), mode,
                                            ctx.session_id))
    except DomainError as e:
        return ctx.fail(str(e), "Sıfırlama yapılmadı")
    except Exception as e:  # noqa: BLE001
        _log.exception("RESET FAILED")
        return ctx.fail(f"Sıfırlama tamamlanamadı: {e}")
    QMessageBox.information(parent, "Sıfırlama", "Sıfırlama tamamlandı. Önceki durumun yedekleri:\n"
                            f"{out['backup']['path']}\n{out['backup']['second']}\n\nUygulama şimdi kapanacak.")
    QApplication.instance().quit()


def run_restore(parent, ctx, path: str, text: str):
    """text: what the backup contains."""
    ask = ConfirmDialog("Yedekten geri yükle", text, "Geri yükle", parent=parent)
    if ask.exec() != QDialog.DialogCode.Accepted:
        return
    try:
        safety = _alone(ctx, lambda: reset.restore(ctx.engine, ctx.username, ask.password.text(), path, ctx.session_id))
    except Exception as e:  # noqa: BLE001
        return ctx.fail(f"Geri yükleme başarısız: {e}")
    QMessageBox.information(parent, "Geri yüklendi",
                            f"Veritabanı geri yüklendi.\nÖnceki durumun yedeği: {safety}\n\nUygulama şimdi kapanacak.")
    QApplication.instance().quit()
