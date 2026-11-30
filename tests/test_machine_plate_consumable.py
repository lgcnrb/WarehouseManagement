"""Machine nameplate data, consumable (sarf) type on products, reason on deactivation."""
import pytest

from wms.config import DEACTIVATE_REASONS
from wms.db import init_db, make_engine, session_scope
from wms.models import Product
from wms.services import catalog, maintenance, picklists, stock


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'p.db'}")
    init_db(e)
    return e


def test_nameplate_flexible_and_canonical(eng):
    from wms.services import nameplate
    with session_scope(eng) as s:
        m = maintenance.save_machine(s, None, "Pres 3", line="Hat 1", plate={
            "açıklama": "Örnek makine", "Gerilim (AC)": "380 v", "Frekans": "50/60 hz",
            "Maks. güç tüketimi": "80", "Akım": "12,5 A", "Demirbaş no": " DMB-001 ", "Soğutma suyu": "15 °C", "Faz": ""})
        row = next(r for r in maintenance.list_machines(s) if r["id"] == m.id)
        assert row["plate"] == {"Açıklama": "Örnek makine", "Gerilim (AC)": "380 V", "Frekans": "50/60 Hz",
                                "Maks. güç tüketimi": "80 kW", "Akım": "12,5 A", "Demirbaş no": "DMB-001",
                                "Soğutma suyu": "15 °C"}                 # list spelling, number + unit, empty row dropped
        assert "Soğutma suyu" in picklists.values(s, nameplate.PROP_KIND)     # a new property joins the shared list
        maintenance.save_machine(s, m.id, "Pres 3", line="Hat 1")            # plate omitted → kept
        assert m.plate["Akım"] == "12,5 A"
        with pytest.raises(maintenance.MaintenanceError):
            maintenance.save_machine(s, m.id, "Pres 3", plate={"Ağırlık": "ağır"})
        picklists.rename(s, nameplate.kind("Soğutma suyu"), "15 °C", "15 °C giriş", actor="t")    # Lists page rename
        assert m.plate["Soğutma suyu"] == "15 °C giriş"
        assert [d["name"] for d in picklists.products_using(s, nameplate.PROP_KIND, "Akım")] == ["Pres 3"]


def test_legacy_nameplate_columns_migrated(tmp_path):
    from sqlalchemy import text
    from wms.db import _plate_from_columns
    e = make_engine(f"sqlite:///{tmp_path / 'l.db'}")
    init_db(e)
    with session_scope(e) as s:
        m = maintenance.save_machine(s, None, "Eski pres")
        mid = m.id
    with e.begin() as c:
        c.execute(text("UPDATE machine SET power='7,5 kW', voltage='400 V 3~', plate_json='{}' WHERE id=:i"), {"i": mid})
    _plate_from_columns(e)
    with session_scope(e) as s:
        assert next(r for r in maintenance.list_machines(s) if r["id"] == mid)["plate"] == {
            "Nominal güç": "7,5 kW", "Gerilim (AC)": "400 V 3~"}


def test_consumable_from_shared_list(eng):
    with session_scope(eng) as s:
        assert "Kayış / bant" in picklists.values(s, picklists.CONSUMABLE)
        p = catalog.save_product(s, None, {"brand": "X", "code": "BELT", "consumable": "  kayış / BANT "})
        assert p.consumable == "Kayış / bant"                      # canonical spelling, never a variant
        catalog.save_product(s, p.id, {"brand": "X", "code": "BELT", "consumable": ""})
        assert s.get(Product, p.id).consumable == ""


def test_deactivate_reason_kept_and_cleared(eng):
    with session_scope(eng) as s:
        stock.add_location(s, "ANA:A1-1")
        p = catalog.save_product(s, None, {"brand": "X", "code": "R1"})
        stock.set_product_addresses(s, p.id, ["ANA:A1-1"])
        stock.receive(s, p.id, 5, to_addr="ANA:A1-1")             # with a movement it is deactivated, not deleted
        assert catalog.deactivate_product(s, p.id, DEACTIVATE_REASONS[0]) == "deactivated"
        d = catalog.product_dict(s.get(Product, p.id))
        assert not d["active"] and d["inactive_reason"] == DEACTIVATE_REASONS[0]
        catalog.reactivate_product(s, p.id)
        assert s.get(Product, p.id).inactive_reason == ""
    assert DEACTIVATE_REASONS[-1] == "Diğer"


def test_machine_nameplate_photo(eng, tmp_path):
    from PIL import Image
    src = tmp_path / "plate.png"
    Image.new("RGB", (2400, 1200), (200, 200, 200)).save(src)
    with session_scope(eng) as s:
        m = maintenance.save_machine(s, None, "Pres 4")
        name = maintenance.set_machine_photo(s, m.id, src)
        f = maintenance.machine_photo_path(m)
        assert f and f.name == name and max(Image.open(f).size) == 1600        # kept readable, scaled down
        row = next(r for r in maintenance.list_machines(s) if r["id"] == m.id)
        assert row["photo"] == name
        maintenance.set_machine_photo(s, m.id, None)
        assert m.photo == "" and not f.exists()


def test_machine_line_information(tmp_path):
    """Machines carry line, station, manufacturer, model and serial number (schema 13)."""
    eng = make_engine(f"sqlite:///{(tmp_path / 'm.db').as_posix()}")
    init_db(eng)
    with session_scope(eng) as s:
        m = maintenance.save_machine(s, None, "Hat 3 · Pres", "Hat 3", station="2. istasyon", maker="Örnek Makine",
                                     model="PR-100", serial="SN-1")
        maintenance.save_machine(s, m.id, "Hat 3 · Pres", "Hat 3", model="PR-100 X")   # omitted fields kept
        with pytest.raises(maintenance.MaintenanceError):
            maintenance.save_machine(s, None, "X", colour="red")
    with session_scope(eng) as s:
        row = next(r for r in maintenance.list_machines(s) if r["name"] == "Hat 3 · Pres")
        assert (row["line"], row["station"], row["maker"], row["model"], row["serial"]) == \
            ("Hat 3", "2. istasyon", "Örnek Makine", "PR-100 X", "SN-1")
        assert maintenance.line_names(s) == ["Hat 3"]
    eng.dispose()
