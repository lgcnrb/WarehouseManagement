# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Desktop side of the built-in web server: on / off and port per computer (QSettings — the database may be shared
by several PCs, only the chosen one serves), start / stop with the app, and a refresh of the open window after a write
from the web. Owned by AppController, so it keeps serving while the app runs in the notification area."""
from PyQt6.QtCore import QObject, QSettings, pyqtSignal

from .. import log as applog
from ..config import APP_ORG, DATA_DIR

_log = applog.get("web")
KEY_ON, KEY_PORT = "web/enabled", "web/port"
_INSTANCE: "WebControl | None" = None


def instance() -> "WebControl | None":
    """The running app's controller (None in tests / after the app object is gone)."""
    try:
        if _INSTANCE is not None:
            _INSTANCE.objectName()                      # raises RuntimeError if the Qt object was deleted
        return _INSTANCE
    except RuntimeError:
        return None


class WebControl(QObject):
    changed = pyqtSignal()                 # data written from the web (delivered in the GUI thread)
    status_changed = pyqtSignal()
    _ping = pyqtSignal()                   # emitted from a server thread → queued to the GUI thread

    def __init__(self, engine, parent=None):
        super().__init__(parent)
        global _INSTANCE
        _INSTANCE = self
        self.engine = engine
        self.server = None
        self.error = ""
        self._ping.connect(self.changed)

    # ---- settings (this computer) ----
    @staticmethod
    def enabled() -> bool:
        return str(QSettings(APP_ORG, "WMS").value(KEY_ON, "0")) == "1"

    @staticmethod
    def port() -> int:
        from ..web.server import DEFAULT_PORT
        try:
            return int(QSettings(APP_ORG, "WMS").value(KEY_PORT, DEFAULT_PORT))
        except (TypeError, ValueError):
            return DEFAULT_PORT

    def configure(self, on: bool, port: int):
        qs = QSettings(APP_ORG, "WMS")
        qs.setValue(KEY_ON, "1" if on else "0")
        qs.setValue(KEY_PORT, int(port))
        self.apply()

    # ---- life cycle ----
    def apply(self):
        """Starts / stops / restarts the server to match the settings."""
        want, port = self.enabled(), self.port()
        if self.server and (not want or self.server.port != port):
            self.stop()
        if want and not self.server:
            from ..web.server import WebServer
            srv = WebServer(self.engine, DATA_DIR, port, on_change=self._ping.emit)
            srv.label_pdf = render_labels                 # label drawing is Qt: injected, the web package stays Qt-free
            srv.label_preview = render_preview
            from .report_print import save_pdf
            srv.report_pdf = save_pdf
            from .label_render import print_to_queue
            srv.label_print = print_to_queue
            try:
                srv.start()
            except OSError as e:
                self.error = f"Web arayüzü başlatılamadı (port {port}): {e.strerror or e}"
                _log.error("WEB | %s", self.error)
                self.status_changed.emit()
                return
            self.server, self.error = srv, ""
        self.status_changed.emit()

    def stop(self):
        if self.server:
            self.server.stop()
            self.server = None
        self.status_changed.emit()

    @property
    def running(self) -> bool:
        return self.server is not None and self.server.running

    @property
    def urls(self) -> list[str]:
        return self.server.urls if self.running else []

    @property
    def fingerprint(self) -> str:
        return self.server.fingerprint if self.server else ""


def qr_pixmap(text: str, side: int):
    """QR of the web address (to open it on a phone by scanning)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QPainter, QPixmap
    from .label_render import draw_qr
    pm = QPixmap(side, side)
    pm.fill(Qt.GlobalColor.white)
    p = QPainter(pm)
    draw_qr(p, 6, 6, side - 12, text)
    p.end()
    return pm


_PDF_LOCK = __import__("threading").Lock()


def render_labels(template, items: list[dict], skip: int = 0) -> bytes:
    """Labels → PDF bytes with the desktop's label drawing (QPdfWriter + QPainter may paint outside the GUI thread;
    one at a time)."""
    import tempfile
    from pathlib import Path
    from .label_render import save_pdf
    with _PDF_LOCK, tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "labels.pdf"
        save_pdf(str(f), template, items, skip)
        return f.read_bytes()


def render_preview(template, item: dict, sheet: bool = False) -> bytes:
    """One label → PNG bytes (the desktop's label preview)."""
    from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
    from .label_render import preview, sheet_preview
    scale = min(420 / template.w_mm, 240 / template.h_mm)
    with _PDF_LOCK:
        img = sheet_preview(template, item, 0.74) if sheet else preview(template, item, scale)
        buf = QByteArray()
        dev = QBuffer(buf)
        dev.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(dev, "PNG")
        dev.close()
    return bytes(buf.data())
