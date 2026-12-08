"""Shared lists: brands / suppliers / technical values are picked, never typed freely, so two
engineers cannot store the same thing two ways ("SKF / Skf / S.K.F.", "24V / 24 v")."""
import pytest
from sqlalchemy import select

from wms import authz
from wms.db import init_db, make_engine, session_scope
from wms.models import PickValue, Product, Supplier
from wms.services import catalog, picklists


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'p.db'}")
    init_db(e)
    return e


def _p(s, brand, code, **kw):
    return catalog.save_product(s, None, {"brand": brand, "code": code, "name": code, **kw})


def test_key_ignores_case_turkish_letters_and_punctuation():
    assert picklists.key("S.K.F.") == picklists.key("skf") == picklists.key(" Skf ")
    assert picklists.key("Şişecam") == picklists.key("SISECAM") == picklists.key("şişe-cam")
    assert picklists.key("İnci") == picklists.key("inci") == picklists.key("INCI")


def test_every_save_stores_the_lists_spelling(eng):
    with session_scope(eng) as s:
        a = _p(s, "SKF", "6204", supplier="Ege Rulman Ltd.")
        b = _p(s, "s.k.f", "6205", supplier="ege rulman ltd")              # typed differently (Excel, web, old form)
        c = _p(s, " Skf ", "6206", specs={"Sızdırmazlık": "2rs", "Gerilim": "24v", "Soket tipi": "m12"})
        d = _p(s, "X", "1", specs={"Soket tipi": "M 12"})
        assert a.brand == b.brand == c.brand == "SKF"
        assert a.supplier_id == b.supplier_id and len(list(s.scalars(select(Supplier)))) == 1
        assert c.specs["Sızdırmazlık"] == "2RS"                            # built-in choice spelling
        assert c.specs["Gerilim"] == "24 V"                                # number + the unit's one spelling
        assert d.specs["Soket tipi"] == "m12"                              # first spelling registered, then reused
        with pytest.raises(catalog.CatalogError):                          # same brand + code in another spelling
            _p(s, "skf", "6204")


def test_add_blocks_same_name_and_warns_about_look_alikes(eng):
    with authz.acting("ENGINEER", "ayse"), session_scope(eng) as s:
        assert picklists.add(s, picklists.BRAND, "  Festo  ") == "Festo"
        with pytest.raises(picklists.PickListError, match="zaten listede"):
            picklists.add(s, picklists.BRAND, "FESTO")
        with pytest.raises(picklists.SimilarExists) as e:
            picklists.add(s, picklists.BRAND, "Fessto")
        assert e.value.similar == ["Festo"]
        with pytest.raises(picklists.SimilarExists):
            picklists.add(s, picklists.BRAND, "Fessto", confirm_similar=True)
        with authz.acting("ADMIN", "admin"):
            assert picklists.add(s, picklists.BRAND, "Fessto", confirm_similar=True) == "Fessto"   # confirmed: really another
    with authz.acting("OPERATOR", "ali"), session_scope(eng) as s:
        with pytest.raises(picklists.PickListError):                        # operators cannot add
            picklists.add(s, picklists.BRAND, "Bosch")


def test_merge_and_rename_update_the_products(eng):
    with session_scope(eng) as s:
        s.add_all([PickValue(kind="brand", value=v) for v in ("SKF", "Skf Rulman")])
        s.flush()
        p1 = _p(s, "SKF", "A1")
        p2 = Product(brand="Skf Rulman", code="A2", name="A2")             # an old record written before the lists
        s.add(p2)
        s.flush()
        ids = p1.id, p2.id
    with session_scope(eng) as s:
        groups = picklists.similar_groups(s, picklists.BRAND)
        assert [sorted(r["name"] for r in g) for g in groups] == [["SKF", "Skf Rulman"]]
    with authz.acting("ADMIN", "admin"), session_scope(eng) as s:
        assert picklists.merge(s, picklists.BRAND, "SKF", ["Skf Rulman"], "admin") == 1
        assert {s.get(Product, i).brand for i in ids} == {"SKF"}
        assert picklists.values(s, picklists.BRAND) == ["SKF"]
        picklists.rename(s, picklists.BRAND, "SKF", "SKF Group", "admin")
        assert {s.get(Product, i).brand for i in ids} == {"SKF Group"}
        picklists.set_active(s, picklists.BRAND, "SKF Group", False, "admin")
        assert picklists.values(s, picklists.BRAND) == []                    # not offered any more…
        assert s.get(Product, ids[0]).brand == "SKF Group"                   # …but the products keep it


