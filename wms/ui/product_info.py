# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Product info page (a separate window, read only). Laid out like the product form so the same thing is in the same place: left — basic data, technical data, photos; right — stock,
critical stock rules, defined locations, supplier barcode and shelf life, equivalents, machines with their line and
station; below — the stock per location × lot and the recent movements. A click on a photo opens it full size. Opened by double click or the 'Ürün bilgisi' button on the Products page;
'Düzenle' opens the form (catalog permission). Price / stock value only for the 'cost' permission."""
from html import escape

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QDialog, QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QScrollArea, QSizePolicy,
                             QTabWidget, QVBoxLayout, QWidget)

from ..i18n import t as _tr
from ..services import catalog, product_sheet
from ..units import fmt
from . import icons
from .base import Cell, make_table, set_rows
from .theme import T
from .widgets import Card, KpiCard, button, label

PHOTO_W, PHOTO_H = 152, 130                               # photo box size (px), three side by side


def _box(title: str) -> tuple[QGroupBox, QVBoxLayout]:
    g = QGroupBox(title)
    v = QVBoxLayout(g)
    v.setSpacing(8)
    return g, v


def _text() -> QLabel:
    lb = label("", wrap=True)
    lb.setTextFormat(Qt.TextFormat.RichText)
    lb.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
    lb.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return lb


def _table(rows: list[tuple[str, str]], empty: str) -> str:
    """Two-column 'field: value' table like the form's label + field rows."""
    muted = T.c["muted"]
    if not rows:
        return f"<span style='color:{muted}'>{escape(empty)}</span>"
    return ("<table cellspacing='0' cellpadding='3'>" + "".join(
        f"<tr><td style='color:{muted}; padding-right:14px'>{escape(k)}</td><td>{v}</td></tr>" for k, v in rows)
        + "</table>")


def _machine_table(rows: list[dict]) -> str:
    """Machine · line · station, one row per machine."""
    muted = T.c["muted"]
    dash = f"<span style='color:{muted}'>—</span>"
    if not rows:
        return dash
    head = "".join(f"<td style='color:{muted}; padding-right:18px'>{x}</td>" for x in ("Makine", "Hat", "İstasyon"))
    return (f"<table cellspacing='0' cellpadding='3'><tr>{head}</tr>" + "".join(
        "<tr>" + "".join(f"<td style='padding-right:18px'>{escape(r[k]) or dash}</td>"
                         for k in ("name", "line", "station")) + "</tr>" for r in rows) + "</table>")


