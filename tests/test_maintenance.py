"""Maintenance module: machines, machine–part, equivalents, photo, orders, new reports, backup copy, email."""
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import select

from wms import db, paths
from wms.db import init_db, make_engine, session_scope
from wms.services import catalog, mailer, maintenance as mt, report_builder as rb, stock


@pytest.fixture
def eng(tmp_path, monkeypatch):
    monkeypatch.setattr(mt, "PHOTO_DIR", tmp_path / "foto")
    e = make_engine(f"sqlite:///{tmp_path / 'm.db'}")
    init_db(e)
    yield e
    e.dispose()


def _prod(s, code, qty=0, addr="ANA:A1-1"):
    p = catalog.save_product(s, None, {"brand": "X", "code": code, "name": f"Parça {code}"})
    if qty:
        if not s.scalar(select(stock.Location.id).where(stock.Location.code == addr.split(":")[1])):
            stock.add_location(s, addr)
        stock.receive(s, p.id, qty, to_addr=addr, user="t")
    return p


def test_machines_parts_learning_and_intervals(eng):
    with session_scope(eng) as s:
        m = mt.save_machine(s, None, "  Pres   3 ", "Pres hattı")
        assert m.name == "Pres 3"
        with pytest.raises(mt.MaintenanceError, match="zaten var"):
            mt.save_machine(s, None, "pres 3")                       # case difference = same machine
        a = _prod(s, "A", 10)
        b = _prod(s, "B", 5, "ANA:A1-2")
        mt.set_machine_parts(s, m.id, [a.id])
        t0 = datetime.now() - timedelta(days=40)
        for d in (0, 10, 20):                                       # replaced every 10 days
            stock.issue(s, a.id, 1, "ANA:A1-1", ref="Pres 3", user="t", ts=t0 + timedelta(days=d), receiver="Ali")
        mt.learn_part(s, "PRES 3", b.id)                            # learned as it is used
        parts = {r["sku"]: r for r in mt.machine_parts(s, m.id)}
        assert set(parts) == {a.sku, b.sku} and parts[b.sku]["source"] == "kullanım"
        assert parts[a.sku]["uses"] == 3 and parts[a.sku]["avg_days"] == 10 and parts[a.sku]["available"] == 7
        assert mt.parts_of(s, "pres 3") == {a.id, b.id} and mt.machines_of(s, a.id) == ["Pres 3"]
        mt.save_machine(s, m.id, "Pres 3", "Hat 1", user="t", station="2. istasyon")
        assert mt.machine_places(s, a.id) == [{"name": "Pres 3", "line": "Hat 1", "station": "2. istasyon"}]
        assert "Ali" in mt.receivers(s)
        r = rb.build(s, "replacement_interval", rb.Params(date.today(), date.today()))
        row = next(x for x in r.rows if x[1] == a.sku)
        assert row[3] == 3 and row[6] == 10 and row[7] == 20 and row[9] == "GECİKTİ"    # 20 days > 10 × 1.2
        h = rb.build(s, "usage_history", rb.Params(date.today() - timedelta(days=60), date.today()))
        assert h.rows[0][7] == "Ali"                                 # receiver column


def test_alternatives_and_photo(eng, tmp_path):
    from PIL import Image
    with session_scope(eng) as s:
        a, b, c = _prod(s, "A"), _prod(s, "B", 3), _prod(s, "C")
        assert mt.set_alternatives(s, a.id, [b.sku, c.sku.lower()]) == sorted([b.sku, c.sku])
        assert [x["sku"] for x in mt.alternatives(s, b.id)] == [a.sku]          # both directions
        assert mt.alternatives(s, a.id)[0]["available"] == 3
        mt.set_alternatives(s, a.id, [c.sku])
        assert mt.alternatives(s, b.id) == []
        with pytest.raises(mt.MaintenanceError, match="bulunamadı"):
            mt.set_alternatives(s, a.id, ["YOK-0001"])
        src = tmp_path / "x.png"
        Image.new("RGB", (2400, 1200), "red").save(src)
        name = mt.set_photo(s, a.id, src)
        f = mt.photo_path(s.get(type(a), a.id))
        assert f and f.name == name and max(Image.open(f).size) == 1000
        mt.set_photo(s, a.id, None)
        assert not f.exists() and mt.photo_path(s.get(type(a), a.id)) is None
        bad = tmp_path / "bad.png"
        bad.write_bytes(b"not an image")
        with pytest.raises(mt.MaintenanceError, match="açılamadı"):
            mt.set_photo(s, a.id, bad)


