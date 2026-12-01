"""End-to-end daily flow — as an OPERATOR, through the screens (including service-layer permissions):

  goods receipt (2 packages) → putaway (lot label) → issue to area → consume from area (machine) → return from area →
  putaway of the returned package → consume from shelf → undo own operation → blind count of a count opened by the
  manager → issue to area / consume on the field terminal.

After every step: no error, ledger = current stock, both seal chains intact, no unlotted stock on shelves, no 'error'
finding in the possible-error audit, product total = receipts − consumption. An operation the operator is not allowed
to do is rejected."""
import pytest
from PyQt6.QtWidgets import QApplication
from sqlalchemy import select

from wms import seal
from wms.db import init_db, make_engine, session_scope
from wms.models import Location, StockBalance
from wms.services import audit, auth, catalog, counting, maintenance, stock
from wms.ui.base import Context


def _check(e, pid, expected, where):
    with session_scope(e) as s:
        assert stock.verify_balances(s) == [], f"{where}: defter ≠ anlık stok"
        assert seal.verify(s)["ok"] and seal.verify(s, seal.AUDIT)["ok"], f"{where}: mühür"
        shelves = {l.id for l in s.scalars(select(Location).where(Location.kind == "NORMAL"))}
        loose = s.scalars(select(StockBalance).where(StockBalance.batch == "", StockBalance.qty > 0,
                                                     StockBalance.location_id.in_(shelves))).all()
        assert not loose, f"{where}: rafta partisiz stok"
        errs = [f for f in audit.run(s) if f["severity"] == "error"]
        assert not errs, f"{where}: denetim hatası {errs}"
        total = sum(q for (l, p, b), q in stock.lots(s, pid).items())
        assert abs(total - expected) < 1e-9, f"{where}: toplam {total} ≠ {expected}"


@pytest.fixture
def env(tmp_path):
    QApplication.instance() or QApplication([])
    e = make_engine(f"sqlite:///{tmp_path / 'e2e.db'}")
    init_db(e)
    with session_scope(e) as s:                                         # setup: administrator / system
        auth.create_user(s, "admin", "Yönetici", "ADMIN", "Parola1234")
        auth.create_user(s, "ali", "Ali Operatör", "OPERATOR", "Parola1234")
        pid = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman"}).id
        for a in ("ANA:A1-1", "KUCUK:K1-1"):
            stock.add_location(s, a)
        stock.set_product_addresses(s, pid, ["ANA:A1-1", "KUCUK:K1-1"])
        maintenance.save_machine(s, None, "Pres 3")
        admin = auth.user_dict(s.scalar(select(auth.User).where(auth.User.username == "admin")))
        ali = auth.user_dict(s.scalar(select(auth.User).where(auth.User.username == "ali")))
    yield e, pid, Context(e, ali), Context(e, admin)
    e.dispose()


