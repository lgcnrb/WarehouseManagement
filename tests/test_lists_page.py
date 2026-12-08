# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Lists page (desktop): moving between sections and rows leaves nothing behind and moves nothing on the screen."""
import pytest
from PyQt6.QtWidgets import QApplication, QMessageBox

from wms.db import init_db, make_engine, session_scope
from wms.services import catalog, picklists
from wms.ui.base import Context
from wms.ui.pages.picklists import TABS, PickListsPage

IFS = "1-02-03-00000-00001"


@pytest.fixture
def page(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'l.db'}")
    init_db(e)
    with session_scope(e) as s:
        cat = catalog.save_category(s, None, "Kayış", [{"key": "tip", "label": "Tip", "type": "text", "unit": ""}])
        for n, (brand, supplier) in enumerate((("Örnek Marka", "Örnek Tedarikçi"), ("Deneme", ""), ("", ""))):
            catalog.save_product(s, None, {"name": f"Örnek ürün {n}", "code": f"K-{n}", "brand": brand, "supplier": supplier,
                                           "category_id": cat.id, "specs": {"tip": "A"}, **({"ifs": IFS} if n == 0 else {})})
        for n in range(4):
            picklists.add(s, picklists.SUPPLIER, f"Boş tedarikçi {n}", "yon", confirm_similar=True)
    p = PickListsPage(Context(e, {"username": "yon", "role": "ADMIN", "full_name": "Yönetici"}))
    p.resize(1000, 700)
    p.show()
    p.refresh()
    yield p
    p.close()
    e.dispose()


def settle():
    for _ in range(5):
        QApplication.processEvents()


def select(page, **want):
    """Selects the row with this name / key."""
    (field, value), = want.items()
    page.table.selectRow(next(i for i, r in enumerate(page._rows) if r.get(field) == value))


def test_widths_never_depend_on_the_selected_row(page):
    for size in ((1200, 800), (1000, 640)):
        page.resize(*size)
        for section in ("quality", "supplier"):
            page.tabs.set_current(section)
            widths = set()
            for row in range(page.table.rowCount()):
                page.table.selectRow(row)
                settle()
                widths.add((page.table.width(), page.ptable.width(), page.ptable.y()))
                assert not overlap(page)
                assert page.table.horizontalScrollBar().maximum() == 0             # every column can be seen
                assert all(page.table.columnWidth(c) >= page.table.sizeHintForColumn(c) for c in (1, 2))
            assert len(widths) == 1, (size, section, widths)


def overlap(page) -> bool:
    """Do the two tables cover each other, or leave the card?"""
    from PyQt6.QtCore import QPoint
    left = page.table.mapTo(page.card, QPoint(0, 0)).x() + page.table.width()
    right = page.ptable.mapTo(page.card, QPoint(0, 0)).x()
    return left > right or right + page.ptable.width() > page.card.width()


def test_the_tables_never_cover_each_other_with_long_texts_in_a_small_window(page):
    """English texts are longer: the right table lay over the left one."""
    from wms.ui.base import set_rows
    page.tabs.set_current("brand")
    settle()
    assert page.table.isVisible() and page.ptable.isVisible()
    for card in (1000, 700, 640, 560):
        page.card.setFixedWidth(card)
        for text in ("OK", "should be completed as soon as possible"):
            set_rows(page.table, [["Örnek", "12345", text]] * 30)
            page._fit_left()
            settle()
            assert not overlap(page), (card, text)


def test_another_section_starts_clean(page):
    names = [k for k, _ in TABS if k != "categories"]
    page.tabs.set_current("brand")
    select(page, name="Örnek Marka")
    assert [d["name"] for d in page._prods] == ["Örnek ürün 0"] and "Örnek Marka" in page.p_title.text()
    for section in names:
        page.tabs.set_current("brand")
        select(page, name="Örnek Marka")
        page.tabs.set_current(section)
        if section == "brand":
            continue
        assert "Örnek Marka" not in page.p_title.text(), section
        if section == "quality":                                # starts with the first check that found something
            assert page._selected()["uses"] and page._prods == page._quality[page._selected()["key"]]
        else:
            assert page._selected() is None and page._prods == [] and page.ptable.rowCount() == 0, section
            assert not page.b_rename.isEnabled() and not page.b_active.isEnabled() and not page.b_merge.isEnabled()
            assert "Veri kalitesi" not in page.hint.text()
        page.tabs.set_current("quality")


def test_title_and_products_belong_to_the_shown_list(page):
    """The title named a data quality check in the machine section."""
    for section, _t in TABS:
        page.tabs.set_current("quality")
        page.tabs.set_current(section)
        if section in ("categories", "quality"):
            continue
        for row in range(min(3, page.table.rowCount())):
            page.table.selectRow(row)
            assert page._rows[row]["name"] in page.p_title.text(), section
    page.tabs.set_current("plate")
    assert page.ptable.horizontalHeaderItem(1).text() == "Makine" and page.ptable.toolTip() == ""
    page.tabs.set_current("brand")
    assert page.ptable.horizontalHeaderItem(1).text() == "Ürün" and "ürün formu" in page.ptable.toolTip()


def test_search_stays_in_its_own_section(page):
    page.tabs.set_current("brand")
    page.search.setText("bulunmayan")
    page.search.apply_search()
    assert page.table.rowCount() == 0 and "Aramaya uyan" in page.table.empty_text
    page.tabs.set_current("quality")
    assert page.search.text() == "" and page.table.rowCount() > 5
    page.tabs.set_current("similar")
    assert page.table.empty_text == "Benzer ad yok"


