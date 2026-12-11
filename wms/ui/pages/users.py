# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""User management (administrator only): accounts, roles and permissions, lock / password, audit log."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QListWidget, QListWidgetItem, QMessageBox, QWidget

from ...config import PERMISSION_LABELS, PERMISSIONS, ROLE_INFO, ROLES
from ...i18n import t as tr
from ...services import auth
from ..base import Cell, Page, make_table, selected_key, set_rows
from ..dialogs import ResetPasswordDialog, UserDialog
from ..widgets import Badge, Card, KpiCard, Segmented, button, divider, flow_host, label, no_wheel, search_edit

STATUS_TONE = {"Aktif": "success", "Pasif": "muted", "Kilitli": "danger", "Parola bekliyor": "warning"}


def _dt(v, fmt="%d.%m.%Y %H:%M"):
    return v.strftime(fmt) if v else "—"


class UsersPage(Page):
    title = "Kullanıcılar"
    subtitle = "Hesaplar, roller ve yetkiler, parola ve kilit işlemleri, denetim kaydı"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.users: dict[int, dict] = {}
        add = button("Yeni kullanıcı", "plus", variant="primary")
        add.clicked.connect(lambda: self.edit(None))
        self.actions.addWidget(add)

        kpis = QHBoxLayout()
        kpis.setSpacing(14)
        self.k_total = KpiCard("Kullanıcı", "users", "primary")
        self.k_active = KpiCard("Aktif", "user-check", "success")
        self.k_locked = KpiCard("Kilitli", "lock", "danger")
        self.k_pending = KpiCard("Parola bekleyen", "alert", "warning")
        self.k_total.set_clickable(lambda: self._quick_status(""))
        self.k_active.set_clickable(lambda: self._quick_status("Aktif"))
        self.k_locked.set_clickable(lambda: self._quick_status("Kilitli"))
        self.k_pending.set_clickable(lambda: self._quick_status("Parola bekliyor"))
        for k in (self.k_total, self.k_active, self.k_locked, self.k_pending):
            kpis.addWidget(k, 1)
        self.body.addLayout(kpis)

        self.seg = Segmented([("users", "Kullanıcılar"), ("roles", "Rol yetkileri"), ("audit", "Denetim kaydı")], "users")
        self.seg.changed.connect(self._switch)
        self.body.addWidget(self.seg)

        # ---- users ----
        self.users_wrap = QWidget()
        self.users_box = QHBoxLayout(self.users_wrap)
        self.users_box.setContentsMargins(0, 0, 0, 0)
        self.users_box.setSpacing(14)
        self.ucard = Card("Kullanıcı listesi", icon_name="users")
        self.u_count = label("", muted=True)
        self.ucard.actions.addWidget(self.u_count)
        bar = flow_host(8)
        self.search = search_edit("Kullanıcı adı veya ad soyad ara…")
        self.search.setProperty("flowFill", True)
        self.search.setMinimumWidth(180)
        self.search.changed.connect(self._fill_users)
        self.role_f = QComboBox()
        self.role_f.setMinimumHeight(38)
        self.role_f.addItem("Tüm roller", "")
        for k, v in ROLES.items():
            self.role_f.addItem(v, k)
        self.role_f.currentIndexChanged.connect(self._fill_users)
        self.status_f = QComboBox()
        self.status_f.setMinimumHeight(38)
        self.status_f.addItem("Tüm durumlar", "")
        for st in STATUS_TONE:
            self.status_f.addItem(st, st)
        self.status_f.currentIndexChanged.connect(self._fill_users)
        no_wheel(self.role_f, self.status_f)
        for w in (self.search, self.role_f, self.status_f):
            bar.layout().addWidget(w)
        self.ucard.body.addWidget(bar)
        self.utable = make_table(["Kullanıcı", "Ad soyad", "Rol", "Durum", "Son giriş", "30 gün"], stretch=[1],
                                 keep=[0, 2, 3, 4])
        self.utable.horizontalHeaderItem(5).setToolTip("Son 30 günde yaptığı stok işlemi sayısı")
        self.utable.doubleClicked.connect(lambda _: self.edit(selected_key(self.utable)))
        self.utable.itemSelectionChanged.connect(self._selection_changed)
        self.ucard.body.addWidget(self.utable, 1)
        btns_host = flow_host(8)
        btns = btns_host.layout()
        self.b_edit = button("Düzenle", "edit")
        self.b_edit.clicked.connect(lambda: self.edit(selected_key(self.utable)))
        self.b_reset = button("Parola sıfırla", "lock")
        self.b_reset.clicked.connect(self.reset)
        self.b_unlock = button("Kilidi aç", "unlock")
        self.b_unlock.clicked.connect(self.unlock)
        self.b_toggle = button("Pasife al", "user-x")
        self.b_toggle.clicked.connect(self.toggle_active)
        self.b_delete = button("Sil", "trash", variant="danger")
        self.b_delete.clicked.connect(self.delete)
        for b in (self.b_edit, self.b_reset, self.b_unlock, self.b_toggle):
            btns.addWidget(b)
        btns.addWidget(self.b_delete)
        self.ucard.body.addWidget(btns_host)
        self.users_box.addWidget(self.ucard, 7)

        self.dcard = Card("Ayrıntı", icon_name="user")
        self.d_name = label("", h2=True)
        self.d_meta = label("", muted=True, wrap=True)
        self.d_status = QHBoxLayout()
        self.d_role = label("", wrap=True)
        self.d_activity = QListWidget()
        self.d_activity.setWordWrap(True)
        self.d_activity.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.d_activity.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.dcard.body.addWidget(self.d_name)
        self.dcard.body.addWidget(self.d_meta)
        self.dcard.body.addLayout(self.d_status)
        self.dcard.body.addWidget(self.d_role)
        self.dcard.body.addWidget(divider())
        self.dcard.body.addWidget(label("Son etkinlik", muted=True))
        self.dcard.body.addWidget(self.d_activity, 1)
        self.users_box.addWidget(self.dcard, 4)
        self.body.addWidget(self.users_wrap, 1)

        # ---- role permissions ----
        self.rcard = Card("Rol yetkileri", "Her rolün yapabildikleri. Kullanıcıya rol, Düzenle'den verilir.",
                          icon_name="shield")
        self.rtable = make_table(["Yetki"] + list(ROLES.values()), stretch=[0])
        self.rtable.setSortingEnabled(False)
        self.rtable.verticalHeader().setDefaultSectionSize(34)
        self.rcard.body.addWidget(self.rtable, 1)
        for k, v in ROLE_INFO.items():
            self.rcard.body.addWidget(label(f"<b>{ROLES[k]}:</b> {v}", wrap=True))
        self.body.addWidget(self.rcard, 1)

        # ---- audit log: the Audit log page itself (date range, search), embedded ----
        from .audit_log import AuditLogPage
        self.acard = AuditLogPage(ctx)
        self.acard.embed()
        self.body.addWidget(self.acard, 1)
        self._fill_roles()
        self._switch("users")

    # ---- view ----
    def open_with(self, tab: str | None = None, **kw):
        super().open_with(**kw)
        if tab in self.seg.buttons:
            self.seg.set_current(tab)

    def _switch(self, key):
        self.users_wrap.setVisible(key == "users")
        self.rcard.setVisible(key == "roles")
        self.acard.setVisible(key == "audit")

    def _fill_roles(self):
        rows = []
        for perm, text in PERMISSION_LABELS.items():
            rows.append([text] + [Cell("✓", "success", align="center") if role in PERMISSIONS.get(perm, set())
                                  else Cell("—", "muted", align="center") for role in ROLES])
        rows.insert(0, ["Görüntüleme (stok, ürünler, hareketler)"] + [Cell("✓", "success", align="center")] * len(ROLES))
        set_rows(self.rtable, rows)

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            users = auth.list_users(s)
        self.users = {u["id"]: u for u in users}
        self.k_total.set(str(len(users)), "hesap")
        self.k_active.set(str(sum(u["status"] != "Pasif" for u in users)),
                          f"{sum(not u['active'] for u in users)} pasif")
        locked = sum(u["locked"] for u in users)
        self.k_locked.set(str(locked), "Kilidi aç ile açılır" if locked else "kilitli hesap yok",
                          "danger" if locked else "muted")
        pending = sum(u["must_change"] for u in users)
        self.k_pending.set(str(pending), "ilk girişte parola belirleyecek" if pending else "yok",
                           "warning" if pending else "muted")
        self._fill_users()

    def _quick_status(self, status: str):
        self.seg.set_current("users")
        idx = self.status_f.findData(status)
        if idx >= 0:
            self.status_f.setCurrentIndex(idx)

    def _fill_users(self, *_):
        t, role, st = self.search.text().strip().lower(), self.role_f.currentData(), self.status_f.currentData()
        keep = selected_key(self.utable)
        users = [u for u in self.users.values()
                 if (not role or u["role"] == role) and (not st or u["status"] == st)
                 and (not t or t in f"{u['username']} {u['full_name']}".lower())]
        self.u_count.setText(f"{len(users)} / {len(self.users)} {tr('hesap')}"
                             if len(users) != len(self.users) else f"{len(users)} {tr('hesap')}")
        set_rows(self.utable, [[Cell(u["username"] + ("  (siz)" if u["username"] == self.ctx.username else ""), bold=True),
                                u["full_name"], u["role_label"], Cell(u["status"], STATUS_TONE[u["status"]]),
                                Cell(_dt(u["last_login"], "%d.%m.%y %H:%M"),
                                     num=u["last_login"].timestamp() if u["last_login"] else 0,
                                     align="left"),
                                u["moves_30d"]] for u in users], [u["id"] for u in users])
        row = 0 if self.utable.rowCount() else -1          # no selection: first user, so the detail panel is not empty
        for r in range(self.utable.rowCount()):
            if self.utable.item(r, 0).data(Qt.ItemDataRole.UserRole + 1) == keep:
                row = r
                break
        if row >= 0:
            self.utable.selectRow(row)
        self._selection_changed()

    def _selected(self) -> dict | None:
        uid = selected_key(self.utable)
        return self.users.get(uid) if uid is not None else None

    def _selection_changed(self):
        u = self._selected()
        me = bool(u) and u["username"] == self.ctx.username
        for b in (self.b_edit, self.b_reset):
            b.setEnabled(u is not None)
        self.b_unlock.setEnabled(bool(u) and u["locked"])
        self.b_toggle.setEnabled(bool(u) and not me)
        self.b_delete.setEnabled(bool(u) and not me)
        self.b_toggle.setText("Aktifleştir" if u and not u["active"] else "Pasife al")
        self._fill_detail(u)

    def _fill_detail(self, u: dict | None):
        while self.d_status.count():
            w = self.d_status.takeAt(0).widget()
            if w:                       # do not show above the panel while waiting for deletion
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self.d_activity.clear()
        if not u:
            self.d_name.setText("Kullanıcı seçin")
            self.d_meta.setText("Ayrıntı ve son etkinlik burada görünür.")
            self.d_role.setText("")
            return
        self.d_name.setText(u["full_name"])
        self.d_meta.setText(f"{u['username']} · oluşturma {_dt(u['created_at'], '%d.%m.%Y')} · son giriş {_dt(u['last_login'])}"
                            + (f" · kilit {_dt(u['locked_until'], '%H:%M')}'e kadar" if u["locked"] else "")
                            + (f" · {u['failed_count']} hatalı deneme" if u["failed_count"] else ""))
        self.d_status.addWidget(Badge(u["role_label"], "primary"))
        self.d_status.addWidget(Badge(u["status"], STATUS_TONE[u["status"]]))
        self.d_status.addStretch(1)
        self.d_role.setText(ROLE_INFO.get(u["role"], ""))
        with self.ctx.scope() as s:
            acts = auth.user_activity(s, u["username"], 25)
        if not acts:
            self.d_activity.addItem("Henüz etkinlik yok")
        for a in acts:
            it = QListWidgetItem(f"{a['ts']:%d.%m %H:%M}  ·  {a['kind']}\n{a['text']}")
            self.d_activity.addItem(it)

    # ---- actions ----
    def _run(self, fn, ok_msg: str):
        try:
            with self.ctx.scope() as s:
                fn(s)
        except auth.AuthError as e:
            return self.ctx.fail(str(e))
        self.ctx.ok(ok_msg)
        self.ctx.data_changed.emit()

    def edit(self, uid):
        if uid is None and self.sender() is self.b_edit:
            return self.ctx.fail("Önce bir kullanıcı seç")
        user = self.users.get(uid) if uid else None
        if UserDialog(self.ctx, user, self).exec():
            self.ctx.ok("Kullanıcı kaydedildi")
            self.ctx.data_changed.emit()

    def reset(self):
        u = self._selected()
        if u is None:
            return self.ctx.fail("Önce bir kullanıcı seç")
        if ResetPasswordDialog(self.ctx, u, self).exec():
            self.ctx.ok(f"{u['username']} için parola sıfırlandı; ilk girişte değiştirecek")
            self.ctx.data_changed.emit()

    def unlock(self):
        u = self._selected()
        if u:
            self._run(lambda s: auth.unlock_user(s, u["id"], self.ctx.username), f"{u['username']} hesabının kilidi açıldı")

    def toggle_active(self):
        u = self._selected()
        if not u:
            return
        if u["active"] and QMessageBox.question(
                self, "Pasife al", f"{u['full_name']} ({u['username']}) artık giriş yapamaz. Geçmiş kayıtları korunur.\n"
                                   "Devam edilsin mi?") != QMessageBox.StandardButton.Yes:
            return
        self._run(lambda s: auth.set_active(s, u["id"], not u["active"], self.ctx.username),
                  f"{u['username']} {'pasife alındı' if u['active'] else 'aktifleştirildi'}")

    def delete(self):
        u = self._selected()
        if not u:
            return
        if QMessageBox.question(self, "Kullanıcıyı sil", f"{u['full_name']} ({u['username']}) kalıcı olarak silinsin mi?\n"
                                "Stok işlemi yapmış hesaplar silinemez; onları pasife alın.") != QMessageBox.StandardButton.Yes:
            return
        self._run(lambda s: auth.delete_user(s, u["id"], self.ctx.username), f"{u['username']} silindi")