def test_operator_full_day(env):
    from wms.ui.pages.counting import CountPage
    from wms.ui.pages.operations import OperationsPage
    from wms.ui.pages.terminal import TerminalPage
    e, pid, op, adm = env
    page = OperationsPage(op)
    page.show()
    total = 0

    def ok(where):
        assert page.err.text() == "", f"{where}: {page.err.text()}"
        _check(e, pid, total, where)

    # 1) goods receipt: 2 packages × 10
    lots = []
    for _ in range(2):                                   # two deliveries: one record and one lot each
        page.open_with(op="receive", product_id=pid, qty=10)
        page.submit()
        if page.err.text():                              # the same quantity again: the duplicate warning asks once more
            page.submit()
        total += 10
        ok("mal kabul")
        lots += [l["batch"] for l in page.label_panel.lots]
    assert len(lots) == 2 and all(stock.is_lot_code(x) for x in lots)

    # 2) putaway: with the lot label, not to a single assigned shelf → a shelf is chosen
    for lot in lots:
        page.open_with(op="putaway")
        page.scan.setText(lot)
        page.on_scan()
        page.f_to.setCurrentText("ANA:A1-1")
        page.submit()
        ok(f"adresleme {lot}")

    # 3) main → line-side store: both packages go to the line-side shelf (flow: receiving → main → line-side → area)
    page.open_with(op="transfer", product_id=pid, qty=20)
    page.f_to.setCurrentText("KUCUK:K1-1")
    page.submit()
    ok("küçük depoya taşı")
    with session_scope(e) as s:
        assert stock.balance(s, pid, stock.get_location(s, "KUCUK:K1-1").id) == 20

    # 3b) issue to area from the line-side store (no machine / receiver asked)
    page.open_with(op="area_out", product_id=pid, qty=6)
    page.submit()
    ok("alana ver")

    # 4) consume from area: machine required
    page.open_with(op="area_use", product_id=pid)
    page.f_qty.setValue(4)
    page.f_ref.setText("Pres 3")
    page.f_note.setText("Arıza")
    page.submit()
    total -= 4
    ok("alandan tüket")

    # 5) return from area: remaining 2 → receiving area (sub-lot); then the returned package is put away
    page.open_with(op="area_close", product_id=pid)
    page.f_qty.setValue(2)
    page.submit()
    ok("alandan iade")
    with session_scope(e) as s:
        back = [b for b, q in stock.batches_at(s, pid, stock.get_location(s, "KUCUK:GIRIS").id) if q > 0]
    assert len(back) == 1 and back[0]                                  # back to where it came from: the line-side store
    page.open_with(op="putaway")
    page.scan.setText(back[0])
    page.on_scan()
    page.f_to.setCurrentText("KUCUK:K1-1")
    page.submit()
    ok("iade paketini adresleme")

    # 6) consume from shelf + undo right away (the operator's own operation)
    page.open_with(op="issue", product_id=pid, qty=1)
    page.f_ref.setText("Pres 3")
    page.submit()
    assert page.err.text() == ""
    page._undo_last()
    ok("raftan tüket + geri al")

    # 7) the operator cannot do what they are not allowed to (even if the screen is bypassed)
    with pytest.raises(Exception, match="Yetkiniz yok"):
        with op.scope() as s:
            stock.adjust_to(s, pid, "ANA:A1-1", 0, user="ali")
    _check(e, pid, total, "yetkisiz düzeltme denemesi")

    # 8) the manager opens the shelf for counting → the operator blind-counts → the manager approves (two-person rule)
    with adm.scope() as s:
        cid = counting.open_counts(s, ["KUCUK:K1-1"], "admin")[0]
    cp = CountPage(op)
    cp.show()
    cp.refresh()
    assert cp.count_id == cid
    for sp in cp.spins:
        sp.setValue(sp.maximum() if sp.maximum() < 1e6 else 0)
    with session_scope(e) as s:
        on_shelf = {b: q for b, q in stock.batches_at(s, pid, stock.get_location(s, "KUCUK:K1-1").id)}
    for i, r in enumerate(cp.rows):
        cp.spins[i].setValue(on_shelf.get(r["batch"], 0))               # whatever is on the shelf (no difference)
    from PyQt6.QtWidgets import QMessageBox
    QMessageBox.question = lambda *a, **k: QMessageBox.StandardButton.Yes   # submit confirmation (in this test)
    cp.submit()
    cp.close()
    _check(e, pid, total, "sayım")

    # 9) field terminal: issue to area → consume
    t = TerminalPage(op)
    t.show()
    t.refresh()
    t.scan.setText(lots[1])                                            # the second package with 10 pcs on the shelf
    t.on_scan()
    assert t.item and t.item["kind"] == "NORMAL" and t.item["have"] == 10
    t.f_qty.setValue(3)
    t.submit()
    assert "Kaydedildi" in t.status.text()
    _check(e, pid, total, "terminal alana ver")
    t.mode.set_current("issue")
    assert t.area_grid.count() == 1                                    # items in the area: selected by tapping
    t.area_grid.itemAt(0).widget().click()
    assert t.item and t.item["kind"] == "ALAN" and t.item["have"] == 3
    t.f_qty.setValue(3)
    t.f_machine.setCurrentText("Pres 3")
    t.submit()
    assert "Kaydedildi" in t.status.text(), t.status.text()
    total -= 3
    _check(e, pid, total, "terminal tüket")
    t.close()
    page.close()
    QApplication.instance().processEvents()