def test_refresh_keeps_the_selected_row_wherever_it_moves(page):
    page.tabs.set_current("quality")
    select(page, key="brand")
    page.ptable.selectRow(0)
    page.refresh(keep_prop=True)
    assert page._selected()["key"] == "brand" and page.ptable.selectionModel().hasSelection()
    page.tabs.set_current("brand")
    select(page, name="Örnek Marka")
    with page.ctx.scope() as s:
        picklists.add(s, picklists.BRAND, "AAA", "yon")                       # now it is a row lower
    page.refresh()
    assert page._selected()["name"] == "Örnek Marka" and page._prods[0]["name"] == "Örnek ürün 0"
    page.open_with(section="quality", check="ifs")                            # the banner's button
    assert page._selected()["key"] == "ifs" and len(page._prods) == 2
    select(page, key="supplier")
    page.refresh()
    assert page._selected()["key"] == "supplier"                              # the banner's choice is used once


def test_buttons_follow_the_selected_row(page):
    page.tabs.set_current("supplier")
    assert not page.b_active.isEnabled()
    select(page, name="Boş tedarikçi 1")
    assert page.b_active.isEnabled() and page.b_rename.isEnabled() and page.b_active.text() == "Pasif yap"
    page.toggle()
    assert page._selected()["name"] == "Boş tedarikçi 1" and page.b_active.text() == "Aktif yap"
    page.toggle()
    assert page.b_active.text() == "Pasif yap"


# ---------------------------------------------------------------- categories
def editor(page):
    page.tabs.set_current("categories")
    return page.categories


def test_old_property_rows_leave_at_once_and_fit(page):
    ed = editor(page)
    for _ in range(4):
        page.refresh()
    assert len(ed.rows) == ed.rows_box.count() == 1                           # no old row waits in the layout
    for _ in range(14):
        ed._add_row(None)
    for size in ((1000, 640), (1200, 800)):
        page.resize(*size)
        settle()
        area = ed.scroll.viewport()
        assert all(r.height() >= 34 for r in ed.rows) and ed.scroll.verticalScrollBar().maximum() > 0
        assert all(r.mapTo(area, r.rect().topRight()).x() <= area.width() for r in ed.rows)


def test_a_change_elsewhere_does_not_throw_away_what_is_typed(page):
    ed = editor(page)
    assert not ed.edited()
    ed._add_row(None)
    ed.rows[-1].name.setCurrentText("Yeni özellik")
    assert ed.edited()
    with page.ctx.scope() as s:
        catalog.save_product(s, None, {"name": "Başka yerde kaydedilen"})
    page.ctx.data_changed.emit()
    page.refresh()
    page.tabs.set_current("brand")
    page.tabs.set_current("categories")
    assert ed.rows[-1].name.currentText() == "Yeni özellik"
    ed._save()
    assert ed.err.text() == "" and not ed.edited()
    with page.ctx.scope() as s:
        assert [f["label"] for f in catalog.list_categories(s)[0]["fields"]] == ["Tip", "Yeni özellik"]


def test_a_category_changed_elsewhere_is_not_overwritten(page, monkeypatch):
    ed = editor(page)
    ed._add_row(None)
    ed.rows[-1].name.setCurrentText("Benim")
    with page.ctx.scope() as s:
        c = catalog.list_categories(s)[0]
        catalog.save_category(s, c["id"], c["name"], c["fields"] + [{"key": "onun", "label": "Onun", "type": "text", "unit": ""}])
    labels = lambda: [f["label"] for f in _categories(page)[0]["fields"]]
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    ed._save()
    assert labels() == ["Tip", "Onun"] and ed.rows[-1].name.currentText() == "Benim"      # nothing lost on either side
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    ed._save()
    assert labels() == ["Tip", "Onun"] and [r.name.currentText() for r in ed.rows] == ["Tip", "Onun"]
    ed._add_row(None)
    ed.rows[-1].name.setCurrentText("Benim")
    ed._save()
    assert labels() == ["Tip", "Onun", "Benim"]


def _categories(page):
    with page.ctx.scope() as s:
        return catalog.list_categories(s)


def test_category_rename_keeps_products_and_can_be_found(page):
    ed = editor(page)
    cid = ed.current_id
    ed.name.setText("Özel ekipman")
    ed._save()
    ed.reload(cid)
    ed.search.setText("ozel ekipman")
    assert ed.name.text() == "Özel ekipman"
    assert ed.matches.text() == "1 kategori"
    assert not ed.list.currentItem().isHidden()
    assert _categories(page)[0]["products"] == 3


@pytest.mark.parametrize(("name", "property_name", "unit"), [
    ("Analog I/O modülü", "Dönüştürücü çözünürlüğü", "bit"),
    ("Kontaktör", "Bobin gerilimi", "V"),
    ("Direnç", "Direnç değeri", "Ω"),
])
def test_create_electrical_category_from_template(page, name, property_name, unit):
    ed = editor(page)
    ed._new()
    ed.template.setCurrentText(name)
    ed._apply_template()
    ed._apply_template()
    ed._save()
    category = next(c for c in _categories(page) if c["name"] == name)
    assert [f["unit"] for f in category["fields"] if f["label"] == property_name] == [unit]
    ed.search.setText(property_name)
    assert ed.matches.text() == "1 kategori"
    assert not ed.list.currentItem().isHidden()
