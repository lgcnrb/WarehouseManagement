"""Maintenance module UI: machine / receiver / order in operations, Machines, Orders, Field terminal, Settings."""
import pytest
from PyQt6.QtWidgets import QApplication, QMessageBox
from sqlalchemy import select

from wms.db import get_setting, init_db, make_engine, session_scope
from wms.models import Movement, User
from wms.services import auth, catalog, labels, maintenance as mt, stock


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(mt, "PHOTO_DIR", tmp_path / "foto")
    eng = make_engine(f"sqlite:///{tmp_path / 'u.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Ad Soyad", "ADMIN", "admin12345")
        a = catalog.save_product(s, None, {"brand": "X", "code": "A1", "name": "Kayış A"})
        b = catalog.save_product(s, None, {"brand": "X", "code": "B1", "name": "Kayış B"})
        stock.add_location(s, "ANA:A1-1")
        stock.add_location(s, "ANA:A1-2")
        stock.receive(s, a.id, 10, user="admin")
        lot = stock.putaway(s, a.id, 10, "ANA:GIRIS", "ANA:A1-1", user="admin").batch
        mt.save_machine(s, None, "Pres 3", "Pres")
        mt.set_alternatives(s, b.id, [a.sku])
        ids = {"a": a.id, "b": b.id, "a_sku": a.sku, "b_sku": b.sku, "lot": lot}
    with session_scope(eng) as s:
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    from wms.ui.base import Context
    ctx = Context(eng, user)
    got = []
    ctx.notified.connect(lambda n: got.append(n))
    yield eng, ctx, ids, got
    QApplication.instance().processEvents()
    eng.dispose()


def test_locations_show_small_store_even_when_empty(env):
    from wms.ui.pages.locations import LocationsPage
    eng, ctx, ids, _ = env
    page = LocationsPage(ctx)
    page.refresh()
    assert any(page.table.item(i, 1).text() == "KUCUK" for i in range(page.table.rowCount()))
    page.wh.set_current("KUCUK")
    assert page.table.rowCount() == 1
    assert page.table.item(0, 4).text() == "0"
    page.table.selectRow(0)
    assert not page.edit_btn.isEnabled()
    assert all(form.isHidden() for form in page.shelf_forms)
    with session_scope(eng) as s:
        stock.receive(s, ids["a"], 7, warehouse="KUCUK")
    page.refresh()
    assert [page.table.item(0, c).text() for c in (3, 4)] == ["1", "7"]
    page.wh.set_current("ANA")
    page.one.setText("KUCUK:Z9-1")
    page.add_one()
    with session_scope(eng) as s:
        assert all(row["code"] != "Z9-1" for row in stock.list_locations(s))


def test_settings_navigation_preserves_section_and_drafts(env):
    from PyQt6.QtWidgets import QPushButton
    from wms.ui.pages.settings import SettingsPage
    _, ctx, _, _ = env
    page = SettingsPage(ctx)
    page.resize(800, 700)
    page.show()
    QApplication.instance().processEvents()
    assert page.section_picker.isVisible() and page.nav.isHidden()
    page.company.setText("Taslak")
    page.section_picker.setCurrentIndex(page.section_picker.findData("about"))
    assert page.version_badge.isVisibleTo(page)
    section = page.stack.currentIndex()
    page.resize(1200, 700)
    QApplication.instance().processEvents()
    assert page.nav.isVisible() and page.nav.currentRow() == section
    support = next(b for b in page.about_hero.parentWidget().findChildren(QPushButton) if b.text() == "Destek araçları")
    support.click()
    assert page.section_picker.currentData() == "support" and page.company.text() == "Taslak"
    page.close()


def test_about_without_activation_rejects_stale_update_results(env, monkeypatch):
    from wms.ui import worker
    from wms.ui.pages.settings import SettingsPage

    _, ctx, _, _ = env
    pending = []
    monkeypatch.setattr(worker, "run_async", lambda _fn, done, _owner: pending.append(done))
    page = SettingsPage(ctx)
    page.open_with(section="about")
    assert not hasattr(page, "license_state")
    page.u_dir.setText("first")
    page._update_info()
    page.u_dir.setText("second")
    page._update_info()
    pending[0]({"version": "9.9.9", "installer": "old.exe", "notes": ""}, None)
    assert not page.u_install.isEnabled()
    pending[1](None, FileNotFoundError())
    assert page.update_state.text() == "Klasöre ulaşılamıyor"
    assert page.u_check.isEnabled() and not page.u_install.isEnabled()


