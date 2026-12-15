import pytest

pytest.importorskip("PyQt6")


def test_product_browser_search_opens_directly_from_form_and_stock(engine, monkeypatch):
    from PyQt6.QtGui import QDesktopServices
    from PyQt6.QtWidgets import QPushButton
    from wms.db import session_scope
    from wms.services import catalog
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog
    from wms.ui.pages.stock import PartQuantitiesPage

    links = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: links.append(url.toString()) or True)
    ctx = Context(engine, {"username": "admin", "role": "ADMIN", "full_name": "Admin"})
    form = ProductDialog(ctx)
    browse = next(button for button in form.findChildren(QPushButton) if button.text() == "Tarayıcıda ara")
    assert not browse.isEnabled()
    monkeypatch.setattr(form.brand, "value", lambda: "ifm")
    form.code.setText("if5538")
    browse.click()
    assert links == ["https://www.ifm.com/tr/tr/product/IF5538"]
    assert not form.name.text()
    form.close()

    with session_scope(engine) as session:
        catalog.save_product(session, None, {"brand": "ifm", "code": "IF5538", "name": "Yaklaşım sensörü"})
    page = PartQuantitiesPage(ctx)
    page.refresh()
    card = page._content.itemAt(0).widget().tiles[0]
    browse = next(button for button in card.findChildren(QPushButton) if button.accessibleName() == "Tarayıcıda ara")
    browse.click()
    assert links == ["https://www.ifm.com/tr/tr/product/IF5538"] * 2
    page.close()


def test_movements_export_includes_matching_rows_beyond_screen_limit(engine, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QFileDialog
    from openpyxl import load_workbook
    from wms.db import session_scope
    from wms.services import catalog, stock
    from wms.ui.base import Context
    from wms.ui.pages.movements import MovementsPage

    with session_scope(engine) as s:
        product = catalog.save_product(s, None, {"brand": "TEST", "code": "MOV", "name": "Test valfi"})
        for qty in (1, 2):
            stock.receive(s, product.id, qty, "ANA", user="admin")
    ctx = Context(engine, {"username": "admin", "role": "ADMIN", "full_name": "Admin"})
    monkeypatch.setattr(ctx, "save_file", lambda write, _message: write())
    path = tmp_path / "movements.xlsx"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(path), "Excel"))
    page = MovementsPage(ctx)
    page.LIMIT = 1
    page.search.setText("Test valfi")
    page.refresh()
    assert page.table.rowCount() == 1 and "Excel" in page.count.text()
    page.export()
    with open(path, "rb") as handle:
        book = load_workbook(handle, read_only=True)
        rows = list(book.active.values)[1:]
        book.close()
    assert [row[6] for row in rows] == [2, 1]
    page._reset_filters()
    assert not page.search.text() and not page.type.selected()


def test_product_dialog_adds_a_spec_with_selected_unit(engine):
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog

    product = ProductDialog(Context(engine, {"username": "admin", "role": "ADMIN"}))
    specs = product.specs
    specs.add_property("Çıkış akımı")                      # a measured value: number + unit
    w, unit, number = specs.rows["Çıkış akımı"]
    assert number and {unit.itemText(i) for i in range(unit.count())} == {"mA", "A"}
    unit.setCurrentText("mA")
    w.setText("10")
    specs.add_property("Sızdırmazlık")                     # text value: picked from the shared list only
    box = specs.rows["Sızdırmazlık"][0]
    assert box.box.insertPolicy() == box.box.InsertPolicy.NoInsert
    box.set_value("2RS")
    box.box.setEditText("listede olmayan değer")
    box._finish_search()
    assert box.box.currentText() == "listede olmayan değer"
    with pytest.raises(ValueError, match="Listeden"):
        specs.value()
    box.set_value("2RS")
    assert specs.value() == {"Çıkış akımı": "10 mA", "Sızdırmazlık": "2RS"}
    specs.remove_property("Çıkış akımı")
    assert specs.value() == {"Sızdırmazlık": "2RS"} and specs.pick.findData("Çıkış akımı") > 0
    assert not product.unit.isEditable() and product.brand.box.isEditable() and product.supplier.box.isEditable()


def test_product_dialog_shows_only_one_section_and_opens_the_section_with_errors(engine, _qapp):
    from wms.db import session_scope
    from wms.services import catalog
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog

    with session_scope(engine) as s:
        category_id = catalog.save_category(s, None, "Motorlar", []).id
    product = ProductDialog(Context(engine, {"username": "admin", "role": "ADMIN"}), many=True)
    product.resize(680, 480)
    product.show()
    try:
        assert product.tabs.count() == 5
        for index in range(product.tabs.count()):
            product.tabs.setCurrentIndex(index)
            _qapp.processEvents()
            assert product.tabs.currentWidget().horizontalScrollBar().maximum() == 0
        product.tabs.setCurrentWidget(product.basic_page)
        assert product.name.isVisible()
        assert product.consumable.isVisible() and product.consumable.value() == ""
        assert not any(field.isVisible() for field in (product.specs, product.supplier, product.addrs, product.photo1))

        product.tabs.setCurrentWidget(product.photo_page)
        product.save()
        assert product.tabs.currentWidget() is product.basic_page
        product.name.setText("Deneme motoru")
        product.category.setCurrentIndex(product.category.findData(category_id))
        product.tabs.setCurrentWidget(product.spec_page)
        _qapp.processEvents()
        assert product.specs.bar.isVisible()
        assert product.spec_page.horizontalScrollBar().maximum() == 0
        product.consumable.box.setEditText("listede olmayan bir sarf türü")
        product.save()
        assert product.tabs.currentWidget() is product.basic_page
        assert product.consumable.box.hasFocus()
        product.consumable.set_value("Filtre")

        product.supplier.box.setEditText("listede olmayan bir tedarikçi")
        product.save()
        assert product.tabs.currentWidget() is product.supply_page
        assert product.supplier.box.hasFocus()
        product.supplier.set_value("")

        product.specs.add_property("Çıkış akımı")
        field, unit, _ = product.specs.rows["Çıkış akımı"]
        unit.setCurrentText("mA")
        field.setText("metin")
        product.save()
        assert product.tabs.currentWidget() is product.spec_page
        assert field.hasFocus()
        field.setText("10")

        mn, mx = product.rule_spins["ANA"]
        mn.setValue(5)
        mx.setValue(3)
        product.save()
        assert product.tabs.currentWidget() is product.stock_page
        assert mx.hasFocus()
        mx.setValue(6)
        product.save(again=True)
        assert product.saved_id is not None and product.again
        edited = ProductDialog(product.ctx, product.saved_id)
        assert edited.tabs.currentWidget() is edited.basic_page
        assert edited.consumable.value() == "Filtre"
        assert edited.specs.value() == {"Çıkış akımı": "10 mA"}
        assert [spin.value() for spin in edited.rule_spins["ANA"]] == [5, 6]
    finally:
        product.close()


def test_table_refresh_preserves_record_selection_only_when_it_still_matches():
    from PyQt6.QtCore import Qt
    from wms.ui.base import make_table, selected_key, set_rows

    table = make_table(["Ürün"], sort=(0, Qt.SortOrder.AscendingOrder))
    set_rows(table, [["Alpha"], ["Bravo"]], [11, 22], preserve_selection=True)
    table.selectRow(1)
    assert selected_key(table) == 22
    set_rows(table, [["Alpha"], ["Aardvark"]], [11, 22], preserve_selection=True)
    assert selected_key(table) == 22 and table.selectedItems()[0].row() == 0
    set_rows(table, [["Alpha"]], [11], preserve_selection=True)
    assert selected_key(table) is None


def test_table_copy_keeps_numeric_zero_and_skips_hidden_columns():
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QTableWidgetItem
    from wms.ui.base import make_table, set_rows

    table = make_table(["Ürün", "Adet", "Not"])
    set_rows(table, [["Conta", 0, "Gizli"]])
    item = QTableWidgetItem()
    item.setData(Qt.ItemDataRole.DisplayRole, 0)
    table.setItem(0, 1, item)
    table.hideColumn(2)
    assert table.as_tsv([0]) == "Ürün\tAdet\nConta\t0"


