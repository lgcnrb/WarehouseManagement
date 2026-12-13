"""Nothing is cut, squeezed or laid on top of something else in a small window (the app allows 1100 x 700)."""
import itertools
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PyQt6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QEvent, QPoint, QRect  # noqa: E402
from PyQt6.QtWidgets import (QAbstractSpinBox, QApplication, QComboBox, QLineEdit, QPushButton, QScrollArea,  # noqa: E402
                             QWidget)

from wms.db import init_db, make_engine, session_scope  # noqa: E402
from wms.models import User  # noqa: E402
from wms.services import auth  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def _flow(app, widths, room, fill=()):
    from wms.ui.widgets import flow_host
    host = flow_host(10)
    kids = []
    for n, width in enumerate(widths):
        w = QWidget()
        w.setMinimumWidth(width)
        w.setFixedHeight(30 if n else 20)
        w.setProperty("flowFill", n in fill)
        host.layout().addWidget(w)
        kids.append(w)
    host.resize(room, host.layout().heightForWidth(room))
    host.show()
    app.processEvents()
    return host, kids


def test_a_row_goes_on_in_the_next_line(app):
    host, kids = _flow(app, (100, 100, 100), 400)
    assert len({k.geometry().center().y() for k in kids[1:]}) == 1 and host.height() == 30
    host, kids = _flow(app, (100, 100, 100), 230)
    assert host.height() == 70 and kids[2].x() == 0 and kids[2].y() >= 40
    for a, b in itertools.combinations(kids, 2):
        assert not a.geometry().intersects(b.geometry())
    assert all(k.geometry().right() < 230 for k in kids)
    assert abs(kids[0].geometry().center().y() - kids[1].geometry().center().y()) <= 1       # centred in the line


def test_the_filling_box_leaves_room_for_the_others(app):
    """The search takes what is left, but the boxes after it stay on the same line if they fit."""
    _host, (search, dates) = _flow(app, (200, 150), 600, fill=(0,))
    assert search.width() == 440 and dates.x() == 450 and dates.y() < 30
    _host, (search, dates) = _flow(app, (200, 150), 300, fill=(0,))
    assert search.width() == 300 and dates.x() == 0 and dates.y() >= 20


def test_page_header_moves_actions_below_title_when_narrow(app, engine):
    from PyQt6.QtWidgets import QBoxLayout

    from wms.ui.base import Context, Page
    from wms.ui.widgets import button

    page = Page(Context(engine, {"username": "reader", "role": "OPERATOR"}))
    page.h1.setText("Stok durumu")
    for name in ("Excel'e aktar", "Gelişmiş filtreler", "Ürün bilgilerini göster"):
        page.actions.addWidget(button(name))
    # Test the page at controlled widths, independently of the CI screen geometry.
    host = QWidget()
    page.setParent(host)
    host.show()
    page.show()
    page.resize(460, 360)
    _pump(app)
    assert page._page_header.layout().direction() == QBoxLayout.Direction.TopToBottom
    assert page.actions.parentWidget().geometry().top() >= page._header_title.geometry().bottom()
    margins = page.layout().contentsMargins()
    title_width = max(230, page._header_title.minimumSizeHint().width())
    wide_width = margins.left() + title_width + page.actions.sizeHint().width() + margins.right() + 80
    page.resize(wide_width, 580)
    _pump(app)
    assert page.width() == wide_width
    assert page._page_header.layout().direction() == QBoxLayout.Direction.LeftToRight
    assert page.actions.parentWidget().geometry().left() > page._header_title.geometry().right()
    host.close()


