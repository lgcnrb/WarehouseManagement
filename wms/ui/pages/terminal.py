# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Field terminal: a simple screen for a tablet or handheld at the machine / line — usage operations only.

Modes (same rules as Usage on the desktop):
  Issue to area  a part in the warehouse (shelf / receiving) moves to the machine / line area — machine + receiver
                 required
  Consume        the part was used: deducted from area stock first, otherwise from the shelf (from the shelf:
                 machine + receiver)
  Return         a leftover part in the area goes back to the warehouse (the receiving area of its source warehouse)

Scan → check → quantity → SAVE; a save can be undone with one tap. Scanning a lot code uses only that lot;
scanning a product label uses the oldest lot first (FIFO)."""
import uuid
from html import escape

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy,
                             QToolButton, QVBoxLayout, QWidget)
from sqlalchemy import select

from ... import units
from ...i18n import t as _tr
from ...models import Movement, Product
from ...services import catalog, field_ops, labels, maintenance, stock
from ...units import fmt
from .. import icons
from ..base import Page
from ..label_panel import LabelPanel
from ..theme import T
from ..widgets import button, no_wheel, qty_spin, set_qty_unit

MODES = [("area_out", "Alana ver", "upload"), ("issue", "Kullanıldı", "check"), ("area_close", "Geri getir", "undo")]
STEPS = {"area_out": ["Parçayı okut", "Hangi alana", "Miktar", "Kaydet"],
         "issue": ["Parçayı okut", "Makine · ne için", "Miktar", "Kaydet"],
         "area_close": ["Alandaki parçayı okut", "Hangi depoya", "Miktar", "Kaydet"]}
HINT = {"area_out": "Parti / ürün etiketini okutun → miktar → KAYDET. Parça küçük depodan alana geçer; henüz "
                    "tüketilmiş sayılmaz. "
                    "Teslim alan olarak sizin adınız yazılır.",
        "issue": "Kullanılan parçanın etiketini okutun → makineyi (ve isterseniz ne için) seçin → miktar → KAYDET. "
                 "Önce alandaki stoktan düşer; alanda yoksa raftan.",
        "area_close": "Alanda artan parçanın etiketini okutun → dönüş deposu (geldiği depo) → miktar → KAYDET."}
SOURCE = field_ops.SOURCE_KINDS
AREA_SRC = stock.AREA_SOURCE_WH + ":"                  # flow: main → line-side → area
NOT_HERE = {"area_out": "küçük depoda yok (önce Taşı ile küçük depoya gönderin)", "issue": "alanda da depoda da yok", "area_close": "alanda yok"}


class ModeTiles(QWidget):
    """Large mode tiles with icons (same interface as Segmented: current, set_current, changed, buttons)."""
    changed = pyqtSignal(str)

    def __init__(self, items, current):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.buttons: dict[str, QToolButton] = {}
        self._icons = {}
        for key, text, ic in items:
            b = QToolButton()
            b.setText(text)
            b.setCheckable(True)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setIconSize(QSize(20, 20))
            b.setMinimumHeight(58)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.set_current(k))
            lay.addWidget(b, 1)
            self.buttons[key] = b
            self._icons[key] = ic
        self.current = current
        self._paint()
        T.changed.connect(self._paint)

    def set_current(self, key, emit=True):
        self.current = key
        self._paint()
        if emit:
            self.changed.emit(key)

    def set_text(self, key, text):
        self.buttons[key].setText(text)

    def _paint(self, *_):
        c = T.c
        for k, b in self.buttons.items():
            on = k == self.current
            b.setChecked(on)
            b.setIcon(icons.icon(self._icons[k], c["on_primary"] if on else c["primary"], 20))
            b.setStyleSheet(
                f"QToolButton {{ background:{c['primary'] if on else c['surface']}; color:{c['on_primary'] if on else c['text']};"
                f" border:1px solid {c['primary'] if on else c['border']}; border-radius:8px; font-size:13px;"
                f" font-weight:{700 if on else 600}; padding:6px 4px; }}"
                f"QToolButton:hover {{ border:2px solid {c['primary']}; }}")


class TerminalPage(Page):
    def external_change(self):
        """Data changed elsewhere: refreshed unless an item is being processed (then after it)."""
        if getattr(self, "item", None) is not None:
            self._dirty = True
        else:
            self._on_change()

    title = "Saha terminali"
    subtitle = "Makine başında: alana ver · tüket · iade"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.setObjectName("terminal")
        fs = button("Tam ekran", "layers", tip="Tam ekran aç / kapat (F11)")
        fs.clicked.connect(self._fullscreen)
        self.actions.addWidget(fs)
        from PyQt6.QtWidgets import QScrollArea
        scroll = QScrollArea()                     # do not squash the content on small screens; let the page scroll
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        host = QWidget()
        host.setObjectName("scrollBody")
        scroll.setWidget(host)
        self.body.addWidget(scroll, 1)
        outer = QHBoxLayout(host)
        outer.setContentsMargins(0, 0, 8, 0)
        outer.addStretch(1)
        col = QVBoxLayout()
        col.setSpacing(10)
        outer.addLayout(col, 8)
        outer.addStretch(1)

        self.mode = ModeTiles(MODES, "area_out")
        self.mode.changed.connect(self._mode)
        col.addWidget(self.mode)
        self.steps_row = QHBoxLayout()
        self.steps_row.setSpacing(6)
        col.addLayout(self.steps_row)
        self.step_lbls = []
        for _ in range(4):                         # created once; when the mode changes only text / colour change
            lb = QLabel()
            lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.steps_row.addWidget(lb, 1)
            self.step_lbls.append(lb)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        col.addWidget(self.hint)

        self.scan = QLineEdit()
        self.scan.setMinimumHeight(40)
        self.scan.setPlaceholderText("Parti barkodunu veya ürün etiketini okutun")
        self._scan_act = self.scan.addAction(icons.icon("scan", T.c["primary"], 18), QLineEdit.ActionPosition.LeadingPosition)
        self.scan.returnPressed.connect(self.on_scan)
        col.addWidget(self.scan)

        # items in the area (Consume / Return): selected by tapping, without scanning the label
        self.area_box = QFrame()
        self.area_box.setObjectName("termCard")
        al = QVBoxLayout(self.area_box)
        al.setContentsMargins(14, 10, 14, 10)
        self.area_title = QLabel("Alanda olanlar")
        al.addWidget(self.area_title)
        self.area_grid = QGridLayout()
        self.area_grid.setSpacing(8)
        al.addLayout(self.area_grid)
        col.addWidget(self.area_box)
        self._area_rows: list[dict] = []

        self.card = QFrame()
        self.card.setObjectName("termCard")
        cl = QHBoxLayout(self.card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(14)
        self.photo = QLabel()
        self.photo.setFixedSize(110, 110)
        self.photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cl.addWidget(self.photo, 0, Qt.AlignmentFlag.AlignTop)
        self.info = QLabel()
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.TextFormat.RichText)
        cl.addWidget(self.info, 1)
        col.addWidget(self.card)

        self.f_machine = QComboBox()                # pick-only: machines come from the Machines list
        self.f_machine.setMaxVisibleItems(20)
        self.f_machine.setPlaceholderText("Makine / hat (listeden)")
        from .operations_defs import REASONS
        self.f_reason = QComboBox()                # what for (optional, fixed list)
        self.f_reason.addItems(REASONS)
        self.f_reason.setPlaceholderText("Ne için (isteğe bağlı)")
        self.f_reason.setCurrentIndex(-1)
        self.use_row = QWidget()
        ur = QHBoxLayout(self.use_row)
        ur.setContentsMargins(0, 0, 0, 0)
        ur.addWidget(self.f_machine, 1)
        ur.addWidget(self.f_reason, 1)
        col.addWidget(self.use_row)
        self.f_to = QComboBox()                    # Issue to area: which area · Return: which warehouse
        col.addWidget(self.f_to)

        self.qty_box = QWidget()
        qrow = QHBoxLayout(self.qty_box)
        qrow.setContentsMargins(0, 0, 0, 0)
        qrow.setSpacing(10)
        self.minus = QPushButton("−")
        self.plus = QPushButton("+")
        self.f_qty = qty_spin("adet", 1)
        self.f_qty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for b, d in ((self.minus, -1), (self.plus, 1)):
            b.setFixedSize(48, 38)
            b.setObjectName("qtyBtn")
            b.clicked.connect(lambda _=False, d=d: self.f_qty.setValue(max(self.f_qty.minimum(), self.f_qty.value() + d)))
        qrow.addWidget(self.minus)
        qrow.addWidget(self.f_qty, 1)
        qrow.addWidget(self.plus)
        for delta in (5, 10):
            qb = QPushButton(f"+{delta}")
            qb.setObjectName("qtyBtn")
            qb.setFixedHeight(38)
            qb.setMinimumWidth(46)
            qb.setToolTip(f"Miktarı +{delta} değiştir")
            qb.clicked.connect(lambda _=False, d=delta: self.f_qty.setValue(
                min(self.f_qty.maximum(), max(self.f_qty.minimum(), self.f_qty.value() + d))))
            qrow.addWidget(qb)
        self.max_btn = QPushButton("Tümü")
        self.max_btn.setObjectName("qtyBtn")
        self.max_btn.setFixedHeight(38)
        self.max_btn.setMinimumWidth(68)
        self.max_btn.setEnabled(False)
        self.max_btn.setToolTip("Seçili kaynak adresteki / partideki tüm miktarı doldur")
        self.max_btn.clicked.connect(lambda: self.f_qty.setValue(
            min(self.f_qty.maximum(), float(self.item["have"]))) if self.item else None)
        qrow.addWidget(self.max_btn)
        col.addWidget(self.qty_box)
        self.go = button("KAYDET", "check", variant="primary", tip="İşlemi kaydet  (Ctrl+Enter)")
        self.go.setMinimumHeight(40)
        self.go.clicked.connect(self.submit)
        col.addWidget(self.go)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=lambda: self.submit() if self.go.isEnabled() else None)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=lambda: self.submit() if self.go.isEnabled() else None)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        col.addWidget(self.status)
        self.label_panel = LabelPanel(ctx)          # label of the sub-lot created on a partial return
        col.addWidget(self.label_panel)
        col.addStretch(1)
        for w in (self.f_machine, self.f_reason, self.f_to):
            w.setMinimumHeight(36)
        self.f_qty.setMinimumHeight(38)
        no_wheel(self.f_machine, self.f_reason, self.f_to, self.f_qty)
        self.item: dict | None = None
        self._style()
        T.changed.connect(self._style)
        self._mode("area_out")
        for sig in (self.f_machine.currentTextChanged, self.f_to.currentIndexChanged):
            sig.connect(lambda *_: self._steps(self._cur_step()) if self.item is not None else None)

    def _style(self, *_):
        c = T.c
        self.setStyleSheet(
            f"#terminal QDoubleSpinBox {{ font-size: 16px; font-weight: 700; padding: 0 8px; }}"
            f"#terminal #qtyBtn {{ font-size: 18px; font-weight: 700; background:{c['surface2']};"
            f" border:1px solid {c['border']}; }}"
            f"#terminal #termCard {{ background:{c['surface']}; border:1px solid {c['border']}; border-radius:8px; }}")
        self.scan.setStyleSheet(f"font-size:14px; padding-left:6px; border:2px solid {c['primary']}; border-radius:8px;")
        self._scan_act.setIcon(icons.icon("scan", c["primary"], 18))
        self.hint.setStyleSheet(f"color:{c['muted']}; font-size:12px;")
        if hasattr(self, "_step"):
            self._steps(self._step)

    # ---- step indicator ----
    def _steps(self, cur: int):
        self._step = cur
        c = T.c
        steps = STEPS[self.mode.current]
        for i, lb in enumerate(self.step_lbls):
            done, on = i < cur, i == cur
            lb.setText(f"{'✓' if done else i + 1}  {steps[i]}")
            fg, bg = ((c["on_primary"], c["primary"]) if on else (c["success"], T.tone("success")[1]) if done
                      else (c["muted"], c["surface2"]))
            lb.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:8px; padding:5px 8px; font-size:12px;"
                             f" font-weight:{700 if on else 600};")

    def _needs_machine(self) -> bool:
        """The machine is only asked for in Consume (from the area or the shelf); receiver = the user doing it."""
        return self.mode.current == "issue" and self.item is not None

    def _cur_step(self) -> int:
        if self.item is None:
            return 0
        if self._needs_machine():
            return 2 if self.f_machine.currentText().strip() else 1
        return 2

    # ---- veri ----
    def refresh(self, *_):
        super().refresh()
        with self.ctx.scope() as s:
            names = maintenance.machine_names(s)
            self._areas = [l["full"] for l in stock.list_locations(s) if l["kind"] == "ALAN"]
            self._area_rows = sorted((r for r in stock.stock_rows(s) if r["kind"] == "ALAN" and r["qty"] > 0),
                                     key=lambda r: r["sku"])
        self._fill_area_list()
        cur = self.f_machine.currentText()
        self.f_machine.clear()
        self.f_machine.addItems(names)
        self.f_machine.setCurrentIndex(self.f_machine.findText(cur) if cur else -1)
        self._fill_target()
        self._show()

    AREA_MAX = 12

    def _fill_area_list(self):
        """Consume / Return: items in the area as touch buttons (at most 12; scan the label for more)."""
        while self.area_grid.count():
            w = self.area_grid.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        rows = self._area_rows
        self.area_title.setText(f"Alanda olanlar ({len(rows)}) — dokunarak seçin" if rows else "Alanda parça yok")
        for i, r in enumerate(rows[:self.AREA_MAX]):
            b = QPushButton(f"{r['sku']} · {fmt(r['qty'])} {r['unit']}\n{(r['name'] or '')[:28]}")
            b.setMinimumHeight(46)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, sku=r["sku"]: self._pick(sku))
            self.area_grid.addWidget(b, i // 3, i % 3)
        self.area_box.setVisible(self.mode.current in ("issue", "area_close") and self.item is None)

    def _pick(self, sku: str):
        """Picking from the list = scanning the product label (same checks, oldest lot first)."""
        self.scan.setText(labels.item_payload(sku, "", None))
        self.on_scan()

    def _fill_target(self, origin: str | None = None):
        """Issue to area: equipment areas (default area selected) · Return: return warehouse (source warehouse selected)."""
        mode = self.mode.current
        self.f_to.blockSignals(True)
        self.f_to.clear()
        if mode == "area_out":
            for a in getattr(self, "_areas", []) or [stock.DEFAULT_AREA]:
                self.f_to.addItem(a, a)
            self.f_to.setCurrentIndex(max(0, self.f_to.findData(stock.DEFAULT_AREA)))
        elif mode == "area_close":
            self.f_to.addItem("Ana depoya iade", "ANA")
            self.f_to.addItem("Küçük depoya iade", "KUCUK")
            self.f_to.setCurrentIndex(max(0, self.f_to.findData(origin or "KUCUK")))
        self.f_to.blockSignals(False)

    def _mode(self, key):
        self.item = None
        self.hint.setText(HINT[key])
        self.f_to.setVisible(key in ("area_out", "area_close"))
        self._fill_target()
        self.label_panel.set_lots([])
        self.status.setText("")
        self.status.setStyleSheet("")
        self._show()
        self.scan.setFocus()

    def _fullscreen(self):
        w = self.window()
        w.showNormal() if w.isFullScreen() else w.showFullScreen()

    # ---- okutma ----
    def on_scan(self):
        text = labels.normalize_scan(self.scan.text())
        self.scan.clear()
        if not text:
            return
        mode = self.mode.current
        try:
            kind, val = labels.parse_scan(text)
        except ValueError:
            kind, val = ("location", text.upper()) if ":" in text else (None, None)
        if kind in (None, "lot"):                         # supplier barcode → product (a 14-digit one may look like a lot)
            with self.ctx.scope() as s:
                p = catalog.by_barcode(s, text) if kind is None or stock.find_lot(s, val) is None else None
                if p is not None:
                    kind, val = "item", {"sku": p.sku, "maker": None, "batch": None, "qty": None}
        with self.ctx.scope() as s:
            if kind == "lot" or (kind == "item" and val.get("batch")):
                code = val if kind == "lot" else val["batch"]
                lot = stock.find_lot(s, code)
                if lot is None:
                    return self._say(f"{code} partisi stokta yok (tükenmiş veya çıkmış)", "danger")
                p = s.get(Product, lot["product_id"])
                item = dict(pid=p.id, batch=code, src=lot["location"], kind=lot["kind"], have=lot["qty"],
                            qty=(val.get("qty") if kind == "item" else None) or lot["qty"])
            elif kind in ("item", "product"):
                p = (catalog.by_code(s, val["sku"]) if kind == "item" else
                     s.scalar(select(Product).where(Product.brand == val[0], Product.code == val[1])))
                if p is None:
                    return self._say("Ürün bulunamadı", "danger")
                item = self._fifo(s, p, mode, val.get("qty") if kind == "item" else None)
                if item is None:
                    return self._say(f"{p.sku} {NOT_HERE[mode]}", "danger")
            elif kind == "location":
                return self._say("Bu ekranda adres değil, parçanın etiketini okutun", "danger")
            else:
                return self._say(f"Tanınmayan etiket: {text}", "danger")
            if mode == "area_out" and item["kind"] in SOURCE[mode] and not item["src"].startswith(AREA_SRC):
                return self._say(f"{p.sku} şu an {item['src']} adresinde — alana yalnızca küçük depodan verilir; "
                                 "önce Taşı ile küçük depoya gönderin", "danger")
            if item["kind"] not in SOURCE[mode]:
                need = {"area_out": "alana yalnız küçük depodaki stok verilir",
                        "issue": "yalnız alandaki veya depodaki stok tüketilir",
                        "area_close": "iade yalnız alandaki parça için yapılır"}[mode]
                return self._say(f"{p.sku} şu an {item['src']} adresinde — {need}", "danger")
            item.update(sku=p.sku, name=p.title, unit=p.unit, code=p.code, photo=maintenance.photo_path(p),
                        alts=maintenance.alternatives(s, p.id), ifs_warning=catalog.ifs_warning(p))
            origin = stock.area_origin(s, p.id, item["src"]) if mode == "area_close" else None
            if self.f_machine.currentText():
                item["fits"] = p.id in maintenance.parts_of(s, self.f_machine.currentText())
        self.item = item
        if mode == "area_close":
            self._fill_target(origin)
        self.f_qty.setMaximum(item["have"])
        set_qty_unit(self.f_qty, item["unit"])
        self.f_qty.setSuffix(f" {item['unit']}")
        self.f_qty.setValue(min(item["qty"] or 1, item["have"]))
        self._show()
        self._say("Okundu — kontrol edip KAYDET'e basın", "primary")

    def _fifo(self, s, p, mode, qty):
        """If the label has no lot: the oldest lot of the source. In Consume the area first, then shelf / receiving."""
        rows = field_ops.sources(s, p.id, mode)
        if not rows:
            return None
        first = rows[0]
        have = first["qty"] if first["batch"] else units.norm(sum(r["qty"] for r in rows if r["location"] == first["location"]))
        return dict(pid=p.id, batch=first["batch"] or None, src=first["location"], kind=first["kind"],
                    have=have, qty=qty or 1)

    # ---- view ----
    def _set_photo(self, photo):
        self.photo.setVisible(True)
        pm = QPixmap(str(photo)) if photo else QPixmap()
        if pm.isNull():
            self.photo.setPixmap(icons.icon("box", T.c["faint"], 52).pixmap(52, 52))
        else:
            self.photo.setPixmap(pm.scaled(108, 108, Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation))

    def _show(self):
        it = self.item
        self.use_row.setVisible(self._needs_machine())
        self.area_box.setVisible(self.mode.current in ("issue", "area_close") and it is None)
        if it is None:
            self._set_photo(None)
            self.info.setText(f"<div style='font-size:14px; color:{T.c['muted']}'>Parçanın etiketini okutun</div>")
            self.max_btn.setText("Tümü")
            self.max_btn.setEnabled(False)
            self.go.setEnabled(False)
            self._steps(0)
            return
        self.max_btn.setText(f"Tümü ({fmt(it['have'])})")
        self.max_btn.setEnabled(it["have"] > 0)
        self._set_photo(it.get("photo"))
        alt = [a for a in it.get("alts", []) if a["available"] > 0]
        where = "alanda" if it["kind"] == "ALAN" else "depoda"
        self.info.setText(
            f"<div style='font-size:20px; font-weight:800'>{escape(it['sku'])}</div>"
            f"<div style='font-size:13px'>{escape(it['name'])}{' · ' + escape(it['code']) if it['code'] != it['sku'] else ''}</div>"
            f"<div style='font-size:14px; margin-top:6px'>Yer: <b>{escape(it['src'])}</b> ({where})"
            + (f" · parti <b>{escape(it['batch'])}</b>" if it.get("batch") else "")
            + f" · mevcut <b>{fmt(it['have'])} {escape(it['unit'])}</b></div>"
            + (f"<div style='color:{T.c['danger']}; font-weight:700'>⚠ {escape(_tr(it['ifs_warning']))}</div>"
               if it.get("ifs_warning") else "")
            + (f"<div style='color:{T.c['success']}'>✓ Bu makineye uyan parça</div>" if it.get("fits") else "")
            + (f"<div style='color:{T.c['muted']}'>Muadil: " + ", ".join(f"{escape(a['sku'])} ({fmt(a['available'])})"
                                                                         for a in alt) + "</div>" if alt else ""))
        self.go.setEnabled(self.ctx.can("operate"))
        self._steps(self._cur_step())

    def _say(self, text, tone="primary"):
        fg, bg = T.tone(tone)
        self.status.setText(text)
        self.status.setStyleSheet(f"background:{bg}; color:{T.c['text']}; border:1px solid {fg}; border-radius:8px;"
                                  "padding:8px 10px; font-size:13px; font-weight:600;")

    # ---- save ----
    def submit(self):
        it, mode = self.item, self.mode.current
        if it is None:
            return self._say("Önce parçanın etiketini okutun", "danger")
        qty = units.norm(self.f_qty.value())
        kw = dict(user=self.ctx.username, batch=it["batch"], op_id=uuid.uuid4().hex,
                  receiver=self.ctx.user.get("full_name") or self.ctx.username)   # receiver = user
        machine = " ".join(self.f_machine.currentText().split())
        if self._needs_machine():
            idx = self.f_machine.findText(machine, Qt.MatchFlag.MatchFixedString)
            if idx < 0:
                return self._say("Makineyi listeden seçin", "danger")
            machine = self.f_machine.itemText(idx)
            kw.update(ref=machine, note=self.f_reason.currentText())
        target = self.f_to.currentData()
        try:
            with self.ctx.scope() as s:
                if mode == "area_out":
                    stock.to_area(s, it["pid"], qty, it["src"], target or stock.DEFAULT_AREA, **kw)
                elif mode == "issue" and it["kind"] == "ALAN":
                    stock.area_take(s, it["pid"], it["src"], qty, consume=True, **kw)
                    maintenance.learn_part(s, machine, it["pid"])
                elif mode == "issue":
                    stock.issue(s, it["pid"], qty, it["src"], **kw)
                    maintenance.learn_part(s, machine, it["pid"])
                else:
                    stock.area_take(s, it["pid"], it["src"], qty, consume=False, return_wh=target or "KUCUK", **kw)
                mid = s.scalar(select(Movement.id).where(Movement.op_id == kw["op_id"]).order_by(Movement.id))
                new_lots = stock.new_lots_of_op(s, kw["op_id"])
        except (stock.StockError, maintenance.MaintenanceError) as e:
            return self._say(str(e), "danger")
        what = {"area_out": f"{fmt(qty)} {it['unit']} {it['sku']} → {target}",
                "issue": f"{fmt(qty)} {it['unit']} {it['sku']} tüketildi · {machine}",
                "area_close": f"{fmt(qty)} {it['unit']} {it['sku']} → {stock.receiving_address(target or 'KUCUK')} (iade)"}[mode]

        def undo():
            try:
                with self.ctx.scope() as s:
                    stock.cancel_operation(s, mid, self.ctx.username, any_user=self.ctx.can("cancel_any"),
                                           note=stock.QUICK_UNDO)
            except stock.StockError as e:
                return self.ctx.fail(str(e), "Geri alınamadı")
            self.ctx.ok(f"Geri alındı: {what}")
            self.ctx.data_changed.emit()
        self.ctx.ok(what, "Kaydedildi", action=("Geri al", undo))
        self._say(f"✓ Kaydedildi: {what}", "success")
        self.label_panel.set_lots(new_lots, auto=True)
        self.item = None
        self._show()
        self._steps(3)
        self.ctx.data_changed.emit()
        self.scan.setFocus()
