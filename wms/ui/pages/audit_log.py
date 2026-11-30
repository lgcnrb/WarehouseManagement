# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Audit log: who changed which setting / user / product and when. Records cannot be deleted or
changed (database guard). Stock movements are shown separately on the Movements page."""
from datetime import datetime, timedelta

from sqlalchemy import or_, select

from ...models import AuditLog
from ..base import Page, make_table, set_rows
from ..widgets import Card, Segmented, search_edit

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
        self.range = Segmented([("7", "7 gün"), ("30", "30 gün"), ("365", "1 yıl"), ("all", "Tümü")], "30")
        self.range.changed.connect(lambda *_: self.refresh())
        self.search = search_edit("Kullanıcı, işlem veya ayrıntı ara…")
        self.search.changed.connect(self.refresh)
        self.body.addWidget(self.range)
        self.body.addWidget(self.search)
        card = Card()
        self.table = make_table(["Zaman", "Kullanıcı", "İşlem", "Ayrıntı"], stretch=3, keep=[0])
        card.body.addWidget(self.table, 1)
        self.body.addWidget(card, 1)

    def refresh(self, *_):
        super().refresh()
        q = select(AuditLog).order_by(AuditLog.id.desc()).limit(2000)
        if self.range.current != "all":
            q = q.where(AuditLog.ts >= datetime.now() - timedelta(days=int(self.range.current)))
        txt = self.search.text().strip()
        if txt:
            like = f"%{txt}%"
            q = q.where(or_(AuditLog.username.ilike(like), AuditLog.action.ilike(like), AuditLog.detail.ilike(like)))
        with self.ctx.scope() as s:
            rows = [(a.ts, a.username, a.action, a.detail) for a in s.scalars(q)]
        set_rows(self.table, [[ts.strftime("%d.%m.%Y %H:%M:%S"), u or "sistem", _label(act), d]
                              for ts, u, act, d in rows])
        self.table.empty_text = "Kayıt yok"
