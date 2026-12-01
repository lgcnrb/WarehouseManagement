# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Custom-drawn components: cards, badges, charts, heat map, notifications."""
import math
import re
from datetime import date
from PyQt6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QValidator
from PyQt6.QtWidgets import (QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout, QLineEdit,
                             QPushButton, QScrollArea, QSizePolicy, QToolTip, QVBoxLayout, QWidget)

from .. import units
from . import icons
from .theme import T, qcolor


# ---------------- small helpers ----------------
def label(text="", muted=False, h1=False, h2=False, kpi=False, wrap=False) -> QLabel:
    lb = QLabel(text)
    for k, v in (("muted", muted), ("h1", h1), ("h2", h2), ("kpi", kpi)):
        if v:
            lb.setProperty(k, True)
    lb.setWordWrap(wrap)
    return lb


GAP = "\u2002"                         # between a button's icon and its text (Qt draws them touching)


class _IconTextButton(QPushButton):
    """Icon + text with a small gap; text() returns the text without it."""

    def __init__(self, text=""):
        super().__init__()
        self.setText(text)

    def setText(self, text):                  # noqa: N802 (Qt name)
        super().setText(GAP + text if text and not text.startswith(GAP) else text)

    def text(self):
        return super().text().lstrip(GAP)


class _ThemeButton(_IconTextButton):
    def __init__(self, text, name, variant, size):
        super().__init__(text)
        self._glyph = (name, variant, size)
        self._recolor()
        T.changed.connect(self._recolor)

    @pyqtSlot()
    def _recolor(self):
        name, variant, size = self._glyph
        role = {"primary": "on_primary", "danger": "danger", "link": "primary"}.get(variant, "muted")
        self.setIcon(icons.icon(name, T.c[role], size))


def button(text="", icon_name=None, variant="", tip="", icon_color=None, size=18) -> QPushButton:
    if icon_name and not icon_color:
        b = _ThemeButton(text, icon_name, variant, size)
    else:
        b = _IconTextButton(text) if icon_name else QPushButton(text)
    if variant:
        b.setProperty("variant", variant)
    if icon_name and icon_color:
        b.setIcon(icons.icon(icon_name, icon_color, size))
    if tip:
        b.setToolTip(tip)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


class QtySpin(QDoubleSpinBox):
    """Quantity box: shows no needless zeros (1 → "1", 2,5 → "2,5"); accepts both comma and dot.
    (The standard box with 3 decimals shows 1 as "1.000", which reads as one thousand in Turkish.)"""

    def textFromValue(self, v: float) -> str:
        return units.fmt(v, thousands=False)

    def _body(self, text: str) -> str:
        return text.removeprefix(self.prefix()).removesuffix(self.suffix()).strip()

    def valueFromText(self, text: str) -> float:
        try:
            return float(self._body(text).replace(",", ".") or 0)
        except ValueError:
            return self.value()

    def validate(self, text: str, pos: int):
        body = self._body(text)
        if body == "" or re.fullmatch(r"\d*([.,]\d*)?", body):
            return QValidator.State.Acceptable if body and body not in (",", ".") else QValidator.State.Intermediate, text, pos
        return QValidator.State.Invalid, text, pos


def qty_spin(unit: str | None = None, minimum: float = 0.0, maximum: float = 10_000_000):
    """Quantity box: integers for counted units (pcs…), decimals for measured units (kg, litre…)."""
    sp = QtySpin()
    sp.setRange(minimum, maximum)
    set_qty_unit(sp, unit)
    return sp


def set_qty_unit(sp, unit: str | None):
    dec = units.decimals_for(unit)
    if sp.decimals() != dec:
        v = sp.value()
        sp.setDecimals(dec)
        sp.setValue(v)
    sp.setSingleStep(1 if dec == 0 else 0.5)


class SearchEdit(QLineEdit):
    """Search box. `changed` is emitted once when typing stops (after 250 ms): no query on every key press."""
    changed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._timer = QTimer(self, singleShot=True, interval=250)
        self._timer.timeout.connect(self.apply_search)
        self.textChanged.connect(lambda _: self._timer.start())
        self.returnPressed.connect(self.apply_search)

    def apply_search(self):
        self._timer.stop()
        self.changed.emit(self.text())

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.text():
            self.clear()
            self.apply_search()
            event.accept()
        else:
            super().keyPressEvent(event)