class ProductInfoDialog(QDialog):
    def __init__(self, ctx, product_id: int, parent=None):
        super().__init__(parent)
        self.ctx, self.product_id = ctx, product_id
        self.edited = False
        self.setWindowTitle("Ürün bilgisi")
        self.setMinimumSize(980, 680)
        self.resize(1180, 900)
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(24, 20, 24, 18)
        self.root.setSpacing(12)
        self._build()
        self.load()

    # ---- layout (the product form's places) ----
    def _build(self):
        head = QVBoxLayout()
        head.setSpacing(2)
        self.sku = label("", h1=True)
        self.sku.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.name = label("", h2=True, wrap=True)
        self.meta = label("", muted=True, wrap=True)
        for w in (self.sku, self.name, self.meta):
            head.addWidget(w)
        self.root.addLayout(head)

        scroll = QScrollArea()                             # small screens: the page scrolls, nothing is squeezed
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        page = QWidget()
        page.setObjectName("page")                         # themed background (like the label designer's scroll host)
        pv = QVBoxLayout(page)
        pv.setContentsMargins(0, 0, 6, 0)
        pv.setSpacing(12)
        cols = QHBoxLayout()
        cols.setSpacing(18)
        left, right = QVBoxLayout(), QVBoxLayout()
        left.setSpacing(12)
        right.setSpacing(12)
        cols.addLayout(left, 11)
        cols.addLayout(right, 10)
        pv.addLayout(cols)

        # left: basic data · technical data · photos
        g, v = _box("Temel bilgiler")
        self.details = _text()
        v.addWidget(self.details)
        left.addWidget(g)
        g, v = _box("Teknik özellikler")
        self.tech = _text()
        v.addWidget(self.tech)
        left.addWidget(g)
        g, v = _box("Fotoğraflar")
        ph = QHBoxLayout()
        self.photo, self.photo2, self.photo3 = self.photos = QLabel(), QLabel(), QLabel()
        for i, w in enumerate(self.photos, 1):
            col = QVBoxLayout()
            col.setSpacing(4)
            col.addWidget(label(("1 · Ana fotoğraf", "2 · Ürün etiketi", "3 · Tedarikçi etiketi")[i - 1], muted=True))
            w.setFixedSize(PHOTO_W, PHOTO_H)
            w.setAlignment(Qt.AlignmentFlag.AlignCenter)
            w.setObjectName("card")
            w.mousePressEvent = lambda ev, box=w: self._open_photo(box, ev)
            col.addWidget(w)
            ph.addLayout(col)
        ph.addStretch(1)
        v.addLayout(ph)
        left.addWidget(g)
        left.addStretch(1)

        # right: stock · rules · defined locations · barcode + shelf life · equivalents · machines
        g, v = _box("Stok")
        kpis = QGridLayout()
        kpis.setSpacing(10)
        self.k_ana = KpiCard("Ana depo", "layers", "primary")
        self.k_small = KpiCard("Küçük depo", "box", "success")
        self.k_area = KpiCard("Ekipman alanında", "activity", "warning")
        self.k_all = KpiCard("Toplam", "database", "muted")
        for i, k in enumerate((self.k_ana, self.k_small, self.k_area, self.k_all)):
            k.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            kpis.addWidget(k, i // 2, i % 2)
        v.addLayout(kpis)
        right.addWidget(g)
        g, v = _box("Kritik stok kuralları (min = kritik seviye, max = hedef seviye)")
        self.rules_lbl = _text()
        v.addWidget(self.rules_lbl)
        right.addWidget(g)
        g, v = _box("Tanımlı adresler (ürün yalnız bu raflara konabilir)")
        self.addr_lbl = _text()
        v.addWidget(self.addr_lbl)
        right.addWidget(g)
        g, v = _box("Tedarikçi barkodu ve raf ömrü")
        self.bc_lbl = _text()
        v.addWidget(self.bc_lbl)
        right.addWidget(g)
        g, v = _box("Muadil parçalar")
        self.more = _text()
        v.addWidget(self.more)
        right.addWidget(g)
        g, v = _box("Kullanıldığı makineler")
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
        scroll.setWidget(page)
        self.root.addWidget(scroll, 1)

        foot = QHBoxLayout()
        self.last = label("", muted=True)
        foot.addWidget(self.last, 1)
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

    # ---- data ----
    def load(self):
        with self.ctx.scope() as s:
            d = product_sheet.sheet(s, self.product_id, with_price=self.ctx.can("cost"))
        self.data = d
        p, u, tot = d["product"], d["product"]["unit"], d["totals"]
        muted = T.c["muted"]
        self.setWindowTitle(f"Ürün bilgisi · {p['sku']}")
        self.sku.setText(p["sku"] or "—")
        self.name.setText(p["name"])
        self.meta.setText(("PASİF ürün" + (f" — {p['inactive_reason']}" if p.get("inactive_reason") else ""))
                          if not p["active"] else "Yalnızca görüntüleme · değiştirmek için Düzenle")

        e = lambda x: escape(x) if x else f"<span style='color:{muted}'>—</span>"           # noqa: E731
        red = f"<span style='color:{T.c['danger']}'>"
        ifs = escape(_tr(catalog.ifs_text(p) or "IFS yok"))
        basic = [("IFS kodu", ifs if p["ifs_state"] == "approved" else f"{red}{ifs}</span>"), ("Marka", e(p["brand"])), ("Üretici kodu", e("" if p["code"] == p["sku"] else p["code"])), ("Ürün adı", e(p.get("raw_name") or p["name"])),
                 ("Kategori", e(p["category"] or "Kategorisiz")), ("Birim", e(u)), ("Tedarikçi", e(p.get("supplier"))),
                 ("Kullanım yeri / açıklama", e(p.get("description"))), ("Sarf malzeme türü", e(p.get("consumable")))]
        if "price" in d:                                  # cost permission only
            from ..services.report_builder import money
            basic.append(("Birim fiyat", money(d["price"]) if d["price"] is not None else e("")))
            if d["price"] is not None:
                basic.append(("Stok değeri", money(d["value"])))
        self.details.setText(_table(basic, ""))
        self.tech.setText(_table([(k, escape(v)) for k, v in d["tech"]], "Teknik bilgi girilmemiş."))

        files = dict(zip(d["photo_slots"], d["photos"]))     # each photo in its own place
        for n, box in enumerate(self.photos, 1):
            self._set_photo(box, files.get(n, ""))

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
            rrows.append((name, f"min {fmt(r['min'])}" + (f" · max {fmt(r['max'])}" if r.get("max") else "") + f" {escape(u)}"
                          if r else e("")))
        self.rules_lbl.setText(_table(rrows, ""))
        self.addr_lbl.setText(_table([(name, e(", ".join(d["addresses"].get(wh) or [])))
                                      for wh, name in (("ANA", "Ana depo"), ("KUCUK", "Küçük depo"))], ""))
        months = d.get("shelf_life") or 0
        self.bc_lbl.setText(_table([("Barkodlar", e(", ".join(d["barcodes"]))),
                                    ("Raf ömrü", escape(f"{months} ay") if months else "— süresiz")], ""))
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
        muted = T.c["muted"]
        alts = "<br>".join(f"{escape(a['sku'])} · {escape(a.get('name', ''))} — {fmt(a['available'])} "
                           f"{escape(a['unit'])} kullanılabilir" for a in d["alternatives"])
        return alts or f"<span style='color:{muted}'>—</span>"

    def _set_photo(self, box: QLabel, path: str):
        pm = QPixmap(path) if path else QPixmap()
        box.setProperty("photo_path", "" if pm.isNull() else path)
        if pm.isNull():
            box.unsetCursor()
            box.setPixmap(icons.icon("box", T.c["faint"], 56).pixmap(56, 56))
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
