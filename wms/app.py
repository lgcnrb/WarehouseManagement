# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Application entry: setup, login loop, theme and main window."""
import sys
import traceback
from datetime import datetime

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication, QMessageBox

from . import log as applog
from . import paths
from .config import APP_NAME, APP_ORG, DATA_DIR
from .db import health_check, init_db, make_engine
from .errors import DomainError, SchemaVersionError, guard_message
from .ui.theme import apply_theme

ERROR_LOG = DATA_DIR / paths.ERROR_LOG
_MUTEX = None


def _install_excepthook():
    """An uncaught exception must not close the app: it is shown to the user, details go to error.log.
    (PyQt6 terminates the app on an exception inside a slot if sys.excepthook is the default.)"""
    def hook(exc_type, exc, tb):
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        applog.get("hata").error("UNEXPECTED ERROR: %s\n%s", exc, text)
        try:
            ERROR_LOG.parent.mkdir(parents=True, exist_ok=True)
            with ERROR_LOG.open("a", encoding="utf-8") as f:
                f.write(f"\n--- {datetime.now():%Y-%m-%d %H:%M:%S} ---\n{text}")
        except OSError:
            pass
        if sys.__stderr__ is not None:               # a packaged (console-less) .exe has no stderr
            sys.__stderr__.write(text)
        if QApplication.instance() is not None:
            guard = guard_message(exc)
            if guard:                                 # a database guard stopped the operation: nothing was written
                QMessageBox.warning(None, APP_NAME, f"Veri koruması işlemi durdurdu, hiçbir şey kaydedilmedi:\n\n{guard}")
                return
            if isinstance(exc, DomainError):          # uncaught business-rule error: its message is enough
                QMessageBox.warning(None, APP_NAME, str(exc))
                return
            if "database is locked" in str(exc):     # another computer is writing at the same time (waited 15 s)
                QMessageBox.warning(None, APP_NAME, "Veritabanı şu an başka bir bilgisayardaki işlem nedeniyle meşgul.\n"
                                                    "İşleminiz kaydedilmedi; birkaç saniye sonra tekrar deneyin.")
                return
            QMessageBox.critical(None, APP_NAME, f"Beklenmeyen bir hata oluştu, işlem tamamlanmadı.\n\n{exc}\n\n"
                                                 f"Ayrıntılar: {ERROR_LOG}\n\nSürerse Ayarlar → Destek → "
                                                 f"'Destek paketi oluştur' ile paketi gönderin.")
    sys.excepthook = hook


_QUIET = ("QFont::setPointSize: Point size <= 0",)          # harmless warnings coming from inside Qt
_QT_HANDLER = None


def _quiet_qt_warnings():
    """Filters harmless internal Qt warnings from the console; every other message is written as is."""
    global _QT_HANDLER
    from PyQt6.QtCore import qInstallMessageHandler

    def handler(_mode, _ctx, msg):
        if not msg.startswith(_QUIET):
            try:
                sys.stderr.write(msg + "\n")
            except Exception:                    # noqa: BLE001 — a console-less package may have no stderr
                pass
    _QT_HANDLER = handler                        # keep it from being garbage-collected
    qInstallMessageHandler(handler)


def run(db_url: str | None = None, demo: bool = False, tray: bool = False) -> int:
    """tray=True: Windows start-up — starts with background tasks in the notification area, without a login window."""
    from .ui.app_icon import app_icon, set_windows_app_id
    set_windows_app_id()
    if sys.platform == "win32":                 # the installer / uninstaller detects a running app by this name
        import ctypes
        global _MUTEX
        _MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "WarehouseManagement_Running")
    import os                                    # keep the harmless colour-profile (ICC) warning out of the console
    rules = os.environ.get("QT_LOGGING_RULES", "")
    if "qt.gui.icc" not in rules:
        os.environ["QT_LOGGING_RULES"] = ";".join(r for r in (rules, "qt.gui.icc=false") if r)
    _quiet_qt_warnings()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setWindowIcon(app_icon())
    from . import i18n
    i18n.install()                               # UI language (Settings → Appearance → Language); Qt texts are translated in English
    from .ui.background import SingleInstance
    instance = SingleInstance()
    if instance.already_running():               # already running (e.g. in the background): bring it to the front, do not open a new copy
        return 0
    instance.listen()
    _install_excepthook()
    log = applog.setup()
    if getattr(sys, "frozen", False):            # start-up entry of versions up to 1.5.4 → new name / new exe
        from . import autostart
        if autostart.migrate_legacy():
            paths.migration_notes.append("start-up entry DepoYonetimi → WarehouseManagement")
    for note in paths.migration_notes:           # one-time move to the English data folder names (paths.py)
        log.info("DATA FOLDER MIGRATION | %s", note)
    apply_theme(app, QSettings(APP_ORG, "WMS").value("theme", "light"))
    from .ui.license_dialog import ensure_license
    if not ensure_license(tray):                 # device lock (only enforced in the packaged build): on a computer that is not
        log.warning("DEVICE LOCK | this computer is not activated, the app did not open")     # activated the database is
        return 4                                                                       # never opened
    engine = make_engine(db_url)
    from .config import VERSION
    log.info("APP STARTED | version=%s | database=%s%s", VERSION, engine.url.database,
             " | packaged" if getattr(sys, "frozen", False) else "")
    try:
        init_db(engine)
    except SchemaVersionError as e:
        log.error("SCHEMA VERSION | %s", e)
        QMessageBox.critical(None, APP_NAME, str(e))
        return 1
    from . import setup_config
    try:                                         # company name entered in the installer wizard (setup.ini)
        setup_config.apply_company(engine)
    except Exception:                            # noqa: BLE001 — never a reason not to start
        log.exception("SETUP CONFIG | company name could not be applied")
    problems = health_check(engine)
    if problems:
        log.error("HEALTH CHECK | %s", " / ".join(problems))
        QMessageBox.warning(None, APP_NAME, "Veritabanı kontrolünde sorun bulundu:\n\n• " + "\n• ".join(problems)
                            + f"\n\nYedekler: {DATA_DIR / paths.BACKUPS}\nSorun sürerse son sağlam yedeğe dönün.")
    if demo:
        from .db import session_scope
        from .services import auth, demo as demo_mod
        with session_scope(engine) as s:
            if auth.user_count(s) == 0:
                if demo == "fabrika":                  # large factory sample (takes a few minutes)
                    from .services.factory_demo import seed_factory
                    seed_factory(s)
                else:
                    demo_mod.seed_demo(s)
    # Backup, backup copy, email summary and stock alerts are background tasks (first round after a few seconds);
    # when the window is closed the app keeps running in the notification area (Settings → Run in background).
    from .ui.background import AppController
    ctrl = AppController(app, engine, start_hidden=tray)
    instance.activated.connect(ctrl.open_ui)
    ctrl.start()
    return app.exec()
