# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Main window: sidebar, top bar and page stack."""
import importlib
from datetime import datetime
from PyQt6.QtCore import QPoint, QSettings, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QPushButton, QToolButton,
                             QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from .. import i18n
from ..config import APP_NAME, APP_ORG
from ..navigation import NAV, OPEN_SIDEBAR_SECTIONS, SECTION_OF, SECTIONS
from . import icons
from .base import Context
from .login import ChangePasswordDialog
from .theme import T, apply_theme, apply_window_frame
from .widgets import ElideLabel, button, label

SIDEBAR_MIN_WIDTH, SIDEBAR_MAX_WIDTH = 208, 224
TR_MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
TR_DAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def today_tr() -> str:
    d = datetime.now()
    if i18n.LANG != "tr":
        return f"{i18n.t(TR_DAYS[d.weekday()])}, {i18n.t(TR_MONTHS[d.month - 1])} {d.day}, {d.year}"
    return f"{d.day} {TR_MONTHS[d.month - 1]} {d.year}, {TR_DAYS[d.weekday()]}"


class MainWindow(QMainWindow):
    logout_requested = pyqtSignal()

    def __init__(self, ctx: Context, app: QApplication):
        super().__init__()
        self.ctx, self.app = ctx, app
        from ..db import get_setting
        with ctx.scope() as s:                              # company name: installer wizard / Settings
            self.company = get_setting(s, "company_name", "")
        from ..i18n import t as _t
        self.setWindowTitle(" — ".join(x for x in (_t(APP_NAME), self.company, ctx.user['full_name']) if x))
        scr = (app.primaryScreen() or QApplication.primaryScreen()).availableGeometry()
        width, height = max(1, scr.width() - 40), max(1, scr.height() - 60)
        self.setMinimumSize(min(1100, width), min(700, height))
        self.resize(min(1480, width), min(920, height))
        self.move(scr.center() - self.rect().center())   # open in the middle of the screen
        self.pages: dict[str, QWidget] = {}
        self.nav_buttons: dict[str, QPushButton] = {}
        self.current = ""
        from .notify import NotificationCenter
        self.notices = NotificationCenter(self)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._sidebar())
        right = QVBoxLayout()
        right.setSpacing(0)
        root.addLayout(right, 1)              # attach to the window first: so the widgets put inside do not stay parentless
        right.addWidget(self._topbar())
        right.addWidget(self._alertbar())
        self._refresh_alerts()                # show / hide after the banner is placed: so it does not flash as a separate window
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)

        from .notify import DesktopToasts, ToastHost
        self.toasts = ToastHost(self)
        self.chat_desktop_alerts = DesktopToasts(parent=self)
        ctx.notified.connect(self._on_notice)
        ctx.navigate.connect(self.go)
        T.changed.connect(self._restyle_icons)
        T.changed.connect(self._update_badges_layout)
        self.go("dashboard")
        if ctx.can("adjust"):                    # administrator / store keeper: possible-error audit at start-up
            from PyQt6.QtCore import QTimer
            self._audit_timer = QTimer(self, singleShot=True)     # tied to the window: does not run once the window is closed
            self._audit_timer.timeout.connect(self._startup_audit)
            self._audit_timer.start(1200)
        # email summary, backup and stock alerts are background tasks (ui/background.py): even without a session
        if ctx.user.get("must_change"):
            self.change_password(forced=True)

    closed = pyqtSignal()                 # window closed (the app may continue in the background)

    def showEvent(self, event):
        super().showEvent(event)
        apply_window_frame(self, T.c)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "sidebar"):
            self.sidebar.setFixedWidth(self._sidebar_width())

    def _sidebar_width(self):
        return max(SIDEBAR_MIN_WIDTH, min(SIDEBAR_MAX_WIDTH, round(self.width() * 0.17)))

    def closeEvent(self, e):
        super().closeEvent(e)
        if e.isAccepted():
            self._message_timer.stop()
            self.chat_desktop_alerts.clear()
        if getattr(self, "_watch", None) is not None:
            self._watch_timer.stop()
            self._watch.close()
        self.closed.emit()

    # ---------- sidebar ----------
    def _sidebar(self) -> QWidget:
        from PyQt6.QtWidgets import QScrollArea
        sb = QWidget()
        sb.setObjectName("sidebar")
        sb.setFixedWidth(self._sidebar_width())
        self.sidebar = sb
        lay = QVBoxLayout(sb)
        lay.setContentsMargins(10, 14, 10, 10)
        lay.setSpacing(4)
        brand = QHBoxLayout()
        brand.setSpacing(8)
        logo = QLabel()
        logo.setFixedSize(36, 36)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        from .app_icon import pixmap as app_pixmap
        logo.setPixmap(app_pixmap(36))
        brand.addWidget(logo)
        brand_text = QWidget()
        col = QVBoxLayout(brand_text)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        t = QLabel(APP_NAME)
        t.setObjectName("brandTitle")
        t.setWordWrap(True)                                  # "Warehouse Management" does not fit on one line
        s = ElideLabel(i18n.t(self.company or "Ekipman deposu"), weight=400, tone="sidebar_section")
        s.setObjectName("brandSub")
        self.brand_sub = s
        col.addWidget(t)
        col.addWidget(s)
        brand.addWidget(brand_text, 1)
        lay.addLayout(brand)
        lay.addSpacing(10)

        # sectioned, scrollable menu (everything reachable on small screens too)
        scroll = QScrollArea()
        scroll.setObjectName("navScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName("navBody")
        nl = QVBoxLayout(body)
        nl.setContentsMargins(0, 0, 0, 8)
        nl.setSpacing(2)
        self.nav_badges: dict[str, QLabel] = {}
        self.nav_sections: dict[str, tuple[QToolButton, QWidget]] = {}
        meta = {n[0]: n for n in NAV}
        from ..navigation import hosted_for, pages_for
        mine = set(pages_for(self.ctx.user))               # the administrator's choice for this user / role default
        self.hosted = hosted_for(self.ctx.user)            # pages shown inside another page (e.g. Audit log in Users)
        for sec, keys in SECTIONS:
            keys = [k for k in keys if (not meta[k][3] or self.ctx.can(meta[k][3])) and k in mine
                    and k not in self.hosted]
            if not keys:
                continue
            heading = QToolButton()
            heading.setObjectName("navSection")
            heading.setText(i18n.t(sec).upper())
            heading.setAccessibleName(i18n.t(sec))
            heading.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            heading.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            heading.setCursor(Qt.CursorShape.PointingHandCursor)
            heading.setCheckable(True)
            heading.setChecked(sec in OPEN_SIDEBAR_SECTIONS)
            heading.toggled.connect(lambda _, name=sec: self._sync_nav_section(name))
            nl.addWidget(heading)
            group = QWidget()
            group_layout = QVBoxLayout(group)
            group_layout.setContentsMargins(0, 0, 0, 0)
            group_layout.setSpacing(2)
            nl.addWidget(group)
            self.nav_sections[sec] = heading, group
            for key in keys:
                title = meta[key][1]
                b = QPushButton(f"  {title}")
                b.setProperty("nav", True)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _=False, k=key: self.go(k))
                bl = QHBoxLayout(b)                       # counter badge on the right (e.g. waiting for putaway)
                bl.setContentsMargins(0, 0, 10, 0)
                bl.addStretch(1)
                badge = QLabel()
                badge.setObjectName("navBadge")
                badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                badge.hide()
                bl.addWidget(badge, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                group_layout.addWidget(b)
                self.nav_buttons[key] = b
                self.nav_badges[key] = badge
                n = len(self.nav_buttons)
                tip = f"{title}" + (f"  (Ctrl+{n})" if n <= 9 else "")
                b.setToolTip(tip)
                b.setProperty("tip", tip)
                if n <= 9:                                # Ctrl+1…9: quick switch between pages (menu order)
                    QShortcut(QKeySequence(f"Ctrl+{n}"), self, activated=lambda k=key: self.go(k))
        nl.addStretch(1)
        scroll.setWidget(body)
        lay.addWidget(scroll, 1)
        QShortcut(QKeySequence("F5"), self, activated=self._refresh_current)
        QShortcut(QKeySequence("F1"), self, activated=self.show_shortcuts)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_page_search)
        chip = QWidget()
        chip.setObjectName("userChip")
        cl = QHBoxLayout(chip)
        cl.setContentsMargins(8, 8, 6, 8)
        cl.setSpacing(8)
        av = QLabel(self._initials())
        av.setFixedSize(34, 34)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar = av                                  # colours follow the theme (_restyle_icons)
        cl.addWidget(av)
        info = QVBoxLayout()
        info.setContentsMargins(0, 0, 0, 0)
        info.setSpacing(0)
        full = self.ctx.user["full_name"]
        nm = ElideLabel(full, weight=600)
        nm.setToolTip(full)
        rl = QLabel(self.ctx.user["role_label"])
        rl.setObjectName("userRole")
        info.addWidget(nm)
        info.addWidget(rl)
        user_info = QWidget()
        user_info.setLayout(info)
        cl.addWidget(user_info, 1)
        menu_btn = QPushButton()
        menu_btn.setProperty("variant", "ghost")
        menu_btn.setFixedSize(26, 26)
        menu_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        menu_btn.setToolTip("Hesap")
        menu_btn.clicked.connect(lambda: self._user_menu(menu_btn))
        av.mousePressEvent = lambda e: self._user_menu(av)
        av.setCursor(Qt.CursorShape.PointingHandCursor)
        self.user_menu_btn = menu_btn
        cl.addWidget(menu_btn)
        lay.addWidget(chip)
        for section in self.nav_sections:
            self._sync_nav_section(section)
        self._update_badges_layout()
        self._restyle_icons()
        return sb

    def _sync_nav_section(self, section: str):
        heading, group = self.nav_sections[section]
        expanded = heading.isChecked()
        heading.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        group.setVisible(expanded)

    def _update_badges_layout(self):
        for badge in self.nav_badges.values():
            n = badge.property("count") or 0
            text = "999+" if n > 999 else str(n)
            badge.setText(text)
            # Measure glyphs only. QLabel.sizeHint() includes the current QSS box and can
            # keep a stale layout width when the app stylesheet is replaced.
            width = max(20, badge.fontMetrics().horizontalAdvance(text) + 10)
            badge.setFixedSize(width, 20)
            badge.setVisible(bool(n))

    def set_nav_badge(self, key: str, count: int, tip: str = ""):
        badge = self.nav_badges.get(key)
        if badge is None:
            return
        badge.setProperty("count", count)
        badge.setToolTip(tip)
        b = self.nav_buttons[key]
        b.setToolTip(b.property("tip") + (f"\n{count}" + (f" · {tip}" if tip else "") if count else ""))
        self._update_badges_layout()

    def _initials(self) -> str:
        parts = self.ctx.user["full_name"].split()
        return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()

    def _user_menu(self, anchor: QWidget):
        m = QMenu(self)
        from PyQt6.QtWidgets import QWidgetAction
        from ..config import ROLES
        head = QWidget()
        hl = QHBoxLayout(head)
        hl.setContentsMargins(12, 8, 16, 8)
        hl.setSpacing(10)
        av = QLabel(self._initials())
        av.setFixedSize(36, 36)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        av.setStyleSheet(f"background:{T.c['primary']}; color:{T.c.get('on_primary', '#FFFFFF')}; border-radius:18px; font-weight:700;")
        hl.addWidget(av)
        col = QVBoxLayout()
        col.setSpacing(0)
        nm = QLabel(self.ctx.user["full_name"])
        nm.setStyleSheet(f"font-weight:700; color:{T.c['text']};")
        rl = QLabel(f"{self.ctx.user['username']} · {ROLES.get(self.ctx.user['role'], self.ctx.user['role'])}")
        rl.setStyleSheet(f"color:{T.c['muted']}; font-size:12px;")
        col.addWidget(nm)
        col.addWidget(rl)
        hl.addLayout(col, 1)
        wa = QWidgetAction(m)
        wa.setDefaultWidget(head)
        m.addAction(wa)
        m.addSeparator()
        mc = T.c["muted"]
        if self.ctx.can("settings") or "settings" in self.nav_buttons:
            m.addAction(icons.icon("sliders", mc, 16), "Ayarlar", lambda: self.go("settings", {"section": "general"}))
        m.addAction(icons.icon("sun" if T.is_dark else "moon", mc, 16),
                    "Açık temaya geç" if T.is_dark else "Koyu temaya geç", self.toggle_theme)
        m.addAction(icons.icon("list", mc, 16), "Klavye kısayolları\tF1", self.show_shortcuts)
        m.addAction(icons.icon("info", mc, 16), "Kullanım kılavuzu", self.show_manual)
        m.addAction(icons.icon("lock", mc, 16), "Parola değiştir", lambda: self.change_password())
        m.addSeparator()
        m.addAction(icons.icon("logout", T.c["danger"], 16), "Çıkış yap", self.logout_requested.emit)
        # bottom left: the menu opens ABOVE the button (so it does not go off the screen / taskbar)
        h = m.sizeHint().height()
        top_left = anchor.mapToGlobal(anchor.rect().topLeft())
        scr = anchor.screen().availableGeometry()
        y = top_left.y() - h - 6
        if y < scr.top():
            y = anchor.mapToGlobal(anchor.rect().bottomLeft()).y() + 6
        x = min(top_left.x(), scr.right() - m.sizeHint().width() - 8)
        m.exec(QPoint(x, y))

    SHORTCUTS = [("Ctrl+K", "Genel arama (menü, işlem, rapor, ürün, adres)"), ("Ctrl+1 … Ctrl+9", "Menüdeki sayfalara geç"),
                 ("Ctrl+F", "Açık sayfada ara"),
                 ("F5", "Sayfayı ve uyarıları yenile"),
                 ("F1", "Bu pencere"), ("Ctrl+S", "Açık ürün / makine formunu kaydet"),
                 ("Ctrl+Enter", "İşlemler / Alana ver formunu hızlı kaydet"),
                 ("Enter", "Okutulan / seçilen kaydı aç, formu kaydet"),
                 ("↑ ↓", "Arama sonuçlarında gezin"), ("Esc", "Aramayı / açılır pencereyi kapat"),
                 ("Ctrl+C", "Tabloda seçili satırları kopyala")]

    def show_manual(self):
        """Illustrated user guide in an in-app window (docs/*.md, for the UI language; 'Open in browser' in the window opens
        the single-file HTML); the short guide if there is no guide file."""
        from ..help import guide_file, manual_html
        from .base import show_guide, show_html
        md = guide_file()
        if md is not None:
            return show_guide(self, "Kullanım kılavuzu", md)
        show_html(self, "Kullanım kılavuzu", manual_html(), export=True)

    def show_shortcuts(self):
        from PyQt6.QtWidgets import QDialog, QGridLayout
        dlg = QDialog(self)
        dlg.setWindowTitle("Klavye kısayolları")
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.addWidget(label("Klavye kısayolları", h2=True))
        g = QGridLayout()
        g.setHorizontalSpacing(18)
        g.setVerticalSpacing(8)
        for i, (k, d) in enumerate(self.SHORTCUTS):
            kl = QLabel(k)
            kl.setStyleSheet(f"background:{T.c['surface2']}; border:1px solid {T.c['border2']}; border-radius:6px;"
                             f" padding:3px 8px; font-weight:700; font-family:Consolas, monospace;")
            g.addWidget(kl, i, 0, Qt.AlignmentFlag.AlignLeft)
            g.addWidget(label(d), i, 1)
        lay.addLayout(g)
        ok = button("Kapat", variant="primary")
        ok.clicked.connect(dlg.accept)
        lay.addWidget(ok, 0, Qt.AlignmentFlag.AlignRight)
        dlg.exec()

    def change_password(self, forced=False):
        dlg = ChangePasswordDialog(self.ctx.engine, self.ctx.user, forced, self)
        if dlg.exec():
            self.ctx.ok("Parolanız güncellendi")
        elif forced:
            self.logout_requested.emit()

    # ---------- top bar ----------
    def _topbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("topbar")
        bar.setFixedHeight(64)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(28, 0, 24, 0)
        lay.setSpacing(12)
        self.crumb = label("", h2=True)
        lay.addWidget(self.crumb)
        lay.addStretch(1)
        from .global_search import GlobalSearch
        self.search = GlobalSearch(self.ctx, [n for n in NAV if n[0] in self.nav_buttons], self)
        self.search.setMinimumWidth(200)             # gives way in a small window: it lay over the date
        self.search.setMaximumWidth(420)
        self.search.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.search.setMinimumHeight(38)
        self.search_icon = self.search.addAction(icons.icon("search", T.c["faint"], 16), QLineEdit.ActionPosition.LeadingPosition)
        self.search.chosen.connect(self.go)
        lay.addWidget(self.search, 100)
        lay.addStretch(1)
        lay.addWidget(label(today_tr(), muted=True))
        from .notify import BellButton, NotificationPanel
        self.bell = BellButton(self.notices)
        self.notif_panel = NotificationPanel(
            self.notices, self, (lambda: self.go("settings", {"section": "notify"})) if self.ctx.can("settings") else None)
        self.bell.clicked.connect(lambda: self.notif_panel.popup_at(self.bell))
        lay.addWidget(self.bell)
        self.chat_btn = button("Sohbet", "chat", variant="ghost", tip="Sohbet")
        self.chat_btn.setCheckable(True)
        self.chat_btn.clicked.connect(lambda: self.go("chat"))
        lay.addWidget(self.chat_btn)
        self._message_timer = QTimer(self)
        self._message_timer.timeout.connect(self._refresh_message_count)
        self._message_timer.start(4000)
        self._chat_cursor = None
        self._refresh_message_count()
        self.ctx.data_changed.connect(self._refresh_message_count)
        self.theme_btn = QPushButton()
        self.theme_btn.setProperty("variant", "ghost")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.setToolTip("Açık / koyu tema")
        self.theme_btn.setFixedSize(38, 38)
        self.theme_btn.clicked.connect(self.toggle_theme)
        lay.addWidget(self.theme_btn)
        return bar

    # ---------- critical stock banner ----------
    def _alertbar(self) -> QWidget:
        """Products without an approved IFS code (administrator) on top; below it warning / critical in the line-side store
        → transfer, critical in the main warehouse → purchase. Refreshed on every data change."""
        self.alert = QWidget()
        self.alert.setObjectName("alertBar")
        rows = QVBoxLayout(self.alert)
        rows.setContentsMargins(28, 6, 24, 6)
        rows.setSpacing(6)
        top, lay = QHBoxLayout(), QHBoxLayout()      # the two stock alerts side by side (less height)
        lay.setSpacing(8)
        rows.addLayout(top)
        rows.addLayout(lay)
        self.alert_rows = {}
        self.alert_boxes = {}
        for key, btn_text, icon in (("ifs", "Eksikleri göster", "list"), ("small", "Transfer et", "truck"),
                                    ("main", "Eksik listesi", "list")):
            box = QWidget()                              # each alert in its own thin box (coloured left edge)
            box.setObjectName(f"alert_{key}")
            box.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            row = QHBoxLayout(box)
            row.setContentsMargins(12, 5, 6, 5)
            row.setSpacing(10)
            lb = label("")                               # short single line; product details in the tooltip (on hover)
            lb.setTextFormat(Qt.TextFormat.RichText)
            lb.setStyleSheet("background:transparent;")
            lb.setMinimumWidth(60)
            policy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            policy.setHeightForWidth(True)               # a narrow window: the text goes on in a second line
            lb.setSizePolicy(policy)
            lb.setWordWrap(True)
            b = button(btn_text, icon, size=15)
            b.setFixedHeight(30)
            b.setStyleSheet("padding: 0px 10px;")        # do not cut off the text in the thin banner
            b.clicked.connect(lambda _=False, k=key: self._alert_action(k))
            x = button("", "x", variant="ghost", tip="Bugünlük gizle (liste değişirse ya da yarın yeniden görünür)")
            x.setFixedSize(26, 26)
            x.clicked.connect(lambda _=False, k=key: self._hide_alert(k))
            row.addWidget(lb, 1)
            row.addWidget(b)
            row.addWidget(x)
            x.setVisible(key != "ifs")                   # stays until the codes are complete
            (top if key == "ifs" else lay).addWidget(box, 1)
            self.alert_rows[key] = (lb, b)
            self.alert_boxes[key] = box
        self._alert_sig = {"small": "", "main": ""}
        self._alert_data = {"small": [], "main": []}
        self.ctx.data_changed.connect(self._refresh_alerts)
        T.changed.connect(self._refresh_alerts)
        # changes made elsewhere (web UI, another computer on the same database): badges, banners and the visible
        # page are refreshed within a few seconds — pages stay in sync without pressing anything
        from PyQt6.QtCore import QTimer
        from ..services import changes
        self._watch = changes.Watcher(self.ctx.engine)
        self._seen = self._watch.poll()
        self.ctx.data_changed.connect(self._absorb_own_change)
        self._watch_timer = QTimer(self)
        self._watch_timer.timeout.connect(self._check_external_change)
        self._watch_timer.start(4000)
        return self.alert                     # first fill after it is placed in the window (inside __init__)

    def _absorb_own_change(self):
        """A change made in this window is already shown: not refreshed a second time by the watcher."""
        self._seen = self._watch.poll()

    def _check_external_change(self):
        if self._watch.poll() == self._seen:
            return
        self._seen = self._watch.counter
        self._refresh_alerts()
        cur = self.stack.currentWidget()
        for page in self.pages.values():
            if page is cur:
                live = getattr(page, "external_change", None)
                (live or page._on_change)()           # the visible page: its own light refresh if it has one
            elif hasattr(page, "_dirty"):
                page._dirty = True                    # the others refresh when they are shown

    def _show_alerts(self):
        """The banners belong to the dashboard: on other pages they would only take room and be ignored."""
        self.alert.setVisible(any(getattr(self, "_alert_on", ())) and getattr(self, "current", "dashboard") == "dashboard")

    def _refresh_alerts(self):
        from ..config import WARNING_FACTOR
        from ..db import get_setting
        from ..services import reports
        with self.ctx.scope() as s:
            factor = float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
            crit = reports.critical_items(s, factor)
            sugg = {g["product_id"]: g for g in reports.transfer_suggestions(s, factor)}
            from ..services import stock as _stock
            waiting = _stock.receiving_lots(s)
            _, area_waiting = _stock.pending_stock_counts(s)
            from ..services import catalog as _catalog
            self._ifs_gaps = _catalog.ifs_gaps(s) if self.ctx.can("ifs") else {"missing": 0, "pending": 0}
        self.set_nav_badge("operations", len(waiting), "parti giriş alanında adreslenmeyi bekliyor")
        self.set_nav_badge("area_ops", area_waiting, "ürün ekipman alanında bekliyor")
        small = [c for c in crit if c["wh"] == "KUCUK" and c["status"] != "YETERLİ"]
        main = [c for c in crit if c["wh"] == "ANA" and c["status"] == "KRİTİK"]
        self._alert_data = {"small": [dict(c, sugg=sugg.get(c["product_id"])) for c in small], "main": main}
        fg_w, bg_w = T.tone("warning")
        fg_d, bg_d = T.tone("danger")
        tip = lambda lst: "\n".join(f"{c['code']} · {c['name']}: {c['qty']:g} / min {c['min']:g}" for c in lst[:15]) \
            + (f"\n… +{len(lst) - 15}" if len(lst) > 15 else "")
        lb, b = self.alert_rows["small"]
        lb.setText(f"<span style='color:{fg_w}; font-weight:700'>⚠ Küçük depo:</span> <b>{len(small)}</b> ürün düşük — "
                   "transfer edin")
        lb.setToolTip(tip(small))
        # "hide for today": stays hidden for the same day and the same product list; shown again when the list changes
        qs, today = QSettings(APP_ORG, "WMS"), f"{datetime.now():%Y%m%d}"
        for key, lst in (("small", small), ("main", main)):
            self._alert_sig[key] = today + "|" + ",".join(sorted(str(c["product_id"]) for c in lst))
        hidden = {k: str(qs.value(f"alerts/hide_{k}", "")) == self._alert_sig[k] for k in ("small", "main")}
        # who acts on it: the line-side store → whoever moves stock; purchasing → engineers / administrators
        small_on = bool(small) and not hidden["small"] and self.ctx.can("operate")
        main_on = bool(main) and not hidden["main"] and self.ctx.can("catalog")
        missing, waiting_ifs = self._ifs_gaps["missing"], self._ifs_gaps["pending"]
        lb_ifs, b_ifs = self.alert_rows["ifs"]
        lb_ifs.setText(f"<span style='color:{fg_d}; font-weight:700'>⛔ IFS kodu:</span> "
                       + " · ".join(x for x in (f"<b>{missing}</b> üründe yok" if missing else "",
                                                f"<b>{waiting_ifs}</b> kod onay bekliyor" if waiting_ifs else "") if x))
        lb_ifs.setToolTip("Onaylı IFS kodu olmayan ürün sipariş listesinde eksik görünür. Yalnız yöneticiye gösterilir.")
        b_ifs.setText("Eksikleri göster" if missing else "IFS onayı")
        ifs_on = bool(missing or waiting_ifs)
        self.alert_boxes["ifs"].setVisible(ifs_on)
        self._alert_on = (ifs_on, small_on, main_on)
        self.alert_boxes["small"].setVisible(small_on)
        b.setVisible(bool(small) and self.ctx.can("operate"))
        lb, b = self.alert_rows["main"]
        lb.setText(f"<span style='color:{fg_d}; font-weight:700'>⛔ Ana depo:</span> <b>{len(main)}</b> ürün kritik — "
                   "satın alma gerekli")
        lb.setToolTip(tip(main))
        self.alert_boxes["main"].setVisible(main_on)
        b.setVisible(bool(main))
        self._show_alerts()
        self._notify_stock(small, main)
        self._notify_due()
        c = T.c
        self.alert.setStyleSheet(
            f"#alertBar {{ background:{c['bg']}; border-bottom:1px solid {c['border']}; }}"
            f"#alert_small {{ background:{bg_w}; border:1px solid {c['border']}; border-left:4px solid {fg_w};"
            f" border-radius:8px; }}"
            f"#alert_ifs {{ background:{bg_d}; border:1px solid {c['border']}; border-left:4px solid {fg_d};"
            f" border-radius:8px; }}"
            f"#alert_main {{ background:{bg_d}; border:1px solid {c['border']}; border-left:4px solid {fg_d};"
            f" border-radius:8px; }}")

    def _hide_alert(self, key: str):
        QSettings(APP_ORG, "WMS").setValue(f"alerts/hide_{key}", self._alert_sig.get(key, ""))
        self._refresh_alerts()

    def _alert_action(self, key: str):
        if key == "ifs":
            return (self.go("picklists", {"section": "quality", "check": "ifs"}) if self._ifs_gaps["missing"]
                    else self.go("products", {"ifs": True}))
        if key == "small":
            first = next((c for c in self._alert_data["small"] if c.get("sugg") and c["sugg"]["qty"] > 0), None)
            if first is None:
                return self.ctx.fail("Ana depoda transfer edilecek stok yok; önce satın alma gerekli")
            self.go("operations", {"op": "transfer", "product_id": first["product_id"], "qty": first["sugg"]["qty"]})
        else:
            self.go("reports", {"report": "shortage"})

    def toggle_theme(self):
        from .theme import COUNTERPART
        name = COUNTERPART.get(T.name, "dark")                # light ↔ dark counterpart (VS Light ↔ VS Dark …)
        apply_theme(self.app, name)
        QSettings(APP_ORG, "WMS").setValue("theme", name)

    def _restyle_icons(self):
        apply_window_frame(self, T.c)
        if hasattr(self, "theme_btn"):
            self.theme_btn.setIcon(icons.icon("sun" if T.is_dark else "moon", T.c["muted"], 20))
            self.theme_btn.setAccessibleName(i18n.t("Açık temaya geç" if T.is_dark else "Koyu temaya geç"))
        if hasattr(self, "chat_btn"):
            self.chat_btn.setChecked(self.current == "chat")
            self.chat_btn.setIcon(icons.icon("chat", T.c["primary"] if self.current == "chat" else T.c["muted"], 18))
        if hasattr(self, "search_icon"):
            self.search_icon.setIcon(icons.icon("search", T.c["faint"], 16))
        if hasattr(self, "avatar"):
            self.avatar.setStyleSheet(f"background:{T.c['primary']}; color:{T.c['on_primary']}; border-radius:17px; "
                                      "font-weight:700;")
        if hasattr(self, "user_menu_btn"):
            self.user_menu_btn.setIcon(icons.icon("more", T.c["sidebar_text"], 18))
        for key, b in self.nav_buttons.items():
            active = key == self.current
            ic = next(n[2] for n in NAV if n[0] == key)
            b.setIcon(icons.icon(ic, T.c["nav_active_text"] if active else T.c["sidebar_text"], 20))

    # ---------- gezinme ----------
    @staticmethod
    def _once_today(name: str) -> bool:
        """True the first time today (per computer): reminders that should not cover the screen at every start."""
        from datetime import date
        from PyQt6.QtCore import QSettings
        from ..config import APP_ORG
        st, today = QSettings(APP_ORG, "WMS"), date.today().isoformat()
        if st.value(f"shown/{name}", "") == today:
            return False
        st.setValue(f"shown/{name}", today)
        return True

    def go(self, key: str, params: dict | None = None):
        if key in getattr(self, "hosted", {}):            # e.g. the web server: a section of Settings
            host, extra, _web = self.hosted[key]
            key, params = host, {**extra, **(params or {})}
        if (key == "operations" and params and params.get("op") in ("area_out", "issue", "area_close", "area_use", "return_use")
                and "area_ops" in self.nav_buttons):
            key = "area_ops"
        chat = key == "chat"
        if not chat and key not in self.nav_buttons:
            return
        if key not in self.pages:
            if chat:
                from .user_messages import TeamMessagesPage as cls
            else:
                meta = next(n for n in NAV if n[0] == key)
                cls = getattr(importlib.import_module(f"wms.ui.pages.{meta[4]}"), meta[5])
            page = cls(self.ctx)
            if chat:
                page.panel.messages_changed.connect(self._refresh_message_count)
            self.pages[key] = page
            self.stack.addWidget(page)
        page = self.pages[key]
        self.current = key
        if section := self.nav_sections.get(SECTION_OF.get(key)):
            section[0].setChecked(True)
        if hasattr(self, "alert"):
            self._show_alerts()
        for k, b in self.nav_buttons.items():
            b.setProperty("active", k == key)
            b.style().unpolish(b)
            b.style().polish(b)
        self._restyle_icons()
        changed = self.stack.currentWidget() is not page
        if chat and params:
            page.open_with(**params)
        self.stack.setCurrentWidget(page)
        if changed:
            from . import motion
            motion.fade_in(page)
        self.crumb.setText(i18n.t("Sohbet") if chat else
                           f"<span style='color:{T.c['faint']}'>{SECTION_OF.get(key, '')}&nbsp;&nbsp;›&nbsp;&nbsp;</span>"
                           f"{next(n[1] for n in NAV if n[0] == key)}")
        if params and not chat:
            page.open_with(**params)
        if page._dirty or (chat and changed):
            page.refresh()

    def _focus_page_search(self):
        from .widgets import SearchEdit
        page = self.pages.get(getattr(self, "current", None))
        if page is None:
            return
        search = next((field for field in page.findChildren(SearchEdit)
                       if field.isVisibleTo(page) and field.isEnabled()), None)
        if search is not None:
            search.setFocus()
            search.selectAll()

    def _refresh_current(self):
        page = self.pages.get(getattr(self, "current", None))
        if page is not None:
            page.refresh()
            self._refresh_alerts()
            self.ctx.ok("Sayfa ve uyarılar güncellendi", "Yenilendi", keep=False)

    def _startup_audit(self):
        """Start-up audit: notification if there are errors / warnings (info-level ones only in the audit window)."""
        from ..services import audit
        if not self.isVisible():                           # do not audit if the window has closed (signed out)
            return
        from .worker import run_async                     # scans the whole ledger: in the background so the UI does not freeze
        run_async(lambda: audit.audit_database(self.ctx.engine), self._startup_audit_done, self)

    def _startup_audit_done(self, fs, error):
        from ..services import audit
        if error is not None:                              # the audit must never block start-up
            import logging
            logging.getLogger("wms.denetim").error("start-up audit did not run: %s", error)
            return
        if not self.isVisible():
            return
        if self.ctx.can("settings"):                      # backup copy: the most important setting against data loss
            from ..db import get_setting
            with self.ctx.scope() as s:
                mdir, merr = get_setting(s, "backup_mirror_dir", ""), get_setting(s, "backup_mirror_error", "")
            if merr:
                self.ctx.notify(merr, "error", "Yedek kopyası alınamadı", ("Ayarlar", lambda: self.go("settings", {"section": "data"})))
            elif not mdir and self._once_today("mirror_warning"):    # a reminder, not every start-up
                self.ctx.notify("Yedekler yalnız bu bilgisayarda; disk bozulursa veri kaybolur. Ağ klasörü veya USB "
                                "seçin.", "warning", "Yedek kopyası ayarlı değil", ("Ayarlar", lambda: self.go("settings", {"section": "data"})))
        serious = [f for f in fs if f["severity"] in ("error", "warning")]
        self._audit_findings = fs
        if serious:
            from .audit_dialog import AuditDialog
            kinds = sorted({f["title"] for f in serious})
            self.ctx.notify(f"{audit.summary(serious)}: " + "; ".join(kinds[:3]) + (" …" if len(kinds) > 3 else ""),
                            "error" if any(f["severity"] == "error" for f in serious) else "warning",
                            "Olası hata denetimi",
                            ("Ayrıntıları gör", lambda: AuditDialog(self.ctx, self, self._audit_findings).exec()))

    def _on_notice(self, n):
        if n.keep:
            n = self.notices.add(n)
        self.toasts.show(n)

    def _refresh_message_count(self):
        from ..services.user_messages import notification_counts, notification_feed
        with self.ctx.scope() as s:
            counts = notification_counts(s, self.ctx.username)
            feed = notification_feed(s, self.ctx.username, self._chat_cursor) if not self.ctx.closing else None
        n = counts["private"] + counts["general"]
        title = i18n.t("Sohbet")
        self.chat_btn.setText(f"{title} ({n})" if n else title)
        if feed is not None:
            self._chat_cursor = feed["cursor"]
            if feed["items"] and hasattr(self, "toasts"):
                self._show_chat_alerts(feed["items"])

    def _show_chat_alerts(self, items):
        from .chat_notify import sound_enabled
        from .notify import Notice

        page = self.pages.get("chat")
        active = self.isActiveWindow() and not self.isMinimized()
        viewing = page.panel.channel if active and self.current == "chat" and page else None
        play = False
        for item in items:
            channel = item["channel"]
            if channel == viewing:
                continue
            title = f"{i18n.t('Genel sohbet')} · {item['name']}" if channel == "general" else item["name"]
            if item["count"] > 1:
                title += f" ({item['count']})"
            notice = Notice(item["text"], "chat", title,
                            (i18n.t("Sohbeti aç"), lambda channel=channel: self._open_chat_alert(channel)), keep=False)
            (self.toasts.show if active else self.chat_desktop_alerts.present)(notice)
            play = True
        if play and sound_enabled():
            QApplication.beep()

    def _open_chat_alert(self, channel):
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        self.go("chat", {"channel": channel})

    def _notify_due(self):
        """Lots whose expiry date is near / passed and machine parts whose planned replacement is near / overdue become
        notifications in the bell. Only what is NEW in the list is notified (once; again when 'near' turns into
        'passed'); on the first run only into the history (no card)."""
        from .notify import Notice
        from ..services import maintenance, shelf_life
        try:
            with self.ctx.scope() as s:
                exp = shelf_life.expiring(s)
                rep_ = maintenance.due_replacements(s)
                from ..navigation import pages_for
                from ..services import equipment
                cal = equipment.calibration_due(s) if "equipment" in pages_for(self.ctx.user) else []
                from ..services import catalog
                ifs = catalog.pending_ifs(s) if self.ctx.can("ifs") else []
        except Exception:  # noqa: BLE001 — a notification must never stop the window
            return
        first = not hasattr(self, "_seen_due")
        seen = getattr(self, "_seen_due", set())
        cur, groups = set(), {}
        for r in exp:
            late = r["days_left"] < 0
            k = f"exp|{r['batch'] or r['product_id']}|{r['location']}|{late}"
            cur.add(k)
            if k not in seen:
                groups.setdefault("exp_late" if late else "exp_soon", []).append(
                    f"{r['sku']} · {r['batch'] or 'partisiz'} ({r['expiry']:%d.%m.%Y})")
        for r in rep_:
            k = f"rep|{r['machine_id']}|{r['product_id']}|{r['status']}"
            cur.add(k)
            if k not in seen:
                groups.setdefault("rep_late" if r["status"] == "GECİKTİ" else "rep_soon", []).append(
                    f"{r['machine']}: {r['sku']} ({r['next']:%d.%m.%Y})")
        for r in cal:
            k = f"cal|{r['id']}|{r['cal_status']}|{r['cal_next']}"
            cur.add(k)
            if k not in seen:
                groups.setdefault("cal_late" if r["cal_status"] == "GECİKTİ" else "cal_soon", []).append(
                    f"{r['code']} {r['name']} ({r['cal_next']:%d.%m.%Y})")
        for r in ifs:
            k = f"ifs|{r['id']}|{r['request']}"
            cur.add(k)
            if k not in seen:
                groups.setdefault("ifs", []).append(f"{r['sku']} {r['name']}")
        specs = {"ifs": ("error", "IFS kodu onay bekliyor", None),
                 "exp_late": ("error", "Son kullanma tarihi geçti", "expiry"),
                 "cal_late": ("error", "Ekipman kalibrasyonu geçti", None),
                 "cal_soon": ("warning", "Ekipman kalibrasyonu yaklaşıyor", None),
                 "exp_soon": ("warning", "Son kullanma tarihi yaklaşıyor", "expiry"),
                 "rep_late": ("error", "Parça değişimi gecikti", "replacement_interval"),
                 "rep_soon": ("warning", "Parça değişimi yaklaşıyor", "replacement_interval")}
        for key, items in groups.items():
            kind, title, report = specs[key]
            msg = ", ".join(items[:4]) + (f" +{len(items) - 4}" if len(items) > 4 else "")
            act = (("Onay listesini aç", lambda: self.go("products", {"ifs": True})) if key == "ifs" else
                   ("Raporu aç", lambda r=report: self.go("reports", {"report": r})) if report else
                   ("Ekipmanı aç", lambda: self.go("equipment", {"view": "cal"})))
            n = self.notices.add(Notice(msg, kind, title, act))
            if (not first or key == "ifs") and hasattr(self, "toasts"):      # a waiting IFS code blocks the order: always
                self.toasts.show(n)
        self._seen_due = cur
        if not hasattr(self, "_due_timer"):                     # the date moves on even when nothing is saved
            from PyQt6.QtCore import QTimer
            self._due_timer = QTimer(self)
            self._due_timer.timeout.connect(self._notify_due)
            self._due_timer.start(3600 * 1000)

    def _notify_stock(self, small: list, main: list):
        """Products NEWLY entering the critical list become notifications (on first start only into the history, no card)."""
        from .notify import Notice
        first = not hasattr(self, "_seen_stock")
        seen = getattr(self, "_seen_stock", {"small": set(), "main": set()})
        cur = {"small": {c["code"] for c in small}, "main": {c["code"] for c in main}}
        for key, kind, title, act in (
                ("main", "error", "Ana depoda kritik stok", ("Eksik raporunu aç", lambda: self._alert_action("main"))),
                ("small", "warning", "Küçük depoda düşük stok", ("Transfer et", lambda: self._alert_action("small")))):
            new = sorted(cur[key] - seen[key])
            if not new:
                continue
            msg = (", ".join(new[:5]) + (f" +{len(new) - 5}" if len(new) > 5 else "") +
                   (" kritik seviyede — satın alma gerekli" if key == "main" else " uyarı seviyesinin altında"))
            n = self.notices.add(Notice(msg, kind, title, act))
            if not first and hasattr(self, "toasts"):
                self.toasts.show(n)
        self._seen_stock = cur
