# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Settings: section list on the left + section page on the right.

General (account, appearance) · Stock and audit (warning threshold, consistency) · Data and backup (import, backup,
restore, backup copy) · Notifications and background (email summary, background running) · Support · About.
"""
import platform
import sys
from pathlib import Path

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget, QScrollArea, QSpinBox, QStackedWidget,
                             QVBoxLayout, QWidget)

from ... import paths
from ...about import COMPONENTS, LEGAL, LEGAL_MISSING, TAGLINE, copyright_line, legal_text
from ...config import APP_NAME, APP_ORG, AUTHOR, AUTHOR_URL, DATA_DIR, ROLES, VERSION, WARNING_FACTOR
from ...db import backup_database, get_setting, set_setting
from ...services import auth
from ..base import Page
from ..login import ChangePasswordDialog
from ..theme import ACCENTS, THEMES, T, apply_theme
from ..widgets import Badge, Card, Segmented, button, flow_host, label

SECTIONS = [("general", "Genel", "user"), ("stock", "Stok ve denetim", "shield"), ("data", "Veri ve yedek", "database"),
            ("notify", "Bildirim ve arka plan", "bell"), ("web", "Web sunucusu", "database"), ("support", "Destek", "activity"),
            ("about", "Hakkında", "info")]


class SettingsPage(Page):
    title = "Ayarlar"
    subtitle = "Görünüm, stok eşikleri, yedekleme, bildirimler ve destek"

    def external_change(self):
        """Data changed elsewhere: not refreshed under the user's unsaved edits; refreshed when shown again."""
        self._dirty = True

    def __init__(self, ctx):
        super().__init__(ctx)
        row = QHBoxLayout()
        row.setSpacing(18)
        self.body.addLayout(row, 1)
        self.nav = QListWidget()
        self.nav.setObjectName("settingsNav")
        self.nav.setFixedWidth(220)
        self.stack = QStackedWidget()
        row.addWidget(self.nav)
        row.addWidget(self.stack, 1)
        self.pages: dict[str, QVBoxLayout] = {}
        for key, title, _ in SECTIONS:
            self.nav.addItem(title)
            if key == "web":                             # the web server page, embedded (its own tables scroll)
                from .web_admin import WebAdminPage
                self.web_page = WebAdminPage(ctx)
                self.web_page.embed()
                scroll = QScrollArea()                   # a low window scrolls instead of squeezing the boxes
                scroll.setWidgetResizable(True)
                scroll.setWidget(self.web_page)
                self.stack.addWidget(scroll)
                continue
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            host = QWidget()                             # scrolls sideways too if something is wider: all can be reached
            host.setObjectName("scrollBody")
            lay = QVBoxLayout(host)
            lay.setContentsMargins(0, 0, 10, 10)
            lay.setSpacing(14)
            scroll.setWidget(host)
            self.stack.addWidget(scroll)
            self.pages[key] = lay
        self.nav.currentRowChanged.connect(self._section)
        admin = ctx.can("settings")
        self._build_general(ctx)
        self._build_stock(ctx, admin)
        self._build_data(ctx, admin)
        self._build_notify(ctx, admin)
        self._build_support(ctx)
        self._build_about()
        T.changed.connect(self._style_about)
        self._style_about()
        for lay in self.pages.values():
            lay.addStretch(1)
        last = str(QSettings(APP_ORG, "WMS").value("settings/section", "general"))
        self.nav.setCurrentRow(next((i for i, s in enumerate(SECTIONS) if s[0] == last), 0))

    def _section(self, i: int):
        self.stack.setCurrentIndex(i)
        if 0 <= i < len(SECTIONS):
            QSettings(APP_ORG, "WMS").setValue("settings/section", SECTIONS[i][0])

    def open_with(self, section: str | None = None, **kw):
        super().open_with(**kw)
        if section:
            self.nav.setCurrentRow(next((i for i, s in enumerate(SECTIONS) if s[0] == section), 0))

    # ------------------------------------------------------------------ Genel
    def _build_general(self, ctx):
        lay = self.pages["general"]
        acc = Card("Hesabım")
        top = QHBoxLayout()
        initials = "".join(p[0] for p in ctx.user["full_name"].split()[:2]).upper()
        av = self.account_avatar = QLabel(initials)
        av.setFixedSize(46, 46)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(av)
        who = QVBoxLayout()
        who.setSpacing(0)
        n = label(ctx.user["full_name"])
        n.setStyleSheet("font-weight:700; font-size:15px;")
        who.addWidget(n)
        who.addWidget(label(f"{ctx.user['username']} · {ROLES.get(ctx.user['role'], ctx.user['role'])}", muted=True))
        top.addLayout(who, 1)
        b = button("Parolamı değiştir", "lock")
        b.clicked.connect(self.change_password)
        top.addWidget(b)
        acc.body.addLayout(top)
        lay.addWidget(acc)

        look = Card("Görünüm", "Tema ve vurgu rengi bu bilgisayarda hatırlanır")
        g = QFormLayout()
        g.setVerticalSpacing(12)
        from ... import i18n
        self.theme = Segmented([(k, i18n.tx("tema", v)) for k, v in THEMES], T.name)
        self.theme.changed.connect(self.set_theme)
        g.addRow("Tema", self.theme)
        self.lang = Segmented(list(i18n.LANGS.items()), i18n.LANG)
        self.lang.changed.connect(self.set_lang)
        g.addRow("Dil", self.lang)
        self.accent_row = QHBoxLayout()
        self.accent_btns = {}
        from PyQt6.QtWidgets import QPushButton
        for key, (name, _, _) in ACCENTS.items():
            sw = QPushButton()
            sw.setFixedSize(34, 34)
            sw.setCheckable(True)
            sw.setAccessibleName(i18n.t(name))
            sw.setToolTip(i18n.t(name))
            sw.setCursor(Qt.CursorShape.PointingHandCursor)
            sw.clicked.connect(lambda _=False, k=key: self.set_accent(k))
            self.accent_row.addWidget(sw)
            self.accent_btns[key] = sw
        self.accent_row.addStretch(1)
        self.accent_note = label("", muted=True, wrap=True)
        self.accent_row.insertSpacing(self.accent_row.count() - 1, 10)
        self.accent_row.insertWidget(self.accent_row.count() - 1, self.accent_note)    # right next to the circles
        aw = QWidget()
        aw.setLayout(self.accent_row)
        self.accent_row.setContentsMargins(0, 0, 0, 0)
        g.addRow("Vurgu rengi", aw)
        self.theme_hint = label("Office: Word'ün mavi düzeni · VS Açık / Koyu: Visual Studio'nun renk düzeni. Üst "
                                "çubuktaki ay / güneş düğmesi açık ↔ koyu karşılığına geçer.", muted=True, wrap=True)
        g.addRow("", self.theme_hint)
        from .. import motion
        self.anim = QCheckBox("Animasyonlar (sayfa geçişi, grafik ve sayaçlar)")
        self.anim.setChecked(str(motion.QSettings(motion.APP_ORG, "WMS").value(motion.KEY, "1")) == "1")
        self.anim.toggled.connect(motion.set_enabled)
        g.addRow("", self.anim)
        look.body.addLayout(g)
        lay.addWidget(look)
        self._paint_accents()
        T.changed.connect(self._paint_accents)                  # also stay in sync with the moon / sun button in the top bar

    def _paint_accents(self):
        from PyQt6.QtGui import QIcon
        from ...i18n import t
        from .. import icons
        from ..theme import contrast

        cur = T.c.get("accent", "mavi")
        fixed = bool(T.c.get("fixed_accent"))                 # preset theme (Office / VS): no accent choice
        for key, sw in self.accent_btns.items():
            col = ACCENTS[key][2 if T.is_dark else 1][0]
            selected = key == cur and not fixed
            ring = T.c["text"] if selected else "transparent"
            foreground = max(("#000000", "#FFFFFF"), key=lambda ink: contrast(ink, col))
            sw.setChecked(selected)
            sw.setIcon(icons.icon("check", foreground, 15) if selected else QIcon())
            sw.setEnabled(not fixed)
            sw.setStyleSheet(f"QPushButton {{ background:{col}; border:3px solid {ring}; border-radius:17px; padding:0; }}"
                             f"QPushButton:hover, QPushButton:focus {{ border:3px solid {T.c.get('focus', T.c['primary'])}; }}"
                             f"QPushButton:disabled {{ background:{col}; border:3px solid transparent; }}")
            sw.setGraphicsEffect(None)
            if fixed:
                from PyQt6.QtWidgets import QGraphicsOpacityEffect
                eff = QGraphicsOpacityEffect(sw)
                eff.setOpacity(0.3)
                sw.setGraphicsEffect(eff)
        self.accent_note.setText(t("Bu tema kendi vurgu rengini kullanır") if fixed else t(ACCENTS[cur][0]))
        if self.theme.current != T.name:                      # may have been changed from the top bar
            self.theme.set_current(T.name, emit=False)

    def set_lang(self, lang: str):
        from ... import i18n
        i18n.save_lang(lang)
        self.ctx.info("Language changed — restart the application" if lang == "en"
                      else "Dil değişti — uygulamayı yeniden başlatın")

    def set_accent(self, key: str):
        from PyQt6.QtWidgets import QApplication
        QSettings(APP_ORG, "WMS").setValue("accent", key)
        apply_theme(QApplication.instance(), T.name, key)
        self._paint_accents()

    # ------------------------------------------------------------------ Stock and audit
    def _build_stock(self, ctx, admin):
        lay = self.pages["stock"]
        comp = Card("Firma", "Kenar çubuğunda ve pencere başlığında görünür (kurulumda girilen ad)")
        cr = QHBoxLayout()
        from PyQt6.QtWidgets import QLineEdit
        self.company = QLineEdit()
        self.company.setMaxLength(60)
        self.company.setMinimumHeight(36)
        self.company.setPlaceholderText("örn. ABC Makina A.Ş.")
        self.company.setEnabled(admin)
        cr.addWidget(label("Firma adı", muted=True))
        cr.addWidget(self.company, 1)
        csv0 = button("Kaydet", "check", variant="primary")
        csv0.clicked.connect(self.save_company)
        csv0.setEnabled(admin)
        cr.addWidget(csv0)
        comp.body.addLayout(cr)
        lay.addWidget(comp)

        if ctx.can("cost"):                             # prices / costs: only who sees them
            from ... import money
            cur = Card("Para birimi", "Birim fiyat, stok değeri ve kullanım maliyeti bu para biriminde gösterilir. "
                                      "Tutarlar çevrilmez: fiyatları bu para biriminde girin.")
            cu = QHBoxLayout()
            self.currency = QComboBox()
            self.currency.setMinimumHeight(36)
            for k, (_sym, text) in money.CURRENCIES.items():
                self.currency.addItem(text, k)
            self.currency.setCurrentIndex(max(0, self.currency.findData(money.code())))
            self.currency.setEnabled(admin)
            cu.addWidget(label("Maliyet", muted=True))
            cu.addWidget(self.currency)
            cs = button("Kaydet", "check", variant="primary")
            cs.clicked.connect(self.save_currency)
            cs.setEnabled(admin)
            cu.addWidget(cs)
            cu.addStretch(1)
            cur.body.addLayout(cu)
            lay.addWidget(cur)

        thr = Card("Uyarı eşiği", "Kullanılabilir miktar ≤ min × çarpan olduğunda ürün 'Uyarı' durumuna geçer; "
                                  "≤ min ise 'Kritik'")
        f = QHBoxLayout()
        self.factor = QDoubleSpinBox()
        self.factor.setRange(1.0, 5.0)
        self.factor.setSingleStep(0.1)
        self.factor.setDecimals(2)
        self.factor.setMinimumHeight(36)
        self.factor.setFixedWidth(140)
        f.addWidget(label("Çarpan", muted=True))
        f.addWidget(self.factor)
        sv = button("Kaydet", "check", variant="primary")
        sv.clicked.connect(self.save_factor)
        sv.setEnabled(admin)
        f.addWidget(sv)
        f.addStretch(1)
        thr.body.addLayout(f)
        lay.addWidget(thr)

        cnt = Card("Son kullanma", "Raf ömrü tanımlı partiler bu kadar gün kala uyarılır")
        cg = QGridLayout()
        cg.setHorizontalSpacing(12)
        self.c_spins = {}
        for i, (key, text, suffix, mx) in enumerate((("expiry_warn_days", "Son kullanma uyarısı", " gün önce", 365),)):
            sp = QSpinBox()
            sp.setRange(1, mx)
            sp.setSuffix(suffix)
            sp.setEnabled(admin)
            r, c = divmod(i, 2)
            cg.addWidget(label(text, muted=True), r, c * 2)
            cg.addWidget(sp, r, c * 2 + 1)
            self.c_spins[key] = sp
        cnt.body.addLayout(cg)
        csv = button("Kaydet", "check", variant="primary")
        csv.clicked.connect(self.save_count_cfg)
        csv.setEnabled(admin)
        cnt.body.addWidget(csv, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(cnt)

        sec = Card("Oturum güvenliği", "Bilgisayar bu süre kullanılmazsa (klavye, fare, okuyucu) oturum kendiliğinden "
                                       "kapanır; açık bırakılan ekranda başkası işlem yapamaz")
        sr = QHBoxLayout()
        self.idle_min = QSpinBox()
        self.idle_min.setRange(0, 480)
        self.idle_min.setSuffix(" dk")
        self.idle_min.setSpecialValueText("Kapalı")
        self.idle_min.setEnabled(admin)
        sr.addWidget(label("Oturum zaman aşımı", muted=True))
        sr.addWidget(self.idle_min)
        isv = button("Kaydet", "check", variant="primary")
        isv.clicked.connect(self.save_idle)
        isv.setEnabled(admin)
        sr.addWidget(isv)
        sr.addStretch(1)
        sec.body.addLayout(sr)
        lay.addWidget(sec)

        health = Card("Veri tutarlılığı", "Stok, hareket defterinden hesaplanır; anlık stok tablosu defterle karşılaştırılır. "
                                          "Arka planda saatte bir kendiliğinden de denetlenir.")
        hr = QHBoxLayout()
        chk = button("Stok tutarlılığını kontrol et", "shield", variant="primary")
        chk.clicked.connect(self.check_consistency)
        chk.setEnabled(admin)
        aud = button("Olası hataları denetle", "alert",
                     tip="Girişte stok beklerken rafa kabul, mükerrer kayıt, adreslenmemiş giriş stoğu, açık alan…")
        aud.clicked.connect(self.run_audit)
        hr.addWidget(chk)
        hr.addWidget(aud)
        hr.addStretch(1)
        health.body.addLayout(hr)
        self.health_lbl = label("Veritabanı uygulama dışından değiştirilmedikçe defter ve anlık stok tablosu her zaman "
                                "aynıdır; yanlış kayıt 19 veritabanı koruması tarafından engellenir.", muted=True, wrap=True)
        health.body.addWidget(self.health_lbl)
        lay.addWidget(health)

    # ------------------------------------------------------------------ Data and backup
    def _build_data(self, ctx, admin):
        lay = self.pages["data"]
        from ..excel_import import run_import, save_template
        data = Card("Excel'den aktarım", "Boş şablonu doldurun, sonra aktarın. Kaydetmeden önce dosya kontrol edilir")
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        firsts = []
        for r, (title, kind, text, tip) in enumerate((
                ("Ürünler (stok değişmez)", "products", "Excel'den ürün aktar",
                 "Ürün bilgileri, kategoriler ve teknik özellikler; stok değişmez"),
                ("Makineler", "machines", "Excel'den makine aktar", "Makine adı, hat, istasyon ve plaka bilgileri"))):
            imp = button(text, "upload", tip=tip)
            imp.clicked.connect(lambda _=False, k=kind: run_import(self, self.ctx, k))
            tpl = button("Boş şablon oluştur", "download", tip="Güncel kategori ve listelerle boş Excel dosyası")
            tpl.clicked.connect(lambda _=False, k=kind: save_template(self, self.ctx, k))
            grid.addWidget(label(title), r, 0)
            row = [imp, tpl]
            if kind == "products":
                full = button("Kayıtlı ürünleri indir", "download",
                              tip="Ürünleri aynı şablonda indirir; Excel'de düzeltip yeniden aktarın")
                full.clicked.connect(lambda: save_template(self, self.ctx, "products", True))
                row.append(full)
            firsts.append(imp)
            line = flow_host(10)
            for b in row:
                b.setEnabled(ctx.can("catalog"))
                line.layout().addWidget(b)
            grid.addWidget(line, r, 1)
        for b in firsts:                                 # the same width: the buttons of both rows stand below each other
            b.setMinimumWidth(max(x.sizeHint().width() for x in firsts))
        grid.setColumnStretch(1, 1)
        data.body.addLayout(grid)
        first = Card("Toplu yükleme", "Raflar, ürünler, resimler ve stok tek Excel'den; stok yalnız bir kez yüklenir")
        from .. import first_load
        fr_host = flow_host(8)
        fr = fr_host.layout()
        self.load_btn = button("Excel'i yükle…", "upload", variant="primary", tip="Önce kontrol edilir; yönetici parolası gerekir")
        self.load_btn.clicked.connect(lambda: first_load.run_load(self, self.ctx))
        self.load_pics = QCheckBox("Resimlerle")
        get = button("Yükleme Excel'ini indir", "download", tip="Boş uygulamada boş form; sonra kayıtlı bilgiler ve stokla dolu")
        get.clicked.connect(lambda: first_load.save_workbook(self, self.ctx, self.load_pics.isChecked()))
        of = button("Yükleme klasörünü aç", "archive", variant="ghost")
        of.clicked.connect(lambda: first_load.open_folder(self.ctx))
        for w in (get, self.load_pics, self.load_btn, of):
            w.setEnabled(admin)
            fr.addWidget(w)
        first.body.addWidget(fr_host)
        self.load_lbl = label("", muted=True, wrap=True)
        first.body.addWidget(self.load_lbl)
        lay.addWidget(first)
        lay.addWidget(data)

        bk = Card("Yedekleme", "Her gün ilk açılışta (ve arka planda) otomatik yedek alınır, son 14 gün saklanır")
        br_host = flow_host(8)
        br = br_host.layout()
        bak = button("Şimdi yedek al…", "database")
        bak.clicked.connect(self.backup)
        bak.setEnabled(admin)
        rst = button("Yedekten geri yükle…", "refresh",
                     tip="Seçilen yedeği doğrular; mevcut durumun güvenlik yedeğini alıp yerine koyar")
        rst.clicked.connect(self.restore)
        rst.setEnabled(admin)
        od = button("Veri klasörünü aç", "archive", variant="ghost")
        od.clicked.connect(self.open_data_dir)
        for w in (bak, rst, od):
            br.addWidget(w)
        bk.body.addWidget(br_host)
        self.path_lbl = label(f"Veri klasörü: {DATA_DIR}", muted=True, wrap=True)
        self.path_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        bk.body.addWidget(self.path_lbl)
        self.auto_lbl = label("", muted=True, wrap=True)
        bk.body.addWidget(self.auto_lbl)
        lay.addWidget(bk)

        mir = Card("Yedek kopyası (ikinci konum)", "Günlük yedek ve resimler ağ klasörüne / USB'ye de kopyalanır. "
                                                   "Son 30 yedek ve son 12 ayın birer yedeği tutulur; kopyalanan "
                                                   "resimler silinmez.")
        self.mirror_lbl = label("", wrap=True)
        mir.body.addWidget(self.mirror_lbl)
        mr_host = flow_host(8)
        mr = mr_host.layout()
        for text, ic, fn in (("Klasör seç…", "archive", self.pick_mirror), ("Şimdi kopyala", "database", self.mirror_now),
                             ("Kapat", "x", self.clear_mirror)):
            b = button(text, ic, variant="ghost" if text == "Kapat" else "")
            b.clicked.connect(fn)
            b.setEnabled(admin)
            mr.addWidget(b)
        mir.body.addWidget(mr_host)
        lay.addWidget(mir)

    # ------------------------------------------------------------------ Notifications and background
    def _build_notify(self, ctx, admin):
        lay = self.pages["notify"]
        from ...services import mailer
        mail = Card("Günlük e-posta özeti", "Siparişsiz kritik stok, geciken sipariş, yaklaşan değişimler, giriş alanında "
                                            "bekleyenler — her gün bir kez")
        self.m_enabled = QCheckBox("Etkin (ayarlanan saatten sonra gönderilir; pencere kapalıyken arka planda da)")
        self.m_host, self.m_user, self.m_from, self.m_to = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.m_pass = QLineEdit()
        self.m_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.m_port = QSpinBox()
        self.m_port.setRange(1, 65535)
        self.m_sec = QComboBox()
        for k, v in mailer.SECURITY.items():
            self.m_sec.addItem(v, k)
        self.m_sec.currentIndexChanged.connect(
            lambda _: self.m_port.setValue({"starttls": 587, "ssl": 465, "none": 25}[self.m_sec.currentData()]))
        self.m_hour = QSpinBox()
        self.m_hour.setRange(0, 23)
        self.m_hour.setSuffix(":00")
        self.m_host.setPlaceholderText("örn. smtp.office365.com, smtp.gmail.com")
        self.m_user.setPlaceholderText("Kullanıcı (genelde e-posta adresi)")
        self.m_pass.setPlaceholderText("Parola / uygulama parolası")
        self.m_from.setPlaceholderText("Gönderen (boşsa kullanıcı)")
        self.m_to.setPlaceholderText("Alıcılar, virgülle: bakim@firma.com, sef@firma.com")
        mail.body.addWidget(self.m_enabled)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        cells = [("Sunucu", self.m_host), ("Güvenlik", self.m_sec), ("Port", self.m_port), ("Saat", self.m_hour),
                 ("Kullanıcı", self.m_user), ("Parola", self.m_pass), ("Gönderen", self.m_from), ("Alıcılar", self.m_to)]
        for i, (t, w) in enumerate(cells):
            r, c = divmod(i, 2)
            grid.addWidget(label(t, muted=True), r, c * 2)
            grid.addWidget(w, r, c * 2 + 1)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        mail.body.addLayout(grid)
        wk_host = flow_host(8)
        wk = wk_host.layout()
        self.w_on = QCheckBox("Haftalık Excel raporu da gönder (kullanım, eksikler, sayım farkları, son kullanma…)")
        self.w_day = QComboBox()
        self.w_day.addItems(mailer.WEEKDAYS)
        wk.addWidget(self.w_on)
        wk.addWidget(self.w_day)
        mail.body.addWidget(wk_host)
        self.mail_lbl = label("", muted=True, wrap=True)
        mail.body.addWidget(self.mail_lbl)
        mb = QHBoxLayout()
        sv2 = button("Kaydet", "check", variant="primary")
        sv2.clicked.connect(self.save_mail)
        ts = button("Deneme gönder", "upload", tip="Şimdiki özet ayarlanan alıcılara hemen gönderilir")
        ts.clicked.connect(self.test_mail)
        for b in (sv2, ts):
            b.setEnabled(admin)
            mb.addWidget(b)
        mb.addStretch(1)
        mail.body.addLayout(mb)

        from ... import autostart
        from .. import background
        bgc = Card("Arka planda çalışma", "Bu bilgisayar için · yedek, yedek kopyası, e-posta özeti, stok uyarıları ve "
                                         "tutarlılık nöbeti pencere kapalıyken de sürer")
        self.bg_on = QCheckBox("Pencere kapatılınca bildirim alanında çalışmaya devam et (oturum kapanır)")
        self.bg_on.setChecked(background.bg_enabled())
        self.bg_on.toggled.connect(background.set_bg_enabled)
        self.bg_auto = QCheckBox("Windows açılınca arka planda başlat (giriş penceresi açılmaz)")
        self.bg_auto.setEnabled(autostart.supported())
        self.bg_auto.toggled.connect(self.set_autostart)
        self.bg_lbl = label("", muted=True, wrap=True)
        for w in (self.bg_on, self.bg_auto, self.bg_lbl):
            bgc.body.addWidget(w)
        lay.addWidget(bgc)                  # background first (email and alerts depend on it), then email
        lay.addWidget(mail)

    # ------------------------------------------------------------------ Destek
    def _build_support(self, ctx):
        lay = self.pages["support"]
        sup = Card("Destek", "Sorun bildirirken sistem bilgisini veya destek paketini gönderin")
        srow_host = flow_host(8)
        srow = srow_host.layout()
        cp = button("Sistem bilgisini kopyala", "copy", tip="Sürümler, veritabanı durumu, yazıcılar — panoya")
        cp.clicked.connect(self.copy_info)
        pk = button("Destek paketi oluştur…", "archive", variant="primary",
                    tip="Sistem bilgisi + işlem günlükleri + hata kayıtları + etiket şablonları (.zip)")
        pk.clicked.connect(self.support_bundle)
        logs = button("İşlem günlüğünü aç", "list", tip="Tüm işlemler, uyarılar ve hatalar: logs/wms.log")
        logs.clicked.connect(self.open_logs)
        for w in (pk, cp, logs):
            srow.addWidget(w)
        sup.body.addWidget(srow_host)
        sup.body.addWidget(label("Destek paketi: sistem bilgisi, işlem günlükleri, hata kayıtları ve etiket şablonları. "
                                 "Veritabanı kopyası isteğe bağlıdır; kopyada parola özetleri silinir.", muted=True,
                                 wrap=True))
        lay.addWidget(sup)
        tips = Card("Sık karşılaşılanlar")
        for q, a in (("Stok ekranla uyuşmuyor", "Ayarlar → Stok ve denetim → Stok tutarlılığını kontrol et; sonra rafı "
                                                "sayıp Stok düzeltme ile işleyin."),
                     ("Yanlış işlem girdim", "İşlemden sonra çıkan bildirimdeki 'Geri al' veya Hareketler → Geri al. "
                                            "Kayıt silinmez, ters kayıt yazılır."),
                     ("Etiket okunmuyor", "Etiketler → Son baskılar'dan aynı QR ile yeniden basın; okuyucunun klavye "
                                         "düzeni Windows'la aynı olmalı."),
                     ("Uygulama açılmıyor", "WarehouseManagement.exe --selftest ile kurulumu doğrulayın; error.log ve "
                                           "logs/wms.log dosyalarını destek paketiyle gönderin.")):
            tips.body.addWidget(label(f"<b>{q}</b><br><span style='color:{T.c['muted']}'>{a}</span>", wrap=True))
        lay.addWidget(tips)

    # ------------------------------------------------------------------ About
    def _build_about(self):
        lay = self.pages["about"]
        from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR
        from PyQt6.QtWidgets import QFrame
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
        col.addWidget(label(TAGLINE, muted=True))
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

        lc = Card("Lisans ve cihaz")
        self.license_state = Badge()
        lc.actions.addWidget(self.license_state)
        lf = QFormLayout()
        self.license_owner = self._about_value()
        self.device_value = self._about_value()
        lf.addRow(label("Lisans sahibi", muted=True), self.license_owner)
        lf.addRow(label("Cihaz kodu", muted=True), self.device_value)
        lc.body.addLayout(lf)
        lr_host = flow_host(8)
        lr = lr_host.layout()
        lk = button("Etkinleştirme kodu gir…", "lock", variant="primary")
        lk.clicked.connect(self.enter_license)
        lk.setEnabled(self.ctx.can("settings"))
        lr.addWidget(lk)
        copy_device = button("Cihaz kodunu kopyala", "copy")
        copy_device.clicked.connect(self._copy_device_code)
        lr.addWidget(copy_device)
        lc.body.addWidget(lr_host)
        lay.addWidget(lc)
        self._show_license()

        upd = Card("Güncelleme", "Ağ klasöründeki yeni sürüm arka planda kontrol edilir; internet gerekmez")
        self.update_state = Badge()
        upd.actions.addWidget(self.update_state)
        ur = QHBoxLayout()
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
        for w, k in ((self.u_dir, 1), (pk, 0), (self.u_check, 0), (self.u_install, 0)):
            ur.addWidget(w, k)
        upd.body.addLayout(ur)
        self.u_lbl = label("", muted=True, wrap=True)
        self.u_lbl.setTextFormat(Qt.TextFormat.RichText)
        upd.body.addWidget(self.u_lbl)
        lay.addWidget(upd)

        support = Card("Destek")
        sr = QHBoxLayout()
        for title, icon, callback in [
            ("Destek araçları", "activity", lambda: self.open_with(section="support")),
            ("Veri klasörü", "archive", self.open_data_dir),
            ("GitHub sayfası", "upload", self.open_github),
        ]:
            action = button(title, icon)
            action.clicked.connect(callback)
            sr.addWidget(action)
        sr.addStretch(1)
        support.body.addLayout(sr)
        lay.addWidget(support)

        tech = Card("Teknik bilgi")
        tg = QFormLayout()
        tg.setVerticalSpacing(6)
        from ... import i18n
        for k, v in (("Uygulama", f"{i18n.t(APP_NAME)} {VERSION}"),
                     ("Veritabanı şeması", str(SCHEMA_VERSION)), ("Geliştirici", AUTHOR),
                     ("Çalışma ortamı", f"Python {platform.python_version()} · PyQt {PYQT_VERSION_STR} · Qt {QT_VERSION_STR}"),
                     ("İşletim sistemi", f"{platform.system()} {platform.release()} ({platform.machine()})"),
                     ("Veri klasörü", str(DATA_DIR))):
            tg.addRow(label(k, muted=True), self._about_value(v))
        tech.body.addLayout(tg)
        lay.addWidget(tech)

        lic = Card("Açık kaynak bileşenler", "Bu uygulama aşağıdaki açık kaynak yazılımlarla geliştirilmiştir")
        lg = QGridLayout()
        lg.setHorizontalSpacing(18)
        lg.setVerticalSpacing(4)
        for i, (n, use, l) in enumerate(COMPONENTS):
            lg.addWidget(label(f"<b>{n}</b>"), i, 0)
            lg.addWidget(label(use, muted=True), i, 1)
            lg.addWidget(label(l, muted=True), i, 2)
        lg.setColumnStretch(1, 1)
        lic.body.addLayout(lg)
        lay.addWidget(lic)
        legal = Card("Lisans ve sözleşmeler", "Kurulumda gösterilen metinler")
        lr = QHBoxLayout()
        for key, title in LEGAL:
            b = button(title, "shield" if key == "privacy" else "list")
            b.clicked.connect(lambda _=False, k=key, t=title: self.show_legal(k, t))
            lr.addWidget(b)
        lr.addStretch(1)
        legal.body.addLayout(lr)
        lay.addWidget(legal)
        lay.addWidget(label(copyright_line(), muted=True, wrap=True))

    @staticmethod
    def _about_value(value=""):
        item = label(value, wrap=True)
        item.setTextFormat(Qt.TextFormat.PlainText)
        item.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse |
                                     Qt.TextInteractionFlag.TextSelectableByKeyboard)
        return item

    def _style_about(self):
        from .. import icons
        c = T.c
        self.account_avatar.setStyleSheet(f"background:{c['primary']}; color:{c['on_primary']}; border-radius:23px; "
                                          "font-weight:700; font-size:16px;")
        for i, (_, _, icon) in enumerate(SECTIONS):
            self.nav.item(i).setIcon(icons.icon(icon, c["muted"], 18))
        self.nav.setStyleSheet(
            f"QListWidget#settingsNav {{ background:{c['surface']}; color:{c['text']}; "
            f"border:1px solid {c['border']}; border-radius:8px; padding:5px; }}"
            f"QListWidget#settingsNav::item:selected {{ background:{c['primary_soft']}; "
            f"color:{c['text']}; border-left:3px solid {c['primary']}; }}"
        )
        self.about_hero.setStyleSheet(
            f"QFrame#aboutHero {{ background:{c['surface']}; border:1px solid {c['border']}; border-radius:8px; }}"
        )
        self.about_title.setStyleSheet("font-size:24px; font-weight:700;")

    def _open_about_guide(self):
        window = self.window()
        if hasattr(window, "show_manual"):
            window.show_manual()

    def _copy_device_code(self):
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.device_value.text())
        self.ctx.ok("Cihaz kodu panoya kopyalandı", keep=False)

    def open_github(self):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(AUTHOR_URL))

    def open_data_dir(self):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(DATA_DIR)))

    def open_logs(self):
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        from ... import log as applog
        applog.LOG_DIR.mkdir(parents=True, exist_ok=True)
        target = applog.LOG_FILE if applog.LOG_FILE.exists() else applog.LOG_DIR
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def check_consistency(self):
        from PyQt6.QtWidgets import QMessageBox
        from ...services import stock
        from ...db import health_check, install_guards
        problems = health_check(self.ctx.engine)
        if any("korumaları eksik" in p for p in problems):
            install_guards(self.ctx.engine)                    # deleted guards are rebuilt
            problems = health_check(self.ctx.engine)
        from ... import seal
        with self.ctx.scope() as s:
            diffs = stock.verify_balances(s)
            sv = seal.verify(s)
            av = seal.verify(s, seal.AUDIT)
        if not sv["ok"]:                              # ledger changed from outside: not repaired, restore a backup
            problems = list(problems) + [f"Hareket defteri mührü #{sv['first_bad']} numaralı kayıtta bozuk "
                                         "(uygulama dışından değiştirilmiş)"]
        if not av["ok"]:
            problems = list(problems) + [f"Denetim kaydı mührü #{av['first_bad']} numaralı kayıtta bozuk "
                                         "(uygulama dışından değiştirilmiş)"]
        if problems:
            self.health_lbl.setText("✕ " + " · ".join(problems))
            self.ctx.fail("Veritabanı kontrolünde sorun var")
        if not diffs and not problems:
            self.health_lbl.setText(f"✓ Tutarlı: dosya sağlam, korumalar etkin, {sv['checked']} hareketin ve "
                                    f"{av['checked']} denetim kaydının mührü doğru, anlık stok tablosu hareket "
                                    "defteriyle birebir aynı.")
            return self.ctx.ok("Stok tutarlı")
        if not diffs:
            return
        self.health_lbl.setText(f"✕ {len(diffs)} adres/ürün/partide fark bulundu.")
        if QMessageBox.question(self, "Stok tutarlılığı",
                                f"{len(diffs)} kayıtta anlık stok tablosu hareket defterinden farklı.\n"
                                "Bu genellikle veritabanının uygulama dışından değiştirilmesiyle olur.\n\n"
                                "Anlık stok tablosu hareket defterinden yeniden kurulsun mu? (Hareketler değişmez.)") \
                == QMessageBox.StandardButton.Yes:
            with self.ctx.scope() as s:
                n = stock.rebuild_balances(s)
                auth.audit(s, self.ctx.username, "SETTING", f"stok tablosu defterden yeniden kuruldu ({len(diffs)} fark)")
            self.health_lbl.setText(f"✓ Yeniden kuruldu ({n} satır). Artık tutarlı.")
            self.ctx.ok("Stok tablosu yeniden kuruldu")
            self.ctx.data_changed.emit()

    def run_audit(self):
        from ..audit_dialog import AuditDialog
        AuditDialog(self.ctx, self).exec()

    def change_password(self):
        if ChangePasswordDialog(self.ctx.engine, self.ctx.user, False, self).exec():
            self.ctx.ok("Parolanız güncellendi")

    def set_theme(self, name):
        from PyQt6.QtCore import QSettings
        from PyQt6.QtWidgets import QApplication
        from ...config import APP_ORG
        apply_theme(QApplication.instance(), name)
        QSettings(APP_ORG, "WMS").setValue("theme", name)
        self._paint_accents()

    def refresh(self, *_):
        super().refresh()
        autos = paths.backup_files(DATA_DIR / paths.BACKUPS / paths.AUTO)
        self.auto_lbl.setText(f"Otomatik yedek: her gün ilk açılışta alınır, son 14 gün saklanır. "
                              f"Son: {autos[-1].name if autos else 'henüz yok'}")
        from ...services import mailer
        with self.ctx.scope() as s:
            self.factor.setValue(float(get_setting(s, "warning_factor", str(WARNING_FACTOR))))
            mdir, mlast = get_setting(s, "backup_mirror_dir", ""), get_setting(s, "backup_mirror_last", "")
            merr = get_setting(s, "backup_mirror_error", "")
            cfg = mailer.load_config(s)
            has_pass, sent = bool(get_setting(s, "mail_pass", "")), get_setting(s, "mail_last_sent", "")
        from ...services import full_load
        with self.ctx.scope() as s:
            st = full_load.status(s)
        self.load_btn.setEnabled(st["open"] and self.ctx.can("settings"))
        self.load_lbl.setText(st["reason"])
        self.load_lbl.setVisible(bool(st["reason"]))
        self.factor.setEnabled(self.ctx.can("settings"))
        from ..theme import T as _T
        if not mdir:
            self.mirror_lbl.setText(f"<span style='color:{_T.c['warning']}'>⚠ Ayarlı değil</span> — yedekler yalnız bu "
                                    "bilgisayarda. Ağ klasörü veya USB seçin.")
        else:
            st = (f"<span style='color:{_T.c['danger']}'>✕ Son deneme başarısız: {merr}</span>" if merr else
                  f"<span style='color:{_T.c['success']}'>✓ Son kopya: {mlast or 'henüz yok'}</span>")
            self.mirror_lbl.setText(f"Klasör: <b>{mdir}</b><br>{st}")
        self.m_enabled.setChecked(cfg["mail_enabled"])
        self.m_host.setText(cfg["mail_host"])
        self.m_sec.blockSignals(True)
        self.m_sec.setCurrentIndex(max(0, self.m_sec.findData(cfg["mail_security"])))
        self.m_sec.blockSignals(False)
        self.m_port.setValue(cfg["mail_port"])
        self.m_user.setText(cfg["mail_user"])
        self.m_pass.clear()
        self.m_pass.setPlaceholderText("Kayıtlı (değiştirmek için yazın)" if has_pass else "Parola / uygulama parolası")
        self.m_from.setText(cfg["mail_from"])
        self.m_to.setText(cfg["mail_to"])
        self.m_hour.setValue(cfg["mail_hour"])
        with self.ctx.scope() as s:
            self.w_on.setChecked(get_setting(s, "report_weekly", "0") == "1")
            self.w_day.setCurrentIndex(int(get_setting(s, "report_weekday", "0") or 0))
            ccfg = {"expiry_warn_days": float(get_setting(s, "expiry_warn_days", "30") or 30)}
            from ..background import IDLE_DEFAULT_MIN
            self.idle_min.setValue(int(float(get_setting(s, "session_idle_min", str(IDLE_DEFAULT_MIN)) or 0)))
            self.u_dir.setText(get_setting(s, "update_dir", ""))
            self.company.setText(get_setting(s, "company_name", ""))
        for k, sp in self.c_spins.items():
            sp.setValue(int(ccfg[k]))
        self._update_info()
        self.mail_lbl.setText(f"Son gönderim: {sent or 'henüz yok'}. Parola Windows kullanıcınıza özel şifreli saklanır.")
        from PyQt6.QtCore import QSettings as _QS
        from ... import autostart
        from ...config import APP_ORG as _ORG
        self.bg_auto.blockSignals(True)
        self.bg_auto.setChecked(autostart.is_enabled())
        self.bg_auto.blockSignals(False)
        last = _QS(_ORG, "WMS").value("bg/last", "")
        self.bg_lbl.setText(f"Son kontrol: {last or 'henüz yok'} · 15 dakikada bir. Hemen çalıştırmak: simge → "
                            "Şimdi kontrol et · kapatmak: simge → Çıkış.")
        self.bg_lbl.adjustSize()

    def set_autostart(self, on: bool):
        from ... import autostart
        try:
            ok = autostart.set_enabled(on)
        except OSError as e:
            self.ctx.fail(f"Windows başlangıç ayarı değiştirilemedi: {e}")
            ok = autostart.is_enabled()
        self.bg_auto.blockSignals(True)
        self.bg_auto.setChecked(ok)
        self.bg_auto.blockSignals(False)
        if ok == on:
            self.ctx.ok("Windows açılınca arka planda başlayacak" if on else "Windows açılışında başlatma kapatıldı",
                        keep=False)

    # ---- backup copy ----
    def pick_mirror(self):
        d = QFileDialog.getExistingDirectory(self, "Yedek kopyası klasörü (ağ klasörü / USB)", str(Path.home()))
        if not d:
            return
        with self.ctx.scope() as s:
            set_setting(s, "backup_mirror_dir", d)
            auth.audit(s, self.ctx.username, "SETTING", f"yedek kopyası klasörü: {d}")
        self.mirror_now()

    def mirror_now(self):
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication
        from ...db import auto_mirror
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            ok, msg = auto_mirror(self.ctx.engine, force=True)
        finally:
            QApplication.restoreOverrideCursor()
        if ok is None:
            self.ctx.warn("Önce yedek kopyası klasörü seçin")
        elif ok:
            self.ctx.ok(f"Yedek kopyalandı: {Path(msg).name}", "Yedek kopyası")
        else:
            self.ctx.fail(msg, "Yedek kopyalanamadı")
        self.refresh()

    def clear_mirror(self):
        with self.ctx.scope() as s:
            set_setting(s, "backup_mirror_dir", "")
            set_setting(s, "backup_mirror_error", "")
        self.refresh()

    # ---- e-posta ----
    def _mail_form(self) -> dict:
        return {"mail_enabled": self.m_enabled.isChecked(), "mail_host": self.m_host.text().strip(),
                "mail_port": self.m_port.value(), "mail_security": self.m_sec.currentData(),
                "mail_user": self.m_user.text().strip(), "mail_from": self.m_from.text().strip(),
                "mail_to": self.m_to.text().strip(), "mail_hour": self.m_hour.value()}

    def save_mail(self) -> bool:
        from ...services import mailer
        form = self._mail_form()
        if form["mail_enabled"]:
            try:
                mailer.validate({**form, "recipients": [x.strip() for x in form["mail_to"].replace(";", ",").split(",")
                                                         if x.strip()]})
            except mailer.MailError as e:
                self.ctx.fail(str(e), "E-posta ayarı")
                return False
        with self.ctx.scope() as s:
            mailer.save_config(s, form, self.m_pass.text() if self.m_pass.text() else None)
            set_setting(s, "report_weekly", "1" if self.w_on.isChecked() else "0")
            set_setting(s, "report_weekday", str(self.w_day.currentIndex()))
            auth.audit(s, self.ctx.username, "SETTING", f"e-posta özeti: {'açık' if form['mail_enabled'] else 'kapalı'}")
        self.ctx.ok("E-posta ayarları kaydedildi", keep=False)
        self.refresh()
        return True

    def test_mail(self):
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication
        from ...services import mailer
        if not self.save_mail():
            return
        with self.ctx.scope() as s:
            cfg = mailer.load_config(s)
            subject, html, text, n = mailer.build_summary(s)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            mailer.send(cfg, "[Deneme] " + subject, html, text, timeout=15)
        except mailer.MailError as e:
            return self.ctx.fail(str(e), "Deneme e-postası")
        finally:
            QApplication.restoreOverrideCursor()
        self.ctx.ok(f"Deneme e-postası gönderildi: {', '.join(cfg['recipients'])}", "E-posta")

    def save_company(self):
        from ...setup_config import clean_company
        name = clean_company(self.company.text())
        with self.ctx.scope() as s:
            set_setting(s, "company_name", name)
            auth.audit(s, self.ctx.username, "SETTING", f"firma adı: {name}")
        self.company.setText(name)
        win = self.window()                                 # shown at once in the sidebar and the window title
        if hasattr(win, "brand_sub"):
            from ...config import APP_NAME as _APP
            win.company = name
            win.brand_sub.setText(name or "Ekipman deposu")
            from ...i18n import t as _t
            win.setWindowTitle(" — ".join(x for x in (_t(_APP), name, self.ctx.user["full_name"]) if x))
        self.ctx.ok("Firma adı kaydedildi")

    def save_idle(self):
        with self.ctx.scope() as s:
            set_setting(s, "session_idle_min", str(self.idle_min.value()))
            auth.audit(s, self.ctx.username, "SETTING", f"oturum zaman aşımı: {self.idle_min.value()} dk")
        self.ctx.ok("Oturum zaman aşımı kaydedildi")

    def save_count_cfg(self):
        with self.ctx.scope() as s:
            for k, sp in self.c_spins.items():
                set_setting(s, k, str(sp.value()))
            auth.audit(s, self.ctx.username, "SETTING", "son kullanma: " +
                       ", ".join(f"{k}={sp.value()}" for k, sp in self.c_spins.items()))
        self.ctx.ok("Son kullanma ayarı kaydedildi")
        self.ctx.data_changed.emit()

    def _show_license(self):
        from ... import license as _lic
        st = _lic.status()
        from ...i18n import t as _t
        title, tone = {"active": ("Etkin", "success"), "dev": ("Geliştirme sürümü", "muted")}.get(
            st["state"], ("Etkinleştirme gerekiyor", "danger"))
        self.license_state.set(_t(title), tone)
        self.license_state.setToolTip(_t(st["message"]))
        self.license_owner.setText(st.get("customer") or "—")
        self.device_value.setText(st["device"])

    def enter_license(self):
        from ..license_dialog import LicenseDialog
        dlg = LicenseDialog(self)
        if dlg.exec():
            owner = dlg.st.get("customer", "")
            self.ctx.ok(f"Bu bilgisayar etkinleştirildi · Kayıtlı: {owner}" if owner
                        else "Bu bilgisayar etkinleştirildi")
        self._show_license()

    # ---- update ----
    def _update_info(self):
        from ...i18n import t
        from ...services import updates
        from ..worker import run_async
        folder = self.u_dir.text().strip()
        if self._update_job is not None and self._update_job[0] == folder:
            return
        if not folder:
            self._update_job = None
            self._show_update(folder, None, None)
            return
        token = object()
        self._update_job = (folder, token)
        self._new_version = None
        self.u_check.setEnabled(False)
        self.u_install.setEnabled(False)
        self.update_state.set(t("Kontrol ediliyor…"), "muted")
        self.u_lbl.clear()

        def done(new, error):
            if self._update_job == (folder, token):
                self._update_job = None
                self._show_update(folder, new, error)

        run_async(lambda: updates.check(folder, strict=True), done, self)

    def _show_update(self, folder, new, error):
        from ...i18n import t
        self._new_version = new
        self.u_check.setEnabled(True)
        if not folder:
            self.update_state.set(t("Klasör ayarlanmamış"), "muted")
            self.u_lbl.setText("Güncelleme klasörü ayarlı değil. Yeni kurulum dosyası (WarehouseManagement-Setup-X.Y.Z.exe) "
                               "imzasıyla (.exe.sig) birlikte bu ağ klasörüne konunca tüm bilgisayarlarda bildirim çıkar.")
        elif error is not None:
            self.update_state.set(t("Klasöre ulaşılamıyor"), "warning")
            self.u_lbl.setText(t("Ağ bağlantısını ve güncelleme klasörüne okuma izninizi kontrol edin."))
        elif new:
            from html import escape
            self.update_state.set(t("Yeni sürüm var"), "primary")
            notes = escape(new["notes"][:600]).replace("\n", "<br>")
            self.u_lbl.setText(f"<b>Yeni sürüm: {new['version']}</b> (kurulu: {VERSION})"
                               + (f"<br>{notes}" if notes else ""))
        else:
            self.update_state.set(t("Yeni sürüm bulunamadı"), "success")
            self.u_lbl.clear()
        self.u_install.setEnabled(bool(new and new["installer"]))

    def pick_update_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Güncelleme klasörü (ağ klasörü)", self.u_dir.text() or str(Path.home()))
        if not d:
            return
        with self.ctx.scope() as s:
            set_setting(s, "update_dir", d)
            auth.audit(s, self.ctx.username, "SETTING", f"güncelleme klasörü: {d}")
        self.u_dir.setText(d)
        self._update_info()

    def install_update(self):
        from PyQt6.QtWidgets import QMessageBox
        new = getattr(self, "_new_version", None)
        if not new or not new["installer"]:
            return
        if QMessageBox.question(self, "Güncelle", f"Sürüm {new['version']} kurulacak. Uygulama kapanır, kurulum "
                                "öncesi yedek alınır, veriler korunur. Devam edilsin mi?") != QMessageBox.StandardButton.Yes:
            return
        import subprocess
        # No file is run before its signature is verified: setup is copied to a local temp folder, the copy is verified
        # and that copy is run (changing the file in the network folder afterwards has no effect).
        from ...services import updates
        try:
            local = updates.stage(new["installer"])
        except updates.UpdateError as e:
            with self.ctx.scope() as s:
                auth.audit(s, self.ctx.username, "UPDATE_REJECTED", f"sürüm {new['version']}: {e}")
            QMessageBox.critical(self, "Güncelleme doğrulanamadı",
                                 f"Güncelleme çalıştırılmadı: {e}. Kurulum dosyasını yayıncıdan yeniden alın.")
            return
        backup_database(self.ctx.engine, DATA_DIR / paths.BACKUPS / f"{paths.PRE_UPDATE}{VERSION}")
        with self.ctx.scope() as s:
            auth.audit(s, self.ctx.username, "UPDATE_START", f"sürüm {new['version']} (imza doğrulandı)")
        subprocess.Popen([str(local)], close_fds=True)
        from PyQt6.QtWidgets import QApplication
        QApplication.instance().quit()

    def show_legal(self, key: str, title: str):
        from PyQt6.QtWidgets import QDialog, QPlainTextEdit

        from ... import i18n
        dlg = QDialog(self)
        dlg.setWindowTitle(title)
        dlg.resize(820, 640)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(12)
        lay.addWidget(label(title, h2=True))
        text = QPlainTextEdit(legal_text(key, i18n.LANG) or i18n.t(LEGAL_MISSING))
        text.setReadOnly(True)
        lay.addWidget(text, 1)
        close = button("Kapat")
        close.clicked.connect(dlg.accept)
        lay.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        dlg.exec()

    def save_currency(self):
        from ... import money
        new = self.currency.currentData()
        with self.ctx.scope() as s:
            old = money.save(s, new)
            if old != new:
                auth.audit(s, self.ctx.username, "SETTING", f"para birimi: {old} → {new}")
        self.ctx.ok(f"Para birimi: {money.CURRENCIES[new][1]}")
        self.ctx.data_changed.emit()

    def save_factor(self):
        with self.ctx.scope() as s:
            set_setting(s, "warning_factor", str(self.factor.value()))
            auth.audit(s, self.ctx.username, "SETTING", f"warning_factor={self.factor.value()}")
        self.ctx.ok("Eşik kaydedildi")
        self.ctx.data_changed.emit()

    def backup(self):
        d = QFileDialog.getExistingDirectory(self, "Yedek klasörü", str(Path.home()))
        if not d:
            return
        try:
            p = backup_database(self.ctx.engine, d)
        except Exception as e:
            return self.ctx.fail(str(e))
        self.ctx.ok(f"Yedek alındı: {p.name}")

    def copy_info(self):
        from PyQt6.QtWidgets import QApplication
        from ...services import support
        QApplication.clipboard().setText(support.info_text(support.system_info(self.ctx.engine)))
        self.ctx.ok("Sistem bilgisi panoya kopyalandı", keep=False)

    def support_bundle(self):
        from PyQt6.QtWidgets import QMessageBox
        from ...services import support
        q = QMessageBox(QMessageBox.Icon.Question, "Destek paketi",
                        "Pakete sistem bilgisi, işlem günlükleri, hata kayıtları ve etiket şablonları eklenecek.\n\n"
                        "Veritabanının bir kopyası da eklensin mi? (Sorunun aynısını görmek için gerekebilir; stok "
                        "verisi içerir. Parola özetleri kopyadan silinir.)", parent=self)
        with_db = q.addButton("Veritabanıyla", QMessageBox.ButtonRole.YesRole)
        q.addButton("Veritabanı olmadan", QMessageBox.ButtonRole.NoRole)
        cancel = q.addButton("Vazgeç", QMessageBox.ButtonRole.RejectRole)
        q.exec()
        if q.clickedButton() is cancel:
            return
        from datetime import datetime
        path, _ = QFileDialog.getSaveFileName(self, "Destek paketi", str(Path.home() / "Desktop" /
                                              f"support_pack_{datetime.now():%Y%m%d_%H%M}.zip"), "Zip (*.zip)")
        if not path:
            return
        res = {}
        if self.ctx.save_file(lambda: res.update(p=support.make_bundle(self.ctx.engine, path,
                                                                      q.clickedButton() is with_db)),
                              "Destek paketi oluşturuldu"):
            from PyQt6.QtCore import QUrl
            from PyQt6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(res["p"]).parent)))

    def eventFilter(self, obj, event):                # noqa: N802 (Qt name)
        """Seven quick clicks on the version open the administrator's reset window (it is in no menu)."""
        from PyQt6.QtCore import QEvent, QTimer
        if obj is getattr(self, "version_badge", None) and self.ctx.can("settings") and event.type() in (
                QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick):
            import time
            now = time.monotonic()
            self._badge_clicks = [x for x in self._badge_clicks if now - x < 4] + [now]
            if len(self._badge_clicks) >= 7:
                self._badge_clicks = []
                from ..first_load import run_reset
                QTimer.singleShot(0, lambda: run_reset(self, self.ctx))
        return super().eventFilter(obj, event)

    def restore(self):
        from ...db import inspect_backup
        path, _ = QFileDialog.getOpenFileName(self, "Geri yüklenecek yedek", str(DATA_DIR / paths.BACKUPS),
                                              "Veritabanı (*.db)")
        if not path:
            return
        try:
            info = inspect_backup(path)
        except ValueError as e:
            return self.ctx.fail(f"Yedek kullanılamaz: {e}")
        last = str(info["last"])[:16].replace("T", " ") or "—"
        from ..first_load import run_restore
        run_restore(self, self.ctx, path,
                    f"{Path(path).name}\n\n{info['products']} ürün · {info['movements']} hareket · {info['users']} "
                    f"kullanıcı\nSon hareket: {last}\n\nBu yedekten sonraki tüm kayıtlar geri alınır. Mevcut durumun "
                    "güvenlik yedeği önce otomatik alınır.\nGeri yüklemeden sonra uygulama kapanır; yeniden açıp giriş yapın.")