def test_page_header_refits_changed_actions_and_stays_stable_at_breakpoint(app, engine):
    from PyQt6.QtWidgets import QBoxLayout

    from wms.ui.base import Context, Page
    from wms.ui.widgets import button

    page = Page(Context(engine, {"username": "reader", "role": "OPERATOR"}))
    controls = [button("İşlem"), button("Filtre")]
    for control in controls:
        page.actions.addWidget(control)
    page.resize(625, 420)
    page.show()
    _pump(app)
    head = page._page_header.layout()
    assert head.direction() == QBoxLayout.Direction.LeftToRight

    controls[0].setText("Seçilen ürünlerin stok listesini Excel dosyasına aktar")
    _pump(app)
    assert head.direction() == QBoxLayout.Direction.TopToBottom
    controls[0].setFocus()
    required = max(230, page._header_title.minimumSizeHint().width()) + page.actions.sizeHint().width() + 16
    margins = page.layout().contentsMargins()
    width = required + margins.left() + margins.right()
    for offset in (-2, 1, -1, 4):
        page.resize(width + offset, 420)
        _pump(app)
        assert head.direction() == QBoxLayout.Direction.TopToBottom
        assert app.focusWidget() is controls[0]
    page.resize(width + 16, 420)
    _pump(app)
    assert head.direction() == QBoxLayout.Direction.LeftToRight
    assert app.focusWidget() is controls[0]
    page.close()


def test_part_card_photo_keeps_its_space_when_columns_reflow(app, engine):
    from wms.services import catalog
    from wms.ui.base import Context
    from wms.ui.pages.stock import PartQuantitiesPage

    with session_scope(engine) as s:
        for i in range(6):
            catalog.save_product(s, None, {"name": f"Long sensor name with a threaded mount {i}",
                                          "code": f"QA-{i}", "unit": "adet"})
    page = PartQuantitiesPage(Context(engine, {"username": "reader", "role": "OPERATOR"}))
    page.card_fields.set_selected(["photo", "sku", "main", "small"])
    page.show()
    for width in (780, 1240):
        page.resize(width, 620)
        for _ in range(4):
            app.processEvents()
        grid = page._content.itemAt(0).widget()
        for tile in grid.tiles:
            layout = tile.layout()
            photo = layout.itemAt(0).widget()
            title = layout.itemAt(1).geometry()
            assert photo.geometry().bottom() < title.top()
    page.close()


def test_an_amount_is_never_cut(app):
    """₺4.336.669,46 was shown as ₺4.336.669,4 in a narrow card."""
    from PyQt6.QtGui import QFontMetrics
    from wms.ui.widgets import KpiCard
    card = KpiCard("Stok değeri", "trend")
    card.set("₺4.336.669,46")
    for width in (260, 160):                         # (the test font is much wider than the real one)
        card.resize(width, 110)
        card.show()
        app.processEvents()
        value = card.value
        assert value.text() == "₺4.336.669,46"
        assert QFontMetrics(value.fit_font()).horizontalAdvance(value.text()) <= value.contentsRect().width(), width


def _pump(app):
    for _ in range(8):
        app.processEvents()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _seen(x, top) -> QRect:
    r = QRect(x.mapTo(top, QPoint(0, 0)), x.size())
    p = x.parentWidget()
    while p is not None and p is not top:
        r = r.intersected(QRect(p.mapTo(top, QPoint(0, 0)), p.size()))
        p = p.parentWidget()
    return r