def test_navigation_badge_keeps_its_width_after_theme_swap(engine, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    from wms.ui.theme import T, apply_theme

    app = QApplication.instance()
    previous, accent = T.preference, T.c.get("accent", "mavi")
    monkeypatch.setattr(MainWindow, "_startup_audit", lambda _self: None)
    monkeypatch.setattr(MainWindow, "_refresh_alerts", lambda _self: None)
    user = {"role": "ADMIN", "username": "admin", "full_name": "Admin", "role_label": "Yönetici"}
    win = MainWindow(Context(engine, user), app)
    try:
        win.show()
        win.set_nav_badge("operations", 16)
        btn, badge = win.nav_buttons["operations"], win.nav_badges["operations"]
        for theme, color in (("light", "mavi"), ("dark", "turuncu"), ("light", "yesil")):
            apply_theme(app, theme, color)
            app.processEvents()
            assert badge.isVisible() and badge.text() == "16" and btn.text().strip()
            assert 20 <= badge.width() < 55
            assert badge.x() > btn.width() // 2 and badge.geometry().right() < btn.width()
        win.resize(1100, 700)
        app.processEvents()
        assert win.sidebar.width() == 208 and badge.text() == "16" and badge.width() >= 20
    finally:
        win.close()
        apply_theme(app, previous, accent)


def test_sidebar_groups_open_on_navigation_and_keep_their_state_on_resize(engine, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow

    monkeypatch.setattr(MainWindow, "_refresh_alerts", lambda self: None)
    monkeypatch.setattr(MainWindow, "_startup_audit", lambda self: None)
    user = {"role": "ADMIN", "username": "admin", "full_name": "Admin", "role_label": "Yönetici"}
    window = MainWindow(Context(engine, user), QApplication.instance())
    try:
        window.show()
        assert {section for section, (heading, _) in window.nav_sections.items() if heading.isChecked()} == {
            "Genel", "Depo işlemleri",
        }
        heading, group = window.nav_sections["Tanımlar"]
        assert group.isHidden()
        window.ctx.navigate.emit("locations", {})
        assert heading.isChecked() and group.isVisible()
        heading.click()
        assert not heading.isChecked() and group.isHidden()
        window.resize(1500, 750)
        assert window.sidebar.width() == 224 and heading.isVisible() and group.isHidden()
        window.resize(1100, 700)
        assert window.sidebar.width() == 208 and heading.isVisible() and group.isHidden()
        assert window.nav_buttons["operations"].text().strip()
    finally:
        window.close()


def test_desktop_theme_contrast_and_native_palette():
    from PyQt6.QtGui import QPalette
    from PyQt6.QtWidgets import QApplication
    from wms.ui.theme import ACCENTS, THEMES, T, apply_theme, contrast

    app = QApplication.instance()
    previous, accent = T.name, T.c.get("accent", "mavi")
    try:
        for theme, _ in THEMES:
            for color in ACCENTS if theme in ("light", "dark") else ("mavi",):
                apply_theme(app, theme, color)
                c = T.c
                for foreground, background in (
                    ("faint", "surface2"), ("muted", "bg"), ("primary", "surface"),
                    ("on_primary", "primary"), ("on_primary", "primary_hover"), ("text", "selection"),
                    ("success", "success_soft"), ("warning", "warning_soft"), ("danger", "danger_soft"),
                    ("on_danger", "danger"), ("text", "chrome"), ("text", "control_hover"),
                    ("nav_active_text", "nav_active"),
                ):
                    assert contrast(c[foreground], c[background]) >= 4.5, (theme, color, foreground, background)
                if theme in ("light", "dark"):
                    assert all(contrast(series, c["surface"]) >= 3 for series in c["chart"]), (theme, color)
                assert app.palette().color(QPalette.ColorRole.Base).name().lower() == c["surface"].lower()
    finally:
        apply_theme(app, previous, accent)


def test_dark_theme_keeps_neutral_surfaces_with_any_accent():
    from PyQt6.QtGui import QColor
    from wms.ui.theme import ACCENTS, palette_for

    baseline = palette_for("dark")
    roles = ("bg", "chrome", "surface", "surface2", "sidebar")
    assert baseline["accent"] == "neutral"
    for accent in ACCENTS:
        palette = palette_for("dark", accent)
        assert palette["accent"] == accent
        assert (palette["primary"] == baseline["primary"]) == (accent == "neutral")
        for role in roles:
            assert palette[role] == baseline[role]
            assert len(set(QColor(palette[role]).getRgb()[:3])) == 1


def test_system_theme_retains_preference_and_accent(tmp_path, monkeypatch):
    from PyQt6.QtCore import QSettings, Qt
    from PyQt6.QtWidgets import QApplication
    from wms.ui import theme
    from wms.ui.theme import T, accent_setting, apply_theme

    app = QApplication.instance()
    previous, accent = T.preference, T.c.get("accent", "mavi")
    hints = app.styleHints()
    path = str(tmp_path / "appearance.ini")
    settings = QSettings(path, QSettings.Format.IniFormat)
    monkeypatch.setattr(theme, "QSettings", lambda *_: QSettings(path, QSettings.Format.IniFormat))
    expected = {"light": "mor", "dark": "turuncu"}
    try:
        for name, color in expected.items():
            settings.setValue(accent_setting(name), color)
        apply_theme(app, "system")
        assert T.name == ("dark" if hints.colorScheme() == Qt.ColorScheme.Dark else "light")
        assert T.preference == "system" and T.c["accent"] == expected[T.name]
        apply_theme(app, "dark")
        hints.colorSchemeChanged.emit(Qt.ColorScheme.Light)
        assert (T.preference, T.name, T.c["accent"]) == ("dark", "dark", "turuncu")
        apply_theme(app, "light")
        assert T.c["accent"] == "mor"
    finally:
        apply_theme(app, previous, accent)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_all_pages_open(tmp_path, theme):
    from PyQt6.QtWidgets import QApplication
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, demo
    from wms.ui.base import Context
    from wms.ui.main_window import NAV, MainWindow
    from wms.ui.theme import apply_theme
    from sqlalchemy import select

    app = QApplication.instance() or QApplication([])
    apply_theme(app, theme)
    eng = make_engine(f"sqlite:///{tmp_path / 'u.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        demo.seed_demo(s)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    w = MainWindow(Context(eng, user), app)
    w.show()
    for item in NAV:
        w.go(item[0])
        app.processEvents()
    w.go("operations", {"op": "transfer_out", "product_id": 1, "qty": 2})
    app.processEvents()
    # global search: independent of Turkish characters; menu, operation, report, product, location
    gs = w.search
    gs.RECENT_KEY = "test/search_recent"                       # must not write to the user's real history
    from PyQt6.QtCore import QSettings
    QSettings("WarehouseManagement", "WMS").remove(gs.RECENT_KEY)
    titles = lambda q: [h[0] for h in gs.search(q)]
    gs._update("")                                             # empty box: quick actions
    assert gs._hits[0] is None and "Mal geldi" in [h[0] for h in gs._hits if h]
    gs._update("zzqx")                                         # no result: a non-selectable info row
    assert gs._hits == [None]
    gs._enter()
    assert "Kullanıldı" in titles("tuket")                    # old words still find it
    assert "Makineye göre kullanım" in titles("MAKİNE")
    assert any("480x18" in t for t in titles("bandi 480"))
    assert any("S5M" in t for t in titles("senkron kayış s5m"))
    assert "ANA:A1-1" in titles("ana:a1-1")
    assert "Hareketler" in titles("hareket")
    gs.setText("tüket")
    gs._update("tüket")
    gs._enter()
    app.processEvents()
    assert w.current == "area_ops" and w.pages["area_ops"].op == "issue"
    gs._update("6205")
    gs._enter()
    app.processEvents()
    assert w.current == "stock" and "6205" in w.pages["stock"].search.text() or \
        w.pages["stock"].search.text().startswith("RLM")
    gs._update("")
    assert [h[0] for h in gs._hits if h][0] != "Mal kabul"    # recently used at the top
    QSettings("WarehouseManagement", "WMS").remove(gs.RECENT_KEY)
    w.close()


@pytest.mark.parametrize("dedicated", [False, True])
def test_operations_area_flow(tmp_path, dedicated):
    """Via the Operations page: issue to area → usage & return; a typed source location is respected."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.base import KEY_ROLE, Context
    from wms.ui.pages.area_ops import AreaOpsPage
    from wms.ui.pages.operations import OperationsPage
    from PyQt6.QtCore import Qt

    app = QApplication.instance() or QApplication([])
    eng = make_engine(f"sqlite:///{tmp_path / 'a.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        from wms.services import maintenance as _mt
        _mt.save_machine(s, None, "Pres 3")
        pid = catalog.save_product(s, None, {"brand": "SKF", "code": "R-1", "name": "Rulman"}).id
        stock.receive(s, pid, 5, warehouse="KUCUK")                     # two packages: 5 and 10
        stock.receive(s, pid, 10, warehouse="KUCUK")
        if dedicated:
            other = catalog.save_product(s, None, {"brand": "Festo", "code": "FM-2", "name": "Aktüatör"}).id
            stock.receive(s, other, 3, warehouse="KUCUK")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = (AreaOpsPage if dedicated else OperationsPage)(Context(eng, user))
    page.show()

    page.open_with(op="area_out", product_id=pid, qty=10)
    assert page.op == "area_out"
    if dedicated:
        assert page.step_seg.current == "area_out"
        table = page.stable
        visible = lambda: [table.item(row, 0).data(KEY_ROLE) for row in range(table.rowCount())
                           if not table.isRowHidden(row)]
        page.f_brand.set_selected(["SKF"], emit=True)
        table.sortItems(1, Qt.SortOrder.AscendingOrder)
        assert visible() == [pid]
        page.f_brand.clear()
        page.wsearch.setText("FM-2")
        assert visible() == [other]
        page.wsearch.clear()
    else:
        assert page.grp_seg.current == "area"
    assert page.f_to.currentText() == "EKIPMAN:ALAN"
    page.f_from.setCurrentIndex(page.f_from.findData("KUCUK:STOK"))   # another row than the first in the list
    shown = lambda k: page.rows[k][1].isVisibleTo(page)
    assert not shown("ref") and not shown("who")      # issue to area: no machine / receiver / work order asked
    page.submit()
    assert page.err.text() == ""

    page.open_with(op="issue" if dedicated else "area_use", product_id=pid)
    assert shown("ref") and not shown("who")                  # consume: only machine · what for (drop-downs)
    page.f_qty.setValue(7)
    assert "Alanda: 10" in page.area_info.text()
    page.submit()
    assert "Makine" in page.err.text()                        # machine required for consumption
    page.f_ref.setText("Pres 3")
    page.f_note.setText("Periyodik bakım")
    page.submit()
    assert page.err.text() == ""
    page.open_with(op="area_close", product_id=pid)           # leftover 3 returned to the warehouse
    assert not shown("ref") and not shown("who")              # return: no machine / what for
    assert page.f_wh.currentData() == "KUCUK"
    page.f_qty.setValue(3)
    page.submit()
    assert page.err.text() == ""
    app.processEvents()
    page.close()

    with session_scope(eng) as s:
        bal = lambda a: stock.balance(s, pid, stock.get_location(s, a).id)
        assert (bal("KUCUK:STOK"), bal("EKIPMAN:ALAN")) == (8, 0)


def test_operations_typed_product_mismatch_is_rejected(tmp_path):
    """If text not in the list is typed into the product box, no operation is done with the previously selected product."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import func, select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import Movement, User
    from wms.services import auth, catalog
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'p.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        pid = catalog.save_product(s, None, {"brand": "SKF", "code": "R-1", "name": "Rulman"}).id
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="receive", product_id=pid, qty=3)
    assert not page.f_product.isEditable() and page.f_product.lineEdit() is None   # pick-only: nothing can be typed
    for box in (page.f_from, page.f_to, page.f_batch, page.f_shelf, page.f_ref):
        assert not box.isEditable()
    page.close()
    app.processEvents()
    with session_scope(eng) as s:
        assert s.scalar(select(func.count()).select_from(Movement)) == 0


def test_operator_cancels_own_operation_from_operations_page(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'c.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "operator", "Görevli", "OPERATOR", "operator123")
        pid = catalog.save_product(s, None, {"brand": "X", "code": "YAG-1", "name": "Yağ", "unit": "litre"}).id
        stock.receive(s, pid, 5, user="baskasi")
        stock.generate_locations(s, "ANA", ["A"], 1, 1)  # a shelf exists: the operator's receipt suggests it
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "operator")))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="receive", product_id=pid)
    assert page.f_qty.decimals() == 3                    # litre: decimals can be entered
    page.f_qty.setValue(2.25)
    page.submit()
    assert page.err.text() == ""
    assert page.label_panel.isVisibleTo(page) and len(page.label_panel.lots) == 1   # new lot → label panel
    page.label_panel.per_box.setValue(1)                 # 1 l containers: 1 + 1 + 0.25 → 3 labels, total 2.25
    its = page.label_panel.items()
    assert [x["qty_text"] for x in its] == ["1 litre", "1 litre", "0,25 litre"]
    assert page.done_undo.isVisibleTo(page)
    page._undo_last()                                    # "Undo" in the confirmation banner
    page.close()
    app.processEvents()
    with session_scope(eng) as s:
        assert stock.balance(s, pid, stock.get_location(s, "ANA:GIRIS").id) == 5


