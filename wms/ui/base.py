# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Page base, application context and table helpers."""
from contextlib import contextmanager
from dataclasses import dataclass
from PyQt6.QtCore import QEvent, QObject, Qt, pyqtSignal
from PyQt6.QtGui import QBrush
from PyQt6.QtWidgets import (QAbstractItemView, QBoxLayout, QFrame, QHBoxLayout, QHeaderView, QLabel, QTableView, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from .. import log as applog, units
from ..config import can

_log = applog.get("arayüz")
from ..db import session_scope
from .theme import T, qcolor
from .widgets import label


class Context(QObject):
    """Session context: database, signed-in user, signals between pages."""
    data_changed = pyqtSignal()
    toast = pyqtSignal(str, str)          # (message, kind) — for simple listeners / tests
    notified = pyqtSignal(object)         # notify.Notice — notification card + history
    navigate = pyqtSignal(str, dict)

    def __init__(self, engine, user: dict):
        super().__init__()
        self.engine, self.user = engine, user
        self.session_id: int | None = None            # this window's signed-in session (sessions.start)
        self.closing = False                          # the database was replaced: the app closes, no heartbeat

    def can(self, perm: str) -> bool:
        return can(self.user["role"], perm)

    @contextmanager
    def scope(self):
        """Database session; service calls inside it are checked against the signed-in user's role."""
        from .. import authz
        with authz.acting(self.user.get("role"), self.user.get("username", "")), session_scope(self.engine) as s:
            yield s

    @property
    def username(self) -> str:
        return self.user["username"]

    def notify(self, msg: str, kind: str = "info", title: str = "", action=None, keep: bool = True):
        """Sends a notification: card at the bottom right + notification history. action = ("Button", function)."""
        from .notify import Notice
        (_log.info if kind in ("success", "info") else _log.warning)(
            "%s | %s | %s", {"success": "BİLGİ", "info": "BİLGİ", "warning": "UYARI", "error": "HATA"}.get(kind, "BİLGİ"),
            self.user.get("username", "-"), msg)
        self.toast.emit(msg, kind)
        self.notified.emit(Notice(msg, kind, title, action, keep))

    def ok(self, msg: str, title: str = "", action=None, keep: bool = True):
        self.notify(msg, "success", title, action, keep)

    def fail(self, msg: str, title: str = "", action=None):
        self.notify(msg, "error", title, action)

    def warn(self, msg: str, title: str = "", action=None):
        self.notify(msg, "warning", title, action)

    def info(self, msg: str, title: str = "", action=None):
        self.notify(msg, "info", title, action)

    def save_file(self, write, ok_msg: str) -> bool:
        """Runs an operation that writes a file; gives a clear message if the file is open / locked or cannot be written."""
        from PyQt6.QtWidgets import QApplication
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            write()
        except PermissionError:
            self.fail("Dosya kaydedilemedi. Dosya Excel'de açıksa kapatın veya yazma izniniz olan başka bir klasör seçin.")
            return False
        except OSError as e:
            self.fail(f"Dosya kaydedilemedi: {e.strerror or e}")
            return False
        finally:
            QApplication.restoreOverrideCursor()
        self.ok(ok_msg)
        return True


class Page(QWidget):
    """Title + action buttons + content area. Refreshes automatically when data changes while visible."""
    title = "Sayfa"
    subtitle = ""

    def __init__(self, ctx: Context):
        super().__init__()
        self.setObjectName("page")
        self.ctx = ctx
        self._dirty = True
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(16)
        self._page_header = QFrame()
        self._page_header.setObjectName("pageHeader")
        head = QHBoxLayout(self._page_header)
        head.setContentsMargins(0, 0, 0, 10)
        title_row = QWidget()
        title = QHBoxLayout(title_row)
        title.setContentsMargins(0, 0, 0, 0)
        box = QVBoxLayout()
        box.setSpacing(2)
        self.h1 = label(self.title, h1=True)
        self.h1.setWordWrap(True)
        self.h_sub = label(self.subtitle, muted=True, wrap=True)   # wraps on small screens: the buttons keep their text
        box.addWidget(self.h1)
        box.addWidget(self.h_sub)
        need = self.h_sub.fontMetrics().horizontalAdvance(self.h_sub.text())
        self.h_sub.setMinimumWidth(min(240, need))      # many buttons must not squeeze it into a thin column
        title.addLayout(box, 1)
        from ..help import HELP
        self.help_btn = None
        if type(self).__name__ in HELP:                 # page help
            from .widgets import button
            hb = button("", "info", variant="ghost", tip="Bu sayfa nasıl kullanılır?")
            hb.clicked.connect(self.show_help)
            title.addWidget(hb, 0, Qt.AlignmentFlag.AlignTop)
            self.help_btn = hb
        from .widgets import flow_host
        act_host = flow_host(8, align_right=True)
        self.actions = act_host.layout()
        self._header_title = title_row
        self._header_actions = act_host
        head.addWidget(title_row, 1)
        head.addWidget(act_host)
        title_row.installEventFilter(self)
        act_host.installEventFilter(self)
        root.addWidget(self._page_header)
        self.body = QVBoxLayout()
        self.body.setSpacing(14)
        root.addLayout(self.body, 1)
        ctx.data_changed.connect(self._on_change)
        T.changed.connect(self._on_change)      # theme changed: items coloured from code are redrawn with the new colours

    def _on_change(self):
        self._dirty = True
        if self.isVisible():
            self.refresh()

    def showEvent(self, e):
        super().showEvent(e)
        self._fit_header()
        if self._dirty:
            self.refresh()

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        self._fit_header()

    def eventFilter(self, watched, event):  # noqa: N802
        if event.type() == QEvent.Type.LayoutRequest and watched in (self._header_title, self._header_actions):
            self._fit_header()
        return super().eventFilter(watched, event)

    def _fit_header(self):
        head = self._page_header.layout()
        margins = self.layout().contentsMargins()
        available = self.width() - margins.left() - margins.right()
        title_width = max(230, self._header_title.minimumSizeHint().width())
        required = title_width + self.actions.sizeHint().width() + 16
        already_stacked = head.direction() == QBoxLayout.Direction.TopToBottom
        # Keep the current arrangement across a small drag or fractional DPI rounding.
        threshold = required + (12 if already_stacked else 0)
        stack = (self.actions.sizeHint().width() > 0 and not self.h1.isHidden() and available < threshold)
        direction = QBoxLayout.Direction.TopToBottom if stack else QBoxLayout.Direction.LeftToRight
        if head.direction() != direction:
            head.setDirection(direction)
            head.setStretch(0, 0 if stack else 1)

    def refresh(self):
        self._dirty = False

    def embed(self):
        """Shown inside another page (a tab / section): no own title, subtitle or help; no outer margins. Its action
        buttons (if any) stay."""
        for w in (self.h1, self.h_sub, self.help_btn):
            if w is not None:
                w.hide()
        self._page_header.setObjectName("")
        self._page_header.layout().setContentsMargins(0, 0, 0, 0)
        self.layout().setContentsMargins(0, 0, 0, 0)

    def show_help(self):
        show_page_help(self)

    def open_with(self, **kw):
        """Navigation parameters from another page: search → the page's search box."""
        box = getattr(self, "search", None)
        if "search" in kw and box is not None and hasattr(box, "setText"):
            box.setText(kw["search"] or "")
            self._dirty = True


def show_page_help(page):
    """Page help (the ⓘ button): what the page is for and how to use it, in the app's theme, sized to its text, with
    a button that opens the full user guide."""
    from PyQt6.QtWidgets import QDialog, QTextBrowser
    from ..help import page_html
    from ..i18n import t
    from .widgets import button
    c = T.c
    css = (f"h2 {{ color:{c['text']}; font-size:17px; margin:0 0 6px 0; }}"
           f"h4 {{ color:{c['primary']}; font-size:13px; margin:14px 0 2px 0; }}"
           f"p {{ color:{c['text']}; font-size:13px; margin:0; line-height:145%; }}")
    dlg = QDialog(page)
    dlg.setWindowTitle(f"{t('Yardım')} — {t(page.title)}")
    lay = QVBoxLayout(dlg)
    lay.setContentsMargins(18, 16, 18, 14)
    lay.setSpacing(12)
    tb = QTextBrowser()
    tb.setFrameShape(QTextBrowser.Shape.NoFrame)
    tb.setStyleSheet(f"QTextBrowser {{ background:{c['surface']}; color:{c['text']}; border:1px solid {c['border']};"
                     " border-radius:8px; padding:12px; }")
    tb.document().setDefaultStyleSheet(css)
    tb.setHtml(page_html(type(page).__name__) or "")
    width = 600
    tb.document().setTextWidth(width - 36 - 26)
    tb.setFixedHeight(int(min(640, max(120, tb.document().size().height() + 30))))   # as tall as the text (scrolls if long)
    lay.addWidget(tb)
    row = QHBoxLayout()
    win = page.window()
    if hasattr(win, "show_manual"):
        g = button("Kullanım kılavuzunu aç", "list")
        g.clicked.connect(lambda: (dlg.accept(), win.show_manual()))
        row.addWidget(g)
    row.addStretch(1)
    ok = button("Kapat", variant="primary")
    ok.clicked.connect(dlg.accept)
    row.addWidget(ok)
    lay.addLayout(row)
    dlg.setFixedWidth(width)
    dlg.page_help_browser = tb                              # for tests
    dlg.exec()


PAPER = "QTextBrowser { background:#FFFFFF; color:#1A1F2C; border:1px solid #D0D5DD; border-radius:8px; padding:8px; }"


def show_guide(parent, title: str, md_path, run: bool = True):
    """Illustrated guide window (wms/ui/guide_view.py): section menu + search on the left, content in the app's theme.
    If a single-file HTML (docs/*.html) is next to it, an 'Open in browser' button appears. run=False: returns
    without opening (tests)."""
    from pathlib import Path
    from .guide_view import GuideDialog
    html = Path(md_path).with_suffix(".html")
    dlg = GuideDialog(parent, title, md_path, html if html.exists() else None)
    if run:
        dlg.setWindowState(dlg.windowState() | Qt.WindowState.WindowMaximized)   # full screen: screenshots at full size
        dlg.exec()
    return dlg


def show_html(parent, title: str, html: str, export: bool = False):
    """Help / guide window. export: 'Save as HTML' button."""
    from PyQt6.QtWidgets import QDialog, QTextBrowser
    from .widgets import button
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.resize(760, 640)
    lay = QVBoxLayout(dlg)
    tb = QTextBrowser()
    tb.setStyleSheet(PAPER)                      # readable in the dark theme too (the guide HTML uses dark text)
    tb.setOpenExternalLinks(True)
    tb.setHtml(html)
    lay.addWidget(tb, 1)
    row = QHBoxLayout()
    row.addStretch(1)
    if export:
        def save():
            from PyQt6.QtWidgets import QFileDialog
            path, _ = QFileDialog.getSaveFileName(dlg, "Kılavuzu kaydet", "Kullanim_Kilavuzu.html", "HTML (*.html)")
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(html)
        sv = button("HTML olarak kaydet…", "upload")
        sv.clicked.connect(save)
        row.addWidget(sv)
    c = button("Kapat", variant="primary")
    c.clicked.connect(dlg.accept)
    row.addWidget(c)
    lay.addLayout(row)
    dlg.exec()


# ---------------- tables ----------------
@dataclass
class Cell:
    text: str = ""
    tone: str | None = None      # success|warning|danger|primary|muted
    num: float | None = None     # sorting + right alignment
    bold: bool = False
    align: str | None = None     # left|right|center


class _Item(QTableWidgetItem):
    def __lt__(self, other):
        a, b = self.data(Qt.ItemDataRole.UserRole), other.data(Qt.ItemDataRole.UserRole)
        if a is not None and b is not None:
            return a < b
        return self.text().lower() < other.text().lower()


KEY_ROLE = Qt.ItemDataRole.UserRole + 1
MAX_AUTO_COL = 240          # upper limit for columns sized to their content
MIN_STRETCH_COL = 180       # the main (stretching) columns keep at least this much space


class _TableActions:
    """Table that redistributes its columns when the width changes. Shows an explanatory message when empty; context menu:
    copy row / table (pastes into Excel), export to Excel, fit columns. Ctrl+C copies the row."""
    empty_text = "Kayıt yok"

    def __init__(self, *a):
        super().__init__(*a)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        _fit_columns(self)

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.rowCount() == 0 and self.empty_text:
            from ..i18n import t
            from PyQt6.QtGui import QPainter
            p = QPainter(self.viewport())
            p.setPen(qcolor(T.c["faint"]))
            from .theme import scale_font
            p.setFont(scale_font(p.font(), 1.05))
            p.drawText(self.viewport().rect().adjusted(16, 16, -16, -16),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, t(self.empty_text))
            p.end()

    # ---- copy / export ----
    def headers(self) -> list[str]:
        model = self.model()
        return [model.headerData(c, Qt.Orientation.Horizontal) or ""
                for c in range(model.columnCount()) if not self.isColumnHidden(c)]

    def row_values(self, r: int) -> list[str]:
        model = self.model()
        return [self.cell_value(r, c) for c in range(model.columnCount()) if not self.isColumnHidden(c)]

    def as_tsv(self, rows: list[int] | None = None) -> str:
        rows = range(self.rowCount()) if rows is None else rows
        lines = ["\t".join(self.headers())] + ["\t".join(self.row_values(r)) for r in rows]
        return "\n".join(lines)

    def _copy(self, rows: list[int] | None):
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.as_tsv(rows))

    def keyPressEvent(self, e):
        from PyQt6.QtGui import QKeySequence
        if e.matches(QKeySequence.StandardKey.Copy):
            sel = sorted({i.row() for i in self.selectedIndexes()})
            if sel:
                return self._copy(sel)
        super().keyPressEvent(e)

    def cell_value(self, r: int, c: int) -> str:
        if r < 0 or c < 0:
            return ""
        val = self.model().index(r, c).data()
        return "" if val is None else str(val)

    def _copy_cell(self, r: int, c: int):
        from PyQt6.QtWidgets import QApplication
        text = self.cell_value(r, c)
        if text:
            QApplication.clipboard().setText(text)

    def _menu(self, pos):
        from PyQt6.QtWidgets import QMenu
        m = QMenu(self)
        r = self.rowAt(pos.y())
        c = self.columnAt(pos.x())
        if r >= 0:
            if c >= 0 and self.cell_value(r, c):
                m.addAction("Hücreyi kopyala", lambda: self._copy_cell(r, c))
            m.addAction("Satırı kopyala", lambda: self._copy([r]))
        selected = sorted({index.row() for index in self.selectedIndexes()})
        if len(selected) > 1:
            m.addAction("Seçili satırları kopyala", lambda: self._copy(selected))
        m.addAction(f"Tabloyu kopyala ({self.rowCount()} satır)", lambda: self._copy(None)).setEnabled(self.rowCount() > 0)
        m.addAction("Excel'e aktar…", self.export_excel).setEnabled(self.rowCount() > 0)
        m.addSeparator()
        m.addAction("Sütunları sığdır", lambda: _fit_columns(self))
        m.exec(self.viewport().mapToGlobal(pos))

    def export_excel(self, path: str | None = None) -> str | None:
        if path is None:
            from datetime import datetime
            from PyQt6.QtWidgets import QFileDialog
            path, _ = QFileDialog.getSaveFileName(self, "Excel'e aktar", f"tablo_{datetime.now():%Y%m%d_%H%M}.xlsx",
                                                  "Excel (*.xlsx)")
            if not path:
                return None
        from ..services.importer import _write
        rows = []
        for r in range(self.rowCount()):
            vals = []
            model = self.model()
            for c in range(model.columnCount()):
                if self.isColumnHidden(c):
                    continue
                index = model.index(r, c)
                num = index.data(Qt.ItemDataRole.UserRole)
                displayed = index.data()
                align = index.data(Qt.ItemDataRole.TextAlignmentRole) or 0
                vals.append(num if isinstance(num, (int, float)) and not isinstance(num, bool) and
                            align & Qt.AlignmentFlag.AlignRight else ("" if displayed is None else displayed))
            rows.append(vals)
        _write(path, "Tablo", self.headers(), rows)
        _log.info("TABLE EXCEL | %s rows → %s", len(rows), path)
        return path


