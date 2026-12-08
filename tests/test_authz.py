"""Service-layer authorisation: role × operation matrix, completeness check, allow / deny in a real flow, denied even
when the UI is bypassed."""
import ast
import inspect
from pathlib import Path

import pytest
from sqlalchemy import func, select

from wms import authz
from wms.config import PERMISSIONS, ROLES, can
from wms.db import init_db, make_engine, session_scope
from wms.errors import DomainError
from wms.models import Movement
from wms.services import (auth, catalog, counting, equipment, excel_setup, full_load, maintenance, minmax, picklists,  # noqa: F401
                          reservations, reset, stock)

ROOT = Path(__file__).resolve().parents[1]


def test_matrix_every_guarded_function_every_role():
    """A role without permission is rejected by every protected function — without touching the database (called with s=None)."""
    assert len(authz.REGISTRY) >= 40
    mods = {"stock": stock, "counting": counting, "auth": auth, "catalog": catalog, "maintenance": maintenance,
            "reservations": reservations, "minmax": minmax, "picklists": picklists, "equipment": equipment,
            "excel_setup": excel_setup, "full_load": full_load, "reset": reset}
    checked = 0
    for name, perm in authz.REGISTRY.items():
        assert perm in PERMISSIONS, name
        mod, fn = name.split(".")
        f = getattr(mods[mod], fn)
        nargs = len([p for p in inspect.signature(f).parameters.values()
                     if p.default is inspect.Parameter.empty and p.kind == p.POSITIONAL_OR_KEYWORD])
        for role in ROLES:
            if can(role, perm):
                continue
            with authz.acting(role, "x"), pytest.raises(DomainError, match="Yetkiniz yok"):
                f(*([None] * nargs))
            checked += 1
    assert checked > 60
    with authz.acting("VIEWER", "v"):                         # a viewer cannot do any write operation
        assert not any(authz.allowed(p) for p in set(authz.REGISTRY.values()))


def test_every_writing_stock_function_is_guarded():
    """Every public function in stock.py that writes movements (move / _out / _split…) must go through a permission
    check — this test catches a new function whose decorator was forgotten."""
    src = (ROOT / "wms" / "services" / "stock.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    writers = {"move", "_out", "_split", "receive", "putaway", "assign_lot", "adjust_to", "issue", "relocate",
               "area_take", "to_area", "close_area"}
    system = {"move", "rebuild_balances", "migrate_transit_split"}      # low level / schema migration (system job)
    missing = []
    for n in tree.body:
        if not isinstance(n, ast.FunctionDef) or n.name.startswith("_") or n.name in system:
            continue
        calls = {c.func.id for c in ast.walk(n) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
        if calls & writers and f"stock.{n.name}" not in authz.REGISTRY:
            missing.append(n.name)
    assert missing == [], f"yetki denetimi olmayan yazan fonksiyonlar: {missing}"


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'a.db'}")
    init_db(e)
    with session_scope(e) as s:                                # setup: system job (no role)
        pid = catalog.save_product(s, None, {"brand": "X", "code": "A", "name": "Rulman"}).id
        stock.add_location(s, "ANA:A1-1")
        lot = stock.receive(s, pid, 10, user="sys").batch
    yield e, pid, lot
    e.dispose()


def _moves(e):
    with session_scope(e) as s:
        return s.scalar(select(func.count()).select_from(Movement))