def test_operations_with_qr_labels(tmp_path, monkeypatch):
    """With QR: the same label twice at goods receipt → quantity adds up; on issue the lot is selected with its location."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, labels, stock
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'q.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        from wms.services import maintenance as _mt
        _mt.save_machine(s, None, "Hat 2")
        cat = catalog.save_category(s, None, "Konveyör bandı", [])
        p = catalog.save_product(s, None, {"brand": "ABC", "code": "L480", "name": "Bant", "category_id": cat.id})
        pid, sku = p.id, p.sku
        stock.add_location(s, "ANA:A1-1")
        stock.receive(s, pid, 4, batch="ESKI", user="admin")
        stock.putaway(s, pid, 4, "ANA:GIRIS", "ANA:A1-1", user="admin")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    assert sku == "KNV-0001"
    from PyQt6.QtWidgets import QMessageBox      # large-quantity / issue-from-receiving warnings are confirmed
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    page = OperationsPage(Context(eng, user))
    page.show()

    warns = []
    page.ctx.toast.connect(lambda m, k: warns.append((k, m)))
    page.open_with(op="receive")
    for _ in range(2):                                    # two boxes of 20 (product label)
        page.scan.setText(labels.item_payload(sku, "ELLE", 20, maker="L480"))
        page.on_scan()
    assert page.f_product.currentData() == pid and page.f_qty.value() == 40
    assert not any(k == "warning" for k, _ in warns)      # maker code same as the record: no warning
    assert "2 etiket" in page.scan_info.text()
    assert page._batch_value() is None and not page.f_batch.isEnabled()   # the system assigns the lot code
    page.submit()
    assert page.err.text() == ""
    with session_scope(eng) as s:
        gid = stock.get_location(s, "ANA:GIRIS").id
        [(lot, q)] = stock.batches_at(s, pid, gid)
        assert lot and q == 40                               # add stock: the package gets its lot code at receipt
    assert page.label_panel.lots and page.label_panel.lots[0]["batch"] == lot       # the package's label is ready
    assert lot in page.label_panel.items()[0]["payload"]

    # putaway: a product label is not enough — the package's lot label is scanned; quantity is the whole package
    page.open_with(op="putaway")
    page.scan.setText(f"{sku}&L480&&25")
    page.on_scan()
    assert page._batch_value() is None and not page.go.isEnabled()                 # no lot: no save
    page.scan.setText(lot)
    page.on_scan()
    assert page._from_addr() == "ANA:GIRIS" and page._batch_value() == lot and page.f_qty.value() == 40
    page.scan.setText("L|ANA:A1-1")
    page.on_scan()
    assert page.f_to.currentText() == "ANA:A1-1" and page.f_to.findText("ANA:GIRIS") < 0
    page.submit()
    assert page.err.text() == ""
    with session_scope(eng) as s:
        a11 = stock.get_location(s, "ANA:A1-1").id
        assert stock.balance(s, pid, gid) == 0                                     # the whole package went to the shelf
        assert stock.balance(s, pid, a11, lot) == 40

    page.open_with(op="issue")
    page.scan.setText(f"{sku}&BASKA-KOD&{lot}&5")         # label of the lot assigned by the system, maker code differs
    page.on_scan()
    assert page._from_addr() == "ANA:A1-1"                # the lot's location was selected automatically
    assert page._batch_value() == lot and page.f_qty.value() == 5
    assert any(k == "warning" and "BASKA-KOD" in m for k, m in warns)   # selected by stock code but warned
    page.f_ref.setText("Hat 2")
    page.submit()
    assert page.err.text() == ""
    page.close()
    app.processEvents()
    with session_scope(eng) as s:
        assert stock.balance(s, pid, a11, lot) == 35                               # the 5 consumed came off that lot
        assert stock.balance(s, pid, a11, "ESKI") == 4


def test_users_page_actions(tmp_path, monkeypatch):
    """Administrator: select a locked user → unlock; deactivate / delete-self buttons disabled; tabs open."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.pages.users import UsersPage

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'u2.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        auth.create_user(s, "ali", "Ali", "OPERATOR", "ali123456")
    with session_scope(eng) as s:
        for _ in range(5):
            try:
                auth.authenticate(s, "ali", "yanlis999")
            except auth.AuthError:
                pass
        me = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    page = UsersPage(Context(eng, me))
    page.show()
    page.refresh()
    rows = {page.utable.item(r, 0).text().split()[0]: r for r in range(page.utable.rowCount())}
    page.utable.selectRow(rows["admin"])
    assert not page.b_toggle.isEnabled() and not page.b_delete.isEnabled()
    page.utable.selectRow(rows["ali"])
    assert page.b_unlock.isEnabled() and "Kilitli" in [page.d_status.itemAt(i).widget().text()
                                                       for i in range(page.d_status.count()) if page.d_status.itemAt(i).widget()]
    page.unlock()
    page.refresh()
    assert not page.users[page._selected()["id"]]["locked"]
    page.toggle_active()                                   # ali'yi pasife al
    page.refresh()
    assert {u["username"]: u for u in page.users.values()}["ali"]["status"] == "Pasif"
    for key in ("roles", "audit", "users"):
        page.seg.set_current(key)
        app.processEvents()
    page.seg.set_current("audit")                          # the Audit log page, embedded
    app.processEvents()
    assert page.acard.table.rowCount() > 0
    page.close()


