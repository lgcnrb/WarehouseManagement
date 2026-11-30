"""Equipment register: information only (never stock), list spellings, history, calibration, photos, lists, web."""
from datetime import date, timedelta

import pytest
from sqlalchemy import text

from wms import authz
from wms.db import SCHEMA_VERSION, init_db, make_engine, schema_version, session_scope
from wms.models import Equipment, Movement, Product
from wms.services import auth, catalog, equipment as eq, picklists, stock, web_views


@pytest.fixture()
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'e.db'}")
    init_db(e)
    return e


def test_save_canonical_history_and_code(eng):
    with session_scope(eng) as s:
        a = eq.save(s, None, {"name": "  Dijital   kumpas ", "type": "ölçü ALETİ", "person": "Ahmet Usta",
                              "place": "bakım atölyesi"}, "muhendis")
        assert (a.code, a.name, a.type, a.place, a.qty, a.status) == (
            "EKP-0001", "Dijital kumpas", "Ölçü aleti", "Bakım atölyesi", 1, "KULLANIMDA")   # list spellings
        assert "Ahmet Usta" in picklists.values(s, picklists.PERSON)          # a new name joins the people list
        b = eq.save(s, None, {"name": "Falçata", "code": " ekp 77 ", "qty": 6}, "muhendis")
        assert b.code == "EKP77" and eq.next_code(s) == "EKP-0002"
        with pytest.raises(eq.EquipmentError, match="başka bir ekipmanda"):
            eq.save(s, None, {"name": "X", "code": "ekp77"})
        with pytest.raises(eq.EquipmentError, match="boş olamaz"):
            eq.save(s, None, {"name": "  "})
        with pytest.raises(eq.EquipmentError, match="en az 1"):
            eq.save(s, a.id, {"qty": 0})
        eq.save(s, a.id, {"person": "", "place": "Ana depo", "status": "ARIZALI"}, "bakim")
        texts = [h["text"] for h in eq.history(s, a.id)]
        assert texts[-1] == "Kayıt oluşturuldu"
        assert {"Kimde: Ahmet Usta → —", "Nerede: Bakım atölyesi → Ana depo", "Durum: Kullanımda → Arızalı"} <= set(texts)
        assert eq.find_code(s, "ekp-0001")["id"] == a.id and eq.find_code(s, "yok") is None


def test_people_are_users_plus_added_names(eng):
    with session_scope(eng) as s:
        auth.create_user(s, "ali", "Ali Veli", "OPERATOR", "parola1234")
        assert "Ali Veli" in picklists.values(s, picklists.PERSON)
        picklists.add(s, picklists.PERSON, "Hakan Öz")
        with pytest.raises(picklists.PickListError, match="zaten listede"):
            picklists.add(s, picklists.PERSON, "hakan OZ.")                 # same name, other spelling
        with pytest.raises(picklists.SimilarExists):
            picklists.add(s, picklists.PERSON, "Hakan Özz")                 # look-alike
        e = eq.save(s, None, {"name": "Multimetre", "person": "hakan öz"})
        assert e.person == "Hakan Öz"
        assert picklists.rename(s, picklists.PERSON, "Hakan Öz", "Hakan Özkan") == "Hakan Özkan"
        assert s.get(Equipment, e.id).person == "Hakan Özkan"              # rename reaches the records
        assert picklists.usage(s, picklists.PERSON) == {"Hakan Özkan": 1}
        assert [d["sku"] for d in picklists.products_using(s, picklists.PERSON, "Hakan Özkan")] == [e.code]
        with pytest.raises(picklists.PickListError):
            picklists.rename(s, picklists.PERSON, "Ali Veli", "Ali")          # a user's name is not edited here


def test_calibration_due_and_summary(eng):
    today = date.today()
    with session_scope(eng) as s:
        eq.save(s, None, {"name": "Kumpas", "cal_last": today - timedelta(days=360), "cal_next": today - timedelta(days=3)})
        eq.save(s, None, {"name": "Mikrometre", "cal_next": today + timedelta(days=12)})
        eq.save(s, None, {"name": "Tork", "cal_next": today + timedelta(days=200)})
        eq.save(s, None, {"name": "Eski", "cal_next": today - timedelta(days=50), "status": "HURDA"})   # not followed
        due = eq.calibration_due(s)
        assert [(r["name"], r["cal_status"]) for r in due] == [("Kumpas", "GECİKTİ"), ("Mikrometre", "YAKLAŞIYOR")]
        st = eq.summary(eq.list_equipment(s))
        assert (st["total"], st["cal_late"], st["cal_soon"]) == (3, 1, 1)
        with pytest.raises(eq.EquipmentError, match="önce olamaz"):
            eq.save(s, None, {"name": "Ters", "cal_last": today, "cal_next": today - timedelta(days=1)})


