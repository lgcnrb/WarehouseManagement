# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Uninstall window: `WarehouseManagement.exe --uninstall` (Windows Settings → Uninstall and the Start menu shortcut).

1. Asks what happens to the data and the licence:
   - keep (default): only the program goes; the activation is parked in the registry so a reinstall needs no code;
   - back up, then delete: data folder + licence into ONE verified zip, then deleted — nothing is deleted unless the
     backup was written and verified;
   - delete: data folder, settings and activation are removed (needs an explicit tick).
   A database outside the data folder (WMS_DB: network / shared) is never backed up or deleted.
2. Removes the program: the regular Inno Setup uninstaller runs silently; Windows Smart App Control blocks that
   unsigned unins000.exe on some computers — then the program is removed by this module (registration, shortcuts,
   folder via cmd.exe after exit).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

APP_EXE = "WarehouseManagement.exe"
MUTEXES = ("WarehouseManagement_Running", "DepoYonetimi_Calisiyor")       # the second: versions up to 1.5.4
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F2C4B8E-3A1D-4E5F-9B7C-2D8A1E6F4C30}_is1"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "WarehouseManagement"
LEGACY_RUN_NAME = "DepoYonetimi"                     # start-up entry written by versions up to 1.5.4
LEGACY_ORG = "DepoYonetimi"                          # settings key of versions up to 1.5.4
# the installer names the shortcuts in its own language (Turkish / English)
SHORTCUTS_PROGRAMS = ("Depo Yönetimi.lnk", "Depo Yönetimi — kaldır.lnk", "Depo Yönetimi — uninstall.lnk",
                      "Warehouse Management.lnk", "Warehouse Management — uninstall.lnk")
SHORTCUTS_DESKTOP = ("Depo Yönetimi.lnk", "Warehouse Management.lnk")

# CSIDL values for SHGetFolderPathW
_CSIDL = {"programs": 0x02, "common_programs": 0x17, "desktop": 0x10, "common_desktop": 0x19}


def install_dir(exe: str | None = None) -> Path | None:
    """Folder of an installed copy, or None (development run, portable zip, or anything that does not look like an
    Inno Setup installation). Only such a folder may ever be deleted."""
    p = Path(exe or sys.executable).resolve()
    d = p.parent
    if p.name.lower() != APP_EXE.lower() or len(d.parts) < 3:
        return None
    if not any(d.glob("unins*.dat")):
        return None
    return d


def other_instance_running() -> bool:
    """The running app holds a named mutex (also used by the installer); this process never creates it."""
    if sys.platform != "win32":
        return False
    import ctypes
    k32 = ctypes.windll.kernel32
    for name in MUTEXES:
        h = k32.OpenMutexW(0x00100000, False, name)       # SYNCHRONIZE
        if h:
            k32.CloseHandle(h)
            return True
    return False


def _folder(csidl: int) -> Path | None:
    import ctypes
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) != 0:
        return None
    return Path(buf.value)