def test_qr_is_drawn_module_by_module():
    """The drawn QR is module by module identical to the qrcode matrix (scanners read it correctly)."""
    from PyQt6.QtGui import QColor, QImage, QPainter
    from wms.ui import label_render as lr
    payload = "KNV-0002|261104-01|20"
    m = lr._qr_matrix(payload)
    n, cell = len(m), 6
    side = (n + 8) * cell
    img = QImage(side, side, QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    lr.draw_qr(p, 0, 0, side, payload)
    p.end()
    for r in range(n + 8):
        for c in range(n + 8):
            dark = QColor(img.pixel(c * cell + cell // 2, r * cell + cell // 2)).lightness() < 128
            expected = 4 <= r < n + 4 and 4 <= c < n + 4 and m[r - 4][c - 4]
            assert dark == expected, (r, c)


def test_label_pdf_pages(tmp_path):
    from wms.services import label_templates as lt
    from wms.ui import label_render as lr
    from wms.ui.label_designer import SAMPLE
    items = [SAMPLE] * 12
    assert lr.save_pdf(str(tmp_path / "a.pdf"), lt.PRESETS[0], items) == 2          # 10 per page
    assert lr.save_pdf(str(tmp_path / "b.pdf"), lt.PRESETS[0], items, start_at=9) == 3   # 9 empty + 12
    assert lr.save_pdf(str(tmp_path / "c.pdf"), lt.PRESETS[4], items) == 12         # roll: one page per label
    assert (tmp_path / "c.pdf").stat().st_size < 200_000


def test_reports_page_exports(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, demo
    from wms.services.report_export import to_excel
    from wms.ui.base import Context
    from wms.ui.pages.reports import ReportsPage, save_pdf

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        demo.seed_demo(s)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = ReportsPage(Context(eng, user))
    page.show()
    page.refresh()
    for i in range(page.list.count()):
        page.list.setCurrentRow(i)
        app.processEvents()
        assert page.report is not None and page.table.columnCount() == len(page.report.columns)
        to_excel(page.report, str(tmp_path / f"r{i}.xlsx"))
        save_pdf(page.report, str(tmp_path / f"r{i}.pdf"))
    assert (tmp_path / "r0.pdf").stat().st_size > 5000
    pack = page.build_pack(str(tmp_path / "paket.xlsx"))
    assert pack.endswith("paket.xlsx")
    # table: copy (TSV pasteable into Excel) and export to Excel
    t = page.table
    tsv = t.as_tsv([0]).splitlines()
    assert tsv[0].split("\t") == t.headers() and len(tsv) == 2
    assert t.export_excel(str(tmp_path / "tablo.xlsx")).endswith("tablo.xlsx")
    page.close()


def test_label_designer_printer_settings(engine):
    from PyQt6.QtWidgets import QApplication
    from wms.db import session_scope
    from wms.services import auth, label_templates as lt
    from wms.ui.base import Context
    from wms.ui.label_designer import LabelDesigner
    with session_scope(engine) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        user = auth.user_dict(auth.authenticate(s, "admin", "admin12345") and
                              s.scalar(__import__("sqlalchemy").select(__import__("wms.models", fromlist=["User"]).User)))
    d = LabelDesigner(Context(engine, user), lt.PRESETS[2])
    assert not d.pbox.isHidden()                                  # roll: printer settings visible
    assert d.settings_tabs.isTabVisible(d.print_tab) and not d.preview_tabs.isTabVisible(1)
    d.rotate.setCurrentIndex(d.rotate.findData(180))
    d.ox.setValue(1.5)
    d.method.setCurrentIndex(d.method.findData("zpl"))
    t = d._collect()
    assert (t.rotate, t.offset_x_mm, t.method, t.thermal) == (180, 1.5, "zpl", True)
    assert "ZPL" in d.info.text()
    d.sheet.setCurrentIndex(0)                                    # A4: printer settings hidden
    assert d.pbox.isHidden()
    assert not d.settings_tabs.isTabVisible(d.print_tab) and d.preview_tabs.isTabVisible(1)
    assert not d.sheet_pic.pixmap().isNull()
    d.show()
    for sheet in ("A4", "roll"):
        d.sheet.setCurrentIndex(d.sheet.findData(sheet))
        for width in (760, 1060):
            d.resize(width, 690)
            for index in range(d.settings_tabs.count()):
                if not d.settings_tabs.isTabVisible(index):
                    continue
                d.settings_tabs.setCurrentIndex(index)
                QApplication.processEvents()
                scroll = d.settings_tabs.currentWidget()
                assert scroll.widget().width() <= scroll.viewport().width(), (sheet, width, index)
            assert d.pic.pixmap().width() <= d.pic.width()
    d.close()


def test_no_qt_font_warnings(tmp_path):
    """No negative / zero point-size warning while drawing (when the style sheet gives a pixel size, pointSizeF() = -1)."""
    from PyQt6.QtCore import qInstallMessageHandler
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, demo
    from wms.ui.base import Context, make_table
    from wms.ui.main_window import NAV, MainWindow
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'f.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        demo.seed_demo(s)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    msgs = []
    old = qInstallMessageHandler(lambda mode, ctx, text: msgs.append(text))
    try:
        w = MainWindow(Context(eng, user), app)
        w.resize(1400, 900)
        w.show()
        for item in NAV:
            w.go(item[0])
            app.processEvents()
            w.grab()
        w.search.RECENT_KEY = "test/font_recent"
        for q in ("", "kul", "670", "zzqx"):
            w.search._update(q)
            app.processEvents()
            w.search.grab()
            w.search.popup.grab()
        t = make_table(["A"])
        t.resize(200, 120)
        t.show()
        app.processEvents()
        t.grab()
        t.close()
        w.ctx.fail("deneme hatası", action=("Aç", lambda: None))
        w.ctx.ok("deneme")
        app.processEvents()
        for c in w.toasts.cards:
            c.grab()
        w.bell.grab()
        w.notif_panel.popup_at(w.bell)
        w.notif_panel.grab()
        w.notif_panel.close()
        w.close()
    finally:
        qInstallMessageHandler(old)
    bad = [m for m in msgs if "Point size" in m or "Pixel size" in m]
    assert not bad, bad[:3]


def test_kpi_and_empty_table_render():
    from PyQt6.QtWidgets import QApplication
    from wms.ui.base import make_table
    from wms.ui.widgets import KpiCard
    k = KpiCard("Deneme", "box")
    k.set("1.250", "alt")
    assert k.value.text() == "1.250"                               # no animation headless: final value
    k.set("3,5 kg")
    assert k.value.text() == "3,5 kg"
    t = make_table(["A", "B"])
    t.resize(300, 200)
    t.show()
    QApplication.instance().processEvents()
    assert t.grab().deviceIndependentSize().width() == 300         # logical pixels at every Windows scale
    t.close()


def test_operations_summary_guides_user(tmp_path):
    """Summary box: missing information → save disabled; insufficient stock → disabled with the reason; ready → enabled."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 's.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        pid = catalog.save_product(s, None, {"brand": "X", "code": "P", "ifs": "1-02-03-00000-00001"}).id
        stock.add_location(s, "ANA:A1-1")
        stock.receive(s, pid, 5)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="transfer")
    assert page.f_product.findData(pid) < 0               # only in receiving: not in the Move list (that is Putaway's job)
    page.open_with(op="putaway")
    assert page._summary()[1] == "need" and not page.go.isEnabled()
    page.f_product.setCurrentIndex(page.f_product.findData(pid))
    assert "parti etiketini" in page._summary()[0] and not page.go.isEnabled()   # never without a selected lot
    page.f_batch.setCurrentIndex(1)                                            # paketin partisi
    assert page.f_qty.value() == 5 and page.f_qty.isReadOnly()                 # quantity = the whole package
    assert page.f_to.findText("ANA:GIRIS") < 0
    assert page.f_to.count() == 1 and page.f_to.currentText() == "ANA:A1-1"   # the only shelf: selected automatically
    text, tone = page._summary()
    assert tone == "ok" and "partinin tamamı" in text and page.go.isEnabled()
    page.submit()
    assert page.done.isVisibleTo(page) and page._last_mid is not None
    page.close()
    app.processEvents()


def test_operations_warnings_need_confirmation(tmp_path, monkeypatch):
    """Issue without shelving + below critical level: yellow warning; not saved without confirmation."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import func, select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import Movement, User
    from wms.services import auth, catalog, stock
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'w.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        from wms.services import maintenance as _mt
        _mt.save_machine(s, None, "Pres 1")
        pid = catalog.save_product(s, None, {"brand": "X", "code": "W"}).id
        stock.receive(s, pid, 5)
        stock.set_rule(s, pid, "ANA", 3, 10)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="issue", product_id=pid, qty=2)
    assert page._summary()[1] == "need"                # cannot be saved without a machine / line
    page.f_ref.setText("Pres 1")
    text, tone = page._summary()
    assert tone == "warn" and "rafa yerleştirilmemiş" in text and "kritik" in text and page.go.isEnabled()
    assert page.go.text() == "Uyarılara rağmen kaydet"       # no dialog: the warning is on screen, pressing confirms
    page.submit()
    count = lambda: session_scope(eng)
    with count() as s:
        assert s.scalar(select(func.count()).select_from(Movement).where(Movement.type == "ISSUE")) == 1
    page.f_qty.setValue(2)                                   # the same operation again right away: the first press stops
    page.submit()
    assert "tekrar basın" in page.err.text()
    with count() as s:
        assert s.scalar(select(func.count()).select_from(Movement).where(Movement.type == "ISSUE")) == 1
    page.submit()                                            # second press: a deliberate second record
    with count() as s:
        assert s.scalar(select(func.count()).select_from(Movement).where(Movement.type == "ISSUE")) == 2
    page.close()
    app.processEvents()


def test_receive_to_shelf_and_direct_transfer(tmp_path):
    """Goods receipt straight to the shelf; move between warehouses in one step (no waiting place); critical stock banner."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'd.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        pid = catalog.save_product(s, None, {"brand": "X", "code": "D"}).id
        for a in ("ANA:A1-1", "KUCUK:STOK"):
            stock.add_location(s, a)
        stock.set_rule(s, pid, "KUCUK", 2, 6)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    w = MainWindow(Context(eng, user), app)
    w.show()
    assert w.alert.isVisibleTo(w)                              # 0 ≤ min 2 in the line-side store: warning banner
    w.go("operations", {"op": "receive", "product_id": pid, "qty": 10})
    page = w.pages["operations"]
    page.submit()                                              # add stock → receiving area
    assert page.err.text() == "" and page.label_panel.isVisibleTo(page)
    page.open_with(op="putaway", product_id=pid, qty=10)       # putaway → shelf
    page.f_to.setCurrentIndex(page.f_to.findText("ANA:A1-1"))
    assert page.f_to.findText("KUCUK:STOK") < 0                # putaway to shelves in the same warehouse
    page.submit()
    assert "parti" in page.err.text()                          # no save without a selected lot
    assert not page.rows["qty"][1].isVisibleTo(page)           # no quantity box: the whole lot
    page.f_batch.setCurrentIndex(1)
    page.submit()
    assert page.err.text() == ""
    page.open_with(op="transfer", product_id=pid, qty=4)
    page.f_from.setCurrentIndex(page.f_from.findData("ANA:A1-1"))
    page.f_to.setCurrentIndex(page.f_to.findText("KUCUK:STOK"))
    assert "ana → küçük" in page._summary()[0]
    page.submit()
    assert page.err.text() == ""
    app.processEvents()
    with session_scope(eng) as s:
        k = stock.get_location(s, "KUCUK:STOK").id
        assert stock.balance(s, pid, k) == 4 and stock.in_transit(s, pid) == 0   # nothing waiting in transit
    assert not w.alert.isVisibleTo(w)                          # line-side store 4 > min 2 × 1.5: warning cleared
    w.close()


def test_first_receipt_of_unknown_product_and_new_shelf(tmp_path, monkeypatch):
    """An unknown scan leaves receipt empty; the user creates the product explicitly and receives it."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, stock
    from wms.ui import dialogs
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage

    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'n.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))

    def fake_exec(dlg):                                   # as if a username was typed and Save pressed
        dlg.name.setText("Yeni kayış")
        dlg.save()
        assert "Kategori seçin" in dlg.err.text()                   # name + category are enough: no IFS code, brand
        from wms.services import catalog
        with session_scope(eng) as s:
            cid = catalog.save_category(s, None, "Kayış", [], "KYS").id
        dlg.category.addItem("Kayış", cid)
        dlg.category.setCurrentIndex(dlg.category.count() - 1)
        dlg.save()
        return dlg.result() == 1 or dlg.saved_id is not None
    monkeypatch.setattr(dialogs.ProductDialog, "exec", fake_exec)
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="receive")
    assert not page.f_to.isVisibleTo(page)                # add stock: the package goes into the receiving area
    page.scan.setText("8690000012345")                    # unregistered barcode
    page.on_scan()
    assert page.f_product.currentData() is None and page.scan_info.text() == "Ürün bulunamadı"
    page.new_product()
    assert page.f_product.currentData() is not None and page.f_product.currentText().startswith("KYS-0001")
    page.f_qty.setValue(12)
    assert "GIRIS" in page._summary()[0]
    assert page.f_shelf.count() == 0                      # empty warehouse: no shelf can be typed here…
    page.submit()
    assert "rafı yok" in page.err.text()
    with session_scope(eng) as s:                         # …it is created on the Locations page first
        stock.add_location(s, "ANA:A1-1")
    page.on_product()
    assert page.f_shelf.currentText() == "ANA:A1-1"       # the free shelf is suggested
    page.submit()
    assert page.err.text() == "" and page.label_panel.isVisibleTo(page)
    pid, lot = page.f_product.currentData(), page.label_panel.lots[0]["batch"]
    assert lot                                            # the package's lot code was assigned at receipt
    page.open_with(op="putaway")
    page.scan.setText(lot)                                # the package's lot label is scanned
    page.on_scan()
    assert page._from_addr() == "ANA:GIRIS" and page.f_qty.value() == 12
    assert page.f_to.currentText() == "ANA:A1-1"          # its assigned shelf is preselected (the only choice)
    page.submit()
    assert page.err.text() == ""
    with session_scope(eng) as s:
        loc = stock.get_location(s, "ANA:A1-1")
        assert loc.kind == "NORMAL" and stock.balance(s, pid, loc.id) == 12
    assert page.f_product.findData(pid) < 0               # fully put away: dropped from the putaway list
    page.close()
    app.processEvents()


def test_save_file_reports_locked_file():
    from wms.ui.base import Context
    ctx = Context(None, {"username": "x", "role": "ADMIN"})
    got = []
    ctx.toast.connect(lambda msg, kind: got.append(kind))

    def locked():
        raise PermissionError(13, "denied")
    assert ctx.save_file(locked, "ok") is False and got == ["error"]
    assert ctx.save_file(lambda: None, "ok") is True and got[-1] == "success"


@pytest.mark.parametrize("username,hidden", [
    ("admin", set()),
    ("muhendis", {"users", "settings", "web_admin"}),
    ("operator", {"rules", "users", "settings", "audit_log", "web_admin", "picklists",        # role
                  "labels", "addr_transfer", "reservations", "movements", "reports", "locations", "products",
                  "machines", "equipment"}),                                                       # short default menu
    ("izleyici", {"operations", "area_ops", "addr_transfer", "stock_adjust", "terminal", "rules", "labels", "users", "settings", "web_admin",
                  "audit_log", "picklists"}),
])
def test_role_navigation(tmp_path, username, hidden):
    """In every role only the permitted pages appear in the sidebar; they open on an empty database too."""
    from sqlalchemy import select

    from PyQt6.QtWidgets import QApplication
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.main_window import NAV, MainWindow
    from wms.ui.theme import apply_theme

    app = QApplication.instance() or QApplication([])
    apply_theme(app, "light")
    eng = make_engine(f"sqlite:///{tmp_path / 'role.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        for u, role in (("admin", "ADMIN"), ("muhendis", "ENGINEER"), ("operator", "OPERATOR"), ("izleyici", "VIEWER")):
            auth.create_user(s, u, u, role, f"{u}12345")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == username)))
    w = MainWindow(Context(eng, user), app)
    w.show()
    from wms.navigation import hosted_for
    assert set(w.nav_buttons) == {n[0] for n in NAV} - hidden - set(hosted_for(user))   # inside their host page
    for key in w.nav_buttons:
        w.go(key)
        app.processEvents()
    if "settings" in w.nav_buttons:                      # an old link to the web server opens its Settings section
        w.go("web_admin")
        app.processEvents()
        page = w.pages["settings"]
        assert w.current == "settings" and page.stack.currentWidget().widget() is page.web_page
        assert page.web_page.isVisible() and page.web_page.timer.isActive()
        w.go("stock")
        app.processEvents()
        assert not page.web_page.timer.isActive()        # it does not work in the background
    if "audit_log" in w.hosted:                          # the old links open the tab inside the host page
        w.go("audit_log")
        app.processEvents()
        assert w.current == "users" and w.pages["users"].seg.current == "audit"
    if "addr_transfer" in w.hosted:
        w.go("addr_transfer")
        app.processEvents()
        ops = w.pages["operations"]
        assert w.current == "operations" and ops.addr_page.isVisible() and not ops.scroll.isVisible()
        ops.grp_seg.set_current("in")                    # back to the steps: the form returns
        app.processEvents()
        assert ops.scroll.isVisible() and not ops.addr_page.isVisible()
    w.close()