def _check_pages(db: str, lang: str) -> dict:
    """Opens every page in a small window (own process: own language and the real Windows fonts)."""
    from wms import i18n
    if lang == "en":
        i18n.install("en")
    app = QApplication([])
    from wms.navigation import pages_for
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    from wms.ui.theme import apply_theme
    apply_theme(app, "dark")
    e = make_engine(f"sqlite:///{db}")
    init_db(e)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "Admin.1234")
    with session_scope(e) as s:
        user = auth.user_dict(s.query(User).filter_by(username="admin").one())
    w = MainWindow(Context(e, user), app)
    w.resize(1100, 700)
    w.show()
    problems, checked = [], []
    for key in pages_for(user):
        w.ctx.navigate.emit(key, {})
        _pump(app)
        page = w.pages.get(key)
        if page is None:
            continue
        checked.append(key)
        nav = getattr(page, "nav", None)
        for n in range(nav.count()) if key == "settings" else (None,):
            if n is not None:
                nav.setCurrentRow(n)
                _pump(app)
            kids = [x for x in page.findChildren(QWidget) if x.isVisible()]
            boxes = [(x, _seen(x, w)) for x in kids if isinstance(x, (QPushButton, QComboBox, QLineEdit, QAbstractSpinBox))
                     and not isinstance(x.parentWidget(), (QComboBox, QAbstractSpinBox, QLineEdit))]
            for (a, ra), (b, rb) in itertools.combinations(boxes, 2):
                o = ra.intersected(rb)
                if o.width() > 4 and o.height() > 4 and not a.isAncestorOf(b) and not b.isAncestorOf(a):
                    problems.append([key, n, "overlap", type(a).__name__, type(b).__name__])
            for x in kids:
                if isinstance(x, QScrollArea) and x.widget() is not None and x.widgetResizable() \
                        and x.widget().objectName() in ("scrollBody", "scrollColumn", "page") \
                        and x.widget().width() > x.viewport().width() + 1:
                    problems.append([key, n, "cut at the side", x.widget().width() - x.viewport().width()])
    for width in (1100, 1280, 1482):
        w.resize(width, 800)
        for key in ("movements", "stock"):
            w.ctx.navigate.emit(key, {})
            _pump(app)
            if w.pages[key].search.width() < 180:                # a search box that can be used
                problems.append([key, width, "small search box", w.pages[key].search.width()])
    w.close()
    w.deleteLater()
    _pump(app)
    e.dispose()
    return {"problems": problems, "checked": checked}


@pytest.mark.skipif(not os.path.exists("C:/Windows/Fonts/segoeui.ttf"), reason="needs the Windows fonts")
@pytest.mark.parametrize("lang", ["tr", "en"])
def test_no_page_overlaps_or_hides_anything_at_the_smallest_size(tmp_path, lang):
    env = dict(os.environ, WMS_HOME=str(tmp_path), QT_QPA_PLATFORM="offscreen", QT_QPA_FONTDIR="C:/Windows/Fonts",
               WMS_NO_ANIM="1", WMS_SETTINGS_ORG="WarehouseManagement_Tests", PYTHONIOENCODING="utf-8",
               PYTHONPATH=str(Path(__file__).resolve().parent.parent))
    env.pop("WMS_DB", None)
    r = subprocess.run([sys.executable, __file__, str(tmp_path / "t.db"), lang], env=env, capture_output=True,
                       text=True, encoding="utf-8", timeout=180)
    assert r.returncode == 0, r.stderr[-2000:]
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert {"stock", "operations", "reports", "labels", "settings", "movements"} <= set(got["checked"])
    assert got["problems"] == []


def test_the_empty_expiry_date_is_translated(tmp_path):
    code = ("from wms import i18n; i18n.install('en')\n"
            "from PyQt6.QtWidgets import QApplication, QDateEdit\n"
            "app = QApplication([]); d = QDateEdit(); d.setSpecialValueText('— SKT yok'); print(d.specialValueText())")
    env = dict(os.environ, WMS_HOME=str(tmp_path), QT_QPA_PLATFORM="offscreen", PYTHONIOENCODING="utf-8",
               PYTHONPATH=str(Path(__file__).resolve().parent.parent))
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.stdout.strip() == "— no expiry", r.stderr[-500:]


def test_disabled_primary_button_recolors_its_icon(app):
    from wms.ui.widgets import button
    btn = button("Kaydet", "check", variant="primary")
    on_img = btn.icon().pixmap(18, 18).toImage()
    btn.setEnabled(False)
    app.processEvents()
    off_img = btn.icon().pixmap(18, 18).toImage()
    assert on_img != off_img
    btn.setEnabled(True)
    app.processEvents()
    assert btn.icon().pixmap(18, 18).toImage() == on_img


