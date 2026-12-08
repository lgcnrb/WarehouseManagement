# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Products / machines from Excel: choose the file → see what would happen → confirm; and the empty templates."""
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QHBoxLayout, QMessageBox, QProgressDialog, QVBoxLayout

from .. import log as applog
from ..errors import DomainError
from ..services import excel_setup as xs
from .base import Cell, make_table, set_rows
from .widgets import Card, button, dialog_header, divider, label

_log = applog.get("excel")
TITLE = {xs.PRODUCTS: "Excel'den ürün aktar", xs.MACHINES: "Excel'den makine aktar"}
COUNTS = ((xs.NEW, "Yeni"), (xs.UPDATE, "Güncellenecek"), (xs.SAME, "Değişmeyecek"), ("photos", "Resim"), (xs.NOTE, "Uyarı"),
          (xs.ERROR, "Hatalı"))


class ImportDialog(QDialog):
    """What the file would do. Nothing has been written when it opens."""

    def __init__(self, kind: str, res: dict, parent=None):
        super().__init__(parent)
        self.res = res
        self.setWindowTitle(TITLE[kind])
        self.resize(880, 620)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header(TITLE[kind],
                                    "Dosya kontrol edildi, henüz hiçbir şey kaydedilmedi. Hatalı satırlar aktarılmaz; stok değişmez.",
                                    "upload"))
        sum_card = Card()
        counts = QHBoxLayout()
        counts.setSpacing(24)
        for key, title in COUNTS:
            if res.get(key) or key in (xs.NEW, xs.UPDATE):
                box = QVBoxLayout()
                box.setSpacing(1)
                box.addWidget(label(title, muted=True))
                box.addWidget(label(str(res[key]), h2=True))
                counts.addLayout(box)
        counts.addStretch(1)
        sum_card.body.addLayout(counts)
        for title, names in res["new_names"]:
            if names:
                more = f" … (+{len(names) - 12})" if len(names) > 12 else ""
                row = QHBoxLayout()
                row.addWidget(label(title, muted=True))
                row.addWidget(label(", ".join(names[:12]) + more, wrap=True), 1)
                sum_card.body.addLayout(row)
        if res["ignored"]:
            row = QHBoxLayout()
            row.addWidget(label("Kullanılmayan sütunlar", muted=True))
            row.addWidget(label(", ".join(res["ignored"]), wrap=True), 1)
            sum_card.body.addLayout(row)
        if res.get("unused_files"):
            files = res["unused_files"]
            row = QHBoxLayout()
            row.addWidget(label(f"Ürünü bulunamayan resim dosyaları ({len(files)})", muted=True))
            row.addWidget(label(", ".join(files[:12]) + (f" … (+{len(files) - 12})" if len(files) > 12 else ""), wrap=True), 1)
            sum_card.body.addLayout(row)
        lay.addWidget(sum_card)
        from ..i18n import t
        rows = []                                    # problems first, then what would change
        for r in sorted(res["issues"], key=lambda r: (r["state"] != xs.ERROR, r["row"])):
            bad = r["state"] == xs.ERROR
            rows.append([Cell(str(r["row"]), num=r["row"]), Cell("Hatalı" if bad else "Uyarı", "danger" if bad else "warning"),
                         r["title"] or "—", r["note"]])
        for r in res["changes"]:
            text = " · ".join(f"{t(f)}: {a or '—'} → {b}" for f, a, b in r["fields"])
            rows.append([Cell(str(r["row"]), num=r["row"]), Cell("Güncellenecek", "primary"), r["title"] or "—", text])
        self.table = make_table(["Satır no", "Durum", "Kayıt", "Açıklama"], stretch=3, min_height=180, keep=[0, 1],
                                sort=(-1, Qt.SortOrder.AscendingOrder))
        set_rows(self.table, rows)
        tcard = Card()
        tcard.body.addWidget(self.table, 1)
        tcard.setVisible(bool(rows))
        self.table.setVisible(bool(rows))
        lay.addWidget(tcard, 1)
        if not rows:
            lay.addStretch(1)
        if kind == xs.PRODUCTS:
            lay.addWidget(label("Dosyadaki IFS kodları yönetici onayına gönderilir.", muted=True))
        lay.addWidget(divider())
        row = QHBoxLayout()
        if rows:
            save = button("Listeyi Excel'e kaydet", "download", tip="Satır numaralarıyla; dosyayı bu listeye göre düzeltin")
            save.clicked.connect(self._save_list)
            row.addWidget(save)
        row.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        self.ok = button("", "check", variant="primary")
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self._update()

    def _save_list(self):
        path, _ = QFileDialog.getSaveFileName(self, "Listeyi Excel'e kaydet", "aktarim_kontrol.xlsx", "Excel (*.xlsx)")
        if path:
            try:
                xs.save_report(self.res, path)
            except OSError:
                QMessageBox.warning(self, self.windowTitle(), "Dosya kaydedilemedi. Excel'de açıksa kapatıp yeniden deneyin.")

    def _update(self, *_):
        n = self.res[xs.NEW] + self.res[xs.UPDATE]
        self.ok.setText(f"{n} kaydı aktar" if n else "Aktarılacak kayıt yok")
        self.ok.setEnabled(n > 0)