def test_notifications_stack_merge_and_history(tmp_path):
    from datetime import datetime, timedelta
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    from wms.ui.notify import Notice, NotificationCenter, ago
    app = QApplication.instance()
    c = NotificationCenter()
    a = c.add(Notice("x", "error"))
    assert c.add(Notice("x", "error")) is a and a.count == 2 and len(c.items) == 1   # tekrar → ×2
    c.add(Notice("y", "success"))
    assert c.unread() == 2 and c.items[0].title == "Tamamlandı"
    c.mark_all_read()
    assert c.unread() == 0
    now = datetime(2026, 1, 5, 12, 0)
    assert ago(now, now) == "şimdi" and ago(now - timedelta(minutes=5), now) == "5 dk önce"

    eng = make_engine(f"sqlite:///{tmp_path / 'n.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Ad Soyad", "ADMIN", "Parola123!")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    w = MainWindow(Context(eng, user), app)
    w.show()
    hit = []
    for i in range(6):
        w.ctx.warn(f"uyarı {i}", action=("Git", lambda: hit.append(1)))
    w.ctx.ok("Yenilendi", keep=False)
    app.processEvents()
    assert len(w.toasts.active()) == 4                           # at most 4 cards
    assert len(w.notices.items) == 6                             # keep=False is not written to the history
    w.ctx.fail("aynı")
    w.ctx.fail("aynı")
    card = w.toasts.active()[-1]
    assert card.notice.count == 2 and card.counter.text() == "×2"
    w.toasts.active()[0]._run_action()
    assert hit == [1]
    assert w.notices.unread() == 7
    w.notif_panel.popup_at(w.bell)
    assert w.notices.unread() == 0
    w.notif_panel.close()
    w.toasts.clear()
    app.processEvents()
    assert w.toasts.active() == []
    w.close()


def test_app_icon(tmp_path):
    from wms.ui.app_icon import app_icon, write_ico
    ic = app_icon()
    assert not ic.isNull() and len(ic.availableSizes()) >= 5
    assert not ic.pixmap(32, 32).toImage().pixelColor(16, 16).alpha() == 0
    assert write_ico(tmp_path / "wms.ico") and (tmp_path / "wms.ico").stat().st_size > 1000


def test_label_history_dialog_reprints_pdf(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication, QFileDialog
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, label_jobs
    from wms.ui.base import Context
    from wms.ui.pages import labels as lp
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'h.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Ad Soyad", "ADMIN", "Parola123!")
        label_jobs.record(s, "admin", "silinmis sablon", "PRINT",
                          [{"kind": "location", "payload": "L|ANA:A1-1", "title": "ANA:A1-1"}])
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    ctx = Context(eng, user)
    got = []
    ctx.toast.connect(lambda m, k: got.append(k))
    monkeypatch.setattr(lp.QDesktopServices, "openUrl", lambda *a: True)
    out = tmp_path / "tekrar.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(out), ""))
    dlg = lp.LabelHistoryDialog(ctx)
    assert dlg.table.rowCount() == 1 and not dlg.print_btn.isEnabled()
    dlg.table.selectRow(0)
    assert dlg.print_btn.isEnabled()
    dlg.copies.setValue(2)
    dlg.save_pdf()
    assert out.exists() and "warning" in got and got[-1] == "success"     # no-template warning + success
    assert dlg.table.rowCount() == 2                                     # the reprint was written to the history too
    with session_scope(eng) as s:
        assert label_jobs.recent(s)[0]["count"] == 2
    dlg.close()
    app.processEvents()
    eng.dispose()


def test_selftest_passes(tmp_path):
    from wms.selftest import run
    rep = tmp_path / "st.txt"
    assert run(str(rep)) == 0
    assert "SONUÇ: BAŞARILI" in rep.read_text(encoding="utf-8")


def test_selftest_result_does_not_depend_on_the_output(tmp_path, monkeypatch):
    """The setup and the build read the exit code: output that cannot show Turkish letters, or is closed, must not turn
    a good result into an error, and a failed check must still be one."""
    import io
    import os
    import subprocess
    import sys
    from pathlib import Path

    from wms import selftest
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYTHONUTF8="0", PYTHONIOENCODING="cp1252")
    rep = tmp_path / "st.txt"
    for args in (["--selftest", "--report", str(rep)], ["--help"]):
        out = subprocess.run([sys.executable, str(root / "run.py"), *args], cwd=root, env=env, capture_output=True, timeout=300)
        assert out.returncode == 0 and b"UnicodeEncodeError" not in out.stderr, (
            rep.read_text(encoding="utf-8") if rep.is_file() else out.stderr[-600:]
        )
        assert out.stdout.strip()
    assert "SONUÇ: BAŞARILI" in rep.read_text(encoding="utf-8")              # the report keeps the letters

    strict = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")                # the check called without run.py
    closed = io.StringIO()
    closed.close()
    for stream in (strict, closed, None):
        monkeypatch.setattr(sys, "stdout", stream)
        assert selftest.run(str(rep)) == 0
    from wms.services import zpl
    monkeypatch.setattr(zpl, "render", lambda *a, **k: 1 / 0)
    monkeypatch.setattr(sys, "stdout", strict)
    assert selftest.run(str(rep)) == 1 and "SONUÇ: BAŞARISIZ" in rep.read_text(encoding="utf-8")