def test_receive_search_clears_previous_product(env):
    from PyQt6.QtTest import QTest
    from wms.ui.pages.operations import OperationsPage
    _, ctx, ids, _ = env
    page = OperationsPage(ctx)
    page.show()
    page.open_with(op="receive", product_id=ids["a"])
    page.scan.setFocus()
    QTest.keyClicks(page.scan, "Kay")
    assert page.product_search.popup().isVisible()
    assert page.product_search.completionCount() == 2
    assert page.f_product.currentData() is None
    page.product_search.popup().hide()
    page.scan.setText("Kayış B")
    page.on_scan()
    assert page.f_product.currentData() == ids["b"]
    page.scan.setText("unregistered-007")
    page.on_scan()
    assert page.f_product.currentData() is None
    assert page.scan_info.text() == "Ürün bulunamadı"
    page.close()


def test_operations_machine_receiver_order_and_learning(env):
    eng, ctx, ids, got = env
    from wms.ui.pages.operations import OperationsPage
    page = OperationsPage(ctx)
    page.show()
    page.open_with(op="issue", product_id=ids["a"])
    assert not page.rows["who"][0].isVisibleTo(page) and "order" not in page.rows   # no receiver / work order
    assert page.rows["ref"][0].isVisibleTo(page) and page.f_ref.count() == 1        # machine from the drop-down
    assert not page.f_ref.isEditable()                            # pick-only: machines come from the Machines page
    page.f_ref.setText("pres 9")                                   # not in the list: nothing selected
    assert page.f_ref.currentIndex() == -1 and page._summary()[1] == "need"
    page.f_ref.setText("pres 3")                                   # spelling difference: matched to the one in the list
    page._machine_changed()
    assert page.f_ref.text() == "Pres 3"
    page.f_note.setText("Arıza")                                   # what for: from the fixed list
    page.f_qty.setValue(2)
    assert page._summary()[1] in ("ok", "warn")
    page.submit()
    assert page.err.text() == ""
    with session_scope(eng) as s:
        m = s.scalar(select(Movement).where(Movement.type == "ISSUE"))
        assert (m.ref, m.note, m.receiver, m.work_order or "") == ("Pres 3", "Arıza", "Ad Soyad", "")
        assert ids["a"] in mt.parts_of(s, "Pres 3")                 # learned from usage
    page.open_with(op="issue", machine="Pres 3")                   # parts that fit the machine at the top of the list
    assert page.f_product.itemText(0).startswith("★ ") and page.f_product.itemData(0) == ids["a"]
    # equivalent suggestion: b has no stock, its equivalent is a
    page.open_with(op="receive", product_id=ids["b"])
    assert "Stokta yok — muadil" in page.pinfo.text() and ids["a_sku"] in page.pinfo.text()
    # add stock: no order asked, straight into the receiving area
    page.open_with(op="receive", product_id=ids["b"], qty=4)
    page.submit()
    assert page.err.text() == ""
    with session_scope(eng) as s:
        assert stock.balance(s, ids["b"], stock.get_location(s, "ANA:GIRIS").id) == 4
    page.close()


def test_machines_page(env, monkeypatch):
    eng, ctx, ids, got = env
    from wms.ui.pages.machines import MachineDialog, MachinesPage
    mp = MachinesPage(ctx)
    mp.show()
    mp.refresh()
    assert mp.table.rowCount() == 1 and mp.head.text().startswith("Pres 3")
    mp.f_part.setCurrentIndex(mp.f_part.findData(ids["b"]))
    mp.add_part()
    mp.refresh()
    assert {r["product_id"] for r in mp.rows} == {ids["b"]}
    dlg = MachineDialog(ctx, None, mp)
    dlg.name.setText("pres 3")
    dlg.save()
    assert "zaten var" in dlg.err.text()
    nav = []
    ctx.navigate.connect(lambda p, k: nav.append((p, k)))
    mp.parts.selectRow(0)
    mp.issue()
    assert nav[-1] == ("operations", {"op": "issue", "machine": "Pres 3", "product_id": ids["b"]})
    from PyQt6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.StandardButton.Yes)
    mp.archive()
    mp.refresh()
    assert mp.table.rowCount() == 0
    mp.include_inactive.setChecked(True)
    assert mp.table.rowCount() == 1 and not mp._machine()["active"]
    assert {r["product_id"] for r in mp.rows} == {ids["b"]}
    mp.close()


