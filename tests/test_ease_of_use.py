"""Ease of use: multi-package receipt, automatic labels, single assigned shelf, bulk lot codes, tap-to-select on the
terminal, hiding an alert for today, limit on safety backups."""
import time

import pytest
from PyQt6.QtWidgets import QApplication
from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope
from wms.models import Movement, User
from wms.services import auth, catalog, stock
from wms.ui.base import Context


def _pump(ms=60):
    app = QApplication.instance()
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.005)


@pytest.fixture
def env(tmp_path):
    eng = make_engine(f"sqlite:///{tmp_path / 'e.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        from wms.services import maintenance
        maintenance.save_machine(s, None, "Pres 3")
        a = catalog.save_product(s, None, {"brand": "X", "code": "A", "name": "Rulman"}).id
        b = catalog.save_product(s, None, {"brand": "X", "code": "B", "name": "Kayış"}).id
        for ad in ("ANA:A1-1", "ANA:A1-2"):
            stock.add_location(s, ad)
        stock.set_product_addresses(s, a, ["ANA:A1-1"])                  # a: single assigned shelf
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    yield eng, Context(eng, user), a, b
    eng.dispose()


def test_receive_packages_service(env):
    eng, _ctx, a, _b = env
    with session_scope(eng) as s:
        ms = stock.receive_packages(s, a, 20, 3, user="t")
        lots = [m.batch for m in ms]
        assert len(set(lots)) == 3 and len({m.op_id for m in ms}) == 1     # 3 separate lots, one operation
        assert [g["qty"] for g in stock.receiving_lots(s)] == [20, 20, 20]
        assert len(stock.new_lots_of_op(s, ms[0].op_id)) == 3              # 3 labels
        for bad in (0, stock.MAX_PACKAGES + 1):
            with pytest.raises(stock.StockError):
                stock.receive_packages(s, a, 1, bad, user="t")
        stock.cancel_operation(s, ms[0].id, "t", any_user=True)            # all undone together
        assert stock.receiving_lots(s) == [] and stock.verify_balances(s) == []


def test_operations_packages_autoprint_single_shelf_and_bulk_lots(env):
    from wms.ui.pages.operations import OperationsPage
    eng, ctx, a, b = env
    page = OperationsPage(ctx)
    page.show()
    printed = []
    page.label_panel._print = lambda: printed.append(len(page.label_panel.lots))
    page.label_panel.auto.setChecked(True)
    page.open_with(op="receive", product_id=a, qty=20)
    page.f_packs.setValue(3)
    assert "3 paket × 20" in page._summary()[0] and "60" in page._summary()[0]
    page.submit()
    _pump()
    assert page.err.text() == "" and len(page.label_panel.lots) == 3 and printed == [3]   # printed automatically
    assert page.f_packs.value() == 1                                       # reset for the next save
    # putaway: when the lot is selected, the product's single assigned shelf is filled in → just save
    lot = page.label_panel.lots[0]["batch"]
    page.open_with(op="putaway")
    page.scan.setText(lot)
    page.on_scan()
    assert page.f_to.currentText() == "ANA:A1-1" and page._summary()[1] == "ok"
    page.submit()
    assert page.err.text() == ""
    # bulk lot codes: all unlotted items in receiving in one operation
    with session_scope(eng) as s:
        stock.receive(s, a, 4, batch="", user="t")
        stock.receive(s, b, 7, batch="", user="t")
    page.refresh()
    assert page.b_all_lots.isVisibleTo(page) and "2 kalem" in page.b_all_lots.text()
    printed.clear()
    page._assign_all_lots()
    _pump()
    with session_scope(eng) as s:
        loose = [g for g in stock.receiving_lots(s) if not g["batch"]]
        assert loose == [] and stock.verify_balances(s) == []
        op_ids = {m.op_id for m in s.scalars(select(Movement).where(Movement.type == "BATCH_SPLIT"))}
        assert len(op_ids) == 1                                            # one operation → one undo
    assert len(page.label_panel.lots) == 2 and printed == [2] and not page.b_all_lots.isVisibleTo(page)
    page.label_panel.auto.setChecked(False)
    page.close()


def test_terminal_area_list_tap(env):
    from wms.ui.pages.terminal import TerminalPage
    eng, ctx, a, _b = env
    with session_scope(eng) as s:
        stock.receive(s, a, 10, user="t")
        stock.putaway(s, a, 10, "ANA:GIRIS", "ANA:A1-1", user="t")
        stock.add_location(s, "KUCUK:K1-1")
        stock.relocate(s, a, 6, "ANA:A1-1", "KUCUK:K1-1", user="t")          # flow: main → line-side → area
        stock.to_area(s, a, 6, "KUCUK:K1-1", user="t", ref="Pres 3")
    t = TerminalPage(ctx)
    t.show()
    t.refresh()
    assert not t.area_box.isVisibleTo(t)                                   # no list in issue-to-area mode
    t.mode.set_current("issue")
    assert t.area_box.isVisibleTo(t) and t.area_grid.count() == 1
    t.area_grid.itemAt(0).widget().click()                                 # tap-to-select = scanning the label
    assert t.item and t.item["kind"] == "ALAN" and not t.area_box.isVisibleTo(t)
    t.f_qty.setValue(6)
    t.f_machine.setCurrentText("Pres 3")                                   # consume: machine from the list
    t.submit()
    assert "Kaydedildi" in t.status.text()
    _pump()
    t.mode.set_current("area_close")
    assert t.area_grid.count() == 0 and "yok" in t.area_title.text()       # list refreshed by the operation
    t.close()


def test_alert_hide_for_today(env):
    from wms.ui.main_window import MainWindow
    eng, ctx, a, _b = env
    with session_scope(eng) as s:
        stock.set_rule(s, a, "ANA", 5, 20)                                  # ana depoda 0 ≤ min → kritik
    w = MainWindow(ctx, QApplication.instance())
    w.show()
    _pump()
    assert w.alert_boxes["main"].isVisibleTo(w)
    w._hide_alert("main")
    assert not w.alert_boxes["main"].isVisibleTo(w)
    w._refresh_alerts()
    assert not w.alert_boxes["main"].isVisibleTo(w)                         # same list: stays hidden
    with session_scope(eng) as s:                                           # list changed → shown again
        b2 = catalog.save_product(s, None, {"brand": "X", "code": "C", "name": "Sensör"}).id
        stock.set_rule(s, b2, "ANA", 3, 9)
    w._refresh_alerts()
    assert w.alert_boxes["main"].isVisibleTo(w)
    w.close()
    _pump()


def test_safety_backups_are_capped(env, tmp_path, monkeypatch):
    import wms.db as db
    eng, *_ = env
    monkeypatch.setattr(db, "DATA_DIR", tmp_path / "veri")
    made = []
    for i in range(8):
        monkeypatch.setattr(db, "datetime", type("D", (), {"now": staticmethod(
            lambda i=i: __import__("datetime").datetime(2026, 1, 1, 0, 0, i))}))
        made.append(db._kept_backup(eng, "pre_migration"))
    left = sorted((tmp_path / "veri" / "backups" / "pre_migration").glob("*.db"))
    assert len(left) == 5 and left[-1] == made[-1]                          # the newest 5 are kept


def test_missed_notifications_reach_bell_history(env):
    """Background notifications arriving while the window is closed are not lost: they go into the bell history (unread)
    when the app opens."""
    from wms.ui import background as bg
    from wms.ui.main_window import MainWindow
    eng, ctx, *_ = env
    ctrl = bg.AppController(QApplication.instance(), eng, use_tray=False)
    ctrl._job_notice("Yedek kopyası alınamadı", "Ağ klasörüne erişilemedi", "error")
    ctrl._job_notice("Son kullanma", "4 partinin süresi yaklaştı", "warning")
    assert len(ctrl._missed) == 2
    ctrl.win = MainWindow(ctx, QApplication.instance())
    ctrl.win.show()
    before = len(ctrl.win.notices.items)
    ctrl._deliver_missed()
    items = ctrl.win.notices.items
    assert len(items) == before + 2 and ctrl._missed == []
    assert {n.title for n in items} >= {"Yedek kopyası alınamadı", "Son kullanma"}
    assert ctrl.win.notices.unread() >= 2
    ctrl._deliver_missed()                                                  # not added twice
    assert len(ctrl.win.notices.items) == before + 2
    ctrl.win.close()
    ctrl.win = None
    _pump()

def test_counting_page_opens_on_selected_tab(env):
    """When the administrator first opens the Counting page, the selected tab ('Count') and the content shown must match
    (previously 'Count' looked selected while the 'Open count' content appeared with an empty table)."""
    from wms.ui.pages.counting import CountPage
    _eng, ctx, *_ = env
    pg = CountPage(ctx)
    pg.show()
    pg.refresh()
    assert pg.tabs.current == "say" and pg.stack.currentWidget() is pg._pages["say"]
    pg.tabs.set_current("ac")
    assert pg.stack.currentWidget() is pg._pages["ac"]
    pg.close()

def test_transfer_targets_defined_or_suggested_free_shelf(env):
    """Transfer to the line-side store: no free choice. Without an assigned KUCUK shelf only free
    shelves are offered, the suggested one first and selected; after the first transfer only that shelf."""
    from wms.services import field_ops
    from wms.ui.pages.operations import OperationsPage
    eng, ctx, a, b = env
    with session_scope(eng) as s:
        for ad in ("KUCUK:K1-1", "KUCUK:K1-2", "KUCUK:K1-3"):
            stock.add_location(s, ad)
        stock.set_product_addresses(s, b, ["KUCUK:K1-1"])                 # another product's shelf
        lot = stock.receive(s, a, 4, "ANA").batch
        stock.putaway(s, a, 4, "ANA:GIRIS", "ANA:A1-1", batch=lot)
        web = field_ops.targets(s, a, "transfer", "ANA:A1-1")
        best = stock.suggest_address(s, a, "KUCUK")
    assert web[0] == best and "KUCUK:K1-1" not in web                      # web: same rule, suggested first
    page = OperationsPage(ctx)
    page.show()
    page.open_with(op="transfer", product_id=a, qty=2)
    page.f_from.setCurrentIndex(page.f_from.findData("ANA:A1-1"))
    _pump()
    offered = [page.f_to.itemText(i) for i in range(page.f_to.count())]
    assert page.f_to.currentText() == best and "KUCUK:K1-1" not in offered   # never another product's shelf
    assert "tanımlı adresi olur" in page._summary()[0]
    page.submit()
    _pump()
    assert page.err.text() == ""
    with session_scope(eng) as s:
        assert stock.allowed_targets(s, a, "KUCUK") == [best] and stock.verify_balances(s) == []
    page.open_with(op="transfer", product_id=a, qty=1)
    page.f_from.setCurrentIndex(page.f_from.findData("ANA:A1-1"))
    _pump()
    assert [page.f_to.itemText(i) for i in range(page.f_to.count()) if page.f_to.itemText(i).startswith("KUCUK")] == [best]
    assert page.f_to.currentText() == best                                  # the defined shelf, selected automatically


def test_scan_first_opens_the_step_that_fits(env):
    """Scan first: the scanned lot's place picks the step; a fitting step stays."""
    from wms.services import field_ops
    from wms.ui.pages.operations import OperationsPage
    eng, ctx, a, b = env
    with session_scope(eng) as s:
        stock.add_location(s, "KUCUK:K1-1")
        in_recv = stock.receive(s, a, 2, "ANA").batch                   # waits in receiving
        on_shelf = stock.receive(s, a, 3, "ANA").batch
        stock.putaway(s, a, 3, "ANA:GIRIS", "ANA:A1-1", batch=on_shelf)  # on a main-store shelf
        assert field_ops.lot_step(s, in_recv, "receive")["op"] == "putaway"
        assert field_ops.lot_step(s, on_shelf, "issue")["fits"]         # issue may use a shelf lot: no switch
        assert field_ops.lot_step(s, "not-a-lot", "receive")["op"] is None
    page = OperationsPage(ctx)
    page.show()
    page.open_with(op="receive")
    page.scan.setText(in_recv)
    page.on_scan()
    _pump()
    assert page.op == "putaway" and page.f_product.currentData() == a and "Rafa koy" in page.scan_info.text()
    page.scan.setText(on_shelf)
    page.on_scan()
    _pump()
    assert page.op == "transfer" and page.f_from.currentData() == "ANA:A1-1"
    page.open_with(op="issue")
    page.scan.setText(on_shelf)
    page.on_scan()
    _pump()
    assert page.op == "issue"                                            # the current step fits: it stays
