"""The administrator chooses each user's pages; operators get a short menu by default."""
from sqlalchemy import select

from wms import authz
from wms.db import init_db, make_engine, session_scope
from wms.models import User
from wms.navigation import pages_for
from wms.services import auth, web_views


def test_admin_chooses_pages_and_menus_follow(tmp_path):
    eng = make_engine(f"sqlite:///{tmp_path / 'u.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "ali", "Ali", "OPERATOR", "parola1234")
        uid = s.scalar(select(User.id).where(User.username == "ali"))
        u = auth.user_dict(s.get(User, uid))
        default_pages = ["dashboard", "stock", "part_quantities", "operations", "area_ops", "terminal", "stock_adjust"]
        assert pages_for(u) == default_pages
        with authz.acting("ADMIN", "admin"):
            auth.set_user_pages(s, uid, ["operations", "labels", "users"], "admin")   # users: role may not → dropped
        u = auth.user_dict(s.get(User, uid))
        assert pages_for(u) == ["dashboard", "operations", "labels"]                 # home always open
        assert [n["key"] for n in web_views.nav(u)] == ["dashboard", "operations", "labels"]
        with authz.acting("ADMIN", "admin"):
            auth.set_user_pages(s, uid, None, "admin")
        assert pages_for(auth.user_dict(s.get(User, uid))) == default_pages
    assert pages_for({"role": "ADMIN", "pages": ["stock"]})[-1] == "web_admin"   # administrators see everything


def test_todo_only_work_the_user_can_open(tmp_path):
    """Today's work: purchasing only for catalog users with Reports; a task whose page is closed is not offered."""
    eng = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(eng)
    crit = [{"wh": "ANA", "status": "KRİTİK", "product_id": 1}, {"wh": "KUCUK", "status": "KRİTİK", "product_id": 1}]
    buy, move = "ürün kritik seviyede — satın alma gerekli", "ürün küçük depoya transfer bekliyor"
    with session_scope(eng) as s:
        texts = lambda u: {t["text"] for t in web_views.todo(s, u, crit)}
        assert {buy, move} <= texts({"role": "ADMIN", "pages": None})
        op = texts({"role": "OPERATOR", "pages": None})
        assert move in op and buy not in op                                  # operators: no purchasing
        assert move not in texts({"role": "OPERATOR", "pages": ["stock"]})   # Operations closed → no transfer task
        eng_tasks = {t["text"]: t["allowed"] for t in web_views.todo(s, {"role": "ENGINEER", "pages": ["operations"]}, crit)}
        assert eng_tasks[buy] is False and eng_tasks[move] is True          # Reports closed → shown, not clickable


def test_pages_inside_other_pages_only_when_both_are_open():
    """Audit log inside Users, Address transfer inside Operations, Web server inside Settings — only when the user can
    open both; otherwise the page stays in the menu (or is not offered at all)."""
    from wms.navigation import hosted_for
    admin = hosted_for({"role": "ADMIN", "pages": None})
    assert set(admin) == {"audit_log", "addr_transfer", "web_admin"}
    engineer = hosted_for({"role": "ENGINEER", "pages": None})
    assert "audit_log" not in engineer and "addr_transfer" in engineer          # no Users page: Audit log in the menu
    assert [n["key"] for n in web_views.nav("ENGINEER")].count("audit_log") == 1
    assert "addr_transfer" not in [n["key"] for n in web_views.nav("ENGINEER")]
    assert hosted_for({"role": "OPERATOR", "pages": None}) == {}                  # default menu: no Address transfer
    op = hosted_for({"role": "OPERATOR", "pages": ["operations", "addr_transfer"]})
    assert op["addr_transfer"][2] == "#/operations/addr"
    assert web_views.hosted({"role": "ADMIN", "pages": None})["audit_log"] == "#/users/audit"