def test_orders_receive_cancel_and_status(eng):
    with session_scope(eng) as s:
        a, b = _prod(s, "A"), _prod(s, "B")
        o = mt.create_order(s, [(a.id, 10), (b.id, 4), (a.id, 2)], "Tedarikçi X",
                            expected=datetime.now() - timedelta(days=1))
        no = o.no
        assert no.startswith(f"SIP-{datetime.now().year}-")
        d = mt.orders(s)[0]
        assert d["status"] == "ACIK" and d["late"] and {l["qty"] for l in d["lines"]} == {12, 4}
        assert mt.on_order(s) == {a.id: 12, b.id: 4}
        mt.check_receipt_order(s, no, a.id, 5)
        m = stock.receive(s, a.id, 5, batch="", order_no=no, user="t")
        d = mt.orders(s)[0]
        assert d["status"] == "KISMI" and mt.on_order(s)[a.id] == 7
        assert mt.open_orders_for(s, a.id)[0]["remaining"] == 7
        with pytest.raises(mt.MaintenanceError, match="iptal edilemez"):
            mt.set_order_status(s, o.id, "IPTAL")
        stock.cancel_operation(s, m.id, "t", any_user=True)          # receipt undone → received quantity drops
        assert mt.orders(s)[0]["status"] == "ACIK" and mt.on_order(s)[a.id] == 12
        stock.receive(s, a.id, 12, batch="", order_no=no, user="t")
        stock.receive(s, b.id, 4, batch="", order_no=no, user="t")
        assert mt.orders(s)[0]["status"] == "TAMAM" and mt.on_order(s) == {}
        with pytest.raises(mt.MaintenanceError, match="tamamlandı"):
            mt.check_receipt_order(s, no, a.id, 1)
        o2 = mt.create_order(s, [(b.id, 1)])
        mt.set_order_status(s, o2.id, "IPTAL")
        assert mt.orders(s, open_only=True) == []
        with pytest.raises(mt.MaintenanceError):
            mt.create_order(s, [(a.id, 0)])
        with pytest.raises(mt.MaintenanceError, match="tam sayı"):
            mt.create_order(s, [(a.id, 1.5)])


def test_lot_aging_and_shortage_on_order(eng):
    with session_scope(eng) as s:
        a = _prod(s, "A")
        stock.add_location(s, "ANA:A1-1")
        stock.receive(s, a.id, 3, to_addr="ANA:A1-1", user="t", ts=datetime.now() - timedelta(days=400))
        stock.set_rule(s, a.id, "ANA", 5, 10)
        r = rb.build(s, "lot_aging", rb.Params(date.today(), date.today(), idle_days=180))
        assert len(r.rows) == 1 and r.rows[0][7] >= 400 and r.kpis[1][1] == "1"
        sh = rb.build(s, "shortage", rb.Params(date.today(), date.today()))
        assert sh.columns[-1].title == "Siparişte (açık)" and sh.rows[0][-1] is None
        mt.create_order(s, [(a.id, 7)])
        sh = rb.build(s, "shortage", rb.Params(date.today(), date.today()))
        assert sh.rows[0][-1] == 7