def test_transfer_target_list_excludes_source(tmp_path):
    """No second putaway to the same location: the source location is not in the target list, the list refreshes when the
    source changes; typing the same location by hand disables saving."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        p = catalog.save_product(s, None, {"brand": "X", "code": "K1", "name": "Kayış"})
        pid = p.id
        for a in ("ANA:A1-1", "ANA:A1-2", "ANA:A1-3"):
            stock.add_location(s, a)
        stock.set_product_addresses(s, pid, ["ANA:A1-1", "ANA:A1-2", "ANA:A1-3"])
        stock.receive(s, pid, 3, to_addr="ANA:A1-1", user="admin")
        stock.receive(s, pid, 2, to_addr="ANA:A1-2", user="admin")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    page.open_with(op="transfer", product_id=pid)
    targets = lambda: [page.f_to.itemText(i) for i in range(page.f_to.count())]
    src = page._from_addr()
    assert src in ("ANA:A1-1", "ANA:A1-2") and src not in targets() and "ANA:A1-3" in targets()
    other = "ANA:A1-2" if src == "ANA:A1-1" else "ANA:A1-1"
    assert other in targets()                    # a new lot can go on another shelf of the same product (merge)
    page.f_to.setCurrentText("ANA:A1-3")
    page.f_from.setCurrentIndex(page.f_from.findData(other))          # source changed → list refreshed
    assert other not in targets() and src in targets()
    assert page.f_to.currentText() == "ANA:A1-3"                       # a valid target was kept
    assert page.f_to.findText(other) < 0 and not page.f_to.isEditable()   # the source cannot be chosen or typed
    page.f_to.setCurrentText("ANA:A1-3")
    page.f_qty.setValue(1)
    assert page._summary()[1] in ("ok", "warn") and page.go.isEnabled()
    page.close()
    app.processEvents()
    eng.dispose()


def test_address_transfer_and_stock_adjust_pages(tmp_path, monkeypatch):
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import Movement, User
    from wms.services import auth, catalog, labels, stock
    from wms.ui.base import Context
    from wms.ui.pages.address_ops import AddressTransferPage
    from wms.ui.pages.counting import CountPage as StockAdjustPage
    app = QApplication.instance()
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    eng = make_engine(f"sqlite:///{tmp_path / 'a.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        a = catalog.save_product(s, None, {"brand": "X", "code": "A1", "name": "Kayış A"})
        b = catalog.save_product(s, None, {"brand": "X", "code": "B1", "name": "Rulman B"})
        c = catalog.save_product(s, None, {"brand": "X", "code": "C1", "name": "Sensör C"})
        pa, pb, pc = a.id, b.id, c.id
        for ad in ("ANA:A1-1", "ANA:A1-2"):
            stock.add_location(s, ad)
        lot_a = stock.receive(s, pa, 10, user="admin").batch          # ANA:GIRIS (main receiving area)
        stock.receive(s, pb, 4, user="admin")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    ctx = Context(eng, user)
    toasts = []
    ctx.notified.connect(lambda n: toasts.append(n))

    # ---- address transfer: from receiving to a shelf = putaway — packages move whole, no partial / unlotted ----
    with session_scope(eng) as s:
        stock.receive(s, pc, 2, batch="", user="admin")                      # old-style unlotted receiving stock
    page = AddressTransferPage(ctx)
    page.show()
    page.refresh()
    page.f_src.setCurrentIndex(page.f_src.findData("ANA:GIRIS"))
    assert len(page.rows) == 3 and page.f_dst.findData("ANA:GIRIS") < 0      # the source is not in the target list
    assert not page.go.isEnabled()
    loose = next(i for i, r in enumerate(page.rows) if not r["batch"])
    assert not (page.table.item(loose, 0).flags() & Qt.ItemFlag.ItemIsEnabled)   # an unlotted row cannot be selected
    assert all(sp.isReadOnly() for sp in page.spins)                          # quantity = the whole package
    ia = next(i for i, r in enumerate(page.rows) if r["batch"] == lot_a)
    page.scan.setText(labels.item_payload(page.rows[ia]["sku"], lot_a, 6, maker="A1"))
    page.on_scan()                                                           # label: row ticked, quantity 10
    assert page.spins[ia].value() == 10
    ib = next(i for i, r in enumerate(page.rows) if r["product_id"] == pb)
    page.table.item(ib, 0).setCheckState(Qt.CheckState.Checked)
    assert not page.f_src.isEditable() and not page.f_dst.isEditable() and not page.f_note.isEditable()   # pick-only
    assert not page.go.isEnabled()                                           # no target chosen yet
    page.f_dst.setCurrentIndex(page.f_dst.findData("ANA:A1-1"))
    assert page.go.isEnabled() and "kısmi" not in page.summary.text()
    page.submit()
    with session_scope(eng) as s:
        a11 = stock.get_location(s, "ANA:A1-1").id
        gir = stock.get_location(s, "ANA:GIRIS").id
        assert stock.balance(s, pa, a11) == 10 and stock.balance(s, pa, gir) == 0 and stock.balance(s, pb, a11) == 4
        assert stock.balance(s, pc, gir, "") == 2                            # unlotted stayed in receiving
        ops = {m.op_id for m in s.scalars(select(Movement).where(Movement.type.in_(["PUTAWAY", "BATCH_SPLIT"])))}
    assert len(ops) == 1                                                     # one operation
    ok = [n for n in toasts if n.kind == "success"][-1]
    assert ok.action and ok.action[0] == "Geri al"
    ok.action[1]()                                                           # undo → everything returns to the receiving area
    with session_scope(eng) as s:
        assert stock.balance(s, pa, gir) == 10 and stock.balance(s, pb, gir) == 4
    with session_scope(eng) as s:
        stock.move_address(s, "ANA:GIRIS", "ANA:A1-1", [(pa, lot_a, 10)], user="admin")
        with pytest.raises(stock.StockError, match="ikinci kez"):
            stock.move_address(s, "ANA:A1-1", "ANA:A1-1", [(pa, lot_a, 1)], user="admin")
        with pytest.raises(stock.StockError):                                # the lot is no longer in receiving
            stock.move_address(s, "ANA:GIRIS", "ANA:A1-2", [(pa, lot_a, 1)], user="admin")
    page.close()

    # ---- stock adjustment: a short, b surplus, c found (not in the system) ----
    adj = StockAdjustPage(ctx)
    adj.show()
    adj.refresh()
    adj.open_with(tab="say")
    assert adj.count_id is None and not adj.go.isEnabled()                   # no open count: cannot be counted
    adj.open_with(tab="ac")                                                  # the administrator opens the shelf for counting
    adj.refresh()
    r = next(i for i in range(adj.t_shelves.rowCount()) if adj.t_shelves.item(i, 0).text() == "ANA:A1-1")
    adj.t_shelves.selectRow(r)
    adj._open_selected()
    adj.open_with(tab="say")
    adj.refresh()
    assert adj.count_id and adj.addr == "ANA:A1-1"
    assert not adj.go.isEnabled() and "sayılmadı" in adj.summary.text()     # blind: count first
    adj.spins[0].setValue(8)                                                 # 10 → 8
    adj.f_new.setCurrentIndex(adj.f_new.findData(pc))
    adj.add_row()
    adj.spins[-1].setValue(3)
    assert adj.go.isEnabled()
    cid = adj.count_id
    adj.submit()
    with session_scope(eng) as s:
        a11 = stock.get_location(s, "ANA:A1-1").id
        assert stock.balance(s, pa, a11) == 10 and stock.balance(s, pc, a11) == 0     # no change without approval
        from wms.services import counting
        assert counting.approve(s, cid, "baska.muhendis")["applied"] == 2
    with session_scope(eng) as s:
        assert stock.balance(s, pa, a11) == 8 and stock.balance(s, pc, a11) == 3
        assert stock.verify_balances(s) == []
    adj.close()
    app.processEvents()
    eng.dispose()


def test_audit_dialog_and_startup_notice(tmp_path):
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.audit_dialog import AuditDialog
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'ad.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        p = catalog.save_product(s, None, {"brand": "X", "code": "K"})
        stock.add_location(s, "ANA:A1-1")
        stock.receive(s, p.id, 5, batch="", user="admin")
        stock.receive(s, p.id, 5, to_addr="ANA:A1-1", user="admin")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    w = MainWindow(Context(eng, user), app)
    w.show()
    w._startup_audit()                                         # runs in the background: wait for the result
    import time
    end = time.time() + 15
    while not w.notices.items and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    n = w.notices.items[0]
    assert n.title == "Olası hata denetimi" and n.kind == "warning" and n.action[0] == "Ayrıntıları gör"
    dlg = AuditDialog(w.ctx, w)
    assert dlg.table.rowCount() >= 1 and "uyarı" in dlg.head.text()
    out = tmp_path / "d.xlsx"
    assert dlg.table.export_excel(str(out)) and out.exists()
    dlg.close()
    w.close()
    app.processEvents()
    eng.dispose()


def test_operation_product_lists_are_scoped(tmp_path):
    """For putaway only items in receiving, for take back from area only items in the area, for issue only items with stock."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, labels, stock
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'sc.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        a, b, c = (catalog.save_product(s, None, {"brand": "X", "code": k}) for k in ("A", "B", "C"))
        stock.add_location(s, "ANA:A1-1")
        stock.receive(s, a.id, 5, batch="", user="admin")                    # a: in receiving
        stock.receive(s, b.id, 4, to_addr="ANA:A1-1", user="admin")          # b: rafta
        stock.add_location(s, "KUCUK:STOK")
        stock.relocate(s, b.id, 1, "ANA:A1-1", "KUCUK:STOK", user="admin")   # flow: main → line-side → area
        stock.to_area(s, b.id, 1, "KUCUK:STOK", user="admin", ref="Hat")     # b: 1 alanda
        ids = (a.id, b.id, c.id)
        skus = (a.sku, b.sku, c.sku)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = OperationsPage(Context(eng, user))
    page.show()
    got = []
    page.ctx.toast.connect(lambda m, k: got.append((k, m)))
    listed = lambda: {page.f_product.itemData(i) for i in range(page.f_product.count())}
    page.open_with(op="putaway")
    assert listed() == {ids[0]} and "girişte 5" in page.f_product.itemText(0)
    assert page.grp_seg.buttons["main"].text().endswith("· 1")              # waiting count on the "2 · Adresleme" step
    page.scan.setText(labels.item_payload(skus[1], "", 1, maker="B"))        # b, which is on the shelf, was scanned
    page.on_scan()
    assert got and got[-1][0] == "error" and "giriş alanında yok" in got[-1][1]
    assert page.f_product.currentData() != ids[1]
    page.open_with(op="area_close")
    assert listed() == {ids[1]}
    page.open_with(op="issue")
    assert listed() == {ids[0], ids[1]}                                      # c has no stock
    page.f_product.setCurrentIndex(page.f_product.findData(ids[1]))
    assert page.f_from.itemData(0) == "EKIPMAN:ALAN"                         # consume: area first
    assert page.wtable.rowCount() == 1                                       # items in the area on the side
    page.f_qty.setValue(1)
    page.submit()                                                            # consume from area: machine is asked
    assert "Makine" in page.err.text()
    with session_scope(eng) as s:
        from wms.services import maintenance as _mt
        _mt.save_machine(s, None, "Hat 1")
    page.refresh()
    page.f_ref.setText("Hat 1")
    page.submit()
    assert page.err.text() == ""
    assert page.wtable.rowCount() == 0                                       # list refreshed by the operation
    assert all(page.f_from.itemData(i) != "EKIPMAN:ALAN" for i in range(page.f_from.count()))
    with session_scope(eng) as s:
        assert stock.balance(s, ids[1], stock.get_location(s, "EKIPMAN:ALAN").id) == 0
        assert stock.verify_balances(s) == []
    page.open_with(op="transfer")
    assert listed() == {ids[1]}                                              # a in receiving: Putaway's job
    assert all(page.f_to.itemText(i) != "ANA:GIRIS" for i in range(page.f_to.count()))
    page.open_with(op="return_use")                                          # old name → Return from area
    assert page.op == "area_close" and listed() == set()                     # nothing left in the area
    page.open_with(op="receive")
    assert listed() == set(ids)                                              # add stock: all
    page.open_with(op="putaway", product_id=ids[2])                          # navigation: the wrong product is not selected
    assert page.f_product.currentData() is None and got[-1][0] == "warning"
    page.close()
    app.processEvents()
    eng.dispose()


