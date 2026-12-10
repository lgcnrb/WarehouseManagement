# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Dashboard: KPIs, trend, critical stock, transfer suggestions, heat map, recent movements."""
from datetime import datetime
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QProgressBar, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from ...config import WARNING_FACTOR
from ...i18n import t
from ...units import fmt as fq
from ...db import get_setting
from ...services import reports
from ..base import Page
from ..main_window import today_tr
from ..theme import T
from ..widgets import (Badge, Card, DonutChart, ElideLabel, HBarChart, HeatGrid, KpiCard, Segmented, TileRow,
                       TrendChart, button, clear_layout, label)

STATUS_TONE = {"KRİTİK": "danger", "UYARI": "warning", "YETERLİ": "success"}
MOVE_TONE = {"RECEIVE": "success", "PUTAWAY": "primary", "ISSUE": "danger", "TRANSFER_OUT": "warning",
             "TRANSFER_IN": "warning", "RETURN_OUT": "muted", "RETURN_IN": "muted", "RETURN_USE": "success",
             "ADJUST": "primary", "REVERSE": "danger", "AREA_OUT": "warning", "AREA_RETURN": "success",
             "TRANSIT_SPLIT": "muted"}


def money(v: float) -> str:
    from ...money import fmt
    return fmt(v, 0)


def money_short(v: float) -> str:
    """Fit on the card: ₺1,90 Mn · ₺896 B · ₺750 (in the currency of the setting)."""
    from ...money import short
    return short(v)


def _route(m: dict) -> str:
    a = "dış giriş" if m["from"] == "—" else m["from"]
    b = "çıkış" if m["to"] == "—" else m["to"]
    return f"{a} → {b}"