def _stage(parent, ctx, kind: str, data: bytes, folder: Path | None) -> dict:
    """Writes the pictures first, with a progress window; the database is not locked meanwhile."""
    with ctx.scope() as s:
        jobs = xs.photo_jobs(s, kind, data, folder)
    if not jobs:
        return {}
    dlg = QProgressDialog("Resimler hazırlanıyor…", "Vazgeç", 0, len(jobs), parent)
    dlg.setWindowTitle(TITLE[kind])
    dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
    dlg.setMinimumDuration(0)
    dlg.setAutoClose(False)
    dlg.setAutoReset(False)

    def step(done, _total):
        dlg.setValue(done)
        QApplication.processEvents()
        return not dlg.wasCanceled()
    try:
        return xs.stage_photos(data, jobs, step)
    finally:
        dlg.close()
        dlg.deleteLater()


def run_import(parent, ctx, kind: str):
    path, _ = QFileDialog.getOpenFileName(parent, TITLE[kind], "", "Excel (*.xlsx *.xlsm)")
    if not path:
        return
    staged: dict = {}
    try:
        data = xs.read_file(path)                    # the same bytes are checked and saved
        folder = Path(path).parent / xs.PHOTO_DIR_NAME
        folder = folder if kind == xs.PRODUCTS and folder.is_dir() else None
        with ctx.scope() as s:
            res = xs.check(s, kind, data, folder)
        dlg = ImportDialog(kind, res, parent)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        staged = _stage(parent, ctx, kind, data, folder) if res.get("photos") else {}
        xs.backup_before(ctx.engine)
        with ctx.scope() as s:
            res = xs.apply(s, kind, data, ctx.username, staged, folder)
    except DomainError as e:
        xs.discard_photos(staged)
        return ctx.fail(str(e), "Aktarım yapılmadı")
    except Exception as e:  # noqa: BLE001 — the transaction is rolled back: nothing was saved
        xs.discard_photos(staged)
        _log.exception("EXCEL IMPORT | %s", kind)
        return ctx.fail(f"Aktarım yapılmadı, hiçbir kayıt değişmedi: {e}")
    if res.get("photos_saved"):
        ctx.ok(f"{res['saved']} kayıt ve {res['photos_saved']} resim aktarıldı")
    else:
        ctx.ok(f"{res['saved']} kayıt aktarıldı")
    if res.get("photo_errors"):
        rows = ", ".join(map(str, res["photo_errors"][:20])) + (" …" if len(res["photo_errors"]) > 20 else "")
        ctx.warn(f"Açılamayan resimler alınmadı. Excel satırları: {rows}")
    ctx.data_changed.emit()


def save_template(parent, ctx, kind: str, filled: bool = False):
    path, _ = QFileDialog.getSaveFileName(parent, "Kayıtlı ürünleri kaydet" if filled else "Boş şablonu kaydet",
                                          xs.FILLED_NAME if filled else xs.TEMPLATE_NAME[kind], "Excel (*.xlsx)")
    if not path:
        return

    def write():
        with ctx.scope() as s:
            xs.template(s, kind, path, filled)
        if kind == xs.PRODUCTS:                      # the pictures go here, named after the product code
            (Path(path).parent / xs.PHOTO_DIR_NAME).mkdir(exist_ok=True)
    if ctx.save_file(write, "Ürünler Excel'e kaydedildi" if filled else "Şablon kaydedildi"):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))