def _run_detached(args: list[str]) -> None:
    flags = 0x00000008 | 0x00000200 | 0x08000000            # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
    subprocess.Popen(args, cwd=tempfile.gettempdir(), creationflags=flags, close_fds=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def start_regular_uninstaller(app_dir: Path, silent: bool = False) -> bool:
    """Starts unins000.exe (silent: no window of its own — the questions were asked here). False when it is missing or
    Windows (Smart App Control) refuses to start it."""
    exes = sorted(app_dir.glob("unins*.exe"))
    if not exes:
        return False
    args = [str(exes[-1])] + (["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"] if silent else [])
    try:
        subprocess.Popen(args, cwd=tempfile.gettempdir())
        return True
    except OSError:
        return False


def _delete_reg_tree(root, path: str) -> None:
    import winreg
    try:
        with winreg.OpenKey(root, path) as k:
            subs = []
            i = 0
            while True:
                try:
                    subs.append(winreg.EnumKey(k, i))
                    i += 1
                except OSError:
                    break
        for s in subs:
            _delete_reg_tree(root, path + "\\" + s)
        winreg.DeleteKey(root, path)
    except OSError:
        pass


def remove_registration(app_dir: Path) -> None:
    """Start-up entry (only if it points to this installation) and the 'Installed apps' entry."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as k:
            for name in (RUN_NAME, LEGACY_RUN_NAME):
                try:
                    val, _ = winreg.QueryValueEx(k, name)
                except OSError:
                    continue
                if str(app_dir).lower() in str(val).lower():
                    winreg.DeleteValue(k, name)
    except OSError:
        pass
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):    # HKLM only works for an admin install
        try:
            with winreg.OpenKey(root, UNINSTALL_KEY) as k:
                loc, _ = winreg.QueryValueEx(k, "InstallLocation")
        except OSError:
            continue
        if Path(loc).resolve() == app_dir:
            _delete_reg_tree(root, UNINSTALL_KEY)


def remove_shortcuts() -> list[Path]:
    removed = []
    for key, names in (("programs", SHORTCUTS_PROGRAMS), ("common_programs", SHORTCUTS_PROGRAMS),
                       ("desktop", SHORTCUTS_DESKTOP), ("common_desktop", SHORTCUTS_DESKTOP)):
        d = _folder(_CSIDL[key])
        if d is None:
            continue
        for n in names:
            f = d / n
            try:
                f.unlink()
                removed.append(f)
            except OSError:
                pass
    return removed


def delete_folder_after_exit(app_dir: Path) -> None:
    """The running exe cannot delete its own folder: a signed Windows tool (cmd.exe) does it after this process ends."""
    cmd = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "cmd.exe")
    _run_detached([cmd, "/d", "/c", f'ping -n 4 127.0.0.1 >nul & rd /s /q "{app_dir}"'])


# ------------------------------------------------------------------ data and licence
class BackupError(Exception):
    pass


def data_info(home: Path) -> tuple[int, int]:
    """(number of files, total bytes) in the data folder."""
    n = size = 0
    if home.is_dir():
        for f in home.rglob("*"):
            try:
                if f.is_file():
                    n, size = n + 1, size + f.stat().st_size
            except OSError:
                pass
    return n, size


def external_database(home: Path) -> Path | None:
    """The database file when it is NOT inside the data folder (WMS_DB: a network / shared database). It is never
    backed up or deleted by an uninstall: other computers may be using it."""
    from .config import DEFAULT_DB_URL
    if not DEFAULT_DB_URL.startswith("sqlite:///") or ":memory:" in DEFAULT_DB_URL:
        return None
    db = Path(DEFAULT_DB_URL[len("sqlite:///"):])
    try:
        db.resolve().relative_to(home.resolve())
        return None
    except ValueError:
        return db


def safe_data_dir(home: Path, app_dir: Path | None = None) -> bool:
    """May this folder be deleted as 'the data folder': a real sub-folder, not the profile, a drive or the program."""
    try:
        h = home.resolve()
    except OSError:
        return False
    if not h.is_dir() or len(h.parts) < 3 or h == Path.home().resolve() or h == h.parent:
        return False
    for other in (Path.home(), app_dir):
        if other is not None:
            try:
                other.resolve().relative_to(h)             # the profile / the program lives inside it: never
                return False
            except ValueError:
                pass
    return True


_README = """Depo Yönetimi — veri ve lisans yedeği / data and licence backup

GERİ YÜKLEME
1. Depo Yönetimi'ni kurun, uygulamayı açmayın.
2. Bu zip içindeki "data" klasörünün içeriğini %USERPROFILE%\\.wms klasörüne kopyalayın.
3. "license.bin" dosyasını (varsa) WarehouseManagement.exe ile aynı klasöre kopyalayın. Yalnız yedeğin alındığı
   bilgisayarda geçerlidir; başka bilgisayarda satıcınızdan yeni etkinleştirme kodu isteyin.

RESTORE
1. Install Depo Yonetimi, do not start it yet.
2. Copy the contents of the "data" folder in this zip to %USERPROFILE%\\.wms
3. Copy "license.bin" (if present) next to WarehouseManagement.exe. It is only valid on the computer the backup was
   taken on; on another computer ask your vendor for a new activation code.
"""


def backup_data(home: Path, dest_dir: Path, license_blob: bytes = b"", stamp: str | None = None) -> Path:
    """Data folder (+ licence) → one verified zip in dest_dir. BackupError / OSError if anything is not right; the
    caller deletes nothing unless this returns."""
    import zipfile
    from datetime import datetime
    from . import paths
    dest_dir = Path(dest_dir)
    if not dest_dir.is_dir():
        raise BackupError(f"Yedek klasörü yok: {dest_dir}")
    try:
        dest_dir.resolve().relative_to(home.resolve())
        raise BackupError("Yedek klasörü, silinecek veri klasörünün içinde olamaz")
    except ValueError:
        pass
    for db in home.glob("*.db"):                             # all committed data into the main file first
        if not paths._checkpointed(db):
            raise BackupError(f"Veritabanı kullanımda, yedeklenemedi: {db.name}")
    files = []
    for f in sorted(home.rglob("*")):
        if f.is_file() and not f.name.endswith("-shm") and not (f.name.endswith("-wal") and f.stat().st_size == 0):
            files.append((f, "data/" + f.relative_to(home).as_posix()))
    stamp = stamp or datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = dest_dir / f"WarehouseManagement-Backup-{stamp}.zip"
    part = dest.with_name(dest.name + ".part")
    expected = {}
    try:
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as z:
            for f, arc in files:
                z.write(f, arc)
                expected[arc] = f.stat().st_size
            if license_blob:
                z.writestr("license.bin", license_blob)
                expected["license.bin"] = len(license_blob)
            z.writestr("README.txt", _README)
        with zipfile.ZipFile(part) as z:                     # verify before anything is deleted
            bad = z.testzip()
            got = {i.filename: i.file_size for i in z.infolist()}
        if bad or any(got.get(arc) != size for arc, size in expected.items()):
            raise BackupError("Yedek doğrulanamadı; hiçbir şey silinmedi")
        os.replace(part, dest)
    finally:
        try:
            part.unlink(missing_ok=True)
        except OSError:
            pass
    return dest


def delete_data(home: Path, app_dir: Path | None = None) -> list[str]:
    """Deletes the data folder. Returns what could not be deleted (empty = everything is gone)."""
    import shutil
    if not home.exists():
        return []
    if not safe_data_dir(home, app_dir):
        return [str(home)]
    failed: list[str] = []
    shutil.rmtree(home, onerror=lambda _fn, path, _exc: failed.append(str(path)))
    return failed


def delete_settings() -> None:
    """Per-user preferences (theme, language, window state; also the registry copy of the activation)."""
    if sys.platform != "win32":
        return
    import winreg
    from .config import APP_ORG
    for org in (APP_ORG, LEGACY_ORG):
        _delete_reg_tree(winreg.HKEY_CURRENT_USER, "Software\\" + org)


# ------------------------------------------------------------------ dialog
KEEP, BACKUP, DELETE = "keep", "backup", "delete"


def _mb(size: int) -> str:
    return f"{size / 1048576:.1f} MB"


def make_dialog(app_dir: Path, home: Path, version: str):
    """The uninstall window: what happens to the data and the licence. `.mode` / `.backup_dir` after exec()."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel,
                                 QLineEdit, QRadioButton, QVBoxLayout)
    from .ui.app_icon import pixmap as app_pixmap
    from .ui.widgets import button, label

    dlg = QDialog()
    dlg.setWindowTitle("Depo Yönetimi'ni kaldır")
    dlg.setMinimumWidth(620)
    dlg.mode, dlg.backup_dir = KEEP, None
    root = QVBoxLayout(dlg)
    root.setContentsMargins(26, 22, 26, 20)
    root.setSpacing(14)

    head = QHBoxLayout()
    head.setSpacing(14)
    logo = QLabel()
    logo.setPixmap(app_pixmap(44))
    logo.setFixedSize(44, 44)
    head.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)
    col = QVBoxLayout()
    col.setSpacing(2)
    col.addWidget(label("Depo Yönetimi'ni kaldır", h1=True))
    sub = label(f"{version}  ·  {app_dir}", muted=True, wrap=True)
    col.addWidget(sub)
    head.addLayout(col, 1)
    root.addLayout(head)

    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setObjectName("sep")
    root.addWidget(line)
    root.addWidget(label("Verileriniz ve lisansınız ne olsun?", h2=True))

    group = QButtonGroup(dlg)
    radios = {}

    def option(mode, title, text):
        box = QVBoxLayout()
        box.setSpacing(3)
        rb = QRadioButton(title)
        f = rb.font()
        f.setBold(True)
        rb.setFont(f)
        group.addButton(rb)
        radios[mode] = rb
        box.addWidget(rb)
        desc = label(text, muted=True, wrap=True)
        desc.setContentsMargins(26, 0, 0, 0)
        box.addWidget(desc)
        root.addLayout(box)
        return box

    option(KEEP, "Verileri ve lisansı koru (önerilen)",
           "Yalnız program kaldırılır. Yeniden kurduğunuzda kaldığınız yerden, yeniden kod girmeden devam edersiniz.")
    bbox = option(BACKUP, "Yedekle, sonra sil",
                  "Veriler ve lisans tek bir zip dosyasına yedeklenir; yedek doğrulandıktan sonra bu bilgisayardan "
                  "silinir.")
    brow = QHBoxLayout()
    brow.setContentsMargins(26, 2, 0, 0)
    target = QLineEdit(str(_folder(0x05) or Path.home()))             # Documents
    target.setReadOnly(True)
    target.setMinimumHeight(34)
    pick = button("Klasör seç…", "archive")
    brow.addWidget(label("Yedek klasörü", muted=True))
    brow.addWidget(target, 1)
    brow.addWidget(pick)
    bbox.addLayout(brow)
    dbox = option(DELETE, "Verileri ve lisansı sil",
                  "Veritabanı, yedekler, günlükler, ayarlar ve cihaz etkinleştirmesi kalıcı olarak silinir. "
                  "Geri alınamaz.")
    sure = QCheckBox("Verilerin kalıcı olarak silineceğini anladım")
    sure.setContentsMargins(26, 0, 0, 0)
    srow = QHBoxLayout()
    srow.setContentsMargins(26, 2, 0, 0)
    srow.addWidget(sure)
    srow.addStretch(1)
    dbox.addLayout(srow)

    from .i18n import t as tr
    n, size = data_info(home)
    notes = QVBoxLayout()
    notes.setSpacing(2)
    notes.addWidget(label(tr("Veri klasörü:") + f" {home}  ·  {n} " + tr("dosya") + f", {_mb(size)}",
                          muted=True, wrap=True))
    ext = external_database(home)
    if ext is not None:
        notes.addWidget(label(tr("Veritabanı bu klasörün dışında:") + f" {ext}", muted=True, wrap=True))
        notes.addWidget(label("Paylaşılan veritabanına kaldırma sırasında dokunulmaz (yedeklenmez, silinmez).",
                              muted=True, wrap=True))
    root.addLayout(notes)

    btns = QHBoxLayout()
    btns.addStretch(1)
    cancel = button("Vazgeç")
    go = button("Kaldır", "trash", variant="primary")
    btns.addWidget(cancel)
    btns.addWidget(go)
    root.addLayout(btns)

    def mode():
        return next(m for m, rb in radios.items() if rb.isChecked())

    def sync():
        m = mode()
        target.setEnabled(m == BACKUP)
        pick.setEnabled(m == BACKUP)
        sure.setEnabled(m == DELETE)
        go.setEnabled(m != DELETE or sure.isChecked())
        go.setText({KEEP: "Kaldır", BACKUP: "Yedekle ve kaldır", DELETE: "Sil ve kaldır"}[m])
        go.setProperty("variant", "danger" if m == DELETE else "primary")     # deleting data: the red button
        go.style().unpolish(go)
        go.style().polish(go)

    def choose():
        d = QFileDialog.getExistingDirectory(dlg, "Yedek klasörü", target.text())
        if d:
            target.setText(str(Path(d)))

    def accept():
        dlg.mode = mode()
        dlg.backup_dir = Path(target.text()) if dlg.mode == BACKUP else None
        dlg.accept()

    radios[KEEP].setChecked(True)
    group.buttonToggled.connect(lambda *_: sync())
    sure.toggled.connect(lambda *_: sync())
    pick.clicked.connect(choose)
    cancel.clicked.connect(dlg.reject)
    go.clicked.connect(accept)
    sync()
    dlg.radios, dlg.sure, dlg.go, dlg.target = radios, sure, go, target      # for tests
    return dlg