class _Table(_TableActions, QTableWidget):
    pass


class _ModelTable(_TableActions, QTableView):
    def rowCount(self):
        return self.model().rowCount()

    def columnCount(self):
        return self.model().columnCount()


def make_model_table(model, stretch: int, keep: list[int]):
    table = _ModelTable()
    table.setModel(model)
    model.setParent(table)
    table.horizontalHeader().setResizeContentsPrecision(40)
    table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
    _configure_table(table, model.columnCount(), [stretch], {}, keep)
    _fit_columns(table)
    return table


def make_table(headers: list[str], stretch: int | list[int] | None = None, widths: dict[int, int] | None = None,
               min_height: int = 0, sort: tuple[int, Qt.SortOrder] = (0, Qt.SortOrder.AscendingOrder),
               keep: list[int] | None = None) -> QTableWidget:
    """stretch: main column(s) sharing the remaining width. The others open at content width (at most MAX_AUTO_COL);
    the user can widen them by hand. keep: columns never shortened even when space is tight (date, operation type,
    code etc.). sort: default sorting (column, direction)."""
    t = _Table(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    stretches = [stretch] if isinstance(stretch, int) else (stretch or [])
    _configure_table(t, len(headers), stretches, widths or {}, keep or [])
    t.sortByColumn(*sort)
    _fit_columns(t)
    if min_height:
        t.setMinimumHeight(min_height)
    return t


def _configure_table(t, columns, stretches, widths, keep):
    t.setMouseTracking(True)                       # highlight the row under the mouse (theme: item:hover)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(max(42, t.fontMetrics().height() + 16))
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setAlternatingRowColors(False)
    t.setShowGrid(False)
    t.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    t.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    t.setSortingEnabled(True)
    t.setWordWrap(False)
    t.horizontalHeader().setHighlightSections(False)
    t.horizontalHeader().setSortIndicatorShown(True)
    hdr = t.horizontalHeader()
    for i in range(columns):
        hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch if i in stretches else QHeaderView.ResizeMode.Interactive)
    for i, w in widths.items():
        hdr.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed)
        t.setColumnWidth(i, w)
    hdr.setMinimumSectionSize(56)
    t.setProperty("auto_cols", [i for i in range(columns) if i not in stretches and i not in widths])
    t.setProperty("stretch_cols", stretches)
    t.setProperty("keep_cols", keep)
    t.setProperty("fixed_cols", list(widths))


