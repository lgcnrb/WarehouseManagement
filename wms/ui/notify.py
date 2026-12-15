# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Notification system.

- Notice: a single notification (kind, title, message, optional action button).
- NotificationCenter: notification history for the session; the same message arriving repeatedly is merged as ×N.
- ToastHost: cards stacked at the bottom right of the window (at most 4). They slide in, show a remaining-time bar,
  pause on hover, and have an action button and a close button.
- BellButton + NotificationPanel: bell with an unread-count badge in the top bar; click opens the history panel.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from PyQt6.QtCore import (QAbstractAnimation, QEasingCurve, QEvent, QObject, QPoint, QPropertyAnimation, QRectF,
                          Qt, QVariantAnimation, pyqtSignal)
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from . import icons, motion
from .theme import T, qcolor, scale_font

# kind → (colour tone, icon, default title)
KINDS = {
    "success": ("success", "check", "Tamamlandı"),
    "error": ("danger", "x", "İşlem yapılamadı"),
    "warning": ("warning", "alert", "Dikkat"),
    "info": ("primary", "info", "Bilgi"),
    "chat": ("primary", "chat", "Sohbet"),
}
DURATION = {"success": 3800, "info": 5500, "warning": 7500, "error": 9000, "chat": 8500}


@dataclass
class Notice:
    msg: str
    kind: str = "info"
    title: str = ""
    action: tuple[str, Callable] | None = None      # ("Button text", function to call)
    keep: bool = True                               # False: toast only, not written to the history (e.g. "Refreshed")
    ts: datetime = field(default_factory=datetime.now)
    read: bool = False
    count: int = 1

    def __post_init__(self):
        if self.kind not in KINDS:
            self.kind = "info"
        self.title = self.title or KINDS[self.kind][2]


def ago(ts: datetime, now: datetime | None = None) -> str:
    sec = ((now or datetime.now()) - ts).total_seconds()
    if sec < 60:
        return "şimdi"
    if sec < 3600:
        return f"{int(sec // 60)} dk önce"
    if sec < 86400 and ts.date() == (now or datetime.now()).date():
        return f"{int(sec // 3600)} sa önce"
    return ts.strftime("%d.%m %H:%M")


class NotificationCenter(QObject):
    changed = pyqtSignal()
    LIMIT = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self.items: list[Notice] = []

    def add(self, n: Notice) -> Notice:
        """Adds to the history. If the same kind + message comes again within 60 s, a counter goes up instead of a new
        record; the returned object is the record in the history (so the toast updates the same card)."""
        last = self.items[0] if self.items else None
        if last and last.kind == n.kind and last.msg == n.msg and (n.ts - last.ts).total_seconds() < 60:
            last.count += 1
            last.ts, last.read = n.ts, False
            self.changed.emit()
            return last
        self.items.insert(0, n)
        del self.items[self.LIMIT:]
        self.changed.emit()
        return n

    def unread(self) -> int:
        return sum(not n.read for n in self.items)

    def mark_all_read(self):
        if self.unread():
            for n in self.items:
                n.read = True
            self.changed.emit()

    def clear(self):
        self.items.clear()
        self.changed.emit()

    def remove(self, n: "Notice"):
        if n in self.items:
            self.items.remove(n)
            self.changed.emit()