def test_tile_row_reflows_only_visible_tiles(app):
    from wms.ui.widgets import KpiCard, TileRow
    cards = [KpiCard(f"KPI {i}", "trend") for i in range(5)]
    row = TileRow(cards, min_w=172, spacing=12)
    row.resize(580, 200)
    row.show()
    app.processEvents()
    assert row.cols == 3
    cards[3].hide()
    cards[4].hide()
    row.reflow()
    app.processEvents()
    assert row.cols == 3 and len(row._shown_tiles) == 3
    row.resize(370, 200)
    app.processEvents()
    assert row.cols == 2


def test_hbar_chart_tracks_hover_row(app):
    from wms.ui.widgets import HBarChart
    chart = HBarChart()
    chart.set_data([("Item A", 10), ("Item B", 5)])
    assert chart._row_at(10) == 0
    assert chart._row_at(35) == 1
    assert chart._row_at(100) is None
    assert chart._row_at(0) is None


def test_clickable_kpi_card_triggers_on_keyboard_and_sets_property(app):
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QKeyEvent
    from wms.ui.widgets import KpiCard
    hits = []
    card = KpiCard("Stok", "layers")
    card.set_clickable(lambda: hits.append("clicked"))
    assert card.property("clickable") is True
    card.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))
    assert hits == ["clicked"]


def test_donut_chart_tracks_legend_hover(app):
    from PyQt6.QtCore import QPointF
    from wms.ui.widgets import DonutChart
    chart = DonutChart()
    chart.resize(360, 220)
    chart.set_data([("Rulman", 10), ("Filtre", 5)])
    chart.show()
    app.processEvents()
    chart.grab()
    assert len(chart._legend_rects) == 2
    rect0, idx0 = chart._legend_rects[0]
    assert chart._hit(QPointF(rect0.center())) == idx0


def test_search_edit_recolors_icon_on_theme_change(app):
    from wms.ui.theme import DARK, LIGHT, T
    from wms.ui.widgets import search_edit
    previous = T.c
    try:
        T.c = dict(LIGHT)
        box = search_edit("Ara…")
        light_img = box._search_action.icon().pixmap(16, 16).toImage()
        T.c = dict(DARK)
        T.changed.emit()
        dark_img = box._search_action.icon().pixmap(16, 16).toImage()
    finally:
        T.c = previous
        T.changed.emit()
    assert light_img != dark_img


def test_table_copy_cell_puts_single_value_on_clipboard(app):
    from wms.ui.base import make_table, set_rows
    tbl = make_table(["Stok kodu", "Ürün"], stretch=1)
    set_rows(tbl, [["RLM-0001", "Rulman 6204"]], [1])
    tbl._copy_cell(0, 0)
    assert app.clipboard().text() == "RLM-0001"


def test_motion_tween_sets_zero_when_start_equals_end(app, monkeypatch):
    from PyQt6.QtWidgets import QWidget
    from wms.ui import motion
    monkeypatch.setattr(motion, "enabled", lambda: True)
    seen = []
    owner = QWidget()
    motion.tween(owner, 0, 0, 300, lambda v: seen.append(v))
    assert seen == [0]


def test_product_dialog_updates_live_sku_badge_and_readiness(app, tmp_path):
    from sqlalchemy import select
    from wms.services import catalog
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog
    eng = make_engine(f"sqlite:///{tmp_path / 'pd.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "Admin1234")
        cat = catalog.save_category(s, None, "Bağlantı elemanı", [], prefix="BGL")
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
        cat_id = cat.id
    dlg = ProductDialog(Context(eng, user))
    assert dlg.sku_badge.text() == "Otomatik kod"
    assert "gerekli" in dlg.ready_lbl.text()
    dlg.category.setCurrentIndex(dlg.category.findData(cat_id))
    assert dlg.sku_badge.text() == "BGL-0001"
    dlg.name.setText("M6 Civata")
    assert "hazır" in dlg.ready_lbl.text()
    dlg.close()
    eng.dispose()


if __name__ == "__main__":
    print(json.dumps(_check_pages(sys.argv[1], sys.argv[2])))
