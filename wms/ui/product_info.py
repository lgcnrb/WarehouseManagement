# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product info page (a separate window, read only). Laid out like the product form so the same thing is in the same
place: hero header with thumbnail, badges and quick actions; left — basic data, technical specs, photos; right — stock
KPIs, defined locations, critical stock rules, supplier barcode and shelf life, equivalents, machines with their line
and station; below — the stock per location × lot and the recent movements. A click on a photo opens it full size.
'Düzenle' opens the form (catalog permission). Price / stock value only for the 'cost' permission."""
from html import escape
from urllib.parse import urlencode

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QPixmap
from PyQt6.QtWidgets import (QApplication, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QSizePolicy,
                             QTabWidget, QVBoxLayout, QWidget)

from ..i18n import t as _tr
from ..services import catalog, product_sheet
from ..units import fmt
from . import icons
from .base import Cell, make_table, set_rows
from .theme import T
from .widgets import Badge, Card, KpiCard, button, flow_host, label, repolish

PHOTO_W, PHOTO_H = 148, 122                               # photo box size (px), three side by side
HERO_PHOTO = 76


def _section(title: str, icon_name: str, subtitle: str = "") -> tuple[Card, QVBoxLayout]:
    """Modern Card section with an inline accent icon and optional muted subtitle."""
    c = Card()
    c.layout().setContentsMargins(16, 14, 16, 14)
    c.layout().setSpacing(10)
    head = QHBoxLayout()
    head.setSpacing(8)
    ic = QLabel()
    ic.setFixedSize(22, 22)
    ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
    ic.setPixmap(icons.pixmap(icon_name, T.c["primary"], 15))
    head.addWidget(ic, 0, Qt.AlignmentFlag.AlignVCenter)
    tcol = QVBoxLayout()
    tcol.setSpacing(1)
    tl = QLabel(title)
    tl.setObjectName("cardTitle")
    tcol.addWidget(tl)
    if subtitle:
        tcol.addWidget(label(subtitle, muted=True, wrap=True))
    head.addLayout(tcol, 1)
    c.body.addLayout(head)
    return c, c.body


def _text() -> QLabel:
    lb = label("", wrap=True)
    lb.setTextFormat(Qt.TextFormat.RichText)
    lb.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
    lb.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return lb


def _pill_html(text: str, tone: str = "primary", mono: bool = False) -> str:
    fg, bg = T.tone(tone)
    fam = "font-family:Consolas,monospace;" if mono else ""
    return (f"<span style='background-color:{bg}; color:{fg}; font-weight:600; {fam}'>"
            f"&nbsp;{escape(text)}&nbsp;</span>")


def _table(rows: list[tuple[str, str]], empty: str) -> str:
    """Two-column 'field: value' table with subtle row dividers and clear filled vs empty hierarchy."""
    muted, grid = T.c["muted"], T.c["grid"]
    if not rows:
        return f"<span style='color:{muted}'>{escape(empty)}</span>"
    cells = []
    for i, (k, v) in enumerate(rows):
        bdr = f"border-bottom:1px solid {grid};" if i < len(rows) - 1 else ""
        cells.append(
            f"<tr><td width='168' style='color:{muted}; padding:5px 16px 5px 0; {bdr} white-space:nowrap;'>{escape(k)}</td>"
            f"<td style='padding:5px 0; {bdr}'>{v}</td></tr>")
    return "<table width='100%' cellspacing='0' cellpadding='0'>" + "".join(cells) + "</table>"


def _spec_grid(items: list[tuple[str, str]], empty: str) -> str:
    """Two-column engineering datasheet grid for technical specifications."""
    muted, surface2, text = T.c["muted"], T.c["surface2"], T.c["text"]
    if not items:
        return f"<span style='color:{muted}'>{escape(empty)}</span>"
    rows = []
    for i in range(0, len(items), 2):
        pair = items[i:i + 2]
        tds = []
        for k, v in pair:
            tds.append(
                f"<td width='50%' style='background:{surface2}; padding:7px 10px; border-radius:6px;'>"
                f"<div style='color:{muted}; font-size:11px;'>{escape(k)}</div>"
                f"<div style='color:{text}; font-weight:600; margin-top:2px;'>{escape(v)}</div></td>")
        if len(pair) == 1:
            tds.append("<td width='50%'></td>")
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return "<table width='100%' cellspacing='6' cellpadding='0'>" + "".join(rows) + "</table>"


def _machine_table(rows: list[dict]) -> str:
    """Machine · line · station, one row per machine."""
    muted, faint, grid = T.c["muted"], T.c["faint"], T.c["grid"]
    dash = f"<span style='color:{faint}'>—</span>"
    if not rows:
        return dash
    head = "".join(
        f"<td style='color:{muted}; font-size:11px; font-weight:600; padding:4px 18px 6px 0; "
        f"border-bottom:1px solid {grid};'>{x}</td>"
        for x in ("Makine", "Hat", "İstasyon"))
    body = []
    for i, r in enumerate(rows):
        bdr = f"border-bottom:1px solid {grid};" if i < len(rows) - 1 else ""
        cols = []
        for idx, k in enumerate(("name", "line", "station")):
            val = escape(r[k])
            if val and idx == 0:
                val = f"<b>{val}</b>"
            cols.append(f"<td style='padding:5px 18px 5px 0; {bdr}'>{val or dash}</td>")
        body.append("<tr>" + "".join(cols) + "</tr>")
    return f"<table width='100%' cellspacing='0' cellpadding='0'><tr>{head}</tr>" + "".join(body) + "</table>"


class ProductInfoDialog(QDialog):
    def __init__(self, ctx, product_id: int, parent=None):
        super().__init__(parent)
        self.ctx, self.product_id = ctx, product_id
        self.edited = False
        self.setWindowTitle("Ürün bilgisi")
        area = (parent.screen() if parent else self.screen()).availableGeometry()
        width, height = max(1, area.width() - 40), max(1, area.height() - 60)
        self.setMinimumSize(min(980, width), min(680, height))
        self.resize(min(1200, width), min(920, height))
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(24, 18, 24, 16)
        self.root.setSpacing(12)
        self._build()
        self.load()

    # ---- layout (the product form's places) ----
    def _build(self):
        # Hero header card: thumbnail + SKU/badges/name + quick actions
        hero = QFrame()
        hero.setObjectName("productHero")
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(16, 14, 16, 14)
        hl.setSpacing(14)

        self.hero_photo = QLabel()
        self.hero_photo.setObjectName("heroThumb")
        self.hero_photo.setFixedSize(HERO_PHOTO, HERO_PHOTO)
        self.hero_photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hero_photo.mousePressEvent = lambda ev: self._open_photo(self.hero_photo, ev)
        hl.addWidget(self.hero_photo, 0, Qt.AlignmentFlag.AlignVCenter)

        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        self.sku = label("", h1=True)
        self.sku.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        top_row.addWidget(self.sku)
        self.copy_sku_btn = button("", "copy", variant="ghost", tip="Stok kodunu kopyala", size=15)
        self.copy_sku_btn.setFixedSize(28, 28)
        self.copy_sku_btn.clicked.connect(self._copy_sku)
        top_row.addWidget(self.copy_sku_btn)
        self.cat_badge = Badge("", "primary")
        self.unit_badge = Badge("", "muted")
        self.ifs_badge = Badge("", "danger")
        self.inactive_badge = Badge("PASİF", "danger")
        self.inactive_badge.hide()
        for b in (self.cat_badge, self.unit_badge, self.ifs_badge, self.inactive_badge):
            top_row.addWidget(b)
        top_row.addStretch(1)
        title_col.addLayout(top_row)

        self.name = label("", h2=True, wrap=True)
        self.name.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.meta = label("", muted=True, wrap=True)
        title_col.addWidget(self.name)
        title_col.addWidget(self.meta)
        hl.addLayout(title_col, 1)

        # Quick operations directly from the product card (only for permitted actions)
        self.quick_host = flow_host(6)
        ql = self.quick_host.layout()
        self.quick_buttons: list = []
        if self.ctx.can("operate"):
            for text, icon, op in (("Mal geldi", "inbox", "receive"),
                                   ("Transfer", "truck", "transfer"),
                                   ("Kullanıldı", "check", "issue")):
                qb = button(text, icon)
                qb.clicked.connect(lambda _=False, o=op: self._jump("operations", {"op": o, "product_id": self.product_id}))
                ql.addWidget(qb)
                self.quick_buttons.append(qb)
        if self.ctx.can("labels"):
            lb_btn = button("Etiket", "tag")
            lb_btn.clicked.connect(lambda: self._jump("labels", {"search": self.sku.text()}))
            ql.addWidget(lb_btn)
            self.quick_buttons.append(lb_btn)
        self.quick_host.setVisible(bool(self.quick_buttons))
        hl.addWidget(self.quick_host, 0, Qt.AlignmentFlag.AlignVCenter)
        self.root.addWidget(hero)

        self.scroll = QScrollArea()                        # small screens: the page scrolls, nothing is squeezed
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        page = QWidget()
        page.setObjectName("page")                         # themed background (like the label designer's scroll host)
        pv = QVBoxLayout(page)
        pv.setContentsMargins(0, 0, 6, 0)
        pv.setSpacing(12)
        cols = QHBoxLayout()
        cols.setSpacing(14)
        left, right = QVBoxLayout(), QVBoxLayout()
        left.setSpacing(12)
        right.setSpacing(12)
        cols.addLayout(left, 11)
        cols.addLayout(right, 10)
        pv.addLayout(cols)

        # left: basic data · technical data · photos
        g, v = _section("Temel bilgiler", "info")
        self.details = _text()
        v.addWidget(self.details)
        self.research_btn = button("İnternetten araştır", "search")
        self.research_btn.clicked.connect(self._research)
        v.addWidget(self.research_btn, 0, Qt.AlignmentFlag.AlignLeft)
        left.addWidget(g)

        g, v = _section("Teknik özellikler", "sliders")
        self.tech = _text()
        v.addWidget(self.tech)
        left.addWidget(g)

        g, v = _section("Fotoğraflar", "box")
        ph = QHBoxLayout()
        ph.setSpacing(10)
        self.photo, self.photo2, self.photo3 = self.photos = QLabel(), QLabel(), QLabel()
        for i, w in enumerate(self.photos, 1):
            col = QVBoxLayout()
            col.setSpacing(4)
            col.addWidget(label(("1 · Ana fotoğraf", "2 · Ürün etiketi", "3 · Tedarikçi etiketi")[i - 1], muted=True))
            w.setFixedSize(PHOTO_W, PHOTO_H)
            w.setAlignment(Qt.AlignmentFlag.AlignCenter)
            w.setObjectName("photoSlot")
            w.mousePressEvent = lambda ev, box=w: self._open_photo(box, ev)
            col.addWidget(w)
            ph.addLayout(col)
        ph.addStretch(1)
        v.addLayout(ph)
        left.addWidget(g)
        left.addStretch(1)

        # right: stock · defined locations · rules · barcode + shelf life · equivalents · machines
        g, v = _section("Stok", "layers")
        self.correct_btn = button("Stok düzelt", "edit") if self.ctx.can("stock_correct") else None
        if self.correct_btn is not None:
            self.correct_btn.clicked.connect(self._correct_stock)
            v.addWidget(self.correct_btn, 0, Qt.AlignmentFlag.AlignLeft)
        kpis = QGridLayout()
        kpis.setSpacing(10)
        self.k_ana = KpiCard("Ana depo", "layers", "primary")
        self.k_small = KpiCard("Küçük depo", "box", "success")
        self.k_area = KpiCard("Ekipman alanında", "activity", "warning")
        self.k_all = KpiCard("Toplam", "database", "muted")
        for i, k in enumerate((self.k_ana, self.k_small, self.k_area, self.k_all)):
            k.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            k.set_clickable(self._focus_stock_tab)
            kpis.addWidget(k, i // 2, i % 2)
        v.addLayout(kpis)
        right.addWidget(g)

        g, v = _section("Tanımlı adresler", "pin", "Ürün yalnız bu raflara konabilir")
        self.addr_lbl = _text()
        v.addWidget(self.addr_lbl)
        right.addWidget(g)

        g, v = _section("Kritik stok kuralları", "shield", "Min = kritik seviye · max = hedef seviye")
        self.rules_lbl = _text()
        v.addWidget(self.rules_lbl)
        right.addWidget(g)

        g, v = _section("Tedarikçi barkodu ve raf ömrü", "scan")
        self.bc_lbl = _text()
        v.addWidget(self.bc_lbl)
        right.addWidget(g)

        g, v = _section("Muadil parçalar", "repeat")
        self.more = _text()
        v.addWidget(self.more)
        right.addWidget(g)

        g, v = _section("Kullanıldığı makineler", "activity")
        self.machines = _text()
        v.addWidget(self.machines)
        right.addWidget(g)
        right.addStretch(1)

        # below: stock per location × lot, recent movements
        self.tabs = QTabWidget()
        self.stock = make_table(["Depo", "Adres", "Yer", "Parti", "Miktar", "SKT"], stretch=[1], keep=[3])
        self.moves = make_table(["Tarih", "İşlem", "Miktar", "Nereden", "Nereye", "Parti", "Kullanıcı", "Makine / ref"],
                                stretch=[7], keep=[0, 1], sort=(0, Qt.SortOrder.DescendingOrder))
        for t in (self.stock, self.moves):
            t.setMinimumHeight(220)
        self.tabs.addTab(self._in_card(self.stock), "Depodaki stok")
        self.tabs.addTab(self._in_card(self.moves), "Son hareketler")
        pv.addWidget(self.tabs)
        self.scroll.setWidget(page)
        self.root.addWidget(self.scroll, 1)

        foot = QHBoxLayout()
        foot.setSpacing(8)
        clock_ic = QLabel()
        clock_ic.setPixmap(icons.pixmap("clock", T.c["muted"], 14))
        foot.addWidget(clock_ic)
        self.last = label("", muted=True)
        foot.addWidget(self.last, 1)
        all_moves = button("Tüm hareketler", "clock", variant="ghost")
        all_moves.clicked.connect(lambda: self._jump("movements", {"search": self.sku.text()}))
        foot.addWidget(all_moves)
        if self.ctx.can("catalog"):
            b = button("Düzenle", "edit")
            b.clicked.connect(self.edit)
            foot.addWidget(b)
        close = button("Kapat", variant="primary")
        close.clicked.connect(self.accept)
        close.setDefault(True)
        foot.addWidget(close)
        self.root.addLayout(foot)

    @staticmethod
    def _in_card(w):
        c = Card()
        c.body.addWidget(w)
        return c

    def _copy_sku(self):
        sku = self.sku.text().strip()
        if sku and sku != "—":
            QApplication.clipboard().setText(sku)
            self.ctx.ok("Stok kodu kopyalandı", keep=False)

    def _jump(self, page: str, params: dict):
        self.accept()
        self.ctx.navigate.emit(page, params)

    def _focus_stock_tab(self):
        self.tabs.setCurrentIndex(0)
        self.scroll.ensureWidgetVisible(self.tabs)

    def _research_query(self):
        product = self.data["product"]
        brand = (product["brand"] or "").strip()
        model = (product["model"] or "").strip()
        name = (product["raw_name"] or "").strip()
        if model:
            return " ".join(part for part in (brand, f'"{model}"', "datasheet") if part)
        if name and name.casefold() != product["sku"].casefold():
            return " ".join(part for part in (brand, name, "teknik özellikler") if part)
        return ""

    def _research(self):
        query = self._research_query()
        if query:
            url = QUrl.fromEncoded(("https://www.google.com/search?" + urlencode({"q": query})).encode("ascii"))
            if not QDesktopServices.openUrl(url):
                self.ctx.warn("Varsayılan tarayıcı açılamadı.")

    def _correct_stock(self):
        from .stock_correction import StockCorrectionDialog

        if StockCorrectionDialog(self.ctx, self.data["product"], self).exec() == QDialog.DialogCode.Accepted:
            self.load()
            self.ctx.data_changed.emit()
            self.ctx.ok("Stok düzeltmesi kaydedildi.")

    # ---- data ----
    def load(self):
        with self.ctx.scope() as s:
            d = product_sheet.sheet(s, self.product_id, with_price=self.ctx.can("cost"))
        self.data = d
        p, u, tot = d["product"], d["product"]["unit"], d["totals"]
        faint = T.c["faint"]
        self.setWindowTitle(f"Ürün bilgisi · {p['sku']}")
        self.sku.setText(p["sku"] or "—")
        self.name.setText(p["name"])
        if self.correct_btn is not None:
            self.correct_btn.setEnabled(bool(p["active"]))
        self.research_btn.setEnabled(bool(self._research_query()))
        self.research_btn.setToolTip(
            ("Marka ve model koduyla tarayıcıda teknik belge ara" if p["model"] else
             "Marka ve ürün adıyla tarayıcıda ara") if self.research_btn.isEnabled()
            else "Arama için model kodu veya ürün adı gerekli")

        # Hero badges
        self.cat_badge.set(p["category"] or "Kategorisiz", "primary")
        self.unit_badge.set(_tr(u), "muted")
        ifs_label = _tr(catalog.ifs_text(p) or "IFS yok")
        ifs_tone = {"approved": "success", "pending": "warning"}.get(p["ifs_state"], "danger")
        self.ifs_badge.set(ifs_label, ifs_tone)
        self.inactive_badge.setVisible(not p["active"])
        self.quick_host.setVisible(bool(self.quick_buttons) and bool(p["active"]))

        if not p["active"]:
            self.meta.setText("PASİF ürün" + (f" — {p['inactive_reason']}" if p.get("inactive_reason") else ""))
        else:
            parts = [x for x in (p.get("brand"), "" if p["code"] == p["sku"] else p["code"], p.get("supplier")) if x]
            self.meta.setText(" · ".join(parts) if parts else "Yalnızca görüntüleme · değiştirmek için Düzenle")

        e = lambda x: f"<b>{escape(x)}</b>" if x else f"<span style='color:{faint}'>—</span>"       # noqa: E731
        ifs_html = _pill_html(ifs_label, ifs_tone)
        basic = [("IFS kodu", ifs_html),
                 ("Marka", e(p["brand"])),
                 ("Üretici kodu", e("" if p["code"] == p["sku"] else p["code"])),
                 ("Ürün adı", e(p.get("raw_name") or p["name"])),
                 ("Kategori", e(p["category"] or "Kategorisiz")),
                 ("Birim", e(u)),
                 ("Tedarikçi", e(p.get("supplier"))),
                 ("Kullanım yeri / açıklama", e(p.get("description"))),
                 ("Sarf malzeme türü", e(p.get("consumable")))]
        if "price" in d:                                  # cost permission only
            from ..services.report_builder import money
            basic.append(("Birim fiyat", f"<b>{money(d['price'])}</b>" if d["price"] is not None else e("")))
            if d["price"] is not None:
                basic.append(("Stok değeri", f"<b>{money(d['value'])}</b>"))
        self.details.setText(_table(basic, ""))
        self.tech.setText(_spec_grid(d["tech"], "Teknik bilgi girilmemiş."))

        files = dict(zip(d["photo_slots"], d["photos"]))     # each photo in its own place
        for n, box in enumerate(self.photos, 1):
            self._set_photo(box, files.get(n, ""))
        first_photo = next((files[k] for k in sorted(files) if files[k]), "")
        self._set_hero_photo(first_photo)

        from ..i18n import t as _t
        rules, ut = d["rules"], _t(u)                     # the unit is translated on its own (it sits inside a template)
        self.k_ana.set(fmt(tot["ANA"]), *self._rule_text(rules.get("ANA"), tot["ANA"], ut))
        self.k_small.set(fmt(tot["KUCUK"]), *self._rule_text(rules.get("KUCUK"), tot["KUCUK"], ut))
        self.k_area.set(fmt(tot["area"]), f"{ut} · makinede / hatta")
        extra = [f"yolda {fmt(tot['transit'])}" if tot["transit"] else "",
                 f"karantina {fmt(tot['quarantine'])}" if tot["quarantine"] else ""]
        self.k_all.set(fmt(tot["all"]), " · ".join(x for x in [ut] + extra if x))

        rrows = []
        for wh, name in (("ANA", "Ana depo"), ("KUCUK", "Küçük depo")):
            r = rules.get(wh)
            if r:
                rtone = "danger" if tot[wh] <= r["min"] else "success"
                txt = f"min {fmt(r['min'])}" + (f" · max {fmt(r['max'])}" if r.get("max") else "") + f" {u}"
                rrows.append((name, _pill_html(txt, rtone)))
            else:
                rrows.append((name, f"<span style='color:{faint}'>—</span>"))
        self.rules_lbl.setText(_table(rrows, ""))

        arows = []
        for wh, name in (("ANA", "Ana depo"), ("KUCUK", "Küçük depo")):
            addrs = d["addresses"].get(wh) or []
            arows.append((name, " ".join(_pill_html(a, "primary", mono=True) for a in addrs)
                          if addrs else f"<span style='color:{faint}'>—</span>"))
        self.addr_lbl.setText(_table(arows, ""))

        months = d.get("shelf_life") or 0
        bcs = d["barcodes"]
        bc_html = " ".join(_pill_html(b, "muted", mono=True) for b in bcs) if bcs else f"<span style='color:{faint}'>—</span>"
        life_html = _pill_html(f"{months} ay", "warning") if months else f"<span style='color:{faint}'>— süresiz</span>"
        self.bc_lbl.setText(_table([("Barkodlar", bc_html), ("Raf ömrü", life_html)], ""))
        self.more.setText(self._more_html(d))
        self.machines.setText(_machine_table(d["machine_places"]))

        order = {"ANA": 0, "KUCUK": 1, "EKIPMAN": 2}                   # the flow: main → line-side → area
        set_rows(self.stock, [[Cell(r["wh_name"], num=order.get(r["wh"], 3) * 1000 + i, align="left"),
                               r["location"], r["kind_name"], r["batch_label"] or "partisiz",
                               Cell(fmt(r["qty"]) + f" {u}", num=r["qty"], bold=True),
                               Cell(f"{r['expiry']:%d.%m.%Y}" if r["expiry"] else "SKT'siz",
                                    tone="danger" if r["expiry"] and _past(r["expiry"]) else None)]
                              for i, r in enumerate(d["stock"])])
        self.stock.empty_text = "Depoda stoğu yok"
        self.tabs.setTabText(0, f"Depodaki stok · {len(d['stock'])}" if d["stock"] else "Depodaki stok")
        set_rows(self.moves, [[Cell(f"{m['ts']:%d.%m.%Y %H:%M}", num=m["ts"].timestamp()),
                               Cell(m["type_label"] + (" (geri alındı)" if m["reversed"] else ""),
                                    tone="muted" if m["reversed"] else None),
                               Cell(fmt(m["qty"]), num=m["qty"]), m["from"], m["to"], m["batch"] or "—", m["user"],
                               m["ref"]] for m in d["recent"]])
        self.moves.empty_text = "Hareket yok"
        self.tabs.setTabText(1, f"Son hareketler · {len(d['recent'])}" if d["recent"] else "Son hareketler")
        self.last.setText(f"Son hareket: {d['last_move']:%d.%m.%Y %H:%M}" if d["last_move"] else "Henüz hareket yok")

    @staticmethod
    def _rule_text(rule, qty, unit):
        if not rule:
            return f"{unit} · kural yok", "muted"
        mn = rule["min"]
        if qty <= mn:
            return f"{unit} · min {fmt(mn)} — kritik", "danger"
        return f"{unit} · min {fmt(mn)}" + (f" / hedef {fmt(rule['max'])}" if rule.get("max") else ""), "success"

    @staticmethod
    def _more_html(d):
        faint = T.c["faint"]
        rows = []
        for a in d["alternatives"]:
            avail = a["available"]
            pill = _pill_html(f"{fmt(avail)} {a['unit']}", "success" if avail > 0 else "muted")
            rows.append(f"<div style='margin:3px 0;'><b>{escape(a['sku'])}</b> · {escape(a.get('name', ''))} &nbsp;{pill}</div>")
        return "".join(rows) or f"<span style='color:{faint}'>—</span>"

    def _set_hero_photo(self, path: str):
        pm = QPixmap(path) if path else QPixmap()
        self.hero_photo.setProperty("photo_path", "" if pm.isNull() else path)
        self.hero_photo.setProperty("filled", not pm.isNull())
        repolish(self.hero_photo)
        if pm.isNull():
            self.hero_photo.unsetCursor()
            self.hero_photo.setPixmap(icons.pixmap("box", T.c["faint"], 30))
            self.hero_photo.setToolTip("")
            return
        dpr = self.devicePixelRatioF()
        img = pm.scaled(int((HERO_PHOTO - 8) * dpr), int((HERO_PHOTO - 8) * dpr),
                        Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        img.setDevicePixelRatio(dpr)
        self.hero_photo.setPixmap(img)
        self.hero_photo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hero_photo.setToolTip("Büyütmek için tıklayın")

    def _set_photo(self, box: QLabel, path: str):
        pm = QPixmap(path) if path else QPixmap()
        box.setProperty("photo_path", "" if pm.isNull() else path)
        box.setProperty("filled", not pm.isNull())
        repolish(box)
        if pm.isNull():
            box.unsetCursor()
            box.setPixmap(icons.pixmap("box", T.c["faint"], 28))
            box.setToolTip("Fotoğraf yok — Düzenle ile eklenebilir")
            return
        dpr = self.devicePixelRatioF()
        img = pm.scaled(int((PHOTO_W - 10) * dpr), int((PHOTO_H - 10) * dpr), Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)
        img.setDevicePixelRatio(dpr)
        box.setPixmap(img)
        box.setCursor(Qt.CursorShape.PointingHandCursor)
        box.setToolTip("Büyütmek için tıklayın")

    def _open_photo(self, box: QLabel, event):
        """Full-size view (the same viewer as in the product form)."""
        path = box.property("photo_path")
        if path and event.button() == Qt.MouseButton.LeftButton:
            from .product_parts import show_image
            show_image(self, path, "Ürün fotoğrafı")

    def edit(self):
        from .dialogs import ProductDialog
        if ProductDialog(self.ctx, self.product_id, self).exec():
            self.edited = True
            self.ctx.data_changed.emit()
            self.ctx.ok("Ürün kaydedildi")
            self.load()


def _past(d) -> bool:
    from datetime import date
    return d < date.today()