def test_direct_stock_correction_is_admin_only_and_keeps_history(eng):
    e, pid, lot = eng
    n0 = _moves(e)
    for role in ("ENGINEER", "OPERATOR", "VIEWER"):
        with authz.acting(role, "deneme"), session_scope(e) as s:
            with pytest.raises(stock.StockError, match="Yetkiniz yok"):
                stock.correct_stock(s, pid, "ANA:GIRIS", lot, 6, 10, "Depo kontrolü")
    assert _moves(e) == n0

    with authz.acting("ADMIN", "yonetici"), session_scope(e) as s:
        with pytest.raises(stock.StockError, match="stoğu değişti"):
            stock.correct_stock(s, pid, "ANA:GIRIS", lot, 6, 9, "Depo kontrolü")
        with pytest.raises(stock.StockError, match="gerekçesini yazın"):
            stock.correct_stock(s, pid, "ANA:GIRIS", lot, 6, 10, "")
        move = stock.correct_stock(s, pid, "ANA:GIRIS", lot, 6, 10, "Depo kontrolü")
        assert (move.qty, move.note, move.user, move.ref) == (4, "Depo kontrolü", "yonetici", stock.CORRECTION_REF)
        mid = move.id
        found = stock.correct_stock(s, pid, stock.SMALL_STOCK, None, 2, 0, "Küçük depo kontrolü")
        assert found.batch and found.batch != lot

    with authz.acting("ENGINEER", "muhendis"), session_scope(e) as s:
        with pytest.raises(stock.StockError, match="Yetkiniz yok"):
            stock.reverse_movement(s, mid, user="muhendis")
        assert stock.balance(s, pid, stock.get_location(s, "ANA:GIRIS").id, lot) == 6
        assert stock.balance(s, pid, stock.get_location(s, stock.SMALL_STOCK).id) == 2
        assert stock.verify_balances(s) == []
    assert _moves(e) == n0 + 2


def test_real_flows_by_role(eng):
    e, pid, lot = eng
    n0 = _moves(e)
    for role in ("VIEWER",):                                   # viewer: no stock operation at all
        with authz.acting(role, "izleyici"), pytest.raises(stock.StockError, match="Yetkiniz yok"):
            with session_scope(e) as s:
                stock.putaway(s, pid, 10, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="izleyici")
    assert _moves(e) == n0                                    # denied: nothing was written
    with authz.acting("OPERATOR", "ali"):
        with session_scope(e) as s:                          # operator: warehouse operations allowed
            m = stock.putaway(s, pid, 10, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="ali")
            stock.issue(s, pid, 2, "ANA:A1-1", user="ali", ref="Hat")
            mid = m.id
        with session_scope(e) as s:                          # but cannot undo someone else's operation
            with pytest.raises(stock.StockError, match="Yetkiniz yok"):
                stock.cancel_operation(s, mid, "ali", any_user=True)
        for call in (lambda s: stock.adjust_to(s, pid, "ANA:A1-1", 5, user="ali"),       # adjustment: engineer
                     lambda s: stock.add_location(s, "ANA:Z9-9"),                         # locations: catalogue
                     lambda s: stock.set_rule(s, pid, "ANA", 1, 5),                       # kural
                     lambda s: catalog.save_product(s, None, {"brand": "Y", "code": "B"}),
                     lambda s: auth.create_user(s, "veli", "V", "OPERATOR", "Parola1234"),
                     lambda s: counting.open_counts(s, ["ANA:A1-1"], "ali")):
            with pytest.raises(DomainError, match="Yetkiniz yok"):
                with session_scope(e) as s:
                    call(s)
    with authz.acting("ENGINEER", "muh"):
        with session_scope(e) as s:                          # engineer: adjustment, can cancel anyone's operation
            stock.adjust_to(s, pid, "ANA:A1-1", 7, user="muh")
            with pytest.raises(DomainError, match="Yetkiniz yok"):
                auth.create_user(s, "veli", "V", "OPERATOR", "Parola1234")   # users: administrator only
    with session_scope(e) as s:
        assert stock.verify_balances(s) == []


def test_ui_context_carries_role(eng):
    """The UI session (ctx.scope) carries the signed-in user's role: even if a viewer finds a way on screen, the service
    rejects the operation and nothing is written."""
    from PyQt6.QtWidgets import QApplication
    from wms.ui.base import Context
    QApplication.instance() or QApplication([])
    e, pid, lot = eng
    n0 = _moves(e)
    ctx = Context(e, {"username": "izleyici", "role": "VIEWER", "full_name": "İzleyici"})
    with pytest.raises(stock.StockError, match="Yetkiniz yok"):
        with ctx.scope() as s:
            stock.putaway(s, pid, 10, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="izleyici")
    assert _moves(e) == n0 and authz.actor() is None           # the role context is cleared when the block ends
    from wms.ui.pages.operations import OperationsPage
    page = OperationsPage(ctx)                                  # even if the button is disabled, submit() called directly
    page.show()
    page.open_with(op="putaway")
    page.scan.setText(lot)
    page.on_scan()
    page.f_to.setCurrentText("ANA:A1-1")
    page._submit()
    assert "Yetkiniz yok" in page.err.text() and _moves(e) == n0
    page.close()
