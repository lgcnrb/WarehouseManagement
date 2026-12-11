# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Audit log: who changed which setting / user / product and when. Records cannot be deleted or
changed (database guard). Stock movements are shown separately on the Movements page."""
from datetime import datetime, timedelta

from PyQt6.QtWidgets import QComboBox
from sqlalchemy import or_, select

from ...models import AuditLog
from ..base import Page, make_table, set_rows
from ..widgets import Card, Segmented, button, flow_host, label, no_wheel, search_edit

ACTIONS = {"LOGIN": "Giriş", "LOGIN_FAIL": "Hatalı giriş", "LOGOUT": "Çıkış", "USER_CREATE": "Kullanıcı eklendi",
           "USER_UPDATE": "Kullanıcı değişti", "PASSWORD": "Parola", "SETTING": "Ayar", "PRODUCT_SAVE": "Ürün kaydı",
           "RULE_SUGGEST": "Min/max önerisi", "COUNT_APPROVE": "Sayım onayı", "COUNT_REJECT": "Sayım reddi", "RESTORE": "Geri yükleme", "BACKUP": "Yedek", "RESET": "Sıfırlama",
           "WEB_LOGIN": "Web girişi", "WEB_LOGIN_DENIED": "Web girişi reddedildi", "WEB_SERVER": "Web sunucusu",
           "WEB_SESSION_END": "Web oturumu kapatıldı"}


def _label(act: str) -> str:
    """The same words as the web (services/auth.AUDIT_LABELS); the older local names as a fallback."""
    from ...services.auth import AUDIT_LABELS
    return AUDIT_LABELS.get(act) or ACTIONS.get(act, act)


class AuditLogPage(Page):
    title = "Denetim kaydı"
    subtitle = "Kullanıcı, ayar ve tanım değişiklikleri · silinemez, değiştirilemez"

    def __init__(self, ctx):
        super().__init__(ctx)
        ex = button("Excel'e aktar", "download", tip="Görünen denetim kayıtlarını Excel olarak kaydet")
        ex.clicked.connect(lambda: self.table.export_excel())
        self.actions.addWidget(ex)

        bar_host = flow_host(8)
        bar = bar_host.layout()
        self.range = Segmented([("1", "Bugün"), ("7", "7 gün"), ("30", "30 gün"), ("365", "1 yıl"), ("all", "Tümü")], "30")
        self.range.changed.connect(lambda *_: self.refresh())
        self.act_filter = QComboBox()
        self.act_filter.setMinimumWidth(160)
        self.act_filter.addItem("Tüm işlemler", "")
        self.act_filter.currentIndexChanged.connect(lambda *_: self.refresh() if not self._filling else None)
        no_wheel(self.act_filter)
        self.search = search_edit("Kullanıcı, işlem veya ayrıntı ara…")
        self.search.setMinimumWidth(200)
        self.search.setProperty("flowFill", True)
        self.search.changed.connect(self.refresh)
        self.count = label("", muted=True)
        bar.addWidget(self.range)
        bar.addWidget(self.act_filter)
        bar.addWidget(self.search)
        bar.addWidget(self.count)
        self.body.addWidget(bar_host)
        card = Card()
        self.table = make_table(["Zaman", "Kullanıcı", "İşlem", "Ayrıntı"], stretch=3, keep=[0])
        card.body.addWidget(self.table, 1)
        self.body.addWidget(card, 1)
        self._filling = False

    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            acts = sorted({a for a in s.scalars(select(AuditLog.action).distinct()) if a}, key=lambda x: _label(x).casefold())
            cur_act = self.act_filter.currentData() or ""
            self._filling = True
            self.act_filter.clear()
            self.act_filter.addItem("Tüm işlemler", "")
            for a in acts:
                self.act_filter.addItem(_label(a), a)
            self.act_filter.setCurrentIndex(max(0, self.act_filter.findData(cur_act)))
            self._filling = False

            q = select(AuditLog).order_by(AuditLog.id.desc()).limit(2000)
            if self.range.current != "all":
                days = int(self.range.current)
                since = (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                         if days == 1 else datetime.now() - timedelta(days=days))
                q = q.where(AuditLog.ts >= since)
            if cur_act:
                q = q.where(AuditLog.action == cur_act)
            txt = self.search.text().strip()
            if txt:
                like = f"%{txt}%"
                q = q.where(or_(AuditLog.username.ilike(like), AuditLog.action.ilike(like), AuditLog.detail.ilike(like)))
            rows = [(a.ts, a.username, a.action, a.detail) for a in s.scalars(q)]
        set_rows(self.table, [[ts.strftime("%d.%m.%Y %H:%M:%S"), u or "sistem", _label(act), d]
                              for ts, u, act, d in rows])
        self.count.setText(f"{len(rows)} kayıt")
        self.table.empty_text = "Kayıt yok"