def test_merge_refuses_a_brand_code_clash(eng):
    with session_scope(eng) as s:
        s.add_all([PickValue(kind="brand", value="ABB"), PickValue(kind="brand", value="A.B.B Ltd")])
        s.add_all([Product(brand="ABB", code="X1", name="x"), Product(brand="A.B.B Ltd", code="X1", name="y")])
    with authz.acting("ADMIN", "admin"), session_scope(eng) as s:
        with pytest.raises(picklists.PickListError, match="iki markada"):
            picklists.merge(s, picklists.BRAND, "ABB", ["A.B.B Ltd"], "admin")


def test_supplier_merge_moves_products(eng):
    with session_scope(eng) as s:
        a = _p(s, "B", "1", supplier="Ege Rulman")
        s.add(Supplier(name="Ege Rulmn"))
        s.flush()
        sid = s.scalar(select(Supplier.id).where(Supplier.name == "Ege Rulmn"))
        b = Product(brand="B", code="2", name="2", supplier_id=sid)
        s.add(b)
        s.flush()
        ids = a.id, b.id
    with authz.acting("ADMIN", "admin"), session_scope(eng) as s:
        picklists.merge(s, picklists.SUPPLIER, "Ege Rulman", ["Ege Rulmn"], "admin")
        assert len({s.get(Product, i).supplier_id for i in ids}) == 1
        assert picklists.values(s, picklists.SUPPLIER) == ["Ege Rulman"]


def test_migration_seeds_the_lists_from_existing_products(tmp_path):
    from wms.db import MIGRATIONS
    e = make_engine(f"sqlite:///{tmp_path / 'm.db'}")
    init_db(e)
    with session_scope(e) as s:
        for pv in s.scalars(select(PickValue)):
            s.delete(pv)
        s.add(Product(brand="Delta", code="D1", name="d", specs_json='{"Soket tipi": "M8"}'))
    fn = dict((v, f) for v, _, f in MIGRATIONS)[17]
    fn(e)
    with session_scope(e) as s:
        assert picklists.values(s, picklists.BRAND) == ["Delta"]
        assert picklists.values(s, picklists.spec_kind("Soket tipi")) == ["M8"]


def test_lists_page_tabs_show_the_right_list(eng):
    pytest.importorskip("PyQt6")
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.services import auth
    from wms.models import User
    from wms.ui.base import Context
    from wms.ui.pages.picklists import PickListsPage
    with session_scope(eng) as s:
        auth.create_user(s, "boss", "Admin", "ADMIN", "admin12345")
        s.add_all([PickValue(kind="brand", value=v) for v in ("Skf", "S.K.F Rulman", "Festo AG")])
        u = auth.user_dict(s.scalar(select(User).where(User.username == "boss")))
    page = PickListsPage(Context(eng, u))
    page.refresh()
    page.tabs.set_current("quality")
    page.tabs.set_current("brand")
    page.refresh()
    assert page.table.rowCount() == 3                                    # Markalar
    page.tabs.set_current("spec")
    page.refresh()
    assert page._kind().startswith("spec:")
    page.tabs.set_current("similar")                                     # starts with the brand list again
    page.refresh()
    assert page._kind() == "brand" and page.table.rowCount() == 2        # Skf + S.K.F Rulman


def test_product_form_ticks_locations_picks_equivalents_and_keeps_two_photos(eng, tmp_path):
    """User 2026-11-21: defined locations are ticked (not typed), equivalents picked, two photos."""
    pytest.importorskip("PyQt6")
    from PIL import Image
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.services import maintenance, stock
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog
    with session_scope(eng) as s:
        for a in ("ANA:A1-1", "ANA:A1-2", "KUCUK:STOK"):
            stock.add_location(s, a)
        pid = _p(s, "SKF", "6204").id
        other = _p(s, "SKF", "6205").sku
        cat_id = catalog.save_category(s, None, "Deneme", []).id
    ctx = Context(eng, {"username": "admin", "role": "ADMIN"})
    dlg = ProductDialog(ctx, pid)
    assert not hasattr(dlg.addrs, "setText") and not dlg.alts.box.isEditable()       # nothing typed
    lst = dlg.addrs.list
    lst.item(1).setCheckState(Qt.CheckState.Checked)                                # ANA:A1-2
    assert dlg.addrs.value() == ["ANA:A1-2"]
    dlg.alts.box.setCurrentIndex(dlg.alts.box.findData(other))
    dlg.alts._add()
    old_code = dlg.data["sku"]
    assert dlg.sku_lbl.text() == f"Stok kodu: {old_code}"
    dlg.name.setText("Rulman 6204")
    dlg.save()
    assert "Kategori seçin" in dlg.err.text()
    dlg.category.addItem("Deneme", cat_id)
    dlg.category.setCurrentIndex(dlg.category.count() - 1)
    dlg.ifs.setText("1-02-03-00000-00001")
    for i, color in ((1, "red"), (2, "blue")):
        f = tmp_path / f"p{i}.png"
        Image.new("RGB", (40, 30), color).save(f)
        getattr(dlg, f"photo{i}").new = str(f)
    dlg.save()
    assert dlg.result() == 1, dlg.err.text()
    with session_scope(eng) as s:
        p = s.get(Product, pid)
        assert stock.product_addresses(s, pid) == ["ANA:A1-2"]
        assert [a["sku"] for a in maintenance.alternatives(s, pid)] == [other]
        assert maintenance.photo_path(p, 1) and maintenance.photo_path(p, 2)
        assert maintenance.photo_path(p, 1) != maintenance.photo_path(p, 2)
        assert (p.sku, p.ifs) == (old_code, "1-02-03-00000-00001")                # the stock code never changes
        assert catalog.by_code(s, old_code).id == pid                            # old labels still find the product


