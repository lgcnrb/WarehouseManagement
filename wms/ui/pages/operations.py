# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Warehouse operations: goods receipt, putaway, transfer, equipment area, return, issue, count.

Working with QR: a label is scanned into the scan box.
  STOCKCODE&MAKERCODE&LOT&QTY → product, lot and quantity are filled in; warns if the maker code differs from the record.
                           Scanning the same label repeatedly adds up the quantity (e.g. 3 boxes of 20 → 60).
                           In issue operations the location holding the lot is selected. Old STOCKCODE|LOT|QTY is read too.
  L|WAREHOUSE:LOCATION   → source / target location is filled in.
"""

from PyQt6.QtCore import QEvent, QObject, QStringListModel, Qt, pyqtSlot
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (QAbstractSpinBox, QCheckBox, QComboBox, QCompleter, QFormLayout, QFrame, QHBoxLayout,
                             QLabel, QLineEdit, QSizePolicy, QVBoxLayout, QWidget)


from ... import units
from ...i18n import t as tr
from ...services import catalog, maintenance, stock
from ...units import fmt
from .. import icons
from ..base import Page, make_table
from ... import log as applog
from ..label_panel import LabelPanel
from ..theme import T

_log = applog.get("işlemler")
from ..widgets import (Card, Segmented, button, clear_layout, divider, flow_host, label, qty_spin, set_qty_unit)

from .operations_defs import (AREA_OPS, AREA_SOURCE_WH, AUTO, GROUP_OF, GROUPS, INBOUND, MACHINE_OPS, OP_ALIAS, OPS, PICK_OPS, REASONS,
                              TRANSIT_SOURCE, USE_OPS, WHEN)
from .operations_side import _OpsSide
from .operations_summary import _OpsSummary
from .operations_scan import _OpsScan
from .operations_save import _OpsSave


class _Combo(QComboBox):
    """Drop-down list; also offers text() / setText() like a line edit (empty text = no selection)."""

    def __init__(self, editable: bool):
        super().__init__()
        self.setEditable(editable)

    def text(self) -> str:
        return self.currentText()

    def setText(self, t: str):
        if not t:
            self.setCurrentIndex(-1)
            if self.isEditable():
                self.setEditText("")
        elif self.isEditable():
            self.setEditText(t)
        else:                                     # pick-only: the list item with the same name (any letter case)
            self.setCurrentIndex(self.findText(t, Qt.MatchFlag.MatchFixedString))


class _AutoLabel(QLabel):
    """Wrapped label that automatically collapses when empty so it never leaves dead vertical gaps."""

    def __init__(self, *, muted: bool = False, error: bool = False):
        super().__init__("")
        self.setWordWrap(True)
        if muted:
            self.setProperty("muted", True)
        if error:
            self.setProperty("error", True)
        self.setVisible(False)

    def setText(self, text: str):             # noqa: N802 (Qt name)
        super().setText(text)
        self.setVisible(bool(text and text.strip()))


class _NoWheelFilter(QObject):
    """Prevents mouse-wheel scrolling on the operations page from accidentally flipping form dropdowns."""

    def eventFilter(self, obj, event):        # noqa: N802 (Qt name)
        if event.type() == QEvent.Type.Wheel:
            event.ignore()
            return True
        return super().eventFilter(obj, event)


OP_ICONS = {"receive": "inbox", "putaway": "pin", "transfer": "truck", "area_out": "upload",
            "area_close": "archive", "area_use": "activity", "issue": "activity", "return_use": "undo"}


class OperationsPage(_OpsSide, _OpsSummary, _OpsScan, _OpsSave, Page):
    title = "İşlemler"
    subtitle = "Etiketi okutun, doğru adım kendiliğinden açılır"
    finder_first = False

    def __init__(self, ctx):
        super().__init__(ctx)
        self.op = "receive"
        self.products, self.locs = [], []
        self._lots: dict[str, list[tuple[str, float]]] = {}     # location → [(lot, qty)] FIFO
        self._pending_batch: tuple[int, str] | None = None      # the lot of the scanned label (product, lot)
        self._scan: dict | None = None                          # counter for the same label scanned repeatedly
        self._next_batch = ""                                   # lot code to assign if left empty at goods receipt
        self._returnable: float | None = None                   # the most that can come back on a return from use

        from ...navigation import hosted_for, pages_for
        self.addr_on = "addr_transfer" in hosted_for(ctx.user)    # Address transfer: a tab here, not a menu page
        self.addr_page = None
        self.grp_seg = Segmented([(g, t) for g, t, _ in GROUPS] + ([("addr", "Adres transferi")] if self.addr_on else []),
                                 GROUPS[0][0])
        for b in self.grp_seg.buttons.values():
            b.setProperty("group", True)
        if type(self) is OperationsPage and "area_ops" in pages_for(ctx.user):
            self.grp_seg.buttons["area"].hide()          # shown as its own dedicated 'Alana ver' sidebar page
        self.grp_seg.changed.connect(self.set_group)
        host_ = flow_host(18)                        # group + operation buttons on one row (so the form starts at the top); the
        segs = host_.layout()                        # operation buttons go below the groups when the window is too narrow
        self.body.addWidget(host_)                   # attach to the page first: so buttons do not stay parentless and flash as separate windows
        segs.addWidget(self.grp_seg)
        self.op_segs: dict[str, Segmented] = {}
        for g, _, ops in GROUPS:
            seg = Segmented([(k, OPS[k][0]) for k in ops], ops[0])
            seg.changed.connect(self.set_op)
            segs.addWidget(seg)                      # place first, then show (otherwise a separate window opens briefly)
            seg.setVisible(g == GROUPS[0][0] and len(ops) > 1)
            self.op_segs[g] = seg

        # cards in a scroll area: on small screens / with a long alert banner fields are not squashed, the page scrolls
        from PyQt6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        host = QWidget()
        host.setObjectName("scrollBody")
        scroll.setWidget(host)
        self.body.addWidget(scroll, 1)
        self.scroll = scroll
        row = QHBoxLayout(host)
        row.setContentsMargins(0, 0, 8, 4)
        row.setSpacing(14)
        row.setAlignment(Qt.AlignmentFlag.AlignTop)      # cards only as tall as their content; they do not fill the screen needlessly

        self._no_wheel = _NoWheelFilter(self)
        card = Card()
        self.card = card
        op_head = QHBoxLayout()
        op_head.setSpacing(12)
        self._op_ic = QLabel()
        self._op_ic.setFixedSize(36, 36)
        self._op_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        op_head.addWidget(self._op_ic, 0, Qt.AlignmentFlag.AlignTop)
        op_tx = QVBoxLayout()
        op_tx.setSpacing(3)
        self.op_title = label("", h2=True)
        self.op_hint = label("", muted=True, wrap=True)
        self.op_hint.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        op_tx.addWidget(self.op_title)
        op_tx.addWidget(self.op_hint)
        op_head.addLayout(op_tx, 1)
        card.body.addLayout(op_head)
        # after saving: what was done + one-click undo
        self.done = QFrame()
        self.done.setObjectName("doneBox")
        dl = QHBoxLayout(self.done)
        dl.setContentsMargins(12, 8, 8, 8)
        self.done_text = label("", wrap=True)
        self.done_undo = button("Geri al", "undo", tip="Bu işlemi iptal et (ters kaydı yazılır)")
        self.done_undo.clicked.connect(self._undo_last)
        dl.addWidget(self.done_text, 1)
        dl.addWidget(self.done_undo)
        self.done.setVisible(False)
        self._last_mid: int | None = None
        card.body.addWidget(self.done)
        self.scan = QLineEdit()
        self.scan.setPlaceholderText("Parti barkodunu okutun (veya raf / ürün etiketi), sonra Enter")
        self.scan.setMinimumHeight(40)
        self.scan.setClearButtonEnabled(True)
        self._scan_act = self.scan.addAction(icons.icon("scan", T.c["faint"], 16), QLineEdit.ActionPosition.LeadingPosition)
        self.scan.returnPressed.connect(self.on_scan)
        card.body.addWidget(self.scan)
        self.document_button = button("Fatura / Paket listesi yükle…", "upload",
                                      tip="Excel, CSV, PDF veya fotoğraf yükleyip kalemleri doğrudan mal kabul yapın")
        self.document_button.clicked.connect(self._receive_document)
        self.document_review = {"pages": [], "rows": [], "unmatched": []}
        card.body.addWidget(self.document_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.scan_info = _AutoLabel(muted=True)
        card.body.addWidget(self.scan_info)
        self._recent_pids: list[int] = []
        self._recent_bar = flow_host(6)
        self._recent_bar.hide()
        card.body.addWidget(self._recent_bar)
        T.changed.connect(self._restyle_op_chrome)

        form = QFormLayout()
        self.form = form
        form.setVerticalSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        # Every list field is pick-only (no typing): products, locations and lots are defined elsewhere; the operator
        # types only the quantity. Keyboard: typing the first letters jumps to the item (stock code).
        self.f_product = QComboBox()
        self.f_product.setMaxVisibleItems(20)
        self.f_product.setPlaceholderText("Ürünü listeden seçin veya etiketini okutun")
        self.f_product.currentIndexChanged.connect(self.on_product)
        self.product_search = QCompleter(self.f_product.model(), self.scan)
        self.product_search.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.product_search.setFilterMode(Qt.MatchFlag.MatchContains)
        self.scan.setCompleter(self.product_search)
        self.product_search.activated[str].connect(self._pick_product_match)
        self.scan.textEdited.connect(self._search_edited)
        self.f_wh = QComboBox()
        self.f_wh.addItem("Ana depo", "ANA")
        self.f_wh.addItem("Küçük depo", "KUCUK")
        self.f_from = QComboBox()
        self.f_from.currentTextChanged.connect(self._fill_batches)
        self.f_to = QComboBox()
        self.f_batch = QComboBox()
        self.f_batch.currentTextChanged.connect(self._update_area_info)
        self.f_batch.currentIndexChanged.connect(self._lock_putaway_qty)    # for putaway the quantity = the whole lot
        self.f_batch.currentIndexChanged.connect(self._update_summary)
        self.f_qty = qty_spin("adet", 1)
        self.f_qty.setMinimumHeight(38)
        self.f_qty.setMinimumWidth(110)
        self.f_qty.setProperty("flowFill", True)
        self.f_qty.valueChanged.connect(self._update_area_info)
        self.f_qty.valueChanged.connect(self._update_pick)
        self.qty_row = flow_host(6)
        ql = self.qty_row.layout()
        ql.addWidget(self.f_qty)
        self._qty_step_btns = []
        for delta, txt in ((-1, "−1"), (1, "+1"), (5, "+5"), (10, "+10")):
            qb = button(txt)
            qb.setMinimumHeight(34)
            qb.setToolTip(tr("Miktarı {} değiştir").format(txt))
            qb.clicked.connect(lambda _=False, d=delta: self._bump_qty(d))
            ql.addWidget(qb)
            self._qty_step_btns.append(qb)
        self.b_qty_max = button("Tümü", tip="Seçili kaynak adresteki / partideki tüm miktarı doldur")
        self.b_qty_max.setMinimumHeight(34)
        self.b_qty_max.clicked.connect(self._fill_max_qty)
        self.b_qty_max.hide()
        ql.addWidget(self.b_qty_max)
        self._info_base: list[str] = []
        self.f_damaged = QCheckBox("Hasarlı (karantinaya al)")
        from PyQt6.QtCore import QDate
        from PyQt6.QtWidgets import QDateEdit
        self.f_expiry = QDateEdit()                     # manufacturer expiry (at goods receipt, optional)
        self.f_expiry.setCalendarPopup(True)
        self.f_expiry.setDisplayFormat("dd.MM.yyyy")
        self.f_expiry.setMinimumDate(QDate(1752, 9, 14))
        self.f_expiry.setSpecialValueText("— SKT yok")       # short: a narrow box must still show it
        self.f_expiry.setToolTip("Kutuda son kullanma tarihi yoksa boş bırakın")
        self.f_expiry.setDate(self.f_expiry.minimumDate())
        self.f_expiry.setMinimumHeight(36)
        self.f_expiry.dateChanged.connect(self._update_summary)
        self.f_expiry.setProperty("flowFill", True)
        self.expiry_row = flow_host(6)                  # the buttons go on below in a narrow window
        expiry_layout = self.expiry_row.layout()
        expiry_layout.addWidget(self.f_expiry)
        for months, lbl in ((6, "+6 ay"), (12, "+1 yıl"), (24, "+2 yıl")):
            eb = button(lbl, tip="Bugünden itibaren son kullanma tarihi ata")
            eb.clicked.connect(lambda _=False, m=months: self.f_expiry.setDate(QDate.currentDate().addMonths(m)))
            expiry_layout.addWidget(eb)
        choose_date = button("Tarih gir", "clock")
        clear_date = button("Temizle", "x")
        choose_date.clicked.connect(lambda: self.f_expiry.setDate(
            QDate.currentDate() if self._expiry() is None else self.f_expiry.date()))
        clear_date.clicked.connect(lambda: self.f_expiry.setDate(self.f_expiry.minimumDate()))
        expiry_layout.addWidget(choose_date)
        expiry_layout.addWidget(clear_date)
        # Consume: machine / line (from the list, searchable by typing) + what for (fixed list). Other operations have no such row.
        self.f_ref = _Combo(editable=False)
        self._machines = QStringListModel(self)
        self.f_ref.setModel(self._machines)
        self.f_ref.setMaxVisibleItems(20)
        self.f_ref.setPlaceholderText("Makine / hat seçin")
        self.f_ref.setText("")
        self.f_note = _Combo(editable=False)
        self.f_note.addItems(REASONS)
        self.f_note.setPlaceholderText("Ne için (isteğe bağlı)")
        self.f_note.setText("")
        self.f_ref.currentTextChanged.connect(self._update_summary)
        self.f_ref.currentTextChanged.connect(lambda *_: self._machine_changed())
        # receiver + work order: no longer asked (receiver = the user doing it); the row stays hidden
        self.f_receiver = QLineEdit()
        self.f_receiver.setPlaceholderText("Teslim alan (teknisyen adı)")
        self._receivers = QStringListModel(self)
        rc = QCompleter(self._receivers, self)
        rc.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        rc.setFilterMode(Qt.MatchFlag.MatchContains)
        self.f_receiver.setCompleter(rc)
        self.f_receiver.textChanged.connect(self._update_summary)
        self.f_wo = QLineEdit()
        self.f_wo.setPlaceholderText("İş emri no (isteğe bağlı)")
        who = QWidget()
        wl = QHBoxLayout(who)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setSpacing(8)
        wl.addWidget(self.f_receiver, 1)
        wl.addWidget(self.f_wo, 1)
        self.add_machine = button("", "plus", tip="Makine listesine ekle")
        self.add_machine.setFixedWidth(40)
        self.add_machine.clicked.connect(self._quick_add_machine)
        self.add_machine.setVisible(False)
        self._machine_set: set[str] = set()
        self._mparts: set[int] = set()
        self._alts: list[dict] = []
        self.rows = {}
        prod_box = QWidget()
        pb = QHBoxLayout(prod_box)
        pb.setContentsMargins(0, 0, 0, 0)
        pb.setSpacing(8)
        self.f_product.setMinimumWidth(180)      # its hint text must not make the form wider than the window
        pb.addWidget(self.f_product, 1)
        batch_box = QWidget()                    # lot + (for putaway, for unlotted receiving stock) "Assign lot code"
        bb = QHBoxLayout(batch_box)
        bb.setContentsMargins(0, 0, 0, 0)
        bb.setSpacing(8)
        bb.addWidget(self.f_batch, 1)
        self.b_lot = button("Parti kodu ver", "tag", tip="Giriş alanındaki partisiz stoğa parti kodu ver ve "
                                                          "etiketini bas; ardından adreslenebilir")
        self.b_lot.clicked.connect(self._assign_lot)
        self.b_lot.setVisible(False)
        bb.addWidget(self.b_lot)
        extra = QWidget()                        # reference + note on one row (keep the form short)
        ex = QHBoxLayout(extra)
        ex.setContentsMargins(0, 0, 0, 0)
        ex.setSpacing(8)
        ex.addWidget(self.f_ref, 1)
        ex.addWidget(self.add_machine)
        ex.addWidget(self.f_note, 1)
        for w in (self.f_product, self.f_wh, self.f_from, self.f_to, self.f_batch, self.f_ref, self.f_note,
                  self.f_receiver, self.f_wo):
            w.setMinimumHeight(36)               # dar ekranda bile ezilmesin
        # goods receipt: the product's shelf. Assigned → shown (fixed); none yet → a free shelf is suggested, the user
        # can pick another one or type a new code. It becomes the product's assigned shelf on save.
        self.f_shelf = QComboBox()
        self.f_shelf.setMinimumHeight(36)
        self.f_shelf.setPlaceholderText("Önce ürün seçin")
        self.f_shelf.currentTextChanged.connect(self._update_summary)
        for w in (self.f_product, self.f_wh, self.f_from, self.f_to, self.f_batch, self.f_shelf, self.f_expiry,
                  self.f_ref, self.f_note):
            w.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            w.installEventFilter(self._no_wheel)
        self.shelf_note = _AutoLabel(muted=True)
        shelf_box = QWidget()
        sb = QVBoxLayout(shelf_box)
        sb.setContentsMargins(0, 0, 0, 0)
        sb.setSpacing(4)
        sb.addWidget(self.f_shelf)
        sb.addWidget(self.shelf_note)
        for key, text, w in (("product", "Ürün", prod_box), ("wh", "Depo", self.f_wh), ("from", "Kaynak adres", self.f_from),
                             ("to", "Hedef adres", self.f_to), ("batch", "Parti", batch_box), ("qty", "Miktar", self.qty_row),
                             ("shelf", "Raf (tanımlı adres)", shelf_box),
                             ("expiry", "Son kullanma (SKT)", self.expiry_row),
                             ("damaged", "", self.f_damaged),
                             ("ref", "Referans / not", extra), ("who", "Teslim alan", who), ("note", "", QWidget())):
            lb = label(text, muted=True)
            form.addRow(lb, w)
            self.rows[key] = (lb, w)
        card.body.addLayout(form)
        self.info = _AutoLabel(muted=True)
        card.body.addWidget(self.info)
        self.area_info = label("", wrap=True)       # Usage & return calculation (also shown in the summary)
        self.area_info.setVisible(False)
        card.body.addWidget(divider())
        # Live summary: in plain words what will happen before saving; what is needed if information is missing / wrong
        self.summary = label("", wrap=True)
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        self.summary.setMinimumHeight(44)
        card.body.addWidget(self.summary)
        self.err = _AutoLabel(error=True)
        card.body.addWidget(self.err)
        self.go = button("İşlemi kaydet", "check", variant="primary")
        self.go.setMinimumHeight(42)
        self.go.clicked.connect(self.submit)
        card.body.addWidget(self.go)
        leftcol = QVBoxLayout()                  # the form should not spread out with gaps even if the right column is long
        leftcol.setSpacing(14)
        leftcol.addWidget(card)
        # transfer step: what the yellow "Küçük depo: … düşük" banner means, as a list (only when there is any)
        self.sg_card = Card("Küçük depoya transfer önerileri",
                            "Küçük depo hedefinin altındakiler · Çek'e basınca form dolar, raf kendiliğinden seçilir",
                            icon_name="truck")
        self.sg_list = QVBoxLayout()
        self.sg_list.setSpacing(8)
        self.sg_card.body.addLayout(self.sg_list)
        self.sg_card.hide()
        leftcol.addWidget(self.sg_card)
        if not self.finder_first:
            leftcol.addStretch(1)
            row.addLayout(leftcol, 5)

        # right column: info on the scanned / selected product + post-operation labelling (recent operations in Movements)
        side = QVBoxLayout()
        side.setSpacing(14)
        # Putaway / area closing: list of waiting products — a click selects the product and the receiving area
        self.wcard = Card("Adresleme bekleyenler", "Satıra tıklayın: ürün ve giriş alanı seçilir, sonra rafı seçin",
                          icon_name="inbox")
        self.wtable = make_table(["Stok kodu", "Ürün", "Nerede", "Parti", "Miktar", "Tanımlı raf"], stretch=1,
                                 min_height=240, keep=[0, 2, 3, 4])   # code / place / lot / quantity are not cut off
        self.wtable.cellClicked.connect(self._pick_waiting)
        from ..widgets import search_edit
        self.wsearch = search_edit("Ara: Stok kodu, ürün, parti, adres…")
        self.wsearch.textChanged.connect(self._filter_side)          # filters while typing (does not go to the database)
        self.wcard.body.addWidget(self.wsearch)
        self.b_all_lots = button("Partisizlerin hepsine kod ver", "tag",
                                 tip="Girişteki bütün partisiz kalemlere tek seferde parti kodu verir (her kalem tek "
                                     "parti) ve etiketlerini hazırlar")
        self.b_all_lots.clicked.connect(self._assign_all_lots)
        self.b_all_lots.setVisible(False)
        self.wcard.body.addWidget(self.b_all_lots)
        self.wcard.body.addWidget(self.wtable)
        self.stable = make_table(["Stok kodu", "Ürün", "Ana", "Küçük"], stretch=1, min_height=240, keep=[0],
                                 widths={2: 72, 3: 72})
        self.stable.cellClicked.connect(self._pick_stock)
        self.wcard.body.addWidget(self.stable)
        self.stable.setVisible(False)
        # transfer: shelf stock of one warehouse at a time (tabs) — a click picks product, source shelf and lot
        self.rtabs = Segmented([("ANA", "Ana depo"), ("KUCUK", "Küçük depo")], "ANA")
        self.rtabs.changed.connect(lambda *_: self._fill_waiting())
        self.wcard.body.insertWidget(0, self.rtabs)
        self.rtable = make_table(["Adres", "Stok kodu", "Ürün", "Parti", "Miktar"], stretch=2, min_height=240,
                                 keep=[0, 1, 3, 4])
        self.rtable.cellClicked.connect(self._pick_shelf)
        self.wcard.body.addWidget(self.rtable)
        self.rtable.setVisible(False)
        self.rtabs.setVisible(False)
        self.wcard.setVisible(False)
        self._waiting: list[dict] = []
        self.pcard = Card("Ürün bilgisi", icon_name="box")
        self._open_prod_btn = button("Ürün kartını aç", "info", variant="link")
        self._open_prod_btn.clicked.connect(self._open_selected_product)
        self._open_prod_btn.hide()
        self.pcard.actions.addWidget(self._open_prod_btn)
        self.pinfo = label("QR okutun veya ürün seçin; ürünün stok, parti ve kural bilgileri burada görünür.",
                           wrap=True)
        self.pinfo.setTextFormat(Qt.TextFormat.RichText)
        self.pinfo.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.pcard.body.addWidget(self.pinfo)
        self.label_panel = LabelPanel(ctx)
        if self.finder_first:
            side.addWidget(self.wcard, 1)
            leftcol.addWidget(self.pcard)
            leftcol.addWidget(self.label_panel)
            leftcol.addStretch(1)
            row.addLayout(side, 5)
            row.addLayout(leftcol, 5)
        else:
            side.addWidget(self.wcard, 1)
            side.addWidget(self.pcard)
            side.addWidget(self.label_panel)
            side.addStretch(1)
            row.addLayout(side, 4)
        self.recent_rows: list[dict] = []
        self._current_warnings: list[str] = []
        self._warning_confirmation = None
        self._rules: dict[str, tuple] = {}
        self._avg_recv = 0.0
        self._pick: list = []
        self._shelf_cache: dict = {}
        self.allowed = False
        self.f_wh.currentIndexChanged.connect(lambda _: self.fill_locations() if self.op == "receive" else None)
        self.f_from.currentTextChanged.connect(self._refresh_targets)    # the target list too when the source changes
        self.f_from.currentTextChanged.connect(self._set_return_wh)      # return warehouse when the area changes
        self.f_from.currentTextChanged.connect(self._machine_hint)       # consume: if from the area the machine is already set
        self.f_from.currentTextChanged.connect(self._update_pick)
        for sig in (self.f_to.currentTextChanged, self.f_batch.currentTextChanged, self.f_qty.valueChanged,
                    self.f_wh.currentIndexChanged, self.f_damaged.toggled, self.f_product.currentIndexChanged,
                    self.f_from.currentTextChanged):
            sig.connect(self._update_summary)
        for sig in (self.f_from.currentTextChanged, self.f_batch.currentTextChanged, self.f_product.currentIndexChanged):
            sig.connect(self._sync_qty_helpers)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self._shortcut_save)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self._shortcut_save)
        self.set_op("receive")

    # ---- veri ----
    def external_change(self):
        """Data changed elsewhere (web UI, another computer): the whole page when the form is empty; while something is
        being entered only the side list (packages waiting, area, shelf stock) — the form is not touched."""
        if self.f_product.currentIndex() < 0:
            return self._on_change()
        with self.ctx.scope() as s:
            waiting, wh_qty = [], {}
            for r in stock.stock_rows(s):
                if r["qty"] <= 0:
                    continue
                if r["kind"] in ("NORMAL", "GIRIS"):
                    w = wh_qty.setdefault(r["product_id"], {})
                    wh = r["location"].split(":")[0]
                    w[wh] = units.norm(w.get(wh, 0) + r["qty"])
                if r["kind"] == "ALAN":
                    waiting.append({"pid": r["product_id"], "loc": r["location"], "kind": r["kind"], "qty": r["qty"],
                                    "batch": None})
            waiting += [dict(g, kind="GIRIS") for g in stock.receiving_lots(s)]
        self._waiting, self._wh_qty = waiting, wh_qty
        n_area = len({w["pid"] for w in waiting if w["kind"] == "ALAN"})
        self._set_badges({"issue": n_area, "area_close": n_area,
                          "putaway": sum(1 for w in waiting if w["kind"] == "GIRIS")})
        self._fill_waiting()
        self._dirty = True                        # the rest when the form is saved / the page is shown again

    def refresh(self):
        super().refresh()
        self._shelf_cache = {}
        with self.ctx.scope() as s:
            self.products = catalog.list_products(s)
            self.locs = stock.list_locations(s)
            self._next_batch = stock.next_batch(s)
            names = maintenance.machine_names(s)            # machine only from the list (so reports are not split)
            self._machine_set = {n.casefold() for n in names}
            self._cat_fields = {c["id"]: c["fields"] for c in catalog.list_categories(s)}
            from ...config import WARNING_FACTOR
            from ...db import get_setting
            from ...services import reports
            self._sugg = reports.transfer_suggestions(s, float(get_setting(s, "warning_factor", str(WARNING_FACTOR))))
            self._returnable_all = stock.returnable_all(s)     # product → quantity that can come back from use
            self._where: dict[int, dict[str, float]] = {}      # product → {location type: quantity}
            self._wh_qty: dict[int, dict[str, float]] = {}     # product → {ANA / KUCUK: shelf + receiving quantity}
            self._waiting = []                                 # (product, location) rows waiting in receiving / the area
            for r in stock.stock_rows(s):
                if r["qty"] > 0:
                    d = self._where.setdefault(r["product_id"], {})
                    d[r["kind"]] = units.norm(d.get(r["kind"], 0) + r["qty"])
                    if r["kind"] in ("NORMAL", "GIRIS"):
                        w = self._wh_qty.setdefault(r["product_id"], {})
                        wh = r["location"].split(":")[0]
                        w[wh] = units.norm(w.get(wh, 0) + r["qty"])
                    if r["kind"] == "ALAN":
                        self._waiting.append({"pid": r["product_id"], "loc": r["location"], "kind": r["kind"],
                                              "qty": r["qty"], "batch": None})
            # receiving area: every package (lot) its own row; unlotted (old) stock on a separate row, not put away without a code
            self._waiting += [dict(g, kind="GIRIS") for g in stock.receiving_lots(s)]
            self._defs = stock.all_definitions(s)
        # the machine list is the drop-down's model: updated AFTER the session closes (the change signal recomputes the
        # summary and opens a new database session — no nested transaction). The selected machine is kept.
        cur = self.f_ref.text()
        self.f_ref.blockSignals(True)
        self._machines.setStringList(names)
        self.f_ref.setText(cur)
        self.f_ref.blockSignals(False)
        n_area = sum(1 for v in self._where.values() if v.get("ALAN"))
        self._set_badges({"issue": n_area, "area_close": n_area,
                          "putaway": sum(1 for w in self._waiting if w["kind"] == "GIRIS")})
        self._fill_products()
        self.fill_locations()
        self.on_product()
        self._fill_suggestions()

    # Product list per operation: only products with stock where the operation can be done
    # Move: only shelf stock (receiving stock goes to the shelf via Putaway; the two paths must not mix)
    PRODUCT_SCOPE = {"putaway": ("GIRIS",), "area_use": ("ALAN",), "area_close": ("ALAN",), "issue": ("ALAN", "NORMAL", "GIRIS"),
                     "transfer": ("NORMAL",), "area_out": ("NORMAL", "GIRIS"), "return_use": ("RETURNABLE",)}
    SCOPE_EMPTY = {"putaway": "Giriş alanında adreslenecek ürün yok", "area_close": "Alanda bekleyen ürün yok",
                   "area_use": "Alanda bekleyen ürün yok", "issue": "Depoda stoğu olan ürün yok", "transfer": "Rafta stoğu olan ürün yok",
                   "area_out": "Küçük depoda stoğu olan ürün yok (önce Taşı ile küçük depoya gönderin)",
                   "return_use": "Kullanıma çıkmış ve dönmemiş ürün yok"}


    def _machine_hint(self, *_):
        pass                                      # the machine is picked from the list for every consumption (no hint needed)

    def _expiry(self):
        """Manufacturer expiry entered at goods receipt (None if empty)."""
        d = self.f_expiry.date()
        return None if not self.f_expiry.isEnabled() or d == self.f_expiry.minimumDate() else d.toPyDate()

    def _from_area(self) -> bool:
        frm = self._from_addr()
        return any(l["full"] == frm and l["kind"] == "ALAN" for l in self.locs) if frm else False

    def _need_machine(self) -> bool:
        """Is the machine mandatory? Only in Consume (from shelf or area): the usage report takes the machine from here."""
        return self.op in MACHINE_OPS

    def _fill_products(self):
        if not hasattr(self, "_where"):
            return
        self._fill_waiting()
        kinds = self.PRODUCT_SCOPE.get(self.op)
        cur = self.f_product.currentData()
        self.f_product.blockSignals(True)
        self.f_product.clear()
        fits = self._mparts if self.op in MACHINE_OPS else set()
        ordered = sorted(self.products, key=lambda p: p["id"] not in fits) if fits else self.products
        for p in ordered:
            text = ("★ " if p["id"] in fits else "") + \
                catalog.product_line(p)
            if kinds:
                q = (self._returnable_all.get(p["id"], 0) if kinds == ("RETURNABLE",) else
                     self._wh_qty.get(p["id"], {}).get(AREA_SOURCE_WH, 0) if self.op == "area_out" else
                     units.norm(sum(self._where.get(p["id"], {}).get(k, 0) for k in kinds)))
                if q <= 0:
                    continue
                where = {"putaway": "girişte", "area_close": "alanda", "area_use": "alanda", "transfer": "rafta",
                         "return_use": "dönebilir", "area_out": "küçük depoda"}.get(self.op, "depoda")
                if self.op == "issue" and self._where.get(p["id"], {}).get("ALAN"):
                    area = self._where[p["id"]]["ALAN"]
                    text += f"   · alanda {fmt(area)} · depoda {fmt(units.norm(q - area))} {p['unit']}"
                else:
                    text += f"   · {where} {fmt(q)} {p['unit']}"
            self.f_product.addItem(text, p["id"])
        idx = self.f_product.findData(cur) if cur else -1
        self.f_product.setCurrentIndex(idx)
        self.f_product.blockSignals(False)
        self.f_product.setPlaceholderText(
            self.SCOPE_EMPTY.get(self.op, "") if kinds and not self.f_product.count()
            else "Ürünü listeden seçin veya etiketini okutun")

    # ---- machine ----
    def _machine_ok(self) -> bool:
        return " ".join(self.f_ref.text().split()).casefold() in self._machine_set

    def _machine_changed(self):
        """Machine selected: normalise to the spelling in the list, move the fitting parts to the top of the list (★)."""
        if self.op not in MACHINE_OPS:
            return
        name = " ".join(self.f_ref.text().split())
        exact = next((n for n in self._machines.stringList() if n.casefold() == name.casefold()), None)
        if exact and exact != self.f_ref.text():
            self.f_ref.setText(exact)
        if exact:
            self.f_ref.setCurrentIndex(self.f_ref.findText(exact))
        with self.ctx.scope() as s:
            parts = maintenance.parts_of(s, name) if exact else set()
        self.add_machine.setVisible(bool(name) and not exact and self.ctx.can("catalog"))
        if parts != self._mparts:
            self._mparts = parts
            self._fill_products()
        self._update_summary()

    def _quick_add_machine(self):
        """Add a machine that is not in the list right away (authorised user)."""
        from PyQt6.QtWidgets import QMessageBox
        name = " ".join(self.f_ref.text().split())
        if not name or QMessageBox.question(self, "Makine ekle", f"'{name}' makine / hat listesine eklensin mi?\n"
                                            "(Yazımı kontrol edin: raporlar bu adla toplanır.)") \
                != QMessageBox.StandardButton.Yes:
            return
        try:
            with self.ctx.scope() as s:
                maintenance.save_machine(s, None, name, user=self.ctx.username)
        except maintenance.MaintenanceError as e:
            return self.ctx.fail(str(e))
        self._machines.setStringList(sorted(self._machines.stringList() + [name], key=str.casefold))
        self._machine_set.add(name.casefold())
        self.f_ref.setText(name)
        self.ctx.ok(f"'{name}' makine listesine eklendi")
        self._machine_changed()

    def _not_in_scope(self, sku: str) -> str:
        return {"putaway": f"{sku} giriş alanında yok — adreslenecek stok yok (zaten rafta olabilir)",
                "area_close": f"{sku} ekipman alanında yok", "area_use": f"{sku} ekipman alanında yok",
                "transfer": f"{sku} rafta yok (girişteyse Adresleme ile rafa koyun)",
                "area_out": f"{sku} küçük depoda yok (alana yalnızca küçük depodan verilir; önce Taşı ile gönderin)",
                "return_use": f"{sku} kullanıma çıkmamış veya hepsi dönmüş — geri dönecek miktar yok",
                }.get(self.op, f"{sku} için depoda stok yok")

    def _set_badges(self, counts: dict[str, int]):
        """Number of items on the buttons of operations with pending work: Putaway (receiving area), deliveries (in transit),
        area. Since units may differ (pcs, kg…), product kinds are counted, not quantities."""
        titles = {g: t for g, t, _ in GROUPS}
        for op, n in counts.items():
            g = GROUP_OF[op]
            seg = self.op_segs[g]
            seg.set_text(op, f"{OPS[op][0]}  · {n}" if n else OPS[op][0])
            seg.buttons[op].setToolTip(f"Bekleyen {n} ürün çeşidi" if n else "")
            if len(seg.buttons) == 1:                    # single-operation group (e.g. 2 · Adresleme): count on the group button
                self.grp_seg.set_text(g, f"{titles[g]}  · {n}" if n else titles[g])
                self.grp_seg.buttons[g].setToolTip(f"Bekleyen {n} ürün çeşidi" if n else "")

    def open_with(self, op=None, product_id=None, qty=None, machine=None, **kw):
        if op == "addr" and self.addr_on:                # Address transfer tab
            self.grp_seg.set_current("addr")
            return
        op = OP_ALIAS.get(op, op)
        if op in OPS:
            self._select_op(op)
        self.refresh()
        if machine and self.op in MACHINE_OPS:            # from the Machines page: machine filled in, fitting parts on top
            self.f_ref.setText(machine)
            self._machine_changed()
        if product_id:
            idx = self.f_product.findData(product_id)
            if idx >= 0:
                self.f_product.setCurrentIndex(idx)
            else:                             # not in this operation's list: no other product stays selected
                p = next((x for x in self.products if x["id"] == product_id), None)
                self.ctx.warn(self._not_in_scope(p["sku"] if p else "Ürün"))
        if qty:
            self.f_qty.setValue(float(qty))

    def _select_op(self, op):
        g = GROUP_OF[op]
        self.grp_seg.set_current(g, emit=False)
        self._show_ops(g)
        self.op_segs[g].set_current(op, emit=False)
        self.set_op(op)

    def _show_ops(self, g):
        """The group's operation buttons; a single-operation group shows no second row (clean). The Address transfer
        tab shows that page instead of the operation form."""
        for k, seg in self.op_segs.items():
            seg.setVisible(k == g and len(seg.buttons) > 1)
        addr = g == "addr"
        if addr and self.addr_page is None:              # built when first opened
            from .address_ops import AddressTransferPage
            self.addr_page = AddressTransferPage(self.ctx)
            self.addr_page.embed()
            self.body.addWidget(self.addr_page, 1)
        if self.addr_page is not None:
            self.addr_page.setVisible(addr)
        self.scroll.setVisible(not addr)

    def set_group(self, g):
        self._show_ops(g)
        if g != "addr":
            self.set_op(self.op_segs[g].current)

    def _fill_suggestions(self):
        """Keep the transfer suggestions below the transfer form, including the empty state."""
        from ..widgets import Badge, clear_layout
        self.sg_card.setVisible(self.op == "transfer")
        if self.op != "transfer":
            return
        sugg = getattr(self, "_sugg", [])
        clear_layout(self.sg_list)
        self.sg_card.title.setText(f"Küçük depoya transfer önerileri · {len(sugg)}")
        if not sugg:
            self.sg_list.addWidget(label("Küçük depo stok kurallarına göre şu anda transfer önerisi yok.",
                                         muted=True, wrap=True))
        for sg in sugg[:8]:
            r = QHBoxLayout()
            col = QVBoxLayout()
            col.setSpacing(0)
            nm = label(f"{sg['name']}")
            nm.setStyleSheet("font-weight:600;")
            col.addWidget(nm)
            col.addWidget(label(f"Küçük depoda {fmt(sg['current'])} / hedef {fmt(sg['max'])} · Ana depoda "
                                f"{fmt(sg['main_qty'])} {sg['unit']}", muted=True, wrap=True))
            r.addLayout(col, 1)
            if sg["status"] == "KRİTİK":
                r.addWidget(Badge("Kritik", "danger"))
            if sg["qty"] > 0 and self.allowed:
                b = button(f"{fmt(sg['qty'])} {sg['unit']} çek", "truck")
                b.clicked.connect(lambda _=False, g=sg: self._pull(g))
                r.addWidget(b)
            elif sg["qty"] <= 0:
                r.addWidget(Badge("Ana depo rafında yok", "danger"))
            self.sg_list.addLayout(r)
        if len(sugg) > 8:
            self.sg_list.addWidget(label(f"+{len(sugg) - 8} ürün daha · Raporlar → Eksik / sipariş listesi", muted=True))

    def _pull(self, sg: dict):
        """Fill the transfer form: product, a main-store shelf as the source, the suggested quantity."""
        self.open_with(op="transfer", product_id=sg["product_id"], qty=sg["qty"])
        i = next((i for i in range(self.f_from.count()) if str(self.f_from.itemData(i) or "").startswith("ANA:")), -1)
        if i < 0:
            self.ctx.fail("Ürünün ana depo raflarında aktarılabilir stoğu yok. Girişteki ürünü önce rafa koyun.")
            return
        self.f_from.setCurrentIndex(i)
        qty_on_shelf = sum(qty for _, qty in self._lots.get(self.f_from.currentData(), []))
        self.f_qty.setValue(min(float(sg["qty"]), qty_on_shelf))

    @pyqtSlot()
    def _restyle_op_chrome(self):
        fg, bg = T.tone("primary")
        self._op_ic.setStyleSheet(f"background:{bg}; border-radius:9px;")
        self._op_ic.setPixmap(icons.pixmap(OP_ICONS.get(getattr(self, "op", "receive"), "inbox"), fg, 18))
        self._scan_act.setIcon(icons.icon("scan", T.c["faint"], 16))

    def _open_selected_product(self):
        pid = self.f_product.currentData()
        if pid:
            from ..product_info import ProductInfoDialog
            ProductInfoDialog(self.ctx, pid, self).exec()

    def _shortcut_save(self):
        if self.isVisible() and self.go.isEnabled():
            self.save()

    def _available_qty(self) -> float:
        if self.op in INBOUND or self.op == "putaway":
            return 0.0
        loc = self._from_addr()
        if not loc:
            return 0.0
        lots = (getattr(self, "_lots", {}) or {}).get(loc, [])
        batch = self._batch_value()
        if batch:
            return units.norm(sum(q for b, q in lots if b == batch))
        return units.norm(sum(q for _, q in lots))

    def _bump_qty(self, delta: float):
        if self.f_qty.isReadOnly():
            return
        low = self.f_qty.minimum()
        cur = self.f_qty.value()
        new_val = max(low, units.norm(cur + delta))
        avail = self._available_qty()
        if avail > 0 and delta > 0 and new_val > avail:
            new_val = avail
        self.f_qty.setValue(new_val)

    def _fill_max_qty(self):
        avail = self._available_qty()
        if avail > 0:
            self.f_qty.setValue(avail)

    def _sync_qty_helpers(self, *_):
        locked = self.op == "putaway"
        for qb in self._qty_step_btns:
            qb.setVisible(not locked)
        avail = self._available_qty()
        show_max = (not locked) and (self.op not in INBOUND) and avail > 0
        self.b_qty_max.setVisible(show_max)
        if show_max:
            self.b_qty_max.setText(f"{tr('Tümü')} ({fmt(avail)})")

    def _remember_product(self, pid: int | None):
        if not pid:
            return
        self._recent_pids = [pid, *[x for x in self._recent_pids if x != pid]][:5]
        self._render_recent_chips()

    def _render_recent_chips(self):
        clear_layout(self._recent_bar.layout())
        shown = 0
        for pid in self._recent_pids:
            p = next((x for x in self.products if x["id"] == pid), None)
            if p is None:
                continue
            if shown == 0:
                self._recent_bar.layout().addWidget(label("Son ürünler:", muted=True))
            chip = button(p["sku"], variant="ghost", tip=f"{p['sku']} — {p['name']}")
            chip.setProperty("seg", True)
            chip.clicked.connect(lambda _=False, i=pid: self._select_recent_product(i))
            self._recent_bar.layout().addWidget(chip)
            shown += 1
        self._recent_bar.setVisible(shown > 0)

    def _select_recent_product(self, pid: int):
        idx = self.f_product.findData(pid)
        if idx >= 0:
            self.f_product.setCurrentIndex(idx)
            self.f_qty.setFocus()
            self.f_qty.selectAll()

    def set_op(self, op):
        self.op = op
        lab, hint, frm, to, wh, qlabel = OPS[op]
        self.op_title.setText(lab)
        self.op_hint.setText(WHEN[op])
        self.op_hint.setToolTip(hint)
        self._restyle_op_chrome()
        self.allowed = self.ctx.can("operate")
        self.go.setToolTip("" if self.allowed else "Bu işlem için yetkiniz yok")
        rcv = op == "receive"                  # goods receipt: product + qty in the package (+ manufacturer expiry); the lot code is assigned on save
        self.document_button.setVisible(rcv and self.allowed)
        show = {"product": True, "wh": wh and not rcv, "from": frm is not None, "to": to is not None,
                "batch": op not in INBOUND, "qty": op != "putaway",     # for putaway the quantity = the whole lot
                "shelf": rcv, "expiry": rcv, "damaged": False,
                "ref": op in MACHINE_OPS, "note": False, "who": False}     # no delivery note / work order / receiver
        prev_use = getattr(self, "_prev_use", None)
        if prev_use is not None and prev_use != (op in USE_OPS):   # the machine name must not leak into another operation's reference
            self.f_ref.setText("")
            self.f_note.setText("")
        self._prev_use = op in USE_OPS
        self.label_panel.setVisible(True)         # at receipt the package's lot label, then the sub-lots
        self.label_panel.set_lots([])
        self.scan.setPlaceholderText(
            "Ürün adı veya stok kodu yazın, ya da barkod okutun" if rcv else
            "PARTİ etiketini okutun, sonra Enter" if op == "putaway" else
            "Parti barkodunu okutun (veya raf / ürün etiketi), sonra Enter")
        self.f_qty.setReadOnly(op == "putaway")   # for putaway the quantity = the whole lot (a package is not split)
        self.f_qty.setEnabled(True)
        self.f_qty.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons if op == "putaway"
                                    else QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        self._sync_qty_helpers()
        for k, (lb, w) in self.rows.items():
            lb.setVisible(show[k])
            w.setVisible(show[k])
        texts = {"product": "Ürün", "qty": qlabel, "batch": "Parti",
                 "from": {"area_close": "Ekipman alanı", "area_use": "Ekipman alanı",
                          "putaway": "Giriş alanı"}.get(op, "Nereden"),
                 "to": {"area_out": "Hangi alana", "putaway": "Hangi rafa"}.get(op, "Nereye"),
                 "wh": {"area_close": "Hangi depoya iade", "receive": "Hangi depoya"}.get(op, "Depo")}
        n = 0
        texts["expiry"] = "Son kullanma (SKT)"
        texts["shelf"] = "Raf (tanımlı adres)"
        order = ("product", "wh", "from", "to", "batch", "qty", "shelf", "expiry")
        if op == "putaway":                       # for putaway the first step is the lot (the package's label); product / receiving come from it
            texts["batch"] = "Parti"
            order = ("batch", "product", "wh", "from", "to", "qty", "shelf", "expiry")
        self._place_batch_row(first=op == "putaway")
        for k in order:                                                          # number the visible steps in order
            if show[k]:
                n += 1
                self.rows[k][0].setText(f"{n} · {texts[k]}")
        self.rows["ref"][0].setText(f"{n + 1} · Makine · ne için")
        self.add_machine.setVisible(False)
        if op == "receive":
            self.f_wh.setCurrentIndex(0)
            self.f_expiry.setDate(self.f_expiry.minimumDate())
        elif op == "area_close":
            self.f_wh.setCurrentIndex(self.f_wh.findData("KUCUK"))
        self.err.setText("")
        self.done.setVisible(False)
        self._scan = None
        self.scan_info.setText("")
        self._fill_products()                 # product list per operation (e.g. for putaway only those in receiving)
        self.fill_locations()
        self.on_product()
        self._fill_suggestions()

    def _place_batch_row(self, first: bool):
        """Moves the lot row to the top of the form (putaway) or to its usual place (after the target location)."""
        lb, w = self.rows["batch"]
        row = self.form.getWidgetPosition(w)[0]
        if row < 0 or (row == 0) == first:
            return
        self.form.takeRow(row)
        want = 0 if first else self.form.getWidgetPosition(self.rows["to"][1])[0] + 1
        self.form.insertRow(want, lb, w)


    def fill_locations(self):
        op = self.op
        to_kind = OPS[op][3]
        self.f_to.clear()
        wh = self.f_wh.currentData()
        # On a move the source location cannot be the target: the stock is already there (a lot stays in one location, no second putaway)
        src = self._from_addr() if to_kind in ("move", "shelf") else ""
        for l in self.locs:
            if l["kind"] in ("TRANSIT", "KARANTINA"):
                continue
            if src and l["full"] == src:
                continue
            if to_kind in ("move", "shelf", "any") and not self._shelf_ok(l):
                continue                                  # not an assigned location of the product: never shown
            if to_kind == "shelf" and (l["kind"] != "NORMAL" or (src and l["wh"] != src.split(":")[0])):
                continue                                  # putaway: shelves in the source's warehouse
            if to_kind == "move" and l["kind"] != "NORMAL":
                continue                                  # move: shelves only (the receiving area is not a target)
            if (to_kind == "area") != (l["kind"] == "ALAN"):
                continue
            if to_kind == "recv" and l["wh"] != wh:          # goods receipt: shelves of the selected warehouse + receiving area
                continue
            self.f_to.addItem(l["full"])
        has_shelf = any(l["kind"] == "NORMAL" and (to_kind != "recv" or l["wh"] == wh) for l in self.locs)
        if to_kind == "area" and self.f_to.count():
            idx = self.f_to.findText(stock.DEFAULT_AREA)
            self.f_to.setCurrentIndex(max(0, idx))
        elif to_kind == "recv" and not has_shelf:      # no shelves in the warehouse yet: into the receiving area
            self.f_to.setCurrentIndex(max(0, self.f_to.findText(f"{wh}:GIRIS")))
        elif self.op == "transfer" and self.f_to.count() and (best := self._best_target(src)):
            self.f_to.setCurrentIndex(max(0, self.f_to.findText(best)))   # defined shelf / suggested free shelf
        elif to_kind in ("shelf", "move") and self.f_to.count() == 1:
            self.f_to.setCurrentIndex(0)        # a single possible shelf (putaway / move) → selected automatically
        else:
            self.f_to.setCurrentIndex(-1)
        self.f_to.setPlaceholderText("Listeden seçin" if self.f_to.count() else
                                     "Uygun adres yok — Ürünler → ürün kartı → Tanımlı adresler")

    def _best_target(self, src: str) -> str:
        """Transfer: the other warehouse of the flow (main → line-side, line-side → main): its assigned shelf, or the
        suggested free shelf when the product has none there yet."""
        if not src:
            return ""
        wh = "KUCUK" if src.startswith("ANA:") else "ANA"
        defs = getattr(self, "_targets", {}).get(wh)
        best = defs[0] if defs else getattr(self, "_suggest", {}).get(wh) or ""
        return best if self.f_to.findText(best) >= 0 else ""

    def _shelf_ok(self, l: dict) -> bool:
        """May the product go on this shelf: only its assigned shelves. A product without one (old stock received
        before shelves were defined at goods receipt) can only be placed by an engineer / admin — no free choice at
        putaway for operators."""
        if l["kind"] != "NORMAL":
            return True
        defs = getattr(self, "_targets", {}).get(l["wh"])
        if defs is None:
            if self.op == "transfer":
                return l["full"] in getattr(self, "_free", {}).get(l["wh"], ())
            return self.op != "putaway" or self.ctx.can("catalog")
        return l["full"] in defs

    def _no_shelf_defined(self) -> bool:
        """Putaway: the product has no assigned shelf in the source warehouse."""
        wh = (self._from_addr() or "ANA:").split(":")[0]
        return bool(self.f_product.currentData()) and getattr(self, "_targets", {}).get(wh, []) is None

    def _refresh_targets(self, *_):
        """On a move the target list is refreshed for the source: the source location is not in the list. A selected / typed
        target is kept if still valid; cleared if it equals the source."""
        if OPS[self.op][3] not in ("move", "shelf", "any"):
            return
        cur = self.f_to.currentText().strip().upper()
        self.f_to.blockSignals(True)
        self.fill_locations()
        if cur and cur != self._from_addr():
            idx = self.f_to.findText(cur)
            if idx >= 0:
                self.f_to.setCurrentIndex(idx)
        self.f_to.blockSignals(False)
        self._update_summary()

    def on_product(self, *_):
        """Fill the source locations (with stock), lots and info line for the product."""
        pid = self.f_product.currentData()
        self.f_from.blockSignals(True)
        self.f_from.clear()
        self.f_from.blockSignals(False)
        self.info.setText("")
        self._info_base = []
        self._lots = {}
        self._targets, self._free, self._suggest = {}, {}, {}
        self._alts, self._pmachines, self._photo = [], [], None
        self._recent_recv = []
        self.expiry_row.setEnabled(False)
        if pid != getattr(self, "_expiry_product_id", None):
            self._expiry_product_id = pid
            self.f_expiry.setDate(self.f_expiry.minimumDate())
        self._apply_qty_rules()
        self._open_prod_btn.setVisible(bool(pid))
        if not pid:
            self.pinfo.setText(
                "QR okutun veya ürün seçin; ürünün stok, parti ve kural bilgileri burada görünür."
                )
            self._fill_batches()
            return
        op = self.op
        with self.ctx.scope() as s:
            rows = [r for r in stock.stock_rows(s, pid) if r["kind"] not in ("TRANSIT", "KARANTINA")]
            if op == "issue":                                   # consume: area items first
                rows.sort(key=lambda r: r["kind"] != "ALAN")
            self._lots = stock.lots_by_location(s, pid)
            self._returnable = stock.returnable(s, pid) if op == "return_use" else None
            self._targets = {wh: stock.allowed_targets(s, pid, wh) for wh in ("ANA", "KUCUK")}
            # a warehouse where the product has no shelf yet: only free shelves, the suggested one first (the first
            # transfer then makes it the product's assigned shelf) — no shelf of another product, no free choice
            self._free = {wh: set(stock.free_shelves(s, wh)) for wh, d in self._targets.items() if d is None}
            self._suggest = {wh: stock.suggest_address(s, pid, wh) for wh in self._free}
            from ...models import Product as _P
            self._alts = maintenance.alternatives(s, pid)
            self._pmachines = maintenance.machines_of(s, pid)
            product = s.get(_P, pid)
            self._photo = maintenance.photo_path(product)
            if op == "receive":
                tracks_expiry = product.has_expiry is not False
                if not tracks_expiry:
                    self.f_expiry.setDate(self.f_expiry.minimumDate())
                self.f_expiry.setSpecialValueText("— SKT yok" if tracks_expiry else "SKT'siz")
                self.expiry_row.setEnabled(tracks_expiry)
            if op == "transfer":
                order = {address: index for index, address in enumerate(self._lots)}
                rows.sort(key=lambda r: order.get(r["location"], len(order)))
            self._rules = {wh: r for (p_, wh), r in stock.get_rules(s).items() if p_ == pid}
            self._avg_recv = stock.avg_receipt(s, pid)
            self._recent_recv = stock.recent_receipts(s, pid) if op == "receive" else []
            if op == "receive":
                wh0 = self.f_wh.currentData() or "ANA"
                self._shelf_free = stock.free_shelves(s, wh0)
                self._shelf_suggest = stock.suggest_address(s, pid, wh0)
            tot = stock.product_totals(s).get(pid, {})
            last = stock.last_move(s, pid)
        self._fill_info(pid, tot, last)
        self._fill_shelf()
        self.f_from.blockSignals(True)
        for r in rows:
            if op != "issue" and (op in AREA_OPS) != (r["kind"] == "ALAN"):
                continue
            if op == "putaway" and r["kind"] != "GIRIS":       # putaway only from the receiving area
                continue
            if op == "transfer" and r["kind"] != "NORMAL":     # move only from a shelf (receiving → shelf = Putaway)
                continue
            if op == "area_out" and not r["location"].startswith(AREA_SOURCE_WH + ":"):
                continue                                       # flow: main → line-side → area (only from the line-side store)
            n = len(self._lots.get(r["location"], []))
            self.f_from.addItem(f"{r['location']}   ({fmt(r['qty'])} {r['unit']}"
                                + (f" · {n} parti)" if n > 1 else ")"), r["location"])
        self.f_from.blockSignals(False)
        self._info_base = []          # the stock distribution is on the product card on the right; here only the picking suggestion
        self._fill_batches()
        self._refresh_targets()
        self._set_return_wh()
        self._update_pick()
        self._machine_hint()

    def _fill_shelf(self):
        """Goods receipt: the product's assigned shelf, or a suggested free shelf (editable) when it has none yet."""
        self.f_shelf.blockSignals(True)
        self.f_shelf.clear()
        wh = self.f_wh.currentData() or "ANA"
        for widget in self.rows["shelf"]:
            widget.setVisible(self.op == "receive" and wh == "ANA")
        defined = (getattr(self, "_targets", {}) or {}).get(wh)
        if defined:
            self.f_shelf.addItems(defined)
            self.f_shelf.setCurrentIndex(0)
            self.f_shelf.setEnabled(False)
            self.shelf_note.setText("Ürünün tanımlı rafı. Değiştirmek için: Ürünler → ürün kartı → Tanımlı adresler.")
        elif self.f_product.currentData():
            free = getattr(self, "_shelf_free", [])
            self.f_shelf.setEnabled(True)
            self.f_shelf.addItems(free)
            sug = getattr(self, "_shelf_suggest", None)
            self.f_shelf.setCurrentIndex(self.f_shelf.findText(sug) if sug else -1)
            self.f_shelf.setPlaceholderText("Boş raf yok — Adresler sayfasında raf oluşturun")
            self.shelf_note.setText("Bu ürünün rafı yok: önerilen boş raf seçildi; listeden başka bir boş raf "
                                    "seçebilirsiniz. Kaydedince ürünün tanımlı rafı olur." if free else
                                    "Bu ürünün rafı yok ve boş raf kalmadı: önce Adresler sayfasında raf oluşturun.")
        else:
            self.f_shelf.setEnabled(False)
            self.shelf_note.setText("")
        self.f_shelf.blockSignals(False)

    def _set_return_wh(self, *_):
        """Take back from area: the leftover returns to the warehouse the product was issued from (default; the user can
        change it)."""
        if self.op != "area_close":
            return
        pid, area = self.f_product.currentData(), self._from_addr()
        if not pid or not area:
            return
        with self.ctx.scope() as s:
            wh = stock.area_origin(s, pid, area)
        if wh and self.f_wh.findData(wh) >= 0:
            self.f_wh.setCurrentIndex(self.f_wh.findData(wh))

    def new_product(self, code: str = ""):
        """Define a product not in the system (no QR / label yet); it comes back selected after saving."""
        from ..dialogs import ProductDialog
        dlg = ProductDialog(self.ctx, None, self, prefill={"code": code, "barcode": code} if code else None)
        if not dlg.exec() or not getattr(dlg, "saved_id", None):
            return
        self.ctx.ok("Yeni ürün tanımlandı; şimdi miktar ve rafı girip kaydedin, ardından etiketini basın")
        self.ctx.data_changed.emit()
        self.refresh()
        self.f_product.setCurrentIndex(self.f_product.findData(dlg.saved_id))
        self.f_qty.setFocus()

    def _new_address(self, to: str) -> str | None:
        """Target location not in the list: 'new' if the format is valid, otherwise None. (WAREHOUSE:SHELF, e.g. ANA:A1-1)"""
        if not to or any(l["full"] == to for l in self.locs):
            return None
        wh, _, code = to.partition(":")
        if wh != "ANA" or not code or not all(c.isalnum() or c in "-_" for c in code):
            return "invalid"
        if self.op == "putaway" and wh != self._from_addr().split(":")[0]:
            return "invalid"                       # putaway to a shelf in the source's warehouse
        return "new"


    # ---- lot ----
    def _batch_source(self) -> str | None:
        """Source location whose lots are listed (None for receipts)."""
        if self.op in INBOUND:
            return None
        return TRANSIT_SOURCE.get(self.op) or self._from_addr()

    def _fill_batches(self, *_):
        """Lot list: free text on receipts (the lot on the label), on issues the lots at the source (oldest first)."""
        pid = self.f_product.currentData()
        pending = self._pending_batch[1] if self._pending_batch and self._pending_batch[0] == pid else None
        self.f_batch.blockSignals(True)
        self.f_batch.clear()
        inbound = self.op in INBOUND
        self.f_batch.setEnabled(not inbound)         # on receipt the system assigns the code; it cannot be changed
        self.b_lot.setVisible(False)
        if inbound:
            self.f_batch.addItem(f"Sistem verir: {self._next_batch}", None)
            self.f_batch.setCurrentIndex(0)
        elif self.op == "putaway":
            # putaway: NO automatic selection — the package's lot label is scanned or picked from the list
            src = self._batch_source()
            lots = self._lots.get(src, []) if src else []
            unit = self._unit()
            self.f_batch.addItem("— okutun veya seçin —", None)
            for b, q in lots:
                if b:
                    self.f_batch.addItem(f"{b}   ({fmt(q)} {unit})", b)
            idx = self.f_batch.findData(pending) if pending else 0
            self.f_batch.setCurrentIndex(max(0, idx))
            loose = units.norm(sum(q for b, q in lots if not b))
            self.b_lot.setVisible(bool(loose) and self.ctx.can("operate"))
            self.b_lot.setText(f"Parti kodu ver ({fmt(loose)} {unit} partisiz)" if loose else "Parti kodu ver")
            self._lock_putaway_qty()
        else:
            src = self._batch_source()
            lots = self._lots.get(src, []) if src else []
            auto = "Otomatik — en eski parti önce"
            self.f_batch.addItem(auto, AUTO)
            unit = self._unit()
            for b, q in lots:
                self.f_batch.addItem(f"{stock.batch_label(b)}   ({fmt(q)} {unit})", b)
            idx = self.f_batch.findData(pending) if pending is not None else 0
            if idx < 0:      # the scanned lot is not in this location: do not silently switch to another lot, the summary says why
                self.f_batch.addItem(f"{pending}   (bu adreste yok)", pending)
                idx = self.f_batch.count() - 1
            self.f_batch.setCurrentIndex(idx)
        if self.op == "transfer" and self._batch_source() == stock.SMALL_STOCK:
            loose = units.norm(sum(q for b, q in self._lots.get(stock.SMALL_STOCK, []) if not b))
            self.b_lot.setVisible(bool(loose) and self.ctx.can("operate"))
            if loose:
                self.b_lot.setText(f"Parti kodu ver ({fmt(loose)} {self._unit()} partisiz)")
        self.f_batch.blockSignals(False)
        self._update_area_info()
        self._update_summary()
        # Note: the quantity box is not clipped to the source — a number changing by itself leads to wrong records nobody
        # notices. If too much is entered the summary turns red, the reason is shown and Save is disabled; the service rejects too.

    def _qty(self) -> float:
        """Operation quantity: for putaway the whole selected lot (box hidden), otherwise the entered quantity."""
        if self.op == "putaway":
            b = self._batch_value()
            return self._have(self._batch_source() or "", b) if b else 0
        return self.f_qty.value()

    def _lock_putaway_qty(self, *_):
        """For putaway the quantity is the whole selected lot (a package is not split); empty until a lot is selected."""
        if self.op != "putaway":
            return
        b = self._batch_value()
        have = self._have(self._batch_source() or "", b) if b else 0
        self.f_qty.blockSignals(True)
        self.f_qty.setValue(have if have else self.f_qty.minimum())
        self.f_qty.blockSignals(False)
        self.f_qty.setEnabled(bool(have))                 # no quantity shown until a lot is selected (disabled)


    def _batch_value(self) -> str | None:
        """On receipt the typed lot (None at goods receipt if empty = automatic code); on issue the selected lot
        (None = automatic / all lots)."""
        if self.op in INBOUND:
            return None                              # the system assigns the lot code
        data = self.f_batch.currentData()
        return None if data == AUTO or data is None else data

    def _update_pick(self, *_):
        """Picking suggestion (location · lot), computed live from the entered quantity."""
        parts = list(self._info_base)
        pid = self.f_product.currentData()
        self._pick = []
        if pid and self.op in PICK_OPS and not self._from_area():          # no shelf suggested when consuming from the area
            with self.ctx.scope() as s:
                pick = stock.suggest_pick(s, pid, self.f_qty.value(), PICK_OPS[self.op])
            self._pick = pick
            if pick:
                short = units.norm(self.f_qty.value() - sum(q for _, _, q in pick))
                parts.append("Önerilen toplama: " + ", ".join(f"{a} [{stock.batch_label(b)}] ×{fmt(q)}" for a, b, q in pick)
                             + (f"  (eksik {fmt(short)})" if short > 0 else ""))
        self.info.setText("\n".join(parts))
        self._update_summary()        # the FIFO warning depends on the suggested lot

    def _unit(self) -> str:
        pid = self.f_product.currentData()
        return next((p["unit"] for p in self.products if p["id"] == pid), "adet")

    def _apply_qty_rules(self):
        """Quantity box: starts at 1 for an integer unit (pcs), at 0.001 for a measured unit;
        in Usage & return 0 (all returned) can be entered too."""
        unit = self._unit()
        set_qty_unit(self.f_qty, unit)
        lo = 1 if units.is_count_unit(unit) else 10 ** -units.QTY_DECIMALS
        self.f_qty.setMinimum(lo)
        self.f_qty.setSuffix(f" {unit}")

    def _product_id(self):
        """The selected product; None if the typed text does not exactly match a product in the list.
        (In an editable list the selected row does not change when the text changes, so no old product lingers.)"""
        txt = self.f_product.currentText().strip()
        if not txt:
            return None
        idx = self.f_product.findText(txt)
        return self.f_product.itemData(idx) if idx >= 0 else None

    def _from_addr(self) -> str:
        """Source location: the location of the item selected in the list, otherwise the typed / scanned text.

        In an editable drop-down the selected row does not change when the text changes; therefore
        `currentData()` is only used when the text is exactly that row.
        """
        txt = self.f_from.currentText().strip()
        idx = self.f_from.findText(txt) if txt else -1
        if idx >= 0:
            return self.f_from.itemData(idx)
        return txt.split()[0].upper() if txt else ""

    def _update_area_info(self, *_):
        if self.op not in AREA_OPS and not (self.op == "issue" and self._from_area()):
            self.area_info.setText("")
            return
        lots = self._lots.get(self._from_addr(), [])
        batch = self._batch_value()
        if batch is not None:
            lots = [(b, q) for b, q in lots if b == batch]
        have = units.norm(sum(q for _, q in lots))
        if not have:
            self.area_info.setText("Alanda bu üründen stok yok" if self.f_product.currentData() else "")
            return
        self.area_info.setText(f"Alanda: {fmt(have)}")


