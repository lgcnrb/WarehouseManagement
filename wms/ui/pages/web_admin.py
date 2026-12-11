# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Web server management (administrator): status, start / stop / restart, port, addresses + QR, certificate; open
sessions (who, IP, device, since when) with remote sign-out; the access log (sign-ins, operations, errors) with
filters and Excel export. Refreshes itself every few seconds while it is on screen."""
from datetime import datetime, timedelta

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout, QLabel, QMessageBox, QSpinBox,
                             QTabWidget, QVBoxLayout, QWidget)

from ...config import ROLES
from ...services import auth, web_log
from .. import web_control
from ..base import Cell, Page, make_table, selected_key, set_rows
from ..widgets import Card, KpiCard, Segmented, button, flow_host, label, no_wheel, search_edit

REFRESH_MS = 5000


class WebAdminPage(Page):
    title = "Web sunucusu"
    subtitle = "Telefon / tablet / tarayıcı erişimi: durum, açık oturumlar ve erişim kaydı"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.start_btn = button("Başlat", "check", variant="primary")
        self.start_btn.clicked.connect(self.toggle)
        self.restart_btn = button("Yeniden başlat", "refresh")
        self.restart_btn.clicked.connect(self.restart)
        self.actions.addWidget(self.restart_btn)
        self.actions.addWidget(self.start_btn)

        kp = QGridLayout()
        kp.setSpacing(12)
        self.k_state = KpiCard("Durum", "database", "primary")
        self.k_sess = KpiCard("Açık oturum", "users", "success")
        self.k_req = KpiCard("Bugün istek", "activity", "muted")
        self.k_ops = KpiCard("Bugün işlem", "repeat", "primary")
        self.k_fail = KpiCard("Hatalı giriş", "lock", "warning")
        for i, k in enumerate((self.k_state, self.k_sess, self.k_req, self.k_ops, self.k_fail)):
            kp.addWidget(k, 0, i)
        self.body.addLayout(kp)

        conn = Card("Bağlantı", "Telefonda bu adresi açın veya QR'ı okutun; tarayıcıdan 'Ana ekrana ekle' ile uygulama gibi kurulabilir.")
        self._primary_url = ""
        row = QHBoxLayout()
        self.qr = QLabel()
        self.qr.setFixedSize(120, 120)
        row.addWidget(self.qr, 0, Qt.AlignmentFlag.AlignTop)
        box = QVBoxLayout()
        self.addr = label("", wrap=True)
        self.addr.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(self.addr)
        pr = QHBoxLayout()
        pr.addWidget(label("Port", muted=True))
        self.port = QSpinBox()
        self.port.setRange(1024, 65535)
        self.port.setMaximumWidth(120)
        pr.addWidget(self.port)
        b = button("Portu uygula")
        b.clicked.connect(self.apply_port)
        pr.addWidget(b)
        self.copy_url_btn = button("Bağlantıyı kopyala", "copy", tip="Birincil telefon / tarayıcı bağlantısını panoya kopyala")
        self.copy_url_btn.setEnabled(False)
        self.copy_url_btn.clicked.connect(self.copy_url)
        pr.addWidget(self.copy_url_btn)
        pr.addStretch(1)
        box.addLayout(pr)
        cr = QHBoxLayout()                                   # the local CA: trusted once per device, no warning
        self.trust_btn = button("Bu bilgisayara güven", "shield",
                                tip="Yerel sertifikayı bu Windows kullanıcısının güvenilen kök sertifikalarına ekler: "
                                    "bu bilgisayarın tarayıcıları artık 'bağlantı gizli değil' demez.")
        self.trust_btn.clicked.connect(self.trust_here)
        cr.addWidget(self.trust_btn)
        self.ca_hint = label("", muted=True, wrap=True)
        cr.addWidget(self.ca_hint, 1)
        box.addLayout(cr)
        row.addLayout(box, 1)
        conn.body.addLayout(row)
        self.body.addWidget(conn)

        self.tabs = QTabWidget()
        # open sessions
        sw = QWidget()
        sl = QVBoxLayout(sw)
        sl.setContentsMargins(0, 8, 0, 0)
        bar = QHBoxLayout()
        bar.addWidget(label("Web'e giriş yapmış cihazlar. Kapatılan oturumdaki cihaz yeniden giriş yapmak zorunda kalır.",
                            muted=True, wrap=True), 1)
        self.kick_btn = button("Oturumu kapat", "logout")
        self.kick_btn.clicked.connect(self.kick_selected)
        self.kick_all_btn = button("Tümünü kapat", "x")
        self.kick_all_btn.clicked.connect(self.kick_all)
        bar.addWidget(self.kick_btn)
        bar.addWidget(self.kick_all_btn)
        sl.addLayout(bar)
        self.sess = make_table(["Kullanıcı", "Ad soyad", "Rol", "IP adresi", "Cihaz", "Giriş", "Son etkinlik", "İstek"],
                               stretch=[1], keep=[5, 6])
        self.sess.itemSelectionChanged.connect(lambda: self.kick_btn.setEnabled(selected_key(self.sess) is not None))
        sl.addWidget(self.sess, 1)
        self.tabs.addTab(sw, "Açık oturumlar")
        # access log
        lw = QWidget()
        ll = QVBoxLayout(lw)
        ll.setContentsMargins(0, 8, 0, 0)
        f_host = flow_host(6)                            # the filters go on below in a narrow window
        f = f_host.layout()
        self.range = Segmented([("1", "Bugün"), ("7", "7 gün"), ("30", "30 gün"), ("90", "90 gün")], "1")
        self.range.changed.connect(lambda *_: self.load_log())
        self.kind = Segmented([("all", "Tümü"), ("important", "Önemli"), ("logins", "Girişler"), ("errors", "Hatalar")],
                              "important")
        self.kind.changed.connect(lambda *_: self.load_log())
        self.user = QComboBox()
        self.user.setMinimumWidth(150)
        self.user.currentIndexChanged.connect(lambda *_: self.load_log())
        no_wheel(self.port, self.user)
        self.search = search_edit("IP, cihaz, ayrıntı ara…")
        self.search.changed.connect(self.load_log)
        ex = button("Excel'e aktar", "download")
        ex.clicked.connect(lambda: self.log.export_excel())
        for w in (self.range, self.kind, self.user):
            f.addWidget(w)
        self.search.setMinimumWidth(180)
        self.search.setProperty("flowFill", True)
        f.addWidget(self.search)
        f.addWidget(ex)
        ll.addWidget(f_host)
        self.log = make_table(["Zaman", "Kullanıcı", "IP adresi", "Cihaz", "İşlem", "Sonuç", "Süre (ms)", "Ayrıntı"],
                              stretch=[7], keep=[0, 4], sort=(0, Qt.SortOrder.DescendingOrder))
        ll.addWidget(self.log, 1)
        ll.addWidget(label(f"Kayıtlar {web_log.RETENTION_DAYS} gün saklanır. Sayfa dosyaları (görsel, stil) kaydedilmez.",
                           muted=True))
        self.tabs.addTab(lw, "Erişim kaydı")
        card = Card()
        self.tabs.setMinimumHeight(220)
        card.body.addWidget(self.tabs, 1)
        self.body.addWidget(card, 1)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        ctl = web_control.instance()
        if ctl is not None:
            ctl.status_changed.connect(self.tick)

    # ---- life cycle ----
    def showEvent(self, e):
        super().showEvent(e)
        self.timer.start(REFRESH_MS)

    def hideEvent(self, e):
        timer = self.__dict__.get("timer")       # gone if Python frees an open window (its scroll area hides the page)
        if timer is not None:
            timer.stop()
        super().hideEvent(e)

    def refresh(self, *_):
        super().refresh()
        self.port.setValue(web_control.WebControl.port())
        self._fill_users()
        self.tick()

    def tick(self):
        """Status, sessions and the log (pending log rows are written first so the screen is current)."""
        ctl = web_control.instance()
        srv = ctl.server if ctl and ctl.running else None
        if srv:
            srv.flush_log()
        self._status(ctl, srv)
        self._sessions(srv)
        self.load_log()

    # ---- status ----
    def _status(self, ctl, srv):
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        with self.ctx.scope() as s:
            sm = web_log.summary(s, today)
        if srv:
            up = datetime.now() - srv.started_at
            h, m = divmod(int(up.total_seconds()) // 60, 60)
            self.k_state.set("Açık", f"port {srv.port} · {h} sa {m} dk", "success")
            self.start_btn.setText("Durdur")
            fp = ":".join(srv.fingerprint[i:i + 2] for i in range(0, 32, 2)).upper()
            from ...i18n import t as _t
            other = (f"<br><span style='color:gray'>{_t('Diğer ağ kartları (sanal ağ veya VPN olabilir):')} "
                     f"{' · '.join(srv.other_urls)}</span>" if srv.other_urls else "")
            self.addr.setText("<br>".join(f"<b>{u}</b>" for u in srv.urls) + other
                              + f"<br><span style='color:gray'>{_t('Sertifika:')} {fp}… · {_t('geçerlilik')} "
                                f"{srv.cert_until}</span>")
            if srv.urls:
                self._primary_url = srv.urls[0]
                self.qr.setPixmap(web_control.qr_pixmap(srv.urls[0], 120))
                self.ca_hint.setText(_t("Telefonda uyarı çıkmaması için cihaz başına bir kez:") +
                                     f" <b>{srv.urls[0]}/ca</b> — " + _t("iPhone profili, Android / Windows / Mac dosyası."))
            else:
                self._primary_url = ""
        else:
            self._primary_url = ""
            err = ctl.error if ctl else "Bu oturumda kullanılamıyor"
            self.k_state.set("Kapalı", err or "Başlat ile açın", "danger" if err else "muted")
            self.start_btn.setText("Başlat")
            self.addr.setText(err or "Sunucu kapalı. Başlat'a basın; ilk açılışta Windows güvenlik duvarı izin isterse "
                                     "'Özel ağlar' için izin verin.")
            self.qr.clear()
            self.ca_hint.setText("")
        self.start_btn.setEnabled(ctl is not None)
        self.restart_btn.setEnabled(srv is not None)
        self.copy_url_btn.setEnabled(bool(self._primary_url))
        self.k_req.set(str(sm["requests"]), f"{sm['ips']} farklı IP · {sm['users']} kullanıcı")
        self.k_ops.set(str(sm["operations"]), "taşıma, alan, tüketim, iade, sayım")
        self.k_fail.set(str(sm["failed_logins"]), "hatalı parola veya izinsiz hesap",
                        "danger" if sm["failed_logins"] else "muted")

    def _sessions(self, srv):
        rows = srv.list_sessions() if srv else []
        set_rows(self.sess, [[r["username"], r["full_name"], ROLES.get(r["role"], r["role"]), r["ip"], r["device"] or "—",
                              Cell(f"{r['created']:%d.%m %H:%M}", num=r["created"].timestamp()),
                              Cell(f"{r['seen']:%H:%M:%S}", num=r["seen"].timestamp()),
                              Cell(str(r["requests"]), num=r["requests"])] for r in rows],
                 [r["sid"] for r in rows])
        self.sess.empty_text = "Açık oturum yok" if srv else "Sunucu kapalı"
        self.k_sess.set(str(len(rows)), ", ".join(sorted({r["username"] for r in rows}))[:60] or "—")
        self.kick_btn.setEnabled(selected_key(self.sess) is not None)
        self.kick_all_btn.setEnabled(bool(rows))

    def _fill_users(self):
        cur = self.user.currentData()
        with self.ctx.scope() as s:
            names = web_log.users(s)
        self.user.blockSignals(True)
        self.user.clear()
        self.user.addItem("Tüm kullanıcılar", "")
        for n in names:
            self.user.addItem(n, n)
        self.user.setCurrentIndex(max(0, self.user.findData(cur)) if cur else 0)
        self.user.blockSignals(False)

    # ---- access log ----
    def load_log(self, *_):
        since = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=int(self.range.current) - 1)
        with self.ctx.scope() as s:
            rows = web_log.query(s, since=since, user=self.user.currentData() or "", kind=self.kind.current,
                                 text=self.search.text())
        tone = lambda st: "danger" if st >= 500 or st in (401, 403) else "warning" if st >= 400 else "success"
        set_rows(self.log, [[Cell(f"{r['ts']:%d.%m.%Y %H:%M:%S}", num=r["ts"].timestamp()), r["username"] or "—",
                             r["ip"], r["device"] or "—", r["action_label"],
                             Cell(str(r["status"]), tone=tone(r["status"]), num=r["status"], align="center"),
                             Cell(str(r["ms"]), num=r["ms"]), r["detail"]] for r in rows])
        self.log.empty_text = "Bu süzgeçte kayıt yok"
        self.tabs.setTabText(1, f"Erişim kaydı · {len(rows)}")

    # ---- actions ----
    def _ctl(self):
        ctl = web_control.instance()
        if ctl is None:
            self.ctx.fail("Web arayüzü bu oturumda kullanılamıyor")
        return ctl

    def toggle(self):
        ctl = self._ctl()
        if ctl is None:
            return
        on = not ctl.running
        if not on and ctl.server and ctl.server.list_sessions() and QMessageBox.question(
                self, "Web sunucusunu durdur", "Açık oturumlar kapanır; cihazlar işlem yapamaz. Durdurulsun mu?") \
                != QMessageBox.StandardButton.Yes:
            return
        ctl.configure(on, self.port.value())
        self._audit("açıldı" if ctl.running else "durduruldu")
        if ctl.error:
            self.ctx.fail(ctl.error)
        self.tick()

    def restart(self):
        ctl = self._ctl()
        if ctl is None:
            return
        ctl.stop()
        ctl.apply()
        self._audit("yeniden başlatıldı")
        self.ctx.ok("Web sunucusu yeniden başlatıldı") if ctl.running else self.ctx.fail(ctl.error)
        self.tick()

    def copy_url(self):
        if not self._primary_url:
            return
        QApplication.clipboard().setText(self._primary_url)
        self.ctx.ok(f"Bağlantı kopyalandı · {self._primary_url}", keep=False)

    def apply_port(self):
        ctl = self._ctl()
        if ctl is None:
            return
        ctl.configure(ctl.enabled(), self.port.value())
        self._audit(f"port {self.port.value()}")
        if ctl.error:
            self.ctx.fail(ctl.error)
        self.tick()

    def kick_selected(self):
        sid = selected_key(self.sess)
        if sid is None:
            return self.ctx.fail("Önce bir oturum seçin")
        self._kick(sid)

    def kick_all(self):
        if QMessageBox.question(self, "Oturumları kapat", "Bütün web oturumları kapatılsın mı?") \
                == QMessageBox.StandardButton.Yes:
            self._kick(None)

    def _kick(self, sid):
        ctl = web_control.instance()
        if not ctl or not ctl.running:
            return
        n = ctl.server.kick(sid, self.ctx.username)
        with self.ctx.scope() as s:
            auth.audit(s, self.ctx.username, "WEB_SESSION_END", f"{n} oturum kapatıldı")
        self.ctx.ok(f"{n} oturum kapatıldı")
        self.tick()

    def _audit(self, what: str):
        with self.ctx.scope() as s:
            auth.audit(s, self.ctx.username, "WEB_SERVER", what)

    def trust_here(self):
        """Adds the local CA to this Windows user's trusted roots (Windows asks for confirmation)."""
        import subprocess
        import sys as _sys
        from ...config import DATA_DIR
        ca = DATA_DIR / "web" / "ca.pem"
        if not ca.exists():
            return self.ctx.fail("Önce web sunucusunu bir kez başlatın (sertifika ilk açılışta üretilir)")
        if _sys.platform != "win32":
            return self.ctx.fail("Yalnız Windows'ta: diğer sistemlerde /ca sayfasındaki adımları izleyin")
        r = subprocess.run(["certutil", "-user", "-addstore", "-f", "Root", str(ca)], capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode == 0:
            self.ctx.ok("Sertifika bu bilgisayara eklendi — tarayıcıyı kapatıp yeniden açın")
        else:
            self.ctx.fail("Sertifika eklenmedi (onay verilmedi ya da Windows izin vermedi)")