def run() -> int:
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
    app = QApplication.instance() or QApplication(sys.argv[:1])
    from . import i18n
    i18n.install()
    from .i18n import t as tr
    from .config import APP_ORG, DATA_DIR, VERSION
    from .ui.app_icon import app_icon
    from .ui.theme import apply_theme
    app.setWindowIcon(app_icon())
    apply_theme(app, QSettings(APP_ORG, "WMS").value("theme", "light"))
    title = tr("Depo Yönetimi'ni kaldır")
    app_dir = install_dir()
    if app_dir is None:
        QMessageBox.warning(None, title, tr("Bu kopya kurulum programıyla kurulmamış; kaldırılacak bir kurulum yok."))
        return 1
    if other_instance_running():
        QMessageBox.warning(None, title, tr("Depo Yönetimi açık (bildirim alanında da olabilir). Önce uygulamadan "
                                            "çıkın, sonra yeniden deneyin."))
        return 1
    dlg = make_dialog(app_dir, DATA_DIR, VERSION)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return 1

    from . import license as lic
    from . import license_store as store
    device = lic.device_code()
    done: list[str] = []
    if dlg.mode == KEEP:
        store.keep_for_reinstall(device)
        done.append(tr("Verileriniz ve lisansınız korundu:") + f"\n{DATA_DIR}")
    else:
        if dlg.mode == BACKUP:
            try:
                z = backup_data(DATA_DIR, dlg.backup_dir, store.blob(device))
            except (BackupError, OSError) as e:
                QMessageBox.critical(None, title, tr("Yedek alınamadı; hiçbir şey silinmedi ve program kaldırılmadı.")
                                     + f"\n\n{i18n.t(str(e))}")
                return 1
            done.append(tr("Yedek alındı ve doğrulandı:") + f"\n{z}")
        failed = delete_data(DATA_DIR, app_dir)
        store.delete_all()
        delete_settings()
        if failed:
            done.append(tr("Bazı dosyalar silinemedi (kullanımda olabilir); elle silebilirsiniz:")
                        + "\n" + "\n".join(failed[:5]))
        else:
            done.append(tr("Veriler, ayarlar ve lisans bu bilgisayardan silindi."))
    done.append(tr("Tamam'a bastığınızda program kaldırılacak."))
    QMessageBox.information(None, title, "\n\n".join(done))

    if not start_regular_uninstaller(app_dir, silent=True):   # blocked by Smart App Control: remove it ourselves
        remove_registration(app_dir)
        remove_shortcuts()
        delete_folder_after_exit(app_dir)
    return 0