ID_HEADERS = ("Stok kodu", "IFS kodu", "Parti", "Parti kodu", "Adres", "Nereden", "Nereye")


def _id_headers() -> set[str]:
    from .. import i18n
    return {h for x in ID_HEADERS for h in (x, i18n.t(x))}


def _fit_columns(t: QTableWidget):
    """Size automatic columns to their content (at most MAX_AUTO_COL). If the total does not fit the table, shrink the
    automatic columns proportionally so the main columns keep MIN_STRETCH_COL (never below the header width)."""
    auto = t.property("auto_cols") or []
    if not auto:
        return
    hdr = t.horizontalHeader()
    keep = set(t.property("keep_cols") or [])
    ids = _id_headers()                         # codes are useless when cut: never shrink them (every table)
    keep |= {c for c in auto if t.model().headerData(c, Qt.Orientation.Horizontal) in ids}
    want, floor = {}, {}
    for c in auto:
        if t.isColumnHidden(c):
            continue
        head = hdr.sectionSizeHint(c)
        want[c] = min(max(t.sizeHintForColumn(c), head), MAX_AUTO_COL)
        floor[c] = want[c] if c in keep else min(want[c], max(head, 64))
    stretch = [c for c in (t.property("stretch_cols") or []) if not t.isColumnHidden(c)]
    fixed = sum(t.columnWidth(c) for c in (t.property("fixed_cols") or []) if not t.isColumnHidden(c))
    avail = t.viewport().width() - fixed
    budget = avail - MIN_STRETCH_COL * len(stretch)
    total = sum(want.values())
    if avail > 0 and total > budget:
        slack = sum(want[c] - floor[c] for c in want)
        k = min(1.0, (total - budget) / slack) if slack else 0
        want = {c: int(want[c] - (want[c] - floor[c]) * k) for c in want}
    for c, w in want.items():
        t.setColumnWidth(c, w)
    # If even shrinking is not enough, the main column is not squashed: fixed at a readable width, the table scrolls horizontally.
    squeeze = avail > 0 and sum(want.values()) + MIN_STRETCH_COL * len(stretch) > avail
    for c in stretch:
        if squeeze:
            hdr.setSectionResizeMode(c, QHeaderView.ResizeMode.Interactive)
            t.setColumnWidth(c, max(MIN_STRETCH_COL, min(t.sizeHintForColumn(c), 320)))
        elif hdr.sectionResizeMode(c) != QHeaderView.ResizeMode.Stretch:
            hdr.setSectionResizeMode(c, QHeaderView.ResizeMode.Stretch)