def _badge(kind: str, size: int = 34) -> QLabel:
    tone, ic, _ = KINDS[kind]
    fg, soft = T.tone(tone)
    b = QLabel()
    b.setFixedSize(size, size)
    b.setAlignment(Qt.AlignmentFlag.AlignCenter)
    b.setPixmap(icons.pixmap(ic, fg, size // 2 + 1, 2.4))
    b.setStyleSheet(f"background:{soft}; border-radius:{size // 2}px;")
    return b


class ToastCard(QFrame):
    closed = pyqtSignal(object)
    WIDTH = 384

    def __init__(self, parent: QWidget, notice: Notice, brand: bool = False, duration: int | None = None):
        super().__init__(parent)
        self.notice = notice
        self._closing = False
        self.setObjectName("toastCard")
        self.setFixedWidth(self.WIDTH)
        self.fg = T.tone(KINDS[notice.kind][0])[0]
        c = T.c
        self.setStyleSheet(f"#toastCard {{ background:{c['surface']}; border:1px solid {c['border2']}; border-radius:8px; }}"
                           f"#toastCard QLabel {{ background:transparent; }}")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 14, 10, 16)
        lay.setSpacing(12)
        lay.addWidget(_badge(notice.kind), 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(3)
        if brand:                                               # desktop notification: which app it came from
            from ..config import APP_NAME
            from .app_icon import app_icon
            br = QHBoxLayout()
            br.setSpacing(6)
            ic = QLabel()
            ic.setPixmap(app_icon().pixmap(14, 14))
            br.addWidget(ic)
            name = QLabel(f"{APP_NAME}  ·  {notice.ts:%H:%M}")
            name.setStyleSheet(f"color:{c['faint']}; font-size:11px; font-weight:600;")
            br.addWidget(name)
            br.addStretch(1)
            col.addLayout(br)
            col.addSpacing(2)
        head = QHBoxLayout()
        head.setSpacing(6)
        self.title = QLabel(notice.title)
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setStyleSheet(f"font-weight:700; color:{c['text']};")
        self.counter = QLabel()
        self.counter.setStyleSheet(f"color:{self.fg}; font-weight:700; font-size:11px;")
        head.addWidget(self.title)
        head.addWidget(self.counter)
        head.addStretch(1)
        col.addLayout(head)
        self.text = QLabel(notice.msg)
        self.text.setTextFormat(Qt.TextFormat.PlainText)
        self.text.setWordWrap(True)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.text.setStyleSheet(f"color:{c['muted']};")
        if notice.kind == "chat" and notice.action:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.text.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            for widget in (self.title, self.text, self.counter):
                widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        col.addWidget(self.text)
        if notice.action:
            b = QPushButton(notice.action[0])
            b.setProperty("variant", "link")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(self._run_action)
            col.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addLayout(col, 1)
        x = QPushButton()
        x.setProperty("variant", "ghost")
        x.setIcon(icons.icon("x", c["faint"], 14))
        x.setFixedSize(26, 26)
        x.setToolTip("Kapat")
        x.setCursor(Qt.CursorShape.PointingHandCursor)
        x.clicked.connect(self.dismiss)
        lay.addWidget(x, 0, Qt.AlignmentFlag.AlignTop)
        sh = QGraphicsDropShadowEffect(self)
        sh.setBlurRadius(30)
        sh.setOffset(0, 8)
        sh.setColor(qcolor(c["shadow"], 70 if T.is_dark else 38))
        self.setGraphicsEffect(sh)
        self.life = QVariantAnimation(self)                    # remaining time (1 → 0)
        self.life.setStartValue(1.0)
        self.life.setEndValue(0.0)
        self.life.setDuration(duration or DURATION[notice.kind])
        self.life.valueChanged.connect(lambda _: self.update())
        self.life.finished.connect(self.dismiss)
        self.slide = QPropertyAnimation(self, b"pos", self)
        self.slide.setDuration(280)
        self.slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.adjustSize()

    def start(self):
        self.life.stop()
        self.life.start()

    def bump(self):
        """The same notification came again: counter ×N, timer restarts."""
        self.counter.setText(f"×{self.notice.count}")
        self.start()

    def enterEvent(self, e):                                    # do not close while being read
        if self.life.state() == QAbstractAnimation.State.Running:
            self.life.pause()
        super().enterEvent(e)

    def leaveEvent(self, e):
        if self.life.state() == QAbstractAnimation.State.Paused and not self._closing:
            self.life.resume()
        super().leaveEvent(e)

    def _run_action(self):
        if self._closing or self.notice.action is None:
            return
        fn = self.notice.action[1]
        self.dismiss()
        fn()

    def mouseReleaseEvent(self, event):  # noqa: N802
        if self.notice.kind == "chat" and self.notice.action and event.button() == Qt.MouseButton.LeftButton:
            event.accept()
            self._run_action()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qcolor(self.fg))
        p.drawRoundedRect(QRectF(1.5, 14, 4, self.height() - 28), 2, 2)          # left colour stripe
        if self.life.state() != QAbstractAnimation.State.Stopped:
            v = float(self.life.currentValue() or 0)
            w = (self.width() - 36) * v
            p.setBrush(qcolor(self.fg, 150))
            p.drawRoundedRect(QRectF(18, self.height() - 5, w, 2.5), 1.25, 1.25)  # remaining time
        p.end()

    def dismiss(self):
        if self._closing:
            return
        self._closing = True
        self.life.stop()
        self.closed.emit(self)

    def move_to(self, pt: QPoint, animate: bool = True):
        if animate and motion.enabled() and self.isVisible():
            self.slide.stop()
            self.slide.setStartValue(self.pos())
            self.slide.setEndValue(pt)
            self.slide.start()
        else:
            self.move(pt)


class ToastHost(QObject):
    """Card stack at the bottom right of the window; newest at the bottom."""
    MAX, MARGIN, GAP = 4, 24, 10

    def __init__(self, window: QWidget):
        super().__init__(window)
        self.w = window
        self.cards: list[ToastCard] = []
        window.installEventFilter(self)

    def active(self) -> list[ToastCard]:
        return [c for c in self.cards if not c._closing]

    def show(self, n: Notice) -> ToastCard:
        for c in self.active():
            if c.notice is n:                                   # merged notification: update the card
                c.bump()
                return c
        card = ToastCard(self.w, n)
        card.closed.connect(self._remove)
        bottom = self.w.height() - self.MARGIN - card.height()
        card.move(self.w.width() + 8 if motion.enabled() else self.w.width() - card.width() - self.MARGIN, bottom)
        card.show()
        card.raise_()
        self.cards.append(card)
        for old in self.active()[:-self.MAX]:
            old.dismiss()
        self._layout()
        card.start()
        return card

    def _remove(self, card: ToastCard):
        if card in self.cards:
            self.cards.remove(card)
        if motion.enabled() and card.isVisible():
            card.slide.stop()
            card.slide.setStartValue(card.pos())
            card.slide.setEndValue(QPoint(self.w.width() + 8, card.y()))
            card.slide.setDuration(220)
            card.slide.setEasingCurve(QEasingCurve.Type.InCubic)
            card.slide.finished.connect(card.deleteLater)
            card.slide.start()
        else:
            card.hide()
            card.deleteLater()
        self._layout()

    def _layout(self, animate: bool = True):
        x = self.w.width() - ToastCard.WIDTH - self.MARGIN
        y = self.w.height() - self.MARGIN
        for c in reversed(self.cards):
            y -= c.height()
            c.move_to(QPoint(x, y), animate)
            c.raise_()
            y -= self.GAP

    def clear(self):
        for c in list(self.active()):
            c.dismiss()

    def eventFilter(self, obj, ev):
        if obj is self.w and ev.type() == QEvent.Type.Resize:
            self._layout(False)
        return False


class DesktopToasts(QObject):
    """While the window is closed (app in the notification area): a notification at the bottom right of the screen in the
    app's own look. Instead of Windows' plain balloon: icon + app name, coloured kind badge, remaining-time bar,
    'Open' button; pauses on hover, does not steal focus, at most 3 cards stacked."""
    MAX, MARGIN, GAP, PAD = 3, 12, 0, 14
    LIFE = {"success": 6000, "info": 9000, "warning": 12000, "error": 15000, "chat": 10500}

    def __init__(self, on_open: Callable | None = None, parent=None):
        super().__init__(parent)
        self.on_open = on_open
        self.wins: list[QWidget] = []

    def show(self, title: str, msg: str, kind: str = "info") -> QWidget:
        n = Notice(msg, kind if kind in KINDS else "info", title,
                   ("Uygulamayı aç", self.on_open) if self.on_open else None)
        return self.present(n)

    def present(self, n: Notice) -> QWidget:
        w = QWidget(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        w.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        w.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        lay = QVBoxLayout(w)
        lay.setContentsMargins(self.PAD, self.PAD // 2, self.PAD, self.PAD + 6)     # room for the shadow
        card = ToastCard(w, n, brand=True, duration=self.LIFE[n.kind])
        lay.addWidget(card)
        card.closed.connect(lambda _c, w=w: self._remove(w))
        w.card = card
        w.adjustSize()
        self.wins.append(w)
        for old in [x for x in self.wins if not x.card._closing][:-self.MAX]:
            old.card.dismiss()
        self._layout()
        w.setWindowOpacity(0.0 if motion.enabled() else 1.0)
        w.show()
        if motion.enabled():
            a = QPropertyAnimation(w, b"windowOpacity", w)
            a.setDuration(220)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.start()
        card.start()
        return w

    def _remove(self, w: QWidget):
        if w in self.wins:
            self.wins.remove(w)
        if motion.enabled() and w.isVisible():
            a = QPropertyAnimation(w, b"windowOpacity", w)
            a.setDuration(200)
            a.setStartValue(w.windowOpacity())
            a.setEndValue(0.0)
            a.finished.connect(w.close)
            a.finished.connect(w.deleteLater)
            a.start()
        else:
            w.close()
            w.deleteLater()
        self._layout()

    def _layout(self):
        from PyQt6.QtGui import QGuiApplication
        scr = QGuiApplication.primaryScreen()
        if scr is None:
            return
        g = scr.availableGeometry()
        y = g.bottom() - self.MARGIN
        for w in reversed(self.wins):
            y -= w.height()
            w.move(g.right() - w.width() - self.MARGIN + self.PAD, y + self.PAD)
            y -= self.GAP

    def clear(self):
        for w in list(self.wins):
            w.card.dismiss()


class BellButton(QPushButton):
    def __init__(self, center: NotificationCenter, parent=None):
        super().__init__(parent)
        self.center = center
        self.setProperty("variant", "ghost")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Bildirimler")
        self.setFixedSize(38, 38)
        center.changed.connect(self.update)
        T.changed.connect(self._restyle)
        self._restyle()

    def _restyle(self):
        self.setIcon(icons.icon("bell", T.c["muted"], 20))

    def paintEvent(self, e):
        super().paintEvent(e)
        n = self.center.unread()
        if not n:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        txt = "9+" if n > 9 else str(n)
        w = 16 if len(txt) == 1 else 20
        r = QRectF(self.width() - w - 3, 3, w, 16)
        p.setPen(qcolor(T.c["surface"]))
        p.setBrush(qcolor(T.c["danger"]))
        p.drawRoundedRect(r, 8, 8)
        f = scale_font(self.font(), 0.78)
        f.setBold(True)
        p.setFont(f)
        p.setPen(qcolor(T.c.get("on_danger", "#FFFFFF")))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, txt)
        p.end()


class NotificationPanel(QFrame):
    """History panel opened by clicking the bell: Today / Earlier groups, close per row, shortcut to settings.
    Opening it marks notifications as read (the highlights stay visible for this opening)."""
    W, MAX_H = 420, 560

    def __init__(self, center: NotificationCenter, parent: QWidget, settings_cb=None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)      # real rounded corners
        self.center = center
        self.settings_cb = settings_cb
        self.setFixedWidth(self.W)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.card = QFrame()
        self.card.setObjectName("notifPanel")
        outer.addWidget(self.card)
        root = QVBoxLayout(self.card)
        root.setContentsMargins(1, 1, 1, 1)
        root.setSpacing(0)
        head = QWidget()
        head.setObjectName("notifHead")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(16, 12, 10, 12)
        self.head_lbl = QLabel("Bildirimler")
        self.head_lbl.setStyleSheet("font-size:15px; font-weight:700;")
        hl.addWidget(self.head_lbl)
        hl.addStretch(1)
        self.read_btn = QPushButton("Tümü okundu")
        self.clear_btn = QPushButton("Temizle")
        for b in (self.read_btn, self.clear_btn):
            b.setProperty("variant", "link")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            hl.addWidget(b)
        self.read_btn.clicked.connect(lambda: (center.mark_all_read(), self.populate()))
        self.clear_btn.clicked.connect(lambda: (center.clear(), self.populate()))
        root.addWidget(head)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        root.addWidget(self.scroll, 1)
        foot = QWidget()
        foot.setObjectName("notifFoot")
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(16, 8, 12, 10)
        self.hint = QLabel("")
        fl.addWidget(self.hint, 1)
        self.set_btn = QPushButton("Bildirim ayarları")
        self.set_btn.setProperty("variant", "link")
        self.set_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_btn.clicked.connect(self._open_settings)
        fl.addWidget(self.set_btn)
        root.addWidget(foot)
        self.foot = foot

    def _open_settings(self):
        self.close()
        if self.settings_cb:
            self.settings_cb()

    def populate(self):
        c = T.c
        self.setStyleSheet(
            f"#notifPanel {{ background:{c['surface']}; border:1px solid {c['border2']}; border-radius:8px; }}"
            f"#notifHead {{ border-bottom:1px solid {c['border']}; background:transparent; }}"
            f"#notifFoot {{ border-top:1px solid {c['border']}; background:transparent; }}"
            f"#notifFoot QLabel {{ color:{c['faint']}; font-size:11px; }}"
            f"#notifRow {{ border-bottom:1px solid {c['grid']}; background:transparent; }}"
            f"#notifRow:hover {{ background:{c['surface2']}; }}"
            f"#notifRow[unread=\"true\"] {{ background:{c['primary_soft']}; }}"
            f"QLabel#notifGroup {{ color:{c['faint']}; font-size:10px; font-weight:700; letter-spacing:1px;"
            f" padding:10px 16px 4px 16px; }}"
            f"#notifPanel QScrollArea, #notifBody {{ background:transparent; border:none; }}")
        self.set_btn.setVisible(self.settings_cb is not None)
        body = QWidget()
        body.setObjectName("notifBody")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        items = self.center.items
        unread = self.center.unread()
        self.head_lbl.setText("Bildirimler" + (f"  ·  {unread} yeni" if unread else ""))
        self.read_btn.setEnabled(bool(unread))
        self.clear_btn.setEnabled(bool(items))
        self.hint.setText(f"{len(items)} bildirim · bu oturumda" if items else "")
        if not items:
            box = QWidget()
            bl = QVBoxLayout(box)
            bl.setContentsMargins(16, 30, 16, 30)
            bl.setSpacing(8)
            ic = QLabel()
            ic.setPixmap(icons.pixmap("bell", c["faint"], 30))
            ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            e = QLabel("Henüz bildirim yok")
            e.setAlignment(Qt.AlignmentFlag.AlignCenter)
            e.setStyleSheet(f"color:{c['text']}; font-weight:600;")
            d = QLabel("İşlem sonuçları, stok uyarıları ve arka plan\ngörevlerinin sonuçları burada listelenir.")
            d.setAlignment(Qt.AlignmentFlag.AlignCenter)
            d.setStyleSheet(f"color:{c['faint']};")
            for w in (ic, e, d):
                bl.addWidget(w)
            lay.addWidget(box)
        now = datetime.now()
        group = None
        for n in items[:100]:
            g = "BUGÜN" if n.ts.date() == now.date() else "DAHA ÖNCE"
            if g != group:
                h = QLabel(g)
                h.setObjectName("notifGroup")
                lay.addWidget(h)
                group = g
            lay.addWidget(self._row(n, now))
        lay.addStretch(1)
        self.scroll.setWidget(body)
        body.adjustSize()
        head_h = self.head_lbl.parentWidget().sizeHint().height()
        foot_h = self.foot.sizeHint().height()
        need = head_h + foot_h + body.sizeHint().height() + 4
        self.setFixedHeight(min(self.MAX_H, max(160, need)))

    def _row(self, n: Notice, now: datetime) -> QFrame:
        c = T.c
        row = QFrame()
        row.setObjectName("notifRow")
        row.setProperty("unread", not n.read)
        rl = QHBoxLayout(row)
        rl.setContentsMargins(16, 10, 8, 10)
        rl.setSpacing(12)
        rl.addWidget(_badge(n.kind, 30), 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(2)
        top = QHBoxLayout()
        t = QLabel(n.title + (f"  ×{n.count}" if n.count > 1 else ""))
        t.setStyleSheet(f"font-weight:600; color:{c['text']};")
        tm = QLabel(ago(n.ts, now))
        tm.setStyleSheet(f"color:{c['faint']}; font-size:11px;")
        tm.setToolTip(n.ts.strftime("%d.%m.%Y %H:%M:%S"))
        top.addWidget(t, 1)
        top.addWidget(tm)
        col.addLayout(top)
        m = QLabel(n.msg)
        m.setWordWrap(True)
        m.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        m.setStyleSheet(f"color:{c['muted']};")
        col.addWidget(m)
        if n.action:
            b = QPushButton(n.action[0] + "  ›")
            b.setProperty("variant", "link")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, fn=n.action[1]: (self.close(), fn()))
            col.addWidget(b, 0, Qt.AlignmentFlag.AlignLeft)
        rl.addLayout(col, 1)
        x = QPushButton()
        x.setProperty("variant", "ghost")
        x.setIcon(icons.icon("x", c["faint"], 12))
        x.setFixedSize(22, 22)
        x.setToolTip("Bu bildirimi kaldır")
        x.setCursor(Qt.CursorShape.PointingHandCursor)
        x.clicked.connect(lambda _=False, it=n: (self.center.remove(it), self.populate()))
        rl.addWidget(x, 0, Qt.AlignmentFlag.AlignTop)
        return row

    def popup_at(self, anchor: QWidget):
        self.populate()
        g = anchor.mapToGlobal(QPoint(anchor.width(), anchor.height() + 6))
        self.move(g.x() - self.width(), g.y())
        self.show()
        self.center.mark_all_read()        # opened = seen (highlights stay for this opening)