def test_defined_addresses_and_lot_scan_in_ui(tmp_path):
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.base import Context
    from wms.ui.pages.address_ops import AddressTransferPage
    from wms.ui.pages.operations import OperationsPage
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'dl.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        a = catalog.save_product(s, None, {"brand": "X", "code": "A"})
        b = catalog.save_product(s, None, {"brand": "X", "code": "B"})
        for ad in ("ANA:A1-1", "ANA:A1-2", "ANA:A1-3"):
            stock.add_location(s, ad)
        stock.set_product_addresses(s, a.id, ["ANA:A1-1", "ANA:A1-3"])
        stock.set_product_addresses(s, b.id, ["ANA:A1-2", "ANA:A1-3"])
        stock.receive(s, a.id, 5, user="admin")
        lot_a = stock.putaway(s, a.id, 5, "ANA:GIRIS", "ANA:A1-1", user="admin").batch
        stock.receive(s, b.id, 3, user="admin")
        aid, bid = a.id, b.id
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    ctx = Context(eng, user)
    page = OperationsPage(ctx)
    page.show()
    targets = lambda box: {box.itemText(i).split()[0] for i in range(box.count())}
    page.open_with(op="putaway", product_id=bid)
    assert targets(page.f_to) == {"ANA:A1-2", "ANA:A1-3"}                     # only b's assigned shelves
    assert "Tanımlı adres:" in page.pinfo.text() and "ANA:A1-2" in page.pinfo.text()
    page.f_batch.setCurrentIndex(1)                                            # paketin partisi
    assert page.f_to.findText("ANA:A1-1") < 0 and not page.f_to.isEditable()   # an unassigned shelf cannot be typed
    page.open_with(op="transfer")
    page.scan.setText(lot_a)                                                   # lot code only
    page.on_scan()
    assert page.f_product.currentData() == aid and page._from_addr() == "ANA:A1-1"
    assert page._batch_value() == lot_a and page.f_qty.value() == 5
    assert targets(page.f_to) == {"ANA:A1-3", "KUCUK:STOK"}                                  # excluding the source, a's assigned one
    page.close()

    tr = AddressTransferPage(ctx)
    tr.show()
    tr.refresh()
    tr.scan.setText(lot_a)                                                     # the source is found automatically
    tr.on_scan()
    assert tr._addr(tr.f_src) == "ANA:A1-1"
    assert tr.table.item(0, 0).checkState() == Qt.CheckState.Checked
    assert {tr.f_dst.itemData(i) for i in range(tr.f_dst.count())} == {"ANA:A1-3", "KUCUK:STOK"}
    tr.close()
    app.processEvents()
    eng.dispose()


