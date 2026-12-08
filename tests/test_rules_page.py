"""Stock rules page: plain cells (no widget per cell), an editor only while editing, only changed rows are saved."""
from PyQt6.QtWidgets import QApplication

from wms.db import init_db, make_engine, session_scope
from wms.services import auth, catalog, stock


def test_rules_table_edit_and_save_only_changes(tmp_path):
    from wms.ui.base import Context
    from wms.ui.pages.rules import RulesPage
    app = QApplication.instance() or QApplication([])
    eng = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Admin", "ADMIN", "admin12345")
        a = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman"}).id
        b = catalog.save_product(s, None, {"brand": "SKF", "code": "6205", "name": "Rulman 2"}).id
        stock.set_rule(s, b, "ANA", 2, 8)
        stock.set_rule(s, b, "KUCUK", 0, 0)
        user = auth.user_dict(s.query(auth.User).filter_by(username="admin").one())
    page = RulesPage(Context(eng, user))
    page.refresh()
    t = page.table
    assert t.cellWidget(0, 1) is None                       # no spin widgets in the table
    disabled = page.pids.index(b)
    assert t.item(disabled, 3).text() == t.item(disabled, 4).text() == "0"
    row = page.pids.index(a)
    delegate = t.itemDelegate()
    idx = t.model().index(row, 1)
    ed = delegate.createEditor(t.viewport(), None, idx)
    delegate.setEditorData(ed, idx)
    ed.setValue(3)
    delegate.setModelData(ed, t.model(), idx)
    assert t.item(row, 1).text() == "3" and page.save_btn.text().endswith("· 1")
    with session_scope(eng) as s:                         # meanwhile someone else changes product b's rule
        stock.set_rule(s, b, "ANA", 5, 9)
    page.save()
    with session_scope(eng) as s:
        rules = stock.get_rules(s)
        from wms.services import reports
        assert (b, "KUCUK") not in rules
        assert stock.get_rules(s, include_disabled=True)[(b, "KUCUK")] == (0, 0)
        assert all(row["wh"] != "KUCUK" for row in reports.critical_items(s))
    assert rules[(a, "ANA")][0] == 3
    assert rules[(b, "ANA")] == (5, 9)                      # unchanged row is not written back over it
    page.close()
    app.processEvents()