_ALIGN = {k: v | Qt.AlignmentFlag.AlignVCenter for k, v in (("left", Qt.AlignmentFlag.AlignLeft),
                                                          ("right", Qt.AlignmentFlag.AlignRight),
                                                          ("center", Qt.AlignmentFlag.AlignHCenter))}


def set_rows(t: QTableWidget, rows: list[list], keys: list | None = None, *, preserve_selection: bool = False):
    """rows: every cell is str | int | float | Cell. keys: value returned for each row on selection."""
    remembered = selected_key(t) if preserve_selection else None
    if preserve_selection:
        t.clearSelection()
    was_sorting = t.isSortingEnabled()
    t.setSortingEnabled(False)
    t.setUpdatesEnabled(False)                 # one repaint at the end, not one per cell (large lists)
    t.setRowCount(len(rows))
    brushes: dict[str, QBrush] = {}            # per call: the theme may have changed since the last fill
    bold = None
    user_role = Qt.ItemDataRole.UserRole
    try:
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                if isinstance(v, Cell):
                    cell = v
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    cell = Cell(text=units.fmt(v), num=v)
                else:
                    cell = Cell(text=str(v))
                it = _Item(cell.text)
                if cell.num is not None:
                    it.setData(user_role, cell.num)
                it.setTextAlignment(_ALIGN[cell.align or ("right" if cell.num is not None else "left")])
                if cell.tone:
                    br = brushes.get(cell.tone)
                    if br is None:
                        br = brushes[cell.tone] = QBrush(qcolor(T.tone(cell.tone)[0]))
                    it.setForeground(br)
                if cell.bold or cell.tone:
                    if bold is None:
                        bold = it.font()
                        bold.setBold(True)
                    it.setFont(bold)
                if c == 0 and keys is not None:
                    it.setData(KEY_ROLE, keys[r])
                if len(cell.text) > 24:          # if the column stays narrow, show the full text in the tooltip
                    it.setToolTip(cell.text)
                t.setItem(r, c, it)
    finally:
        t.setSortingEnabled(was_sorting)
        t.setUpdatesEnabled(True)
    _fit_columns(t)
    if remembered is not None:
        for row in range(t.rowCount()):
            if key_at(t, row) == remembered:
                t.selectRow(row)
                break


def selected_key(t: QTableWidget):
    rows = t.selectionModel().selectedRows()
    if not rows:
        return None
    return key_at(t, rows[0].row())


def key_at(t: QTableWidget, row: int):
    return t.model().index(row, 0).data(KEY_ROLE)


def empty_hint(parent_layout: QVBoxLayout, text: str) -> QLabel:
    lb = label(text, muted=True)
    lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
    parent_layout.addWidget(lb)
    return lb
