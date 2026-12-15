# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Running in the background.

- BackgroundJobs: runs every 15 minutes even without a session — daily backup, backup copy (network / USB), daily
  email summary, new critical-stock alert. Network jobs (email) run on a separate thread; the UI never freezes.
- Tray: notification-area icon and menu (Open · Check now · Exit), Windows notifications.
- SingleInstance: if the app is already running, a second start does not launch a new copy; it brings the running
  one to the front.
- AppController: the flow between login window / main window / notification area. Closing the window ends the
  session (security) but the app keeps doing its tasks in the notification area; 'Open' asks to sign in again.
"""
import sys
import getpass
from datetime import datetime

from PyQt6.QtCore import QObject, QSettings, QTimer, pyqtSignal, pyqtSlot

from .. import log as applog
from .. import paths
from ..config import APP_NAME, APP_ORG

_log = applog.get("arkaplan")
TICK_MS = 15 * 60 * 1000
SETTINGS = ("bg/enabled", "1")                 # keep running in the background when the window is closed (per computer)


def bg_enabled() -> bool:
    return str(QSettings(APP_ORG, "WMS").value(*SETTINGS)) == "1"


def set_bg_enabled(on: bool):
    QSettings(APP_ORG, "WMS").setValue(SETTINGS[0], "1" if on else "0")


# ---------------------------------------------------------------- jobs
def last_backup_time() -> datetime | None:
    """Time of the newest backup file (automatic or manual)."""
    from ..config import BACKUP_DIR
    files = paths.backup_files(BACKUP_DIR, recursive=True)
    return datetime.fromtimestamp(max(f.stat().st_mtime for f in files)) if files else None


class BackgroundJobs(QObject):
    notify = pyqtSignal(str, str, str)          # (title, message, kind: info | warning | error | success)
    status_changed = pyqtSignal()               # update the notification-area menu / icon
    _mail_result = pyqtSignal(bool, str)
    _weekly_result = pyqtSignal(bool, str)
    _backup_result = pyqtSignal(bool, str)
    update_found = pyqtSignal(dict)

    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        # the last status shown in the notification area
        self.status = {"last_tick": None, "crit_main": 0, "crit_small": 0, "expiring": 0, "expired": 0,
                       "integrity": 0, "backup_busy": False}
        self._backup_result.connect(self._backup_finished)
        self._weekly_result.connect(self._weekly_finished)
        self._mail_busy = False
        self._mail_retry_at: datetime | None = None
        self._known_crit: set | None = None    # only remembered in the first round (no flood of old alerts at start-up)
        self._last_integrity: datetime | None = None
        self._integrity_key: tuple = ()
        self.last_tick: datetime | None = None
        self._mail_result.connect(self._mail_finished)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def start(self, first_delay_ms: int = 3000):
        self.timer.start(TICK_MS)
        QTimer.singleShot(first_delay_ms, self.tick)

    def tick(self, manual: bool = False):
        """A single round: each step is independent; if one fails the others still run. manual: 'Check now' — consistency
        is also scanned at once and a short summary is shown at the end."""
        failed = []
        for name, fn in (("yedek", self._backup), ("tutarlılık", lambda: self._integrity(force_async=manual)),
                         ("stok", self._stock), ("son kullanma", self._expiry), ("e-posta", self._mail),
                         ("haftalık rapor", self._weekly), ("güncelleme", self._update)):
            try:
                fn()
            except Exception:                    # noqa: BLE001 — the background must never bring the app down
                _log.exception("BACKGROUND JOB ERROR | %s", name)
                failed.append(name)
        self.last_tick = datetime.now()
        self.status["last_tick"] = self.last_tick
        QSettings(APP_ORG, "WMS").setValue("bg/last", self.last_tick.strftime("%d.%m.%Y %H:%M"))
        self.status_changed.emit()
        if manual:
            st = self.status
            parts = [f"Kritik stok: {st['crit_main'] + st['crit_small']}",
                     f"SKT: {st['expiring']}" + (f" ({st['expired']} geçmiş)" if st["expired"] else ""),
                     f"Tutarlılık: {'sorun var' if st['integrity'] else 'sorun yok'}"]
            b = last_backup_time()
            if b:
                parts.insert(0, f"Son yedek: {b:%d.%m %H:%M}")
            if failed:
                parts.append("çalışmayan: " + ", ".join(failed))
            self.notify.emit("Kontrol tamamlandı", " · ".join(parts), "warning" if failed else "success")

    # ---- manual backup ----
    def backup_now(self):
        """Take a backup now (on a separate thread) and also update the backup copy if configured."""
        if self.status["backup_busy"]:
            return
        self.status["backup_busy"] = True
        self.status_changed.emit()
        import threading
        from ..config import DATA_DIR
        from ..db import auto_mirror, backup_database

        def work():
            try:
                dest = backup_database(self.engine, DATA_DIR / paths.BACKUPS)
                ok, msg = auto_mirror(self.engine, force=True)
                self._backup_result.emit(True, str(dest) + (f"\nKopya: {msg}" if ok else
                                                             f"\nKopya alınamadı: {msg}" if ok is False else ""))
            except Exception as e:               # noqa: BLE001
                self._backup_result.emit(False, str(e))
        threading.Thread(target=work, daemon=True, name="yedek").start()

    def _backup_finished(self, ok: bool, msg: str):
        self.status["backup_busy"] = False
        self.status_changed.emit()
        if ok:
            _log.info("MANUAL BACKUP | %s", msg.replace("\n", " | "))
        self.notify.emit("Yedek alındı" if ok else "Yedek alınamadı", msg, "success" if ok else "error")

    # ---- backup ----
    def _backup(self):
        from ..db import auto_backup, auto_mirror
        b = auto_backup(self.engine)
        if b:
            _log.info("AUTOMATIC BACKUP | %s", b)
        ok, msg = auto_mirror(self.engine)
        if ok is False:
            self.notify.emit("Yedek kopyası alınamadı", msg, "error")

    # ---- stock consistency (hourly) ----
    def _integrity(self, force: bool = False, force_async: bool = False):
        """Is ledger = stock table, are there negatives / a lot in two locations, is the database intact. Changes nothing;
        reports a problem immediately (if new). Repair is in Settings → Check stock consistency.
        force: immediately and synchronously (tests) · force_async: immediately, in the background (manual check)."""
        from datetime import timedelta
        from ..services import audit
        now = datetime.now()
        if not (force or force_async) and self._last_integrity and now - self._last_integrity < timedelta(hours=1):
            return
        self._last_integrity = now
        if force:                                          # manual / test: immediately
            return self._integrity_done(audit.audit_database(self.engine), None)
        from .worker import run_async                     # the hourly scan must not freeze the UI
        run_async(lambda: audit.audit_database(self.engine), self._integrity_done, self)

    def _integrity_done(self, findings, error):
        if error is not None:
            _log.error("CONSISTENCY CHECK DID NOT RUN | %s", error)
            return
        errors = [f for f in findings if f["severity"] == "error"]
        self.status["integrity"] = len(errors)
        self.status_changed.emit()
        key = tuple(sorted((f["code"], f["detail"]) for f in errors))
        if errors and key != self._integrity_key:
            _log.error("CONSISTENCY PROBLEM | %s", " / ".join(f"{f['title']}: {f['detail']}" for f in errors[:5]))
            self.notify.emit("Stok tutarlılık sorunu", f"{len(errors)} sorun: " + "; ".join(
                f["title"] for f in errors[:3]) + " — Ayarlar → Olası hataları denetle", "error")
        self._integrity_key = key

    # ---- stok ----
    def _stock(self):
        from ..config import WARNING_FACTOR
        from ..db import get_setting, session_scope
        from ..services import reports
        with session_scope(self.engine) as s:
            factor = float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
            crit = reports.critical_items(s, factor)
        now = {(c["product_id"], c["wh"]): c for c in crit
               if (c["wh"] == "ANA" and c["status"] == "KRİTİK") or (c["wh"] == "KUCUK" and c["status"] != "YETERLİ")}
        self.status["crit_main"] = sum(1 for w in now if w[1] == "ANA")
        self.status["crit_small"] = len(now) - self.status["crit_main"]
        if self._known_crit is None:
            self._known_crit = set(now)
            return
        new = [now[k] for k in now if k not in self._known_crit]
        self._known_crit = set(now)
        if new:
            names = ", ".join(f"{c['code']} ({c['qty']:g}/{c['min']:g})" for c in new[:4]) + \
                (f" +{len(new) - 4}" if len(new) > 4 else "")
            where = "ana depoda kritik" if all(c["wh"] == "ANA" for c in new) else "kritik / düşük seviyede"
            self.notify.emit("Stok uyarısı", f"{len(new)} ürün {where}: {names}", "warning")

    # ---- expiry (once a day) ----
    def _expiry(self):
        """The count is updated every round (shown in the menu); the notification once a day — not repeated even if the app
        is reopened on the same day (the day is kept in the settings)."""
        from ..db import session_scope
        from ..services import shelf_life
        with session_scope(self.engine) as s:
            rows = shelf_life.expiring(s)
        gone = sum(1 for r in rows if r["days_left"] < 0)
        self.status["expiring"], self.status["expired"] = len(rows), gone
        today = datetime.now().date().isoformat()
        qs = QSettings(APP_ORG, "WMS")
        if str(qs.value("bg/expiry_day", "")) == today:
            return
        qs.setValue("bg/expiry_day", today)
        if rows:
            self.notify.emit("Son kullanma", f"{len(rows)} partinin süresi " + (f"geçti / yaklaştı ({gone} geçmiş)"
                             if gone else "yaklaştı") + " — Raporlar → Son kullanma", "warning")

    # ---- weekly Excel report ----
    def _weekly(self):
        from ..db import session_scope
        from ..services import mailer
        if getattr(self, "_weekly_busy", False):
            return
        with session_scope(self.engine) as s:
            if not mailer.weekly_due(s):
                return
            cfg = mailer.load_config(s)
            subject, html, text, att = mailer.build_weekly(s)
        self._weekly_busy = True
        import threading

        def work():
            try:
                mailer.send(cfg, subject, html, text, attachments=att)
                self._weekly_result.emit(True, ", ".join(cfg["recipients"]))
            except Exception as e:               # noqa: BLE001
                self._weekly_result.emit(False, str(e))
        threading.Thread(target=work, daemon=True, name="haftalik").start()

    def _weekly_finished(self, ok: bool, msg: str):
        from ..db import session_scope
        from ..services import mailer
        self._weekly_busy = False
        if ok:
            with session_scope(self.engine) as s:
                mailer.mark_weekly_sent(s)
            self.notify.emit("Haftalık rapor gönderildi", msg, "info")
        else:
            self.notify.emit("Haftalık rapor gönderilemedi", msg + " — sonraki kontrolde yeniden denenecek", "warning")

    # ---- update (network folder) ----
    def _update(self):
        from ..db import get_setting, session_scope
        from ..services import updates
        with session_scope(self.engine) as s:
            folder = get_setting(s, "update_dir", "")
        new = updates.check(folder)
        if new and new["version"] != getattr(self, "_told_version", None):
            self._told_version = new["version"]
            self.update_found.emit(new)
            self.notify.emit("Yeni sürüm var", f"Sürüm {new['version']} güncelleme klasöründe. Ayarlar → Hakkında → "
                             "Güncelle ile kurabilirsiniz (veriler korunur).", "info")

    # ---- e-posta ----
    def _mail(self):
        from ..db import session_scope
        from ..services import mailer
        if self._mail_busy or (self._mail_retry_at and datetime.now() < self._mail_retry_at):
            return
        with session_scope(self.engine) as s:
            if not mailer.due(s):
                return
            cfg = mailer.load_config(s)
            subject, html, text, _n = mailer.build_summary(s)
        self._mail_busy = True
        import threading

        def work():
            try:
                mailer.send(cfg, subject, html, text)
                self._mail_result.emit(True, ", ".join(cfg["recipients"]))
            except Exception as e:               # noqa: BLE001 — the result is passed to the main thread
                self._mail_result.emit(False, str(e))
        threading.Thread(target=work, daemon=True, name="eposta").start()

    def _mail_finished(self, ok: bool, msg: str):
        from datetime import timedelta
        from ..db import session_scope
        from ..services import mailer
        self._mail_busy = False
        if ok:
            with session_scope(self.engine) as s:
                mailer.mark_sent(s)
            self._mail_retry_at = None
            self.notify.emit("Günlük özet gönderildi", msg, "info")
        else:
            self._mail_retry_at = datetime.now() + timedelta(hours=1)
            self.notify.emit("Günlük özet gönderilemedi", msg + " — 1 saat sonra yeniden denenecek", "warning")


# ---------------------------------------------------------------- single instance
class SingleInstance(QObject):
    """Single instance per Windows user. A second start sends 'show' to the running one and exits."""
    activated = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        from PyQt6.QtNetwork import QLocalServer
        self.name = f"WarehouseManagement-{getpass.getuser()}"
        self.server = QLocalServer(self)
        self.server.newConnection.connect(self._incoming)

    def already_running(self) -> bool:
        from PyQt6.QtNetwork import QLocalSocket
        sock = QLocalSocket()
        sock.connectToServer(self.name)
        if sock.waitForConnected(400):
            sock.write(b"show")
            sock.flush()
            sock.waitForBytesWritten(400)
            sock.disconnectFromServer()
            return True
        return False

    def listen(self):
        from PyQt6.QtNetwork import QLocalServer
        QLocalServer.removeServer(self.name)       # stale name left over from a previous crash
        self.server.listen(self.name)

    def _incoming(self):
        conn = self.server.nextPendingConnection()
        if conn is not None:
            conn.waitForReadyRead(300)
            conn.readAll()
            conn.disconnectFromServer()
        self.activated.emit()


# ---------------------------------------------------------------- notification area
class Tray(QObject):
    """Notification area: icon (coloured dot if there is a problem), status tooltip and menu:
    status lines · Open · Check now · Back up now · Mute for 1 hour · Exit."""
    open_requested = pyqtSignal()
    quit_requested = pyqtSignal()
    check_requested = pyqtSignal()
    backup_requested = pyqtSignal()
    MUTE_KEY = "bg/mute_until"

    def __init__(self, parent=None):
        super().__init__(parent)
        from PyQt6.QtWidgets import QMenu, QSystemTrayIcon
        from . import icons
        from .app_icon import app_icon
        self.icon = QSystemTrayIcon(app_icon(), self)
        self.icon.setToolTip(f"{APP_NAME} — arka planda çalışıyor")
        self.status: dict = {}
        self._level = None
        self.menu = QMenu()
        self.st_lines = [self.menu.addAction("") for _ in range(3)]       # status (not clickable)
        for a in self.st_lines:
            a.setEnabled(False)
        self.menu.addSeparator()
        self.menu.addAction(icons.icon("home", "#475467", 16), "Aç", self.open_requested.emit)
        self.menu.addAction(icons.icon("refresh", "#475467", 16), "Şimdi kontrol et (yedek · stok · e-posta)",
                            self.check_requested.emit)
        self.a_backup = self.menu.addAction(icons.icon("archive", "#475467", 16), "Şimdi yedek al",
                                            self.backup_requested.emit)
        self.a_mute = self.menu.addAction("1 saat sessize al (hata bildirimleri yine gelir)", self._toggle_mute)
        self.a_mute.setCheckable(True)
        self.menu.addSeparator()
        self.menu.addAction("Çıkış (arka plan görevleri de durur)", self.quit_requested.emit)
        self.menu.aboutToShow.connect(self._refresh_menu)
        self.icon.setContextMenu(self.menu)
        # the activated(ActivationReason) argument cannot be converted to Python in some PyQt6 versions ("unable to convert
        # a C++ 'QSystemTrayIcon::ActivationReason'") → connected to a slot without arguments; right click is told apart via the menu.
        self.icon.activated.connect(self._clicked)
        self.icon.messageClicked.connect(self.open_requested.emit)
        self._click_pending = False
        from .notify import DesktopToasts
        self.toasts = DesktopToasts(self.open_requested.emit, self)

    @staticmethod
    def available() -> bool:
        from PyQt6.QtWidgets import QSystemTrayIcon
        return QSystemTrayIcon.isSystemTrayAvailable()

    def show(self):
        self.icon.show()

    def hide(self):
        self.icon.hide()

    @pyqtSlot()
    def _clicked(self):
        """The icon was clicked (left / double / right). Shortly after, open the app unless the context menu is open;
        a double click is collapsed into one so it does not open twice."""
        if self._click_pending:
            return
        self._click_pending = True

        def go():
            self._click_pending = False
            if not self.menu.isVisible():
                self.open_requested.emit()
        QTimer.singleShot(250, go)

    # ---- status / mute ----
    def muted(self) -> bool:
        v = str(QSettings(APP_ORG, "WMS").value(self.MUTE_KEY, "") or "")
        try:
            return bool(v) and datetime.fromisoformat(v) > datetime.now()
        except ValueError:
            return False

    def _toggle_mute(self):
        from datetime import timedelta
        until = "" if self.muted() else (datetime.now() + timedelta(hours=1)).isoformat(timespec="minutes")
        QSettings(APP_ORG, "WMS").setValue(self.MUTE_KEY, until)
        self._refresh_menu()

    def _lines(self) -> list[str]:
        st = self.status
        t = st.get("last_tick")
        b = last_backup_time()
        crit = st.get("crit_main", 0) + st.get("crit_small", 0)
        return [f"Son kontrol: {t:%H:%M}" if t else "Son kontrol: henüz yok",
                f"Son yedek: {b:%d.%m.%Y %H:%M}" if b else "Son yedek: yok",
                f"Kritik stok: {crit} · SKT: {st.get('expiring', 0)}"
                + (" · TUTARLILIK SORUNU" if st.get("integrity") else "")]

    def _refresh_menu(self):
        for a, text in zip(self.st_lines, self._lines()):
            a.setText(text)
        busy = self.status.get("backup_busy")
        self.a_backup.setEnabled(not busy)
        self.a_backup.setText("Yedek alınıyor…" if busy else "Şimdi yedek al")
        m = self.muted()
        self.a_mute.setChecked(m)
        if m:
            until = str(QSettings(APP_ORG, "WMS").value(self.MUTE_KEY, ""))[11:16]
            self.a_mute.setText(f"Sessiz ({until}'e kadar) — açmak için tıklayın")
        else:
            self.a_mute.setText("1 saat sessize al (hata bildirimleri yine gelir)")

    def set_status(self, st: dict):
        """Last status of the background jobs: tooltip text and the coloured dot on the icon."""
        self.status = dict(st)
        self.icon.setToolTip(f"{APP_NAME}\n" + "\n".join(self._lines()))
        level = ("danger" if st.get("integrity") else
                 "warning" if st.get("crit_main") or st.get("expired") else None)
        if level != self._level:
            self._level = level
            self.icon.setIcon(self._badged(level))

    @staticmethod
    def _badged(level):
        """App icon; a coloured dot at the bottom right if there is a problem (orange: stock / expiry, red: consistency)."""
        from PyQt6.QtCore import QRectF
        from PyQt6.QtGui import QColor, QIcon, QPainter, QPen
        from .app_icon import app_icon
        if level is None:
            return app_icon()
        pm = app_icon().pixmap(64, 64)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#FFFFFF"), 4))
        p.setBrush(QColor("#F04438" if level == "danger" else "#F79009"))
        p.drawEllipse(QRectF(36, 36, 26, 26))
        p.end()
        return QIcon(pm)

    def message(self, title: str, msg: str, kind: str = "info"):
        """App-styled notification at the bottom right of the screen (otherwise a Windows balloon). Only errors while muted."""
        if kind != "error" and self.muted():
            _log.info("NOTIFICATION (muted) | %s | %s", title, msg)
            return
        try:
            self.toasts.show(title, msg, kind)
        except Exception:                                   # noqa: BLE001 — system balloon if the notification cannot be shown
            from PyQt6.QtWidgets import QSystemTrayIcon
            icon = {"error": QSystemTrayIcon.MessageIcon.Critical,
                    "warning": QSystemTrayIcon.MessageIcon.Warning}.get(kind, QSystemTrayIcon.MessageIcon.Information)
            self.icon.showMessage(title, msg, icon, 8000)


# ---------------------------------------------------------------- flow
class AppController(QObject):
    """Sign-in → main window; when the window closes (with background on) continue in the notification area."""

    def __init__(self, app, engine, start_hidden: bool = False, use_tray: bool | None = None):
        super().__init__()
        self.app, self.engine = app, engine
        self.win = None
        self._login_open = False
        self._told_tray = False
        self._missed: list[tuple] = []           # notifications received while the window was closed (time, title, message, kind)
        self.jobs = BackgroundJobs(engine, self)
        self.jobs.notify.connect(self._job_notice)
        from .web_control import WebControl            # built-in web UI (Settings → Notifications and background)
        self.web = WebControl(engine, self)
        self.web.changed.connect(self._web_changed)
        self.tray = Tray(self) if (Tray.available() if use_tray is None else use_tray) else None
        if self.tray:
            self.tray.open_requested.connect(self.open_ui)
            self.tray.quit_requested.connect(self.quit)
            self.tray.check_requested.connect(lambda: self.jobs.tick(manual=True))
            self.tray.backup_requested.connect(self.jobs.backup_now)
            self.jobs.status_changed.connect(lambda: self.tray.set_status(self.jobs.status))
            self.tray.show()
        self.app.setQuitOnLastWindowClosed(False)
        self.start_hidden = start_hidden

    def start(self):
        self.jobs.start()
        self.web.apply()
        self._idle = QTimer(self)                    # session timeout (Settings → Stock and audit → Session)
        self._idle.timeout.connect(self._check_idle)
        self._idle.start(30_000)
        from ..services.sessions import HEARTBEAT_S
        self._beat = QTimer(self)                    # one platform at a time: alive + was it taken over elsewhere?
        self._beat.timeout.connect(self._heartbeat)
        self._beat.start(HEARTBEAT_S * 1000)
        if not (self.start_hidden and self._keep_running()):
            self.open_ui()
        else:
            _log.info("STARTED IN BACKGROUND (Windows start-up)")

    # ---- windows ----
    def open_ui(self):
        if self.win is not None:
            self.win.showNormal()
            self.win.raise_()
            self.win.activateWindow()
            return
        if self._login_open:
            return
        from PyQt6.QtWidgets import QDialog
        from .base import Context
        from .login import LoginDialog
        from .main_window import MainWindow
        self._login_open = True
        try:
            dlg = LoginDialog(self.engine)
            ok = dlg.exec() == QDialog.DialogCode.Accepted
        finally:
            self._login_open = False
        if not ok:
            _log.info("NO SIGN-IN")
            if not self._keep_running():
                self.quit()
            return
        ctx = Context(self.engine, dlg.user)
        self._sid = ctx.session_id = getattr(dlg, "session_id", None)
        _log.info("SIGNED IN | %s (%s)", dlg.user["username"], dlg.user["role"])
        self.win = MainWindow(ctx, self.app)
        self.win.logout_requested.connect(self._logout)
        self.win.closed.connect(self._closed)
        self.win.show()
        QTimer.singleShot(600, self._deliver_missed)

    def _end_session(self, why: str):
        w, self.win = self.win, None
        sid, self._sid = getattr(self, "_sid", None), None
        if sid:
            try:
                from ..db import session_scope
                from ..services import sessions
                with session_scope(self.engine) as s:
                    sessions.end(s, sid, why)
            except Exception:                         # noqa: BLE001 — the window closes even if the database is gone
                _log.exception("SESSION END NOT RECORDED")
        if w is not None:
            _log.info("SESSION ENDED | %s · %s", w.ctx.username, why)
            w.closed.disconnect(self._closed)
            w.close()
            w.deleteLater()

    def _check_idle(self):
        """Ends the session if the computer has not been used for the configured time (waits while a confirmation dialog is open)."""
        if self.win is None or self.win.ctx.closing:
            return
        from PyQt6.QtWidgets import QApplication
        limit = idle_limit_min(self.engine)
        if not limit or QApplication.activeModalWidget() is not None:
            return
        idle = system_idle_seconds()
        if idle is None or idle < limit * 60:
            return
        user = self.win.ctx.username
        _log.warning("SESSION TIMEOUT | %s · idle for %s min", user, int(idle // 60))
        try:
            from ..db import session_scope
            from ..services.auth import audit
            with session_scope(self.engine) as s:
                audit(s, user, "LOGOUT", f"{limit} dk hareketsizlik: oturum kendiliğinden kapandı")
        except Exception:                                 # noqa: BLE001 — the session ends even if the audit cannot be written
            pass
        self._end_session("idle timeout")
        QTimer.singleShot(0, self.open_ui)

    def _heartbeat(self):
        sid = getattr(self, "_sid", None)
        if self.win is None or not sid or self.win.ctx.closing:
            return
        try:
            from ..db import session_scope
            from ..services import sessions
            with session_scope(self.engine) as s:
                alive = sessions.touch(s, sid)
                why = "" if alive else sessions.ended_reason(s, sid)
        except Exception:                             # noqa: BLE001 — a network hiccup must not sign the user out
            return
        if alive:
            return
        user = self.win.ctx.username
        _log.warning("SESSION TAKEN OVER | %s · %s", user, why)
        self._sid = None                              # already ended in the database
        self._end_session("taken over")
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(None, APP_NAME, f"Oturumunuz kapatıldı: {why or 'başka bir yerden giriş yapıldı'}.\n"
                                                "Kullanıcı aynı anda yalnız bir yerden girebilir.")
        QTimer.singleShot(0, self.open_ui)

    def _logout(self):
        self._end_session("signed out")
        QTimer.singleShot(0, self.open_ui)            # sign-in window again

    def _closed(self):
        self._end_session("window closed")
        if self._keep_running():
            if self.tray is not None and not self._told_tray:
                self._told_tray = True
                self.tray.message(APP_NAME, "Arka planda çalışmaya devam ediyor (yedek, e-posta özeti, stok "
                                            "uyarıları). Açmak için simgeye tıklayın; tamamen kapatmak için "
                                            "sağ tık → Çıkış.")
        else:
            self.quit()

    def _web_changed(self):
        """A write from the web: the open window shows it at once."""
        if self.win is not None:
            self.win.ctx.data_changed.emit()

    def _keep_running(self) -> bool:
        return self.web.running or (bg_enabled() and self.tray is not None)

    def quit(self):
        self._end_session("app closed")
        self.web.stop()
        if self.tray:
            self.tray.hide()
        _log.info("APP CLOSED")
        self.app.quit()

    # ---- background notifications ----
    def _job_notice(self, title: str, msg: str, kind: str):
        """In-app notification if the window is open and visible; otherwise a Windows notification."""
        if self.win is not None and self.win.isVisible() and not self.win.isMinimized():
            if kind != "warning" or title != "Stok uyarısı":       # the window already shows the stock alert
                self.win.ctx.notify(msg, kind if kind in ("info", "warning", "error", "success") else "info", title)
        else:
            # window closed: the desktop card is temporary → kept so it is not missed; goes into the bell history when the app opens
            self._missed.append((datetime.now(), title, msg, kind))
            del self._missed[:-50]
            if self.tray:
                self.tray.message(title, msg, kind)

    def _deliver_missed(self):
        """Adds notifications received while the window was closed to the newly opened window's history (unread); one summary card."""
        if not self._missed or self.win is None:
            return
        from .notify import Notice
        missed, self._missed = self._missed, []
        for ts, title, msg, kind in missed:
            self.win.notices.add(Notice(msg, kind if kind in ("info", "warning", "error", "success") else "info",
                                        title, ts=ts))
        worst = "error" if any(k == "error" for *_, k in missed) else \
            "warning" if any(k == "warning" for *_, k in missed) else "info"
        self.win.ctx.notify(f"Uygulama kapalıyken {len(missed)} bildirim geldi: "
                            + " · ".join(dict.fromkeys(t for _, t, _, _ in missed)) + " — ayrıntı için zile tıklayın",
                            worst, "Kaçırılan bildirimler", keep=False)
        toasts = getattr(self.tray, "toasts", None)
        if toasts is not None:
            toasts.clear()                        # the cards on the desktop are no longer needed


IDLE_DEFAULT_MIN = 30


def idle_limit_min(engine) -> int:
    """Session timeout (minutes); 0 = off."""
    from ..db import get_setting, session_scope
    try:
        with session_scope(engine) as s:
            return max(0, int(float(get_setting(s, "session_idle_min", str(IDLE_DEFAULT_MIN)) or 0)))
    except Exception:                                     # noqa: BLE001
        return IDLE_DEFAULT_MIN


def system_idle_seconds() -> float | None:
    """Time since the keyboard / mouse / scanner was last used (Windows). None if unknown."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
        return None
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0