def test_terminal_area_out_consume_return_undo(env):
    """The field terminal has only three modes: Issue to area · Consume · Return. Issue to area asks for no machine /
    receiver (receiver = user); Consume asks for the machine (+ optional what for). Return goes back to the source
    warehouse. Every save can be undone."""
    eng, ctx, ids, got = env
    from wms.ui.pages.terminal import MODES, TerminalPage
    assert [k for k, *_ in MODES] == ["area_out", "issue", "area_close"]
    t = TerminalPage(ctx)
    t.show()
    t.refresh()
    loc = lambda s, a: stock.get_location(s, a).id
    # issue to area: scan the lot code → no machine / receiver asked
    assert t.mode.current == "area_out"
    t.scan.setText(ids["lot"])                                             # still in the main warehouse: refused
    t.on_scan()
    assert t.item is None and "küçük depo" in t.status.text()
    with session_scope(eng) as s:                                          # flow: main → line-side → area
        stock.add_location(s, "KUCUK:STOK")
        stock.relocate(s, ids["a"], 10, "ANA:A1-1", "KUCUK:STOK", batch=ids["lot"], user="admin")
    t.refresh()
    t.scan.setText(ids["lot"])
    t.on_scan()
    assert t.item and t.item["src"] == "KUCUK:STOK" and t.f_qty.value() == 10
    assert t.f_to.currentData() == stock.DEFAULT_AREA and not t.use_row.isVisibleTo(t)
    t.f_qty.setValue(6)
    t.submit()
    assert "Kaydedildi" in t.status.text()
    with session_scope(eng) as s:
        assert stock.balance(s, ids["a"], loc(s, "KUCUK:STOK")) == 4
        assert stock.balance(s, ids["a"], loc(s, stock.DEFAULT_AREA)) == 6
        m = s.scalar(select(Movement).where(Movement.type == "AREA_OUT"))
        assert m.receiver == "Ad Soyad" and not m.ref                          # receiver = user
    # consume: area stock first; machine (and optional what for) from the drop-down
    t.mode.set_current("issue")
    t.scan.setText(labels.item_payload(ids["a_sku"], "", None, maker="A1"))
    t.on_scan()
    assert t.item["kind"] == "ALAN" and t.use_row.isVisibleTo(t)
    t.f_qty.setValue(2)
    t.submit()
    assert "Makineyi" in t.status.text()
    t.f_machine.setCurrentText("Pres 3")
    t.f_reason.setCurrentIndex(t.f_reason.findText("Arıza"))
    t.submit()
    assert "Kaydedildi" in t.status.text()
    with session_scope(eng) as s:
        assert stock.balance(s, ids["a"], loc(s, stock.DEFAULT_AREA)) == 4
    [n for n in got if n.title == "Kaydedildi"][-1].action[1]()            # geri al
    with session_scope(eng) as s:
        assert stock.balance(s, ids["a"], loc(s, stock.DEFAULT_AREA)) == 6
    # return: leftover in the area → back to the source warehouse (line-side)
    t.mode.set_current("area_close")
    t.scan.setText(labels.item_payload(ids["a_sku"], "", None, maker="A1"))
    t.on_scan()
    assert t.item["kind"] == "ALAN" and t.f_to.currentData() == "KUCUK"
    t.f_qty.setValue(6)
    t.submit()
    assert "Kaydedildi" in t.status.text()
    with session_scope(eng) as s:
        assert stock.balance(s, ids["a"], loc(s, stock.DEFAULT_AREA)) == 0
        assert stock.balance(s, ids["a"], loc(s, "KUCUK:STOK")) == 10
        assert stock.verify_balances(s) == []
    t.scan.setText(labels.item_payload(ids["a_sku"], "", None, maker="A1"))  # nothing left in the area
    t.on_scan()
    assert t.item is None and "alanda yok" in t.status.text()
    # consume: from the shelf if nothing in the area — the machine stays selected (repeated issues to the same machine)
    t.mode.set_current("issue")
    t.scan.setText(ids["lot"])
    t.on_scan()
    assert t.item["src"] == "KUCUK:STOK" and t.use_row.isVisibleTo(t)
    t.f_qty.setValue(1)
    t.submit()
    assert "Kaydedildi" in t.status.text()
    with session_scope(eng) as s:
        assert stock.balance(s, ids["a"], loc(s, "KUCUK:STOK")) == 9
    t.close()


def test_settings_mirror_and_mail(env, tmp_path, monkeypatch):
    eng, ctx, ids, got = env
    from PyQt6.QtWidgets import QFileDialog
    from wms.services import mailer
    from wms.ui.pages.settings import SettingsPage
    usb = tmp_path / "usb"
    usb.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(usb))
    sp = SettingsPage(ctx)
    sp.show()
    sp.refresh()
    assert "Ayarlı değil" in sp.mirror_lbl.text()
    sp.pick_mirror()
    assert (usb / "WarehouseManagement_backups").exists() and "Son kopya" in sp.mirror_lbl.text()
    sp.m_enabled.setChecked(True)
    sp.m_host.setText("smtp.ornek.com")
    sp.m_to.setText("kotu-adres")
    assert sp.save_mail() is False
    sp.m_to.setText("bakim@ornek.com")
    sp.m_pass.setText("Gizli-1")
    assert sp.save_mail()
    with session_scope(eng) as s:
        assert mailer.load_config(s)["recipients"] == ["bakim@ornek.com"]
        assert mailer.unprotect(get_setting(s, "mail_pass")) == "Gizli-1"
    sent = []
    monkeypatch.setattr(mailer, "send", lambda cfg, sub, h, t, timeout=20: sent.append(sub))
    sp.test_mail()
    assert sent and sent[0].startswith("[Deneme]")
    sp.close()
