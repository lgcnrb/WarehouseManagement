"""Goods receipt picks / suggests the product's shelf; addresses are created per warehouse (2026-11-16)."""
import pytest

from wms.db import init_db, make_engine, session_scope
from wms.services import auth, catalog, stock


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{(tmp_path / 'w.db').as_posix()}")
    init_db(e)
    with session_scope(e) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "Admin12345!")
        stock.generate_locations(s, "ANA", ["A", "B"], 2, 1)
        stock.generate_locations(s, "KUCUK", ["K"], 2, 1)
    yield e
    e.dispose()


def _product(s, code, cat=None):
    return catalog.save_product(s, None, {"brand": "T", "code": code, "name": code, "category_id": cat}).id


def test_suggestion_prefers_the_row_of_the_same_category_and_skips_used_shelves(eng):
    with session_scope(eng) as s:
        cat = catalog.save_category(s, None, "Vakum", []).id
        p1, p2, p3 = _product(s, "V1", cat), _product(s, "V2", cat), _product(s, "X1")
        assert stock.free_shelves(s, "ANA") == ["ANA:A1-1", "ANA:A2-1", "ANA:B1-1", "ANA:B2-1"]
        stock.assign_first_address(s, p1, "ANA:B1-1")
        assert stock.suggest_address(s, p2, "ANA") == "ANA:B2-1"              # next to its category
        assert stock.suggest_address(s, p3, "ANA") == "ANA:A1-1"              # first free shelf
        assert stock.suggest_address(s, p3, "KUCUK") == "KUCUK:K1-1"          # the small warehouse too
        assert "ANA:B1-1" not in stock.free_shelves(s, "ANA")


def test_first_assignment_at_receipt_and_putaway_follows_it(eng):
    with session_scope(eng) as s:
        pid = _product(s, "P1")
        assert stock.assign_first_address(s, pid, "ANA:A2-1") == "ANA:A2-1"
        assert stock.assign_first_address(s, pid, "ANA:A2-1") == "ANA:A2-1"     # same shelf again: fine
        with pytest.raises(stock.StockError):
            stock.assign_first_address(s, pid, "ANA:A1-1")                       # changing needs the product card
        with pytest.raises(stock.StockError):
            stock.assign_first_address(s, pid, "ANA:GIRIS")                      # only shelves
        m = stock.receive(s, pid, 3, "ANA", user="admin")
        assert stock.allowed_targets(s, pid, "ANA") == ["ANA:A2-1"]
        with pytest.raises(stock.StockError):
            stock.putaway(s, pid, 3, "ANA:GIRIS", "ANA:A1-1", batch=m.batch, user="admin")
        stock.putaway(s, pid, 3, "ANA:GIRIS", "ANA:A2-1", batch=m.batch, user="admin")
        assert stock.verify_balances(s) == []


def test_receive_form_suggests_a_shelf_and_saves_it(eng, qtbot_like):
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    from sqlalchemy import select
    from wms.models import User
    with session_scope(eng) as s:
        pid = _product(s, "NEW1")
        u = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, u))
    page.refresh()
    page.set_op("receive")
    page.f_product.setCurrentIndex(page.f_product.findData(pid))
    page.on_product()
    assert page.f_shelf.isEnabled() and page.f_shelf.currentText() == "ANA:A1-1"
    page.f_shelf.setCurrentText("ANA:B2-1")                                     # the user picks another shelf
    page.f_qty.setValue(2)
    page.submit()
    assert not page.err.text(), page.err.text()
    with session_scope(eng) as s:
        assert stock.allowed_targets(s, pid, "ANA") == ["ANA:B2-1"]
        assert sum(q for (lid, p), q in stock.totals(s).items() if p == pid) == 2
    page.on_product()
    assert not page.f_shelf.isEnabled() and page.f_shelf.currentText() == "ANA:B2-1"    # now fixed (assigned)


def test_receive_form_allows_past_expiry_and_clears_it_on_product_change(eng, qtbot_like):
    from datetime import date
    from PyQt6.QtCore import QDate
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage

    with session_scope(eng) as s:
        tracked = catalog.save_product(s, None, {"brand": "X", "code": "DATED", "has_expiry": True}).id
        undated = catalog.save_product(s, None, {"brand": "X", "code": "UNDATED", "has_expiry": False}).id
    page = OperationsPage(Context(eng, {"username": "admin", "role": "ADMIN", "full_name": "Admin"}))
    page.refresh()
    page.set_op("receive")
    page.f_product.setCurrentIndex(page.f_product.findData(tracked))
    page.f_expiry.setDate(QDate(1999, 12, 31))
    assert page._expiry() == date(1999, 12, 31)
    page.f_product.setCurrentIndex(page.f_product.findData(undated))
    assert page._expiry() is None and not page.f_expiry.isEnabled()
    page.f_product.setCurrentIndex(page.f_product.findData(tracked))
    assert page._expiry() is None and page.f_expiry.isEnabled()


def test_locations_page_adds_a_shelf_to_the_chosen_warehouse(eng, qtbot_like):
    from sqlalchemy import select
    from wms.models import User
    from wms.ui.base import Context
    from wms.ui.pages.locations import LocationsPage
    with session_scope(eng) as s:
        u = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = LocationsPage(Context(eng, u))
    page.one_wh.setCurrentIndex(page.one_wh.findData("KUCUK"))
    page.one.setText("m3-2")
    page.add_one()
    page.one.setText("ANA:Z9-1")                                                 # a full code picks the warehouse
    assert page.one_wh.currentData() == "ANA"
    page.add_one()
    with session_scope(eng) as s:
        assert stock.get_location(s, "KUCUK:M3-2").kind == "NORMAL"
        assert stock.get_location(s, "ANA:Z9-1").kind == "NORMAL"
    assert [page.g_wh.itemData(i) for i in range(page.g_wh.count())] == ["ANA", "KUCUK"]


@pytest.fixture
def qtbot_like():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])