def search_edit(placeholder="Ara…", width: int = 0):
    e = SearchEdit()
    e.setPlaceholderText(placeholder)
    e.setClearButtonEnabled(True)
    e.setMinimumHeight(38)
    e.addAction(icons.icon("search", T.c["faint"], 16), QLineEdit.ActionPosition.LeadingPosition)
    if width:
        e.setFixedWidth(width)
    return e


def repolish(w: QWidget):
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            clear_layout(item.layout())


class Badge(QLabel):
    def __init__(self, text="", tone="muted"):
        super().__init__(text)
        self.tone = tone
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.restyle()
        T.changed.connect(self.restyle)

    def set(self, text, tone):
        self.setText(text)
        self.tone = tone
        self.restyle()

    def restyle(self):
        fg, bg = T.tone(self.tone)
        self.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:9px; padding:3px 10px; font-weight:600; font-size:11px;")


class Card(QFrame):
    """Card with a title. Content goes into the `body` layout, top-right buttons into the `actions` layout."""
    def __init__(self, title="", subtitle=""):
        super().__init__()
        self.setObjectName("card")
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)
        head = QHBoxLayout()
        box = QVBoxLayout()
        box.setSpacing(1)
        self.title = QLabel(title)
        self.title.setObjectName("cardTitle")
        box.addWidget(self.title)
        self.sub = label(subtitle, muted=True, wrap=True)
        box.addWidget(self.sub)
        head.addLayout(box, 1)
        self.actions = QHBoxLayout()
        head.addLayout(self.actions)
        root.addLayout(head)
        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        root.addLayout(self.body, 1)
        # Visibility AFTER the labels are placed in the card: if a parentless widget is made visible, Qt briefly shows it
        # as a separate window (little windows flashing on screen during page switches).
        self.sub.setVisible(bool(subtitle))
        self.title.setVisible(bool(title))