def test_global_search_popup_behaves(tmp_path):
    """Search list: as tall as its content, focus stays in the box, ↑/↓ skip headers, the typed text does not change,
    Enter selects, Esc closes."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QKeyEvent
    from PyQt6.QtCore import QEvent
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, demo
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'g.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        demo.seed_demo(s)
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    w = MainWindow(Context(eng, user), app)
    w.resize(1400, 900)
    w.show()
    gs = w.search
    gs.RECENT_KEY = "test/popup_recent"
    gs._update("")                                            # empty: headers + quick actions
    assert gs.popup.isVisible()
    rows = gs.model.rowCount()
    need = sum(gs.popup.sizeHintForRow(r) for r in range(rows))
    assert gs.popup.height() >= min(need, gs.popup.MAX_H - 20)    # does not open too short (it used to size by the first row)
    assert gs._hits[gs.popup.currentIndex().row()] is not None    # header not selected
    gs.setText("kay")
    gs._update("kay")
    picked = []
    gs.chosen.connect(lambda p, k: picked.append((p, k)))
    first = gs.popup.currentIndex().row()
    gs.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Down, Qt.KeyboardModifier.NoModifier))
    assert gs.popup.currentIndex().row() != first and gs.text() == "kay"   # text unchanged
    gs.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Up, Qt.KeyboardModifier.NoModifier))
    assert gs.popup.currentIndex().row() == first
    gs._enter()
    assert picked and not gs.popup.isVisible()
    gs._update("")
    gs.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
    assert not gs.popup.isVisible()
    w.close()
    app.processEvents()
    eng.dispose()


def test_user_menu_opens_upward_and_notification_panel(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication, QMenu
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    app = QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'm.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Ad Soyad", "ADMIN", "admin12345")
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    w = MainWindow(Context(eng, user), app)
    w.resize(1400, 900)
    w.show()
    app.processEvents()
    shown = {}
    monkeypatch.setattr(QMenu, "exec", lambda self, pos: shown.update(pos=pos, actions=[a.text() for a in self.actions()]))
    w._user_menu(w.user_menu_btn)
    btn_top = w.user_menu_btn.mapToGlobal(w.user_menu_btn.rect().topLeft()).y()
    assert shown["pos"].y() < btn_top                                   # opens above the button
    assert "Çıkış yap" in shown["actions"] and any("Klavye" in a for a in shown["actions"])
    # notification panel: as tall as its content, removing one by one, groups
    w.ctx.ok("bir")
    w.ctx.warn("iki")
    panel = w.notif_panel
    panel.popup_at(w.bell)
    assert 160 <= panel.height() <= panel.MAX_H and panel.set_btn.isVisibleTo(panel)
    n = len(w.notices.items)
    w.notices.remove(w.notices.items[0])
    panel.populate()
    assert len(w.notices.items) == n - 1
    w.notices.clear()
    panel.populate()
    assert 160 <= panel.height() <= 260                                   # empty state: short, no gaps
    panel.close()
    w.close()
    app.processEvents()
    eng.dispose()


def test_no_stray_windows_on_navigation(tmp_path):
    """During page switches no widget may briefly open as a separate window (making a parentless widget visible)."""
    from PyQt6.QtCore import QEvent, QObject
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, demo
    from wms.ui.base import Context
    from wms.ui.main_window import NAV, MainWindow

    app = QApplication.instance() or QApplication([])
    eng = make_engine(f"sqlite:///{tmp_path / 'f.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        demo.seed_demo(s)
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    stray = []

    class Spy(QObject):
        def eventFilter(self, o, e):
            if (e.type() == QEvent.Type.Show and o.isWidgetType() and o.isWindow()
                    and o.windowType().name in ("Widget", "Window") and type(o).__name__ != "MainWindow"):
                stray.append(f"{type(o).__name__}:{o.objectName()} {getattr(o, 'text', lambda: '')()[:30]}")
            return False

    spy = Spy()
    app.installEventFilter(spy)
    try:
        w = MainWindow(Context(eng, user), app)
        w.show()
        for item in NAV:
            w.go(item[0])
            app.processEvents()
        w.close()
    finally:
        app.removeEventFilter(spy)
    assert stray == [], f"ayrı pencere olarak çakan bileşenler: {stray}"


def test_product_info_page(tmp_path, monkeypatch):
    """Products → Ürün bilgisi (button / double-click): identity, photo box, stock per warehouse, location × lot in the
    flow order (main → line-side → area), rules, recent movements; never a price (user, 2026-11-18)."""
    from PIL import Image
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QDialog
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, maintenance, product_sheet, stock
    from wms.ui import product_parts
    from wms.ui.base import Context
    from wms.ui.pages.products import ProductsPage
    from wms.ui.product_info import ProductInfoDialog
    QApplication.instance()
    eng = make_engine(f"sqlite:///{tmp_path / 'pi.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        pid = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman", "price": 99.5}).id
        for a in ("ANA:A1-1", "KUCUK:STOK"):
            stock.add_location(s, a)
        stock.receive(s, pid, 10, user="admin")
        stock.putaway(s, pid, 10, "ANA:GIRIS", "ANA:A1-1", user="admin")
        stock.relocate(s, pid, 4, "ANA:A1-1", "KUCUK:STOK", user="admin")
        stock.to_area(s, pid, 1, "KUCUK:STOK", user="admin", ref="Pres 3")
        stock.set_rule(s, pid, "KUCUK", 5, 8)
        for name, line, station in (("Pres <3>", "Hat 2", "1. istasyon"), ("Fırın", "Hat 1", "")):
            m = maintenance.save_machine(s, None, name, line, user="admin", station=station)
            maintenance.set_machine_parts(s, m.id, [pid])
        monkeypatch.setattr(maintenance, "PHOTO_DIR", tmp_path / "foto")
        pic = tmp_path / "p.png"
        Image.new("RGB", (640, 480), "navy").save(pic)
        maintenance.set_photo(s, pid, pic)
        d = product_sheet.sheet(s, pid)
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    assert d["totals"] == {"ANA": 6, "KUCUK": 3, "area": 1, "transit": 0, "quarantine": 0, "all": 10}
    assert [r["wh"] for r in d["stock"]] == ["ANA", "KUCUK", "EKIPMAN"]                # flow order
    assert d["recent"][0]["type"] == "AREA_OUT" and "price" not in d["product"]       # no cost anywhere
    assert not any(r["type"] in product_sheet.BOOKKEEPING for r in d["recent"])
    dlg = ProductInfoDialog(Context(eng, user), pid)
    dlg.show()
    assert dlg.correct_btn is not None and dlg.correct_btn.isEnabled()
    from urllib.parse import parse_qs, urlsplit

    from PyQt6.QtGui import QDesktopServices

    opened_urls = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened_urls.append(url) or True)
    dlg.research_btn.click()
    assert parse_qs(urlsplit(bytes(opened_urls[-1].toEncoded()).decode("ascii")).query) == {
        "q": ['SKF "6204" datasheet'],
    }
    assert dlg.sku.text() == (d["product"]["sku"] or "—") and dlg.photo.pixmap() is not None
    assert dlg.k_ana.value.text() == "6" and dlg.k_small.value.text() == "3" and dlg.k_area.value.text() == "1"
    assert "kritik" in dlg.k_small.sub.text()                                         # 3 ≤ min 5
    assert dlg.stock.rowCount() == 3 and dlg.moves.rowCount() >= 3
    html = dlg.machines.text()                                                        # machine, line, station; line order
    places = [html.index(x) for x in ("Fırın", "Hat 1", "Pres &lt;3&gt;", "Hat 2", "1. istasyon")]
    assert places == sorted(places)
    shown = []
    monkeypatch.setattr(product_parts, "show_image", lambda parent, path, title: shown.append(path))
    QTest.mouseClick(dlg.photo, Qt.MouseButton.LeftButton)                            # a photo opens full size
    QTest.mouseClick(dlg.photo, Qt.MouseButton.RightButton)
    QTest.mouseClick(dlg.photo2, Qt.MouseButton.LeftButton)                           # no second photo: nothing opens
    assert shown == [d["photo"]]
    assert "₺99,50" in dlg.details.text() and "₺895,50" in dlg.details.text()          # cost permission: price + value
    from wms.ui.stock_correction import StockCorrectionDialog

    def correct(dialog):
        dialog.location.setCurrentIndex(dialog.location.findData(stock.SMALL_STOCK))
        dialog.quantity.setValue(2)
        assert not dialog.save.isEnabled()
        dialog.reason.setText("Fiziksel sayım")
        dialog.save.click()
        return dialog.result()

    monkeypatch.setattr(StockCorrectionDialog, "exec", correct)
    dlg.correct_btn.click()
    assert dlg.k_small.value.text() == "2"
    assert dlg.data["recent"][0]["type_label"] == "Stok düzeltme"
    dlg.close()
    op = ProductInfoDialog(Context(eng, {"username": "op", "role": "OPERATOR"}), pid)   # no cost permission: no money
    assert op.correct_btn is None
    assert "99" not in op.details.text() + op.more.text() and "₺" not in op.details.text()
    op.data["product"]["model"] = ""
    op.research_btn.click()
    assert parse_qs(urlsplit(bytes(opened_urls[-1].toEncoded()).decode("ascii")).query) == {
        "q": ["SKF Rulman teknik özellikler"],
    }
    op.close()
    page = ProductsPage(Context(eng, user))
    page.show()
    page.refresh()
    assert not page.info_btn.isEnabled()
    page.table.selectRow(0)
    assert page.info_btn.isEnabled()
    opened = []
    ProductInfoDialog.exec = lambda self: opened.append(self.product_id) or QDialog.DialogCode.Accepted
    try:
        page.info_btn.click()
    finally:
        del ProductInfoDialog.exec
    assert opened == [pid]
    page.close()


def test_products_and_stock_multi_select_filters(tmp_path):
    """MultiFilterButton supports selecting multiple categories, brands, statuses and location kinds on Products and Stock."""
    from PyQt6.QtWidgets import QApplication
    from sqlalchemy import select
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import auth, catalog, stock
    from wms.ui.base import Context
    from wms.ui.pages.products import ProductsPage
    from wms.ui.pages.stock import StockPage

    QApplication.instance() or QApplication([])
    eng = make_engine(f"sqlite:///{tmp_path / 'mf.db'}")
    init_db(eng)
    try:
        with session_scope(eng) as s:
            auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
            c1 = catalog.save_category(s, None, "Rulman", [], prefix="RLM").id
            c2 = catalog.save_category(s, None, "Sensör", [], prefix="SNS").id
            c3 = catalog.save_category(s, None, "Kayış", [], prefix="KYS").id
            p1 = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman 6204", "category_id": c1})
            p2 = catalog.save_product(s, None, {"brand": "Omron", "code": "E2E", "name": "Sensör E2E", "category_id": c2})
            p3 = catalog.save_product(s, None, {"brand": "Gates", "code": "5M", "name": "Kayış 5M", "category_id": c3})
            stock.add_location(s, "ANA:A1-1")
            for p, q in ((p1, 10), (p2, 2), (p3, 5)):
                stock.receive(s, p.id, q, user="admin")
                stock.putaway(s, p.id, q, "ANA:GIRIS", "ANA:A1-1", user="admin")
            stock.set_rule(s, p2.id, "ANA", 5, 10)
            user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
        ctx = Context(eng, user)

        pp = ProductsPage(ctx)
        pp.refresh()
        assert pp.table.rowCount() == 3
        pp.cat.set_selected([c1, c2], emit=True)
        assert pp.table.rowCount() == 2 and "(2)" in pp.cat.text()
        pp.f_brand.set_selected(["SKF"], emit=True)
        assert pp.table.rowCount() == 1
        pp._reset_filters()
        assert pp.table.rowCount() == 3
        pp.f_status.set_selected(["KRİTİK"], emit=True)
        assert pp.table.rowCount() == 1
        pp.close()

        sp = StockPage(ctx)
        sp.refresh()
        assert sp.table.rowCount() == 3
        sp.f_cat.set_selected(["Rulman", "Kayış"], emit=True)
        assert sp.table.rowCount() == 2
        sp.f_brand.set_selected(["SKF"], emit=True)
        assert sp.table.rowCount() == 1
        sp.f_kind.set_selected(["GIRIS"], emit=True)
        assert sp.table.rowCount() == 0
        sp._reset_filters()
        assert sp.table.rowCount() == 3
        sp.close()
    finally:
        eng.dispose()