def test_transfer_side_list_tabs_per_store_and_click_fills_the_form(eng):
    """User 2026-11-21: step 3 = transfer between stores; on the right the shelf stock per store (tabs) with live search."""
    pytest.importorskip("PyQt6")
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.services import stock
    from wms.ui.base import Context
    from wms.ui.pages.operations import OperationsPage
    from wms.ui.pages.operations_defs import GROUPS
    assert [g[1] for g in GROUPS][1:3] == ["2 · Rafa koy", "3 · Küçük depoya gönder"]
    with session_scope(eng) as s:
        for a in ("ANA:A1-1", "KUCUK:STOK"):
            stock.add_location(s, a)
        pid = _p(s, "SKF", "6204").id
        stock.set_product_addresses(s, pid, ["ANA:A1-1", "KUCUK:STOK"])
        lot = stock.receive(s, pid, 6).batch
        stock.putaway(s, pid, 6, "ANA:GIRIS", "ANA:A1-1", batch=lot)
    page = OperationsPage(Context(eng, {"username": "admin", "role": "ADMIN"}))
    page.show()
    page.open_with(op="transfer")
    assert page.rtable.isVisibleTo(page) and page.rtabs.current == "ANA" and page.rtable.rowCount() == 1
    page.wsearch.setText("yok böyle")                                    # live search: hides while typing
    assert page.rtable.isRowHidden(0)
    page.wsearch.setText("")
    page._pick_shelf(0)
    assert page.f_product.currentData() == pid and page._from_addr() == "ANA:A1-1" and page.f_batch.currentData() == lot
    assert page.f_to.currentText() == "KUCUK:STOK"                       # the only possible target: selected
    page.rtabs.set_current("KUCUK")
    assert page.rtable.rowCount() == 0


def test_data_quality_checks_and_lists_tab(eng):
    """User 2026-11-21: quality data at product entry — missing IFS code / brand / shelf…, duplicate maker codes."""
    from wms.services import data_quality as dq, stock
    with session_scope(eng) as s:
        stock.add_location(s, "ANA:A1-1")
        good = _p(s, "SKF", "6204-2RS", ifs="1-02-03-00000-00001", name="Rulman 6204")
        stock.set_product_addresses(s, good.id, ["ANA:A1-1"])
        stock.set_rule(s, good.id, "ANA", 2, 6)
        twin = _p(s, "FAG", "6204 2rs", name="Rulman")            # same maker code written differently
        bare = Product(brand="", code="X1", name="ab")
        s.add(bare)
        s.flush()
        ids = good.id, twin.id, bare.id
    with session_scope(eng) as s:
        r = dq.scan(s)
        has = lambda key, pid: pid in {d["id"] for d in r[key]}       # noqa: E731
        assert not has("ifs", ids[0]) and has("ifs", ids[1])
        assert has("dup_code", ids[0]) and has("dup_code", ids[1])    # "6204-2RS" = "6204 2rs"
        assert has("brand", ids[2]) and has("name", ids[2]) and not has("shelf", ids[0]) and not has("rule", ids[0])
        assert [p.id for p in dq.same_code(s, "6204-2rs", ids[0])] == [ids[1]]
        assert "price" not in dq.product_issues(s, ids[0]) and "price" in dq.product_issues(s, ids[0], True)
    pytest.importorskip("PyQt6")
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from wms.ui.base import Context
    from wms.ui.pages.picklists import PickListsPage
    page = PickListsPage(Context(eng, {"username": "admin", "role": "ADMIN"}))
    page.tabs.set_current("quality")
    page.refresh()
    row = next(i for i, x in enumerate(page._rows) if x["key"] == "dup_code")
    page.table.selectRow(row)
    assert {d["id"] for d in page._prods} == {ids[0], ids[1]} and page.ptable.rowCount() == 2


