# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""About section of the desktop settings page."""
import platform
import sys

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout

from ...about import COMPONENTS, LEGAL, TAGLINE, copyright_line
from ...config import APP_NAME, AUTHOR, AUTHOR_URL, DATA_DIR, GITHUB_USERNAME, PROJECT_URL, VERSION
from ..widgets import Badge, Card, button, flow_host, label


class AboutSection:
    def _build_about(self):
        lay = self.pages["about"]
        from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR
        from PyQt6.QtWidgets import QFrame, QSizePolicy
        from ...db import SCHEMA_VERSION
        from ..app_icon import pixmap as app_pixmap
        hero = self.about_hero = QFrame()
        hero.setObjectName("aboutHero")
        h = QHBoxLayout(hero)
        h.setContentsMargins(24, 22, 24, 22)
        h.setSpacing(20)
        logo = QLabel()
        logo.setPixmap(app_pixmap(84))
        logo.setFixedSize(84, 84)
        h.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(4)
        self.about_title = label(APP_NAME, h1=True)
        col.addWidget(self.about_title)
        col.addWidget(label(TAGLINE, muted=True, wrap=True))
        chips = QHBoxLayout()
        chips.setSpacing(6)
        self.version_badge = Badge(f"Sürüm {VERSION}", "primary")
        self.version_badge.installEventFilter(self)
        self._badge_clicks: list[float] = []
        chips.addWidget(self.version_badge)
        chips.addWidget(Badge("Windows paketi" if getattr(sys, "frozen", False) else "Geliştirme sürümü"))
        chips.addStretch(1)
        col.addLayout(chips)
        ar_host = flow_host(8)
        ar = ar_host.layout()
        guide = button("Kullanım kılavuzunu aç", "list", variant="primary")
        guide.clicked.connect(self._open_about_guide)
        cp = button("Sistem bilgisini kopyala", "copy")
        cp.clicked.connect(self.copy_info)
        for w in (guide, cp):
            ar.addWidget(w)
        col.addSpacing(6)
        col.addWidget(ar_host)
        h.addLayout(col, 1)
        lay.addWidget(hero)

        github = Card("GitHub", f"{AUTHOR} · @{GITHUB_USERNAME}", icon_name="user")
        github_actions = flow_host(8)
        github.body.addWidget(github_actions)
        for text, icon, url in (("Proje deposu", "archive", PROJECT_URL), ("GitHub profili", "user", AUTHOR_URL)):
            action = button(text, icon, tip=url)
            action.clicked.connect(lambda _checked=False, target=url: QDesktopServices.openUrl(QUrl(target)))
            github_actions.layout().addWidget(action)
        lay.addWidget(github)

        from ...help import release_history, release_notes_file
        from ..base import show_guide
        release = Card("Sürüm bilgileri", f"Sürüm {VERSION}", icon_name="info")
        notes_file = release_notes_file()
        notes = button("Sürüm notları", "list")
        notes.setEnabled(notes_file is not None)
        if notes_file is not None:
            versions = release_history()
            if versions:
                release.body.addWidget(label(" · ".join(versions), muted=True, wrap=True))
            notes.clicked.connect(lambda: show_guide(self, "Sürüm notları", notes_file))
        release.body.addWidget(notes, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(release)

        upd = Card("Güncelleme", "Ağ klasöründeki yeni sürüm arka planda kontrol edilir; internet gerekmez", icon_name="refresh")
        self.update_state = Badge()
        upd.actions.addWidget(self.update_state)
        update_actions = flow_host(8)
        ur = update_actions.layout()
        self.u_dir = QLineEdit()
        self.u_dir.setReadOnly(True)
        self.u_dir.setPlaceholderText("Güncelleme klasörü (ör. \\\\sunucu\\paylasim\\WarehouseManagement)")
        pk = button("Klasör seç…", "archive")
        pk.clicked.connect(self.pick_update_dir)
        pk.setEnabled(self.ctx.can("settings"))
        self.u_check = button("Şimdi kontrol et", "refresh")
        self.u_check.clicked.connect(self._update_info)
        self._update_job = None
        self.u_install = button("Güncelle", "upload", variant="primary")
        self.u_install.clicked.connect(self.install_update)
        upd.body.addWidget(self.u_dir)
        for action in (pk, self.u_check, self.u_install):
            ur.addWidget(action)
        upd.body.addWidget(update_actions)
        self.u_lbl = label("", muted=True, wrap=True)
        self.u_lbl.setTextFormat(Qt.TextFormat.RichText)
        upd.body.addWidget(self.u_lbl)
        lay.addWidget(upd)

        support = Card("Destek", icon_name="activity")
        support_actions = flow_host(8)
        sr = support_actions.layout()
        for title, icon, callback in [
            ("Destek araçları", "activity", lambda: self.select_section("support")),
            ("Veri klasörü", "archive", self.open_data_dir),
        ]:
            action = button(title, icon)
            action.clicked.connect(callback)
            sr.addWidget(action)
        support.body.addWidget(support_actions)
        lay.addWidget(support)

        tech = Card("Teknik bilgi", icon_name="info")
        tg = QFormLayout()
        tg.setVerticalSpacing(6)
        from ... import i18n
        for k, v in (("Uygulama", f"{i18n.t(APP_NAME)} {VERSION}"),
                     ("Veritabanı şeması", str(SCHEMA_VERSION)), ("Geliştirici", AUTHOR),
                     ("Çalışma ortamı", f"Python {platform.python_version()} · PyQt {PYQT_VERSION_STR} · Qt {QT_VERSION_STR}"),
                     ("İşletim sistemi", f"{platform.system()} {platform.release()} ({platform.machine()})"),
                     ("Veri klasörü", str(DATA_DIR))):
            value = self._about_value(v)
            value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            value.setToolTip(v)
            tg.addRow(label(k, muted=True), value)
        tech.body.addLayout(tg)
        details = button("Teknik ayrıntılar", "info")
        details.setCheckable(True)
        lay.addWidget(details)
        lay.addWidget(tech)
        tech.hide()
        details.toggled.connect(tech.setVisible)

        lic = Card("Açık kaynak bileşenler", "Bu uygulama aşağıdaki açık kaynak yazılımlarla geliştirilmiştir", icon_name="list")
        lg = QGridLayout()
        lg.setHorizontalSpacing(18)
        lg.setVerticalSpacing(4)
        for i, (n, use, l) in enumerate(COMPONENTS):
            lg.addWidget(label(f"<b>{n}</b>"), i, 0)
            lg.addWidget(label(use, muted=True, wrap=True), i, 1)
            lg.addWidget(label(l, muted=True, wrap=True), i, 2)
        lg.setColumnStretch(1, 1)
        lic.body.addLayout(lg)
        lay.addWidget(lic)
        lic.hide()
        details.toggled.connect(lic.setVisible)
        legal = Card("Lisans ve sözleşmeler", "Kurulumda gösterilen metinler", icon_name="shield")
        legal_actions = flow_host(8)
        lr = legal_actions.layout()
        for key, title in LEGAL:
            b = button(title, "shield" if key == "privacy" else "list")
            b.clicked.connect(lambda _=False, k=key, t=title: self.show_legal(k, t))
            lr.addWidget(b)
        legal.body.addWidget(legal_actions)
        lay.addWidget(legal)
        lay.addWidget(label(copyright_line(), muted=True, wrap=True))

    @staticmethod
    def _about_value(value=""):
        item = label(value, wrap=True)
        item.setTextFormat(Qt.TextFormat.PlainText)
        item.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse |
                                     Qt.TextInteractionFlag.TextSelectableByKeyboard)
        return item