def ago(ts: datetime) -> str:
    d = datetime.now() - ts
    m = int(d.total_seconds() // 60)
    if m < 1:
        return "az önce"
    if m < 60:
        return f"{m} dk önce"
    if m < 60 * 24:
        return f"{m // 60} sa önce"
    return f"{d.days} gün önce" if d.days < 7 else ts.strftime("%d.%m.%Y")


class _ClickRow(QFrame):
    """Elevated mini-row inside dashboard cards; optionally clickable to open product details or navigate."""

    clicked = pyqtSignal()

    def __init__(self, on_click=None, margins=(11, 9, 11, 9), spacing=4):
        super().__init__()
        self.setObjectName("dashRow")
        self._clickable = on_click is not None
        self.setProperty("clickable", self._clickable)
        if self._clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.clicked.connect(on_click)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(*margins)
        self.box.setSpacing(spacing)

    def mouseReleaseEvent(self, e):           # noqa: N802 (Qt name)
        if self._clickable and e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
            e.accept()
            return
        super().mouseReleaseEvent(e)


def _empty_box(text: str, tone: str = "muted", action=None) -> QFrame:
    box = QFrame()
    box.setObjectName("dashEmpty")
    if tone in ("warning", "danger", "success"):
        fg = T.tone(tone)[0]
        box.setStyleSheet(f"QFrame#dashEmpty {{ background:{T.c['surface2']}; border:1px solid {T.c['border2']}; "
                          f"border-left:3px solid {fg}; border-radius:8px; }}")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(14, 12, 14, 12)
    lay.setSpacing(10)
    lb = label(text, wrap=True)
    lb.setStyleSheet(f"color:{T.c['text'] if tone in ('warning', 'danger') else T.tone(tone)[0]}; "
                     "font-size:12.5px; font-weight:500;")
    lay.addWidget(lb)
    if action is not None:
        lay.addWidget(action, 0, Qt.AlignmentFlag.AlignLeft)
    return box


class DashboardPage(Page):
    title = "Gösterge paneli"

    def __init__(self, ctx):
        super().__init__(ctx)
        first = ctx.user["full_name"].split()[0]
        self.h1.setText(f"Merhaba, {first}")
        self.h_sub.setText(f"{today_tr()} · depodaki güncel durum")
        self.days = 30
        quick = [("operations", {"op": "receive"}, "Mal geldi", "inbox", "operate"),
                 ("operations", {"op": "putaway"}, "Rafa koy", "pin", "operate"),
                 ("addr_transfer", {}, "Adres transferi", "truck", "operate"),
                 ("operations", {"op": "area_out"}, "Alana ver", "upload", "operate"),
                 ("stock_adjust", {}, "Sayım", "edit", "count")]
        for page, params, text, ic, perm in quick:
            if ctx.can(perm):
                b = button(text, ic, variant="primary" if text == "Mal geldi" else "")
                b.clicked.connect(lambda _=False, p=page, k=params: ctx.navigate.emit(p, dict(k)))
                self.actions.addWidget(b)
        rf = button("", "refresh", variant="ghost", tip="Yenile")
        rf.clicked.connect(self.refresh)
        self.actions.addWidget(rf)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        host = QWidget()
        host.setObjectName("scrollBody")
        scroll.setWidget(host)
        self.body.addWidget(scroll)
        self.grid = QGridLayout(host)
        self.grid.setContentsMargins(0, 0, 8, 0)
        self.grid.setSpacing(14)
        for c in range(12):
            self.grid.setColumnStretch(c, 1)

        self.kpis = {
            "products": KpiCard("Kalem sayısı", "box", "primary"),
            "qty": KpiCard("Toplam adet", "layers", "primary"),
            "critical": KpiCard("Kritik stok", "alert", "danger"),
            "transit": KpiCard("Küçük depo", "truck", "warning"),
            "area": KpiCard("Alanda", "archive", "warning"),
            "today": KpiCard("Bugün işlem", "activity", "success"),
            "value": KpiCard("Kullanım", "activity", "primary"),
        }
        if ctx.can("cost"):                       # stock value + 30-day usage cost (only for the cost permission)
            self.kpis["money"] = KpiCard("Stok değeri", "trend", "success")
        self._wire_kpis()
        self.tiles = TileRow(self.kpis.values())
        self.grid.addWidget(self.tiles, 0, 0, 1, 12)     # wraps 8 → 4 + 4 on narrower windows

        # To do: pending work at a glance; a click opens the related screen with that operation
        self.todo_card = Card("Yapılacaklar", "Bekleyen işler — tıklayınca ilgili ekran açılır", icon_name="check")
        self.todo_badge = Badge("", "muted")
        self.todo_card.actions.addWidget(self.todo_badge)
        self.todo_row = QGridLayout()            # 3 columns: so texts are not cut off when there are many task types
        self.todo_row.setHorizontalSpacing(10)
        self.todo_row.setVerticalSpacing(8)
        for c in range(3):
            self.todo_row.setColumnStretch(c, 1)
        self.todo_card.body.addLayout(self.todo_row)
        self.grid.addWidget(self.todo_card, 1, 0, 1, 12)

        self.trend_card = Card("Giriş / çıkış trendi", "Dışarıdan giren ve depodan çıkan adetler", icon_name="trend")
        self.range = Segmented([("7", "7 gün"), ("30", "30 gün"), ("90", "90 gün")], "30")
        self.range.changed.connect(self._set_range)
        self.trend_card.actions.addWidget(self.range)
        self.trend = TrendChart()
        self.trend_card.body.addWidget(self.trend)
        self.grid.addWidget(self.trend_card, 3, 0, 1, 8)

        self.cat_card = Card("Kategori dağılımı", "Kullanılabilir stok", icon_name="layers")
        self.donut = DonutChart()
        self.cat_card.body.addWidget(self.donut)
        self.grid.addWidget(self.cat_card, 3, 8, 1, 4)

        self.crit_card = Card("Kritik stok uyarıları", "Min seviyesine yaklaşan ürünler", icon_name="alert")
        more = button("Tümü", variant="link")
        more.clicked.connect(lambda: ctx.navigate.emit("rules" if ctx.can("rules") else "stock", {}))
        self.crit_card.actions.addWidget(more)
        self.crit_list = QVBoxLayout()
        self.crit_list.setSpacing(10)
        self.crit_card.body.addLayout(self.crit_list)
        self.crit_card.body.addStretch(1)
        self.grid.addWidget(self.crit_card, 2, 0, 1, 4)    # action cards on top

        self.tr_card = Card("Transfer önerileri", "Küçük depo hedefinin altındakiler", icon_name="truck")
        if ctx.can("operate"):
            tr_more = button("Tümü", variant="link")
            tr_more.clicked.connect(lambda: ctx.navigate.emit("operations", {"op": "transfer"}))
            self.tr_card.actions.addWidget(tr_more)
        self.tr_list = QVBoxLayout()
        self.tr_list.setSpacing(8)
        self.tr_card.body.addLayout(self.tr_list)
        self.tr_card.body.addStretch(1)
        self.grid.addWidget(self.tr_card, 2, 4, 1, 4)

        self.top_card = Card("En çok kullanılan parçalar", "Son 30 gün, miktar", icon_name="activity")
        self.top = HBarChart(0)
        self.top_card.body.addWidget(self.top)
        self.top_card.body.addStretch(1)
        self.wh = HBarChart(1)
        self.top_card.body.addWidget(label("Depolara göre stok", h2=True))
        self.top_card.body.addWidget(self.wh)
        self.grid.addWidget(self.top_card, 4, 0, 1, 4)    # analysis cards below

        self.heat_card = Card("Raf doluluk haritası", "Göz bazında toplam adet", icon_name="pin")
        self.heat_seg = Segmented([("ANA", "Ana"), ("KUCUK", "Küçük")], "ANA")
        self.heat_seg.changed.connect(lambda _: self._load_heat())
        self.heat_card.actions.addWidget(self.heat_seg)
        self.heat = HeatGrid()
        self.heat_card.body.addWidget(self.heat)
        self.grid.addWidget(self.heat_card, 4, 4, 1, 4)

        self.rec_card = Card("Son hareketler", "Depodaki canlı akış", icon_name="clock")
        rec_more = button("Tümü", variant="link")
        rec_more.clicked.connect(lambda: ctx.navigate.emit("movements", {}))
        self.rec_card.actions.addWidget(rec_more)
        self.rec_list = QVBoxLayout()
        self.rec_list.setSpacing(8)
        self.rec_card.body.addLayout(self.rec_list)
        self.rec_card.body.addStretch(1)
        self.grid.addWidget(self.rec_card, 2, 8, 1, 4)

        self.dead_card = Card("Atıl stok", "60 gündür hareket görmeyenler", icon_name="archive")
        dead_more = button("Rapor", variant="link")
        dead_more.clicked.connect(lambda: ctx.navigate.emit("reports", {"report": "dead_stock"}))
        self.dead_card.actions.addWidget(dead_more)
        self.dead_list = QVBoxLayout()
        self.dead_list.setSpacing(8)
        self.dead_card.body.addLayout(self.dead_list)
        self.dead_card.body.addStretch(1)
        self.grid.addWidget(self.dead_card, 4, 8, 1, 4)
        for w in host.findChildren(Card) + list(self.kpis.values()):
            w.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        # operators: the day's own work only — figures and analysis stay with engineers / administrators
        self.simple = ctx.user.get("role") == "OPERATOR"
        if self.simple:
            for w in (self.tiles, self.trend_card, self.cat_card, self.crit_card, self.top_card, self.heat_card,
                      self.dead_card):
                w.hide()
            self.todo_card.title.setText("Bugün yapılacaklar")
            self.todo_card.sub.setText("Size düşen işler — tıklayın, ilgili ekran açılır")
            self.grid.addWidget(self.tr_card, 2, 0, 1, 6)
            self.grid.addWidget(self.rec_card, 2, 6, 1, 6)
            self.grid.setRowStretch(3, 1)                # spare height below the cards, not inside them

    def _wire_kpis(self):
        from ...navigation import pages_for
        mine = set(pages_for(self.ctx.user))
        op = self.ctx.can("operate") and "operations" in mine
        targets = {
            "products": ("products", {}) if "products" in mine else None,
            "qty": ("stock", {}) if "stock" in mine else None,
            "critical": (("rules", {}) if self.ctx.can("rules") and "rules" in mine
                         else ("reports", {"report": "shortage"}) if "reports" in mine else None),
            "transit": ("operations", {"op": "transfer"}) if op else (("stock", {}) if "stock" in mine else None),
            "area": ("operations", {"op": "issue"}) if op else (("stock", {}) if "stock" in mine else None),
            "today": ("movements", {}) if "movements" in mine else None,
            "value": ("reports", {"report": "usage_summary"}) if "reports" in mine else None,
            "money": ("reports", {"report": "stock_value"}) if "reports" in mine else None,
        }
        for key, card in self.kpis.items():
            dest = targets.get(key)
            if dest:
                page, params = dest
                card.set_clickable(lambda p=page, kw=params: self.ctx.navigate.emit(p, dict(kw)))

    def _set_range(self, key: str):
        self.days = int(key)
        self._load_trend()

    def _load_trend(self):
        with self.ctx.scope() as s:
            trend = reports.trend(s, self.days)
        c = T.c["chart"]
        self.trend.set_data(trend["labels"], [(t("Giriş"), trend["in"], c[1]), (t("Çıkış"), trend["out"], c[0])])

    def _load_heat(self):
        with self.ctx.scope() as s:
            small_has_shelves = bool(reports.heatmap(s, "KUCUK")["rows"])
            self.heat_seg.setVisible(small_has_shelves)
            wh = self.heat_seg.current if small_has_shelves else "ANA"
            if not small_has_shelves and self.heat_seg.current != "ANA":
                self.heat_seg.set_current("ANA", emit=False)
            self.heat.set_data(reports.heatmap(s, wh))

    # ---------- veri ----------
    def refresh(self):
        super().refresh()
        with self.ctx.scope() as s:
            factor = float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
            crit = reports.critical_items(s, factor)
            k = reports.kpis(s, factor, critical=crit)
            sugg = reports.transfer_suggestions(s, factor)
            cats = reports.category_distribution(s)
            whs = reports.warehouse_compare(s)
            top = reports.top_issued(s, 30, 6)
            rec = reports.recent_movements(s, 7)
            dead = reports.dead_stock(s, 60, 6)
            from datetime import date as _date, timedelta as _td
            from ...services import report_builder as rb, stock
            entry, area = stock.pending_stock_counts(s)
            pending, late_orders = {}, []                 # order tracking removed
            from ...services import maintenance
            due = maintenance.due_replacements(s)      # planned intervals only: the same list as the bell
            self._use_cost = (sum(x[10] or 0 for x in rb._usage(s, rb.Params(_date.today() - _td(days=29), _date.today())))
                              if "money" in self.kpis else 0)
            overdue = [r for r in due if r["status"] == "GECİKTİ"]
            soon = [r for r in due if r["status"] == "YAKLAŞIYOR"]
            from ...services import counting
            cs = counting.counts_summary(s)
            extra = {"count_due": cs["open"], "count_pending": cs["review"]}
            from ...services import equipment
            extra["cal_due"] = len(equipment.calibration_due(s))
            from ...services import catalog
            ifs = catalog.ifs_alerts(s, crit)
            extra["ifs_pending"], extra["ifs_order"] = ifs["pending"], ifs["order"]
            try:
                from ...services import shelf_life
                extra["expiring"] = len(shelf_life.expiring(s))
            except ImportError:
                pass
        extra["replace_soon"] = len(soon)
        self._fill_todo(crit, entry, area, pending, late_orders, overdue, extra)
        self.kpis["products"].set(f"{k['products']:,}".replace(",", "."), "aktif kalem")
        self.kpis["qty"].set(fq(k["total_qty"]), "kullanılabilir")
        self.kpis["critical"].set(str(k["critical"]), f"{k['warning']} uyarıda",
                                  "danger" if k["critical"] else "success")
        small = sum(1 for c in crit if c["wh"] == "KUCUK" and c["status"] != "YETERLİ")
        self.kpis["transit"].set(str(small), "transfer gerekli" if small else "seviyeler yeterli",
                                 "warning" if small else "success")
        self.kpis["area"].set(fq(k["area"]),"kullanım bekliyor" if k["area"] else "alanda ürün yok")
        self.kpis["today"].set(str(k["moves_today"]), "bugünkü işlem")
        self.kpis["value"].set(str(k["used_30"]), f"30 gün · {k['machines_30']} makine")
        self.kpis["value"].setToolTip("Son 30 günde tüketime verilen kalem sayısı ve kullanıldığı makine sayısı")
        if "money" in self.kpis:
            self.kpis["money"].set(rb.money(k["value"]), f"30 gün kullanım: {rb.money(self._use_cost)}")
            self.kpis["money"].setToolTip("Kullanılabilir stok × ürün kartındaki birim fiyat · son 30 günde kullanılan "
                                          "parçaların maliyeti (kullanım anındaki fiyatla)")
        self.kpis["area"].setToolTip("Ekipman alanına verilmiş, kullanım / iade bekleyen miktar")
        self.kpis["transit"].setToolTip("Küçük depoda uyarı / kritik seviyedeki ürün sayısı")
        self._load_trend()
        self.donut.set_data(cats, "adet")
        self.top.set_data(top)
        self.wh.set_data(whs)
        self._load_heat()
        self._fill_critical(crit)
        self._fill_suggestions(sugg, small_low=small)
        self._fill_recent(rec)
        self._fill_dead(dead)

    def _fill_todo(self, crit, entry, area, pending=None, late_orders=(), overdue=(), extra=None):
        pending = pending or {}
        extra = extra or {}
        small = [c for c in crit if c["wh"] == "KUCUK" and c["status"] != "YETERLİ"]
        main = [c for c in crit if c["wh"] == "ANA" and c["status"] == "KRİTİK" and not pending.get(c["product_id"])]
        from ...navigation import pages_for
        mine = set(pages_for(self.ctx.user))              # a task only when its page is in the user's menu
        op = self.ctx.can("operate") and "operations" in mine
        rep = "reports" in mine
        tasks = [  # (count, text, tone, target page, parameter, permitted)
            (extra.get("ifs_pending", 0), "IFS kodu onaylanmadı, sipariş listesine girmez", "danger", "products",
             {"ifs": True}, self.ctx.can("ifs") and "products" in mine),
            (extra.get("ifs_order", 0), "sipariş gereken üründe onaylı IFS kodu yok", "danger", "reports",
             {"report": "shortage"}, rep and self.ctx.can("ifs")),
            (len(main), "ürün kritik seviyede — satın alma gerekli", "danger", "reports", {"report": "shortage"},
             rep and self.ctx.can("catalog")),
            (entry, "ürün adreslenmeyi bekliyor", "warning", "operations", {"op": "putaway"}, op),
            (len(small), "ürün küçük depoya transfer bekliyor", "warning", "operations", {"op": "transfer"}, op),
            (len(overdue), "parçanın değişimi gecikti", "warning", "reports", {"report": "replacement_interval"}, rep),
            (extra.get("replace_soon", 0), "parçanın değişimi yaklaştı", "primary", "reports",
             {"report": "replacement_interval"}, rep),
            (area, "ürün alanda, kapatılmadı", "primary", "operations", {"op": "area_close"}, op),
            (extra.get("count_pending", 0), "sayım onay bekliyor", "danger", "stock_adjust", {"tab": "onay"},
             self.ctx.can("approve") and "stock_adjust" in mine),
            (extra.get("expiring", 0), "partinin son kullanma tarihi yaklaştı / geçti", "warning", "reports",
             {"report": "expiry"}, rep),
            (extra.get("count_due", 0), "raf sayılmayı bekliyor", "primary", "stock_adjust", {"tab": "say"},
             self.ctx.can("count") and "stock_adjust" in mine),
            (extra.get("cal_due", 0), "ekipmanın kalibrasyonu yaklaştı / geçti", "warning", "equipment", {"view": "cal"},
             "equipment" in mine),
        ]
        if not self.ctx.can("ifs"):                       # IFS work is only the administrator's: not even greyed out
            tasks = tasks[2:]
        clear_layout(self.todo_row)
        self._todo_cols = self._cols_for_width()
        self._stretch_todo()
        shown = 0
        for n, text, tone, page, params, allowed in tasks:
            if not n or (getattr(self, "simple", False) and not allowed):    # operators: only work they can do
                continue
            fg, bg = T.tone(tone)
            tile = _ClickRow((lambda p=page, k=params: self.ctx.navigate.emit(p, dict(k))) if allowed else None,
                             margins=(12, 10, 12, 10), spacing=0)
            tile.setObjectName("todoTile")
            tile.setStyleSheet(
                f"QFrame#todoTile {{ background:{T.c['surface2']}; border:1px solid {T.c['border2']}; "
                f"border-left:3px solid {fg}; border-radius:8px; }}"
                + (f"QFrame#todoTile:hover {{ border-color:{fg}; background:{bg}; }}" if allowed else ""))
            tile.setEnabled(allowed)
            tile.setToolTip(f"{n} {text}")
            h = QHBoxLayout()
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(10)
            cnt = label(str(n))
            cnt.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cnt.setMinimumWidth(34)
            cnt.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:6px; padding:3px 8px; "
                              "font-size:13px; font-weight:700;")
            h.addWidget(cnt, 0, Qt.AlignmentFlag.AlignVCenter)
            tx = ElideLabel(text)
            tx.setStyleSheet(f"color:{T.c['text']}; font-size:13px; font-weight:600;")
            h.addWidget(tx, 1, Qt.AlignmentFlag.AlignVCenter)
            chv = label("›")
            chv.setStyleSheet(f"color:{T.c['muted']}; font-size:16px; font-weight:600;")
            h.addWidget(chv, 0, Qt.AlignmentFlag.AlignVCenter)
            tile.box.addLayout(h)
            self.todo_row.addWidget(tile, shown // self._todo_cols, shown % self._todo_cols)
            shown += 1
        if shown:
            self.todo_badge.set(t("{} bekleyen").format(shown), "warning")
        else:
            self.todo_badge.set(t("Temiz"), "success")
            ok = _empty_box("✓ Bekleyen iş yok — giriş alanı boş, kritik / alan bekleyen ürün yok.", "success")
            self.todo_row.addWidget(ok, 0, 0, 1, 3)
        self._todo_buttons = [self.todo_row.itemAt(i).widget() for i in range(shown)]

    def _cols_for_width(self) -> int:
        return 3 if self.width() >= 1060 else 2

    def _stretch_todo(self):
        for c in range(3):
            self.todo_row.setColumnStretch(c, 1 if c < self._todo_cols else 0)

    def resizeEvent(self, e):                        # noqa: N802 (Qt name)
        super().resizeEvent(e)
        cols = self._cols_for_width()
        if cols != getattr(self, "_todo_cols", cols):
            self._todo_cols = cols
            for b in self._todo_buttons:
                self.todo_row.removeWidget(b)
            for i, b in enumerate(self._todo_buttons):
                self.todo_row.addWidget(b, i // cols, i % cols)
            self._stretch_todo()

    def _open_product(self, product_id: int):
        from ..product_info import ProductInfoDialog
        ProductInfoDialog(self.ctx, product_id, self).exec()

    def _fill_critical(self, crit):
        clear_layout(self.crit_list)
        shown = [c for c in crit if c["status"] != "YETERLİ"][:6]
        if not shown:
            self.crit_list.addWidget(_empty_box("✓ Tüm ürünler yeterli seviyede", "success"))
        for c in shown:
            tone = STATUS_TONE[c["status"]]
            item = _ClickRow(lambda pid=c["product_id"]: self._open_product(pid), margins=(11, 9, 11, 9), spacing=6)
            top = QHBoxLayout()
            top.setSpacing(8)
            nm = ElideLabel(c["name"])
            nm.setStyleSheet("font-weight:600; font-size:13px;")
            top.addWidget(nm, 1)
            top.addWidget(Badge(c["status"], tone), 0, Qt.AlignmentFlag.AlignVCenter)
            item.box.addLayout(top)
            meta = QHBoxLayout()
            meta.setSpacing(8)
            left_m = ElideLabel(f"{c['code']} · {c['wh_name']}")
            left_m.setStyleSheet(f"color:{T.c['muted']}; font-size:12px;")
            meta.addWidget(left_m, 1)
            qty_m = label(f"{fq(c['qty'])} / {fq(c['min'])} {c['unit']}")
            qty_m.setStyleSheet(f"color:{T.tone(tone)[0]}; font-size:12px; font-weight:600;")
            meta.addWidget(qty_m, 0)
            item.box.addLayout(meta)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(max(3, min(100, int(c["qty"] / max(c["min"] * 2, 1) * 100))))
            bar.setTextVisible(False)
            fg = T.tone(tone)[0]
            bar.setStyleSheet(f"QProgressBar::chunk {{ background:{fg}; border-radius:3px; }}")
            item.box.addWidget(bar)
            self.crit_list.addWidget(item)

    def _fill_suggestions(self, sugg, *, small_low: int = 0):
        clear_layout(self.tr_list)
        if not sugg:
            if small_low:
                if self.ctx.can("rules"):
                    act = button("Stok kurallarını aç", "shield")
                    act.clicked.connect(lambda: self.ctx.navigate.emit("rules", {}))
                elif self.ctx.can("operate"):
                    act = button("Transfer ekranı", "truck")
                    act.clicked.connect(lambda: self.ctx.navigate.emit("operations", {"op": "transfer"}))
                else:
                    act = None
                msg = t("Küçük depoda {} ürün min seviyesinde; otomatik çekme önerisi için Stok kuralları sayfasında "
                        "hedef (max) miktarı tanımlayın.").format(small_low)
                self.tr_list.addWidget(_empty_box(msg, "warning", action=act))
            else:
                self.tr_list.addWidget(_empty_box("✓ Küçük depo hedef seviyelerinde", "success"))
        for sg in sugg[:6]:
            item = _ClickRow(lambda pid=sg["product_id"]: self._open_product(pid), margins=(11, 9, 11, 9), spacing=4)
            row = QHBoxLayout()
            row.setSpacing(8)
            col = QVBoxLayout()
            col.setSpacing(2)
            nm = ElideLabel(sg["name"])
            nm.setStyleSheet("font-weight:600; font-size:13px;")
            col.addWidget(nm)
            sub = ElideLabel(t("Küçük: {} / {} · Ana: {}").format(fq(sg["current"]), fq(sg["max"]), fq(sg["main_qty"])))
            sub.setStyleSheet(f"color:{T.c['muted']}; font-size:12px;")
            col.addWidget(sub)
            row.addLayout(col, 1)
            if self.ctx.can("operate") and sg["qty"] > 0:
                b = button(f"{fq(sg['qty'])} {sg['unit']} çek", "truck")
                b.clicked.connect(lambda _=False, g=sg: self.ctx.navigate.emit(
                    "operations", {"op": "transfer", "product_id": g["product_id"], "qty": g["qty"]}))
                row.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
            elif sg["qty"] == 0:
                row.addWidget(Badge("Ana depoda yok", "danger"), 0, Qt.AlignmentFlag.AlignVCenter)
            item.box.addLayout(row)
            self.tr_list.addWidget(item)

    def _fill_recent(self, rec):
        clear_layout(self.rec_list)
        if not rec:
            self.rec_list.addWidget(_empty_box("Henüz hareket yok"))
        for m in rec:
            tone = MOVE_TONE.get(m["type"], "muted")
            item = _ClickRow(lambda pid=m["product_id"]: self._open_product(pid), margins=(10, 8, 10, 8), spacing=4)
            top = QHBoxLayout()
            top.setSpacing(6)
            top.addWidget(Badge(m["type_label"], tone), 0, Qt.AlignmentFlag.AlignVCenter)
            qty_lb = label(f"{fq(m['qty'])} {m['unit']}")
            qty_lb.setStyleSheet("font-weight:600; font-size:12.5px;")
            top.addWidget(qty_lb, 0, Qt.AlignmentFlag.AlignVCenter)
            nm = ElideLabel(m["name"])
            nm.setStyleSheet("font-size:12.5px;")
            top.addWidget(nm, 1, Qt.AlignmentFlag.AlignVCenter)
            tm = label(ago(m["ts"]), muted=True)
            tm.setStyleSheet(f"color:{T.c['muted']}; font-size:11px;")
            top.addWidget(tm, 0, Qt.AlignmentFlag.AlignVCenter)
            item.box.addLayout(top)
            who = m["user"] or "sistem"
            sub = ElideLabel(f"{who} · {_route(m)}")
            sub.setStyleSheet(f"color:{T.c['muted']}; font-size:11.5px;")
            item.box.addWidget(sub)
            self.rec_list.addWidget(item)

    def _fill_dead(self, dead):
        clear_layout(self.dead_list)
        if not dead:
            self.dead_list.addWidget(_empty_box("✓ Atıl stok bulunmuyor", "success"))
        for d in dead:
            item = _ClickRow(lambda pid=d["product_id"]: self._open_product(pid), margins=(11, 9, 11, 9), spacing=2)
            row = QHBoxLayout()
            row.setSpacing(8)
            col = QVBoxLayout()
            col.setSpacing(2)
            nm = ElideLabel(d["name"])
            nm.setStyleSheet("font-weight:600; font-size:13px;")
            col.addWidget(nm)
            cd = ElideLabel(d["code"])
            cd.setStyleSheet(f"color:{T.c['muted']}; font-size:12px;")
            col.addWidget(cd)
            row.addLayout(col, 1)
            idle = "hiç hareket yok" if d["idle"] > 3000 else f"{d['idle']} gündür"
            row.addWidget(Badge(f"{idle} · {fq(d['qty'])} {d['unit']}", "warning"), 0, Qt.AlignmentFlag.AlignVCenter)
            item.box.addLayout(row)
            self.dead_list.addWidget(item)