def test_migration_seeds_machines_from_history(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    e = make_engine(f"sqlite:///{tmp_path / 'old.db'}")
    init_db(e)
    with session_scope(e) as s:
        a = _prod(s, "A", 5)
        stock.issue(s, a.id, 1, "ANA:A1-1", ref="Hat 2 ", user="t")
        pid = a.id
    with e.begin() as c:                                             # old database: machine table empty, version 6
        c.exec_driver_sql("DELETE FROM machine_part")
        c.exec_driver_sql("DELETE FROM machine")
        c.exec_driver_sql("PRAGMA user_version = 6")
    init_db(e)
    with session_scope(e) as s:
        assert mt.machine_names(s) == ["Hat 2"] and mt.parts_of(s, "Hat 2") == {pid}
    e.dispose()


def test_mirror_backup(eng, tmp_path):
    target = tmp_path / "usb"
    target.mkdir()
    with session_scope(eng) as s:
        db.set_setting(s, "backup_mirror_dir", str(target))
    ok, msg = db.auto_mirror(eng)
    assert ok and (target / "WarehouseManagement_backups").exists()
    assert db.auto_mirror(eng) == (None, "")                        # received today
    with session_scope(eng) as s:
        db.set_setting(s, "backup_mirror_dir", str(tmp_path / "yok"))
    ok, msg = db.auto_mirror(eng, force=True)
    assert ok is False and "ulaşılamıyor" in msg
    with session_scope(eng) as s:
        assert db.get_setting(s, "backup_mirror_error")
    for i in range(db.MIRROR_KEEP + 3):                              # old copies are deleted
        (target / "WarehouseManagement_backups" / f"depo_yedek_2000010{i:02d}_000000.db").write_bytes(b"x")
    db.mirror_backup(eng, target)
    assert len(paths.backup_files(target / "WarehouseManagement_backups")) == db.MIRROR_KEEP


def test_mail_summary_password_and_send(eng, monkeypatch):
    assert mailer.unprotect(mailer.protect("Gizli-123")) == "Gizli-123"
    assert mailer.protect("Gizli-123") != "Gizli-123"
    with session_scope(eng) as s:
        a = _prod(s, "A", 1)
        stock.set_rule(s, a.id, "ANA", 5, 10)
        stock.receive(s, a.id, 2, batch="", user="t")                # waiting in receiving
        mailer.save_config(s, {"mail_enabled": True, "mail_host": "smtp.ornek.com", "mail_port": 587,
                               "mail_security": "starttls", "mail_user": "depo@ornek.com",
                               "mail_from": "depo@ornek.com", "mail_to": "a@ornek.com; b@ornek.com",
                               "mail_hour": 7}, password="Gizli-123")
        cfg = mailer.load_config(s)
        assert cfg["recipients"] == ["a@ornek.com", "b@ornek.com"] and "Gizli" not in db.get_setting(s, "mail_pass")
        subject, html, text, n = mailer.build_summary(s)
        assert n >= 2 and "siparişi verilmemiş" in text and a.code in text and "giriş stoğu" in text
        assert mailer.due(s, datetime.now().replace(hour=9))
        assert not mailer.due(s, datetime.now().replace(hour=6))
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent["host"] = (host, port)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def starttls(self, context):
            sent["tls"] = True

        def login(self, u, p):
            sent["login"] = (u, p)

        def send_message(self, m):
            sent["to"] = m["To"]
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    mailer.send(cfg, subject, html, text)
    assert sent == {"host": ("smtp.ornek.com", 587), "tls": True, "login": ("depo@ornek.com", "Gizli-123"),
                    "to": "a@ornek.com, b@ornek.com"}
    with session_scope(eng) as s:
        mailer.mark_sent(s, datetime.now().replace(hour=9))
        assert not mailer.due(s, datetime.now().replace(hour=10))
    with pytest.raises(mailer.MailError, match="Geçersiz"):
        mailer.validate({**cfg, "recipients": ["kotu-adres"]})