def test_editing_needs_catalog_permission(eng):
    with session_scope(eng) as s:
        with authz.acting("OPERATOR", "operator"), pytest.raises(eq.EquipmentError):
            eq.save(s, None, {"name": "Kumpas"})
        with authz.acting("ENGINEER", "muhendis"):
            assert eq.save(s, None, {"name": "Kumpas"}).id


def test_never_touches_stock(eng):
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman"})
        stock.receive(s, p.id, 5, "ANA")
        before = s.scalar(text("SELECT COUNT(*) FROM movement"))
        e = eq.save(s, None, {"name": "Transpalet", "qty": 2, "place": "Ana depo"})
        eq.save(s, e.id, {"qty": 3, "status": "BAKIMDA"})
        assert s.scalar(text("SELECT COUNT(*) FROM movement")) == before
        assert stock.verify_balances(s) == []


def test_photos_keep_add_remove(eng, tmp_path):
    from PIL import Image
    files = []
    for i in range(3):
        f = tmp_path / f"p{i}.png"
        Image.new("RGB", (40, 30), (i * 80, 0, 0)).save(f)
        files.append(f)
    with session_scope(eng) as s:
        e = eq.save(s, None, {"name": "Kumpas"})
        names = eq.set_photos(s, e.id, [], files[:2])
        assert len(names) == 2 and all(eq.photo_path(n) for n in names)
        kept = eq.set_photos(s, e.id, [names[1]], [files[2]])
        assert kept[0] == names[1] and eq.photo_path(names[0]) is None      # the removed file is deleted
        with pytest.raises(eq.EquipmentError, match="En fazla"):
            eq.set_photos(s, e.id, kept, files * 1)
        assert eq.get(s, e.id)["photos"] == kept
        assert any(h["text"] == "Fotoğraflar güncellendi" for h in eq.history(s, e.id))


def test_technical_value_rename_reaches_products(eng):
    """The technical-value branch was nested in the nameplate branch: renaming a value left products unchanged."""
    with session_scope(eng) as s:
        p = catalog.save_product(s, None, {"brand": "X", "code": "OR1", "name": "O-ring", "specs": {"Malzeme": "NBR"}})
        kind = picklists.spec_kind("Malzeme")
        picklists.add(s, kind, "Nitril (NBR)")
        picklists.merge(s, kind, "Nitril (NBR)", ["NBR"])
        assert s.get(Product, p.id).specs["Malzeme"] == "Nitril (NBR)"


def test_web_view_and_todo(eng):
    from wms.services import web_pages
    today = date.today()
    with session_scope(eng) as s:
        eq.save(s, None, {"name": "Kumpas", "cal_next": today + timedelta(days=5)})
        d = web_pages.call(s, {"role": "VIEWER", "username": "x", "pages": None}, "equipment", "r", {})
        assert d["rows"][0]["name"] == "Kumpas" and "cal_last" in d["rows"][0]
        text_ = "ekipmanın kalibrasyonu yaklaştı / geçti"
        admin = {t["text"]: t for t in web_views.todo(s, {"role": "ADMIN", "pages": None})}
        assert admin[text_]["n"] == 1 and admin[text_]["allowed"]
        op = {t["text"] for t in web_views.todo(s, {"role": "OPERATOR", "pages": None})}
        assert text_ not in op                                     # Equipment is not in the operator's menu


def test_migration_creates_tables_on_old_database(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'old.db'}")
    init_db(e)
    with e.begin() as c:
        c.exec_driver_sql("DROP TABLE equipment_log")
        c.exec_driver_sql("DROP TABLE equipment")
        c.exec_driver_sql("PRAGMA user_version = 26")
    from wms.db import migrate
    migrate(e)
    assert schema_version(e) == SCHEMA_VERSION >= 27
    with session_scope(e) as s:
        assert eq.save(s, None, {"name": "Kumpas"}).code == "EKP-0001"
        assert s.query(Movement).count() == 0