def test_category_editor_rows_instead_of_coded_text(tmp_path):
    """Lists → Kategoriler ve özellikler: properties row by row (name, type, unit); saved like the old text format."""
    from wms.models import User
    from wms.services import auth
    from wms.ui.base import Context
    from wms.ui.pages.picklists import PickListsPage
    eng = make_engine(f"sqlite:///{tmp_path / 'c.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    page = PickListsPage(Context(eng, user))
    page.tabs.set_current("categories")
    page.refresh()                                   # what showing the page does
    ed = page.categories
    assert page.stack.currentWidget() is ed
    ed._new()
    ed.name.setText("Rulman")
    ed.rows[0].name.setCurrentText("İç çap")
    ed.rows[0].type.setCurrentIndex(1)
    ed.rows[0].unit.setCurrentText("mm")
    ed._add_row(None)
    ed.rows[1].name.setCurrentText("Sızdırmazlık")
    assert "İç çap (mm)" in ed.preview.text() and "Sızdırmazlık ▾" in ed.preview.text()
    ed._save()
    assert ed.err.text() == ""
    with session_scope(eng) as s:
        c = next(c for c in catalog.list_categories(s) if c["name"] == "Rulman")
    assert [(f["label"], f["type"], f["unit"]) for f in c["fields"]] == [("İç çap", "number", "mm"),
                                                                          ("Sızdırmazlık", "text", "")]


def test_brand_spelling_and_model_variants_do_not_duplicate_products(engine):
    from wms.services.catalog import CatalogError
    with session_scope(engine) as s:
        catalog.save_product(s, None, {"brand": "SKF", "code": "6205", "name": "Rulman"})
        with pytest.raises(CatalogError, match="Benzer marka"):
            catalog.save_product(s, None, {"brand": "SKT", "code": "6205", "name": "Rulman"})
        with pytest.raises(CatalogError, match="zaten kayıtlı"):
            catalog.save_product(s, None, {"brand": "S.K.F.", "code": "62 05", "name": "Rulman"})


def test_product_form_does_not_save_unresolved_brand_search(engine):
    from PyQt6.QtWidgets import QDialog
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog

    with session_scope(engine) as s:
        category = catalog.save_category(s, None, "Rulman", [])
        picklists.add(s, picklists.BRAND, "SKF")
        category_id = category.id
    dlg = ProductDialog(Context(engine, {"username": "admin", "role": "ADMIN"}))
    dlg.name.setText("Bilyalı rulman")
    dlg.category.setCurrentIndex(dlg.category.findData(category_id))
    dlg.brand.box.setEditText("SKT")
    dlg.save()
    assert dlg.result() != QDialog.DialogCode.Accepted
    assert "Listeden" in dlg.err.text() and dlg.brand.box.currentText() == "SKT"
    with session_scope(engine) as s:
        assert not catalog.list_products(s)
    dlg.brand.box.setEditText("S.K.F.")
    dlg.save()
    assert dlg.result() == QDialog.DialogCode.Accepted
    with session_scope(engine) as s:
        assert catalog.list_products(s)[0]["brand"] == "SKF"


def test_product_matches_include_inactive_and_skip_identity_already_saved(engine):
    from wms.services import data_quality as dq

    with session_scope(engine) as s:
        group = catalog.save_category(s, None, "Rulman", [])
        p = catalog.save_product(s, None, {"name": "Rulman", "brand": "SKF", "code": "6204",
                                           "category_id": group.id, "active": False})
        assert dq.product_entry_matches(s, None, p.name, "62 04", "S.K.F.", group.id) == [
            {"sku": p.sku, "title": p.title, "active": False, "duplicate": True}]
        assert not dq.product_entry_matches(s, p.id, p.name, "6204", "SKF", group.id)
        matches = dq.product_entry_matches(s, None, p.name, "", "SKF", group.id)
        assert len(matches) == 1 and not matches[0]["duplicate"]


def test_category_change_cannot_reinterpret_a_saved_measurement(engine):
    with session_scope(engine) as s:
        field = {"key": "cap", "label": "Çap", "type": "number", "unit": "mm"}
        first = catalog.save_category(s, None, "Parça milimetre", [field])
        second = catalog.save_category(s, None, "Parça santimetre", [{**field, "unit": "cm"}])
        data = {"name": "Burç", "category_id": first.id, "specs": {"cap": 12.5}}
        p = catalog.save_product(s, None, data)
        with pytest.raises(catalog.CatalogError, match="birimi değişiyor"):
            catalog.save_product(s, p.id, {**data, "category_id": second.id})
        assert p.specs["cap"] == 12.5 and p.category_id == first.id
        catalog.save_product(s, p.id, {**data, "category_id": second.id, "specs": {"cap": 1.25}})
        assert p.category_id == second.id and p.specs["cap"] == 1.25
