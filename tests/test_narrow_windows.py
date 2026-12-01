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


if __name__ == "__main__":
    print(json.dumps(_check_pages(sys.argv[1], sys.argv[2])))