class TileRow(QWidget):
    """Equal tiles in one row; when the row is too narrow for `min_w` each, they wrap into balanced rows
    (8 tiles → 4 + 4) instead of squeezing and cutting their values."""

    def __init__(self, tiles, min_w: int = 170, spacing: int = 14):
        super().__init__()
        self.tiles, self.min_w, self.cols = list(tiles), min_w, 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(spacing)
        self._place(len(self.tiles))

    def _place(self, cols: int):
        if cols == self.cols:
            return
        self.cols = cols
        for t in self.tiles:
            self.grid.removeWidget(t)
        for c in range(self.grid.columnCount()):
            self.grid.setColumnStretch(c, 0)
        for i, t in enumerate(self.tiles):
            self.grid.addWidget(t, i // cols, i % cols)
        for c in range(cols):
            self.grid.setColumnStretch(c, 1)

    def resizeEvent(self, e):                 # noqa: N802 (Qt name)
        n, sp = len(self.tiles), self.grid.spacing()
        if n:
            fit = max(1, (e.size().width() + sp) // (self.min_w + sp))
            rows = -(-n // min(n, fit))
            self._place(-(-n // rows))
        super().resizeEvent(e)


class KpiCard(QFrame):
    def __init__(self, title: str, icon_name: str, tone: str = "primary"):
        super().__init__()
        self.setObjectName("card")
        self.icon_name, self.tone = icon_name, tone
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)   # never taller than its content
        col = QVBoxLayout(self)
        col.setContentsMargins(16, 14, 16, 14)
        col.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(6)
        self.title = label(title, muted=True)
        self.title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.title.setWordWrap(True)                     # narrow cards: wrap to two lines instead of cutting the title
        self.title.setToolTip(title)
        top.addWidget(self.title, 1, Qt.AlignmentFlag.AlignTop)
        self.bubble = QLabel()
        self.bubble.setFixedSize(30, 30)
        self.bubble.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(self.bubble, 0, Qt.AlignmentFlag.AlignTop)
        col.addLayout(top)
        self.value = FitLabel("—")
        self.value.setProperty("kpi", True)
        self.value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.sub = label("")
        self.sub.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        col.addWidget(self.value)
        col.addWidget(self.sub)
        self.sub_tone = "muted"
        self.restyle()
        T.changed.connect(self.restyle)

    def set(self, value: str, sub: str = "", sub_tone: str = "muted"):
        import re
        from . import motion
        new = int(value.replace(".", "")) if re.fullmatch(r"\d{1,3}(\.\d{3})+|\d+", value or "") else None
        old = getattr(self, "_num", None)
        self._num = new
        if new is not None and old != new:            # integer value: count up from the old value to the new one
            fmt_int = lambda v: f"{int(round(v)):,}".replace(",", ".")
            motion.tween(self, old or 0, new, 450, lambda v: self.value.setText(fmt_int(v)))
        else:
            self.value.setText(value)
        self.value.setToolTip(value)
        self.sub.setToolTip(sub)                     # a narrow card may cut them
        self.sub.setText(sub)
        self.sub.setVisible(bool(sub))               # no empty line under the value (reports: more table rows)
        self.sub_tone = sub_tone
        self.restyle()

    def restyle(self):
        fg, bg = T.tone(self.tone)
        self.bubble.setStyleSheet(f"background:{bg}; border-radius:6px;")
        self.bubble.setPixmap(icons.pixmap(self.icon_name, fg, 16))
        self.sub.setStyleSheet(f"color:{T.tone(self.sub_tone)[0]}; font-size:12px; font-weight:500;")


class FlowLayout(QLayout):
    """A row that goes on in the next line when it does not fit: nothing is cut and nothing lies on top of something
    else. With enough room it looks like one normal row."""

    def __init__(self, parent=None, spacing: int = 6):
        super().__init__(parent)
        self._items: list = []
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(spacing)

    def addItem(self, item):                         # noqa: N802 (Qt names from here on)
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):                             # noqa: N802
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):                             # noqa: N802
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):                   # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self):                     # noqa: N802
        return True

    def heightForWidth(self, width):                 # noqa: N802
        return self._place(QRect(0, 0, width, 0), False)

    def setGeometry(self, rect):                     # noqa: N802
        super().setGeometry(rect)
        self._place(rect, True)

    def _shown(self):
        return [i for i in self._items if not i.isEmpty()]

    def sizeHint(self):                              # noqa: N802
        hints = [i.sizeHint() for i in self._shown()]
        return QSize(sum(h.width() for h in hints) + self.spacing() * max(0, len(hints) - 1),
                     max((h.height() for h in hints), default=0))

    def minimumSize(self):                           # noqa: N802
        sizes = [i.minimumSize() for i in self._shown()]
        return QSize(max((x.width() for x in sizes), default=0), max((x.height() for x in sizes), default=0))

    def _place(self, rect: QRect, move: bool) -> int:
        lines, used = [[]], 0
        for item in self._shown():
            fill = item.widget() is not None and bool(item.widget().property("flowFill"))   # takes the rest of its line
            want = item.minimumSize().width() if fill else item.sizeHint().width()
            w = max(min(want, rect.width()), item.minimumSize().width())
            if lines[-1] and used + self.spacing() + w > rect.width():
                lines.append([])
            used = w if not lines[-1] else used + self.spacing() + w
            lines[-1].append([item, w, fill])
        y = rect.y()
        for n, line in enumerate(lines):
            free = rect.width() - sum(w for _i, w, _f in line) - self.spacing() * (len(line) - 1)
            boxes, high = [], 0
            for item, w, fill in line:
                if fill and free > 0:
                    w, free = w + free, 0
                h = item.heightForWidth(w) if item.hasHeightForWidth() else item.sizeHint().height()
                boxes.append((item, w, h))
                high = max(high, h)
            x = rect.x()
            for item, w, h in boxes if move else ():
                item.setGeometry(QRect(QPoint(x, y + (high - h) // 2), QSize(w, h)))      # centred in its line
                x += w + self.spacing()
            y += high + (self.spacing() if n < len(lines) - 1 else 0)
        return y - rect.y()


def flow_host(spacing: int = 6) -> QWidget:
    """A widget with a FlowLayout whose height follows its width."""
    host = QWidget()
    FlowLayout(host, spacing)
    p = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
    p.setHeightForWidth(True)
    host.setSizePolicy(p)
    return host


class ElideLabel(QLabel):
    """One line; a text that does not fit ends with … and is whole in the tooltip. It never asks for width."""

    def __init__(self, text: str = "", weight: int = 600, tone: str = "text"):
        super().__init__(text)
        self.tone = tone
        self.setStyleSheet(f"font-weight:{weight};")
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _e):                        # noqa: N802
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        self.setToolTip("" if text == self.text() else self.text())
        p = QPainter(self)
        p.setPen(qcolor(T.c[self.tone]))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        p.end()


class FitLabel(QLabel):
    """A number that is always shown whole: in a narrow card the letters get smaller (a cut amount would be misread)."""
    MIN_PX = 9

    def fit_font(self) -> QFont:
        font = QFont(self.font())
        px = font.pixelSize() if font.pixelSize() > 0 else QFontMetrics(font).height()
        while px > self.MIN_PX and QFontMetrics(font).horizontalAdvance(self.text()) > self.contentsRect().width():
            px -= 1
            font.setPixelSize(px)
        return font

    def paintEvent(self, _e):                        # noqa: N802
        p = QPainter(self)
        p.setFont(self.fit_font())
        p.setPen(qcolor(T.c["text"]))
        p.drawText(self.contentsRect(), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.text())
        p.end()


class _ScrollColumn(QScrollArea):
    """Asks for the whole width of its content, so it normally scrolls only up and down."""

    def minimumSizeHint(self):                       # noqa: N802
        size = super().minimumSizeHint()
        if self.widget() is not None:
            size.setWidth(self.widget().minimumSizeHint().width() + self.verticalScrollBar().sizeHint().width())
        return size

    def eventFilter(self, obj, event):               # noqa: N802
        if obj is self.widget() and event.type() == QEvent.Type.LayoutRequest:
            self.updateGeometry()
        return super().eventFilter(obj, event)


def scroll_column(spacing: int = 12) -> tuple[QScrollArea, QVBoxLayout]:
    """A column that scrolls when the window is too low, instead of squeezing its boxes into each other."""
    area = _ScrollColumn()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    host = QWidget()
    host.setObjectName("scrollColumn")
    area.setStyleSheet("QScrollArea, #scrollColumn { background: transparent; }")
    col = QVBoxLayout(host)
    col.setContentsMargins(0, 0, 6, 0)
    col.setSpacing(spacing)
    area.setWidget(host)
    return area, col


def keep_text(btn: QPushButton) -> QPushButton:
    """The button is never narrower than its text; the boxes beside it give way."""
    btn.setSizePolicy(QSizePolicy.Policy.Minimum, btn.sizePolicy().verticalPolicy())
    return btn


class Segmented(QWidget):
    """Buttons of which one is chosen. They go on in the next line when the window is too narrow."""
    changed = pyqtSignal(str)

    def __init__(self, items: list[tuple[str, str]], current: str | None = None):
        super().__init__()
        lay = FlowLayout(self)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.buttons: dict[str, QPushButton] = {}
        for key, text in items:
            b = QPushButton(text.replace("&", "&&"))      # so '&' is not taken as a shortcut marker and lost
            b.setProperty("seg", True)
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.set_current(k))
            lay.addWidget(b)
            self.buttons[key] = b
            self._fit(b)
        self.current = current or items[0][0]
        self.set_current(self.current, emit=False)

    @staticmethod
    def _fit(b: QPushButton):
        """The selected button is drawn bold; size it for the bold text so the text is not cut off."""
        f = QFont(b.font())
        f.setBold(True)
        b.setMinimumWidth(QFontMetrics(f).horizontalAdvance(b.text()) + 40)

    def set_text(self, key: str, text: str):
        b = self.buttons[key]
        b.setText(text.replace("&", "&&"))
        self._fit(b)

    def set_current(self, key: str, emit=True):
        self.current = key
        for k, b in self.buttons.items():
            b.setChecked(k == key)
        if emit:
            self.changed.emit(key)


# ---------------- charts ----------------
def nice_max(v: float) -> float:
    if v <= 0:
        return 1
    exp = 10 ** math.floor(math.log10(v))
    for m in (1, 2, 2.5, 5, 10):
        if v / exp <= m:
            return m * exp
    return 10 * exp


class _Chart(QWidget):
    def __init__(self):
        super().__init__()
        T.changed.connect(self.update)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.progress = 1.0                # 0 → 1: bar / ring grow animation when data arrives

    def _grow(self):
        from . import motion

        def step(v):
            self.progress = v
            self.update()
        motion.tween(self, 0.0, 1.0, 420, step)

    def _painter(self) -> QPainter:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        return p

    def _font(self, size=11, bold=False) -> QFont:
        f = QFont(self.font())
        f.setPixelSize(size)
        f.setBold(bold)
        return f

    def _empty(self, p: QPainter, text="Veri yok"):
        p.setPen(qcolor(T.c["faint"]))
        p.setFont(self._font(12))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, text)


class TrendChart(_Chart):
    """Daily in / out line chart: smooth line, area fill, value box on hover."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(230)
        self.setMouseTracking(True)
        self.labels: list[date] = []
        self.series: list[tuple[str, list[float], str]] = []
        self.hover: int | None = None

    def set_data(self, labels: list[date], series: list[tuple[str, list[float], str]]):
        self.labels, self.series, self.hover = labels, series, None
        self.update()

    def _plot(self) -> QRectF:
        return QRectF(42, 34, self.width() - 42 - 14, self.height() - 34 - 28)

    def _x(self, i: int, r: QRectF) -> float:
        n = len(self.labels)
        return r.left() + (r.width() * i / (n - 1) if n > 1 else r.width() / 2)

    def mouseMoveEvent(self, e):
        r, n = self._plot(), len(self.labels)
        if n > 1 and r.adjusted(-10, -10, 10, 10).contains(e.position()):
            self.hover = min(n - 1, max(0, round((e.position().x() - r.left()) / r.width() * (n - 1))))
        else:
            self.hover = None
        self.update()

    def leaveEvent(self, e):
        self.hover = None
        self.update()

    def paintEvent(self, e):
        p = self._painter()
        if not self.labels or not any(any(s[1]) for s in self.series):
            return self._empty(p, "Bu aralıkta hareket yok")
        r, n, c = self._plot(), len(self.labels), T.c
        top = nice_max(max(max(s[1]) for s in self.series))
        # grid + y labels
        p.setFont(self._font(11))
        for i in range(5):
            y = r.bottom() - r.height() * i / 4
            p.setPen(QPen(qcolor(c["grid"]), 1))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
            p.setPen(qcolor(c["faint"]))
            p.drawText(QRectF(0, y - 9, r.left() - 8, 18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{top * i / 4:g}")
        # x labels
        step = max(1, n // 7)
        for i in range(0, n, step):
            p.setPen(qcolor(c["faint"]))
            p.drawText(QRectF(self._x(i, r) - 24, r.bottom() + 6, 48, 16), Qt.AlignmentFlag.AlignCenter, self.labels[i].strftime("%d.%m"))
        # series
        for name, vals, color in self.series:
            pts = [QPointF(self._x(i, r), r.bottom() - r.height() * v / top) for i, v in enumerate(vals)]
            path = QPainterPath(pts[0])
            for a, b in zip(pts, pts[1:]):
                mx = (a.x() + b.x()) / 2
                path.cubicTo(QPointF(mx, a.y()), QPointF(mx, b.y()), b)
            area = QPainterPath(path)
            area.lineTo(QPointF(pts[-1].x(), r.bottom()))
            area.lineTo(QPointF(pts[0].x(), r.bottom()))
            area.closeSubpath()
            g = QLinearGradient(0, r.top(), 0, r.bottom())
            g.setColorAt(0, qcolor(color, 70))
            g.setColorAt(1, qcolor(color, 0))
            p.fillPath(area, g)
            p.setPen(QPen(qcolor(color), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        # legend
        x = r.left()
        for name, vals, color in self.series:
            p.setBrush(qcolor(color))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(x + 5, 14), 5, 5)
            p.setPen(qcolor(c["muted"]))
            p.setFont(self._font(12))
            p.drawText(QRectF(x + 15, 5, 120, 18), Qt.AlignmentFlag.AlignVCenter, f"{name} ({sum(vals):g})")
            x += 15 + QFontMetrics(self._font(12)).horizontalAdvance(f"{name} ({sum(vals):g})") + 18
        # hover
        if self.hover is not None:
            i = self.hover
            hx = self._x(i, r)
            p.setPen(QPen(qcolor(c["border2"]), 1, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(hx, r.top()), QPointF(hx, r.bottom()))
            lines = [self.labels[i].strftime("%d.%m.%Y")] + [f"{nm}: {vs[i]:g}" for nm, vs, _ in self.series]
            for nm, vs, color in self.series:
                p.setBrush(qcolor(c["surface"]))
                p.setPen(QPen(qcolor(color), 2.2))
                p.drawEllipse(QPointF(hx, r.bottom() - r.height() * vs[i] / top), 4.5, 4.5)
            fm = QFontMetrics(self._font(12))
            w = max(fm.horizontalAdvance(t) for t in lines) + 20
            h = 14 + 17 * len(lines)
            bx = hx + 12 if hx + 12 + w < self.width() else hx - 12 - w
            box = QRectF(bx, r.top() + 4, w, h)
            p.setPen(QPen(qcolor(c["border2"]), 1))
            p.setBrush(qcolor(c["surface"]))
            p.drawRoundedRect(box, 8, 8)
            p.setFont(self._font(12))
            for k, t in enumerate(lines):
                p.setPen(qcolor(c["text"] if k else c["muted"]))
                p.drawText(QRectF(box.left() + 10, box.top() + 7 + 17 * k, w - 12, 17), Qt.AlignmentFlag.AlignVCenter, t)


class DonutChart(_Chart):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(200)
        self.items: list[tuple[str, float]] = []
        self.center_label = "toplam"

    def set_data(self, items: list[tuple[str, float]], center_label="toplam"):
        changed = items != self.items
        self.items, self.center_label = items, center_label
        if changed:
            self._grow()
        self.update()

    def paintEvent(self, e):
        p = self._painter()
        if not self.items:
            return self._empty(p)
        c, cols, total = T.c, T.c["chart"], sum(v for _, v in self.items)
        size = min(self.height() - 8, self.width() * 0.46)
        ring = QRectF(6 + 11, (self.height() - size) / 2 + 11, size - 22, size - 22)
        start = 90 * 16
        for i, (nm, v) in enumerate(self.items):
            span = -int(v / total * 360 * 16 * self.progress)
            p.setPen(QPen(qcolor(cols[i % len(cols)]), 22, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
            p.drawArc(ring, start, span + (24 if len(self.items) > 1 else 0))
            start += span
        p.setPen(qcolor(c["text"]))
        p.setFont(self._font(22, True))
        p.drawText(ring, Qt.AlignmentFlag.AlignCenter, f"{total:,.0f}".replace(",", "."))
        p.setPen(qcolor(c["muted"]))
        p.setFont(self._font(11))
        p.drawText(ring.adjusted(0, 36, 0, 36), Qt.AlignmentFlag.AlignCenter, self.center_label)
        # legend
        lx, row_h = size + 28, 24
        y = max(4, (self.height() - row_h * min(len(self.items), 7)) / 2)
        fm = QFontMetrics(self._font(12))
        for i, (nm, v) in enumerate(self.items[:7]):
            p.setBrush(qcolor(cols[i % len(cols)]))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(QRectF(lx, y + 7, 10, 10), 3, 3)
            p.setFont(self._font(12))
            p.setPen(qcolor(c["text"]))
            pct = f"{v / total * 100:.0f}%"
            avail = self.width() - lx - 22 - 44
            p.drawText(QRectF(lx + 18, y, avail, row_h), Qt.AlignmentFlag.AlignVCenter, fm.elidedText(nm, Qt.TextElideMode.ElideRight, int(avail)))
            p.setPen(qcolor(c["muted"]))
            p.drawText(QRectF(self.width() - 52, y, 46, row_h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, pct)
            y += row_h


class HBarChart(_Chart):
    ROW = 30

    def __init__(self, color_idx=0):
        super().__init__()
        self.items: list[tuple[str, float]] = []
        self.color_idx = color_idx
        self.setMinimumHeight(60)

    def set_data(self, items: list[tuple[str, float]]):
        changed = items != self.items
        self.items = items
        self.setMinimumHeight(max(60, len(items) * self.ROW + 4))
        if changed:
            self._grow()
        self.update()

    def paintEvent(self, e):
        p = self._painter()
        if not self.items:
            return self._empty(p)
        c = T.c
        mx = max(v for _, v in self.items) or 1
        lw = int(self.width() * 0.40)
        fm = QFontMetrics(self._font(12))
        for i, (nm, v) in enumerate(self.items):
            y = i * self.ROW + 2
            p.setFont(self._font(12))
            p.setPen(qcolor(c["text"]))
            p.drawText(QRectF(0, y, lw - 8, self.ROW), Qt.AlignmentFlag.AlignVCenter, fm.elidedText(nm, Qt.TextElideMode.ElideRight, lw - 10))
            track = QRectF(lw, y + 9, self.width() - lw - 46, 12)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(qcolor(c["grid"]))
            p.drawRoundedRect(track, 6, 6)
            p.setBrush(qcolor(c["chart"][(self.color_idx + (i if self.color_idx < 0 else 0)) % len(c["chart"])]))
            p.drawRoundedRect(QRectF(track.left(), track.top(), max(10, track.width() * v / mx * self.progress),
                                     track.height()), 6, 6)
            p.setPen(qcolor(c["muted"]))
            p.drawText(QRectF(self.width() - 40, y, 40, self.ROW), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, units.fmt(v))


class HeatGrid(_Chart):
    """Shelf occupancy map: row letter × bay number."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(170)
        self.setMouseTracking(True)
        self.data: dict = {"rows": [], "bays": [], "cells": {}}
        self._rects: list[tuple[QRectF, str]] = []

    def set_data(self, data: dict):
        self.data = data
        self.update()

    def mouseMoveEvent(self, e):
        for rect, tip in self._rects:
            if rect.contains(e.position()):
                QToolTip.showText(e.globalPosition().toPoint(), tip, self)
                return
        QToolTip.hideText()

    def paintEvent(self, e):
        p = self._painter()
        rows, bays, cells = self.data["rows"], self.data["bays"], self.data["cells"]
        self._rects = []
        if not rows:
            return self._empty(p, "Raf adresi tanımlı değil")
        c = T.c
        gap, left, top = 5, 22, 20
        cw = min(60, (self.width() - left) / len(bays) - gap)
        ch = min(46, (self.height() - top - 24) / len(rows) - gap)
        base, hi = QColor(c["grid"]), QColor(c["primary"])
        mx = max((v["qty"] for v in cells.values()), default=1) or 1
        p.setFont(self._font(11))
        for j, b in enumerate(bays):
            p.setPen(qcolor(c["faint"]))
            p.drawText(QRectF(left + j * (cw + gap), 0, cw, top), Qt.AlignmentFlag.AlignCenter, str(b))
        for i, rw in enumerate(rows):
            y = top + i * (ch + gap)
            p.setPen(qcolor(c["faint"]))
            p.drawText(QRectF(0, y, left - 4, ch), Qt.AlignmentFlag.AlignCenter, rw)
            for j, b in enumerate(bays):
                cell = cells.get((rw, b))
                rect = QRectF(left + j * (cw + gap), y, cw, ch)
                if not cell:
                    continue
                t = 0 if cell["qty"] == 0 else 0.25 + 0.75 * cell["qty"] / mx
                col = QColor(int(base.red() + (hi.red() - base.red()) * t), int(base.green() + (hi.green() - base.green()) * t),
                             int(base.blue() + (hi.blue() - base.blue()) * t))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(col)
                p.drawRoundedRect(rect, 6, 6)
                if cell["qty"]:
                    p.setPen(QColor("#FFFFFF") if t > 0.55 else qcolor(c["text"]))
                    p.drawText(rect, Qt.AlignmentFlag.AlignCenter, units.fmt(cell["qty"]))
                self._rects.append((rect, f"{rw}{b}: {units.fmt(cell['qty'])} ·{cell['filled']}/{cell['levels']} kat dolu · {cell['items']} kalem"))
        # colour scale
        y = self.height() - 14
        p.setFont(self._font(11))
        p.setPen(qcolor(c["faint"]))
        p.drawText(QRectF(left, y - 4, 40, 16), Qt.AlignmentFlag.AlignVCenter, "Boş")
        g = QLinearGradient(left + 36, 0, left + 136, 0)
        g.setColorAt(0, base)
        g.setColorAt(1, hi)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(QRectF(left + 36, y, 100, 7), 3, 3)
        p.setPen(qcolor(c["faint"]))
        p.drawText(QRectF(left + 142, y - 4, 40, 16), Qt.AlignmentFlag.AlignVCenter, "Dolu")
