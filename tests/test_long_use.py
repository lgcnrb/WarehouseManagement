# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Years of use: limits that are only reached after a long time, and saving that must not slow down with the history."""
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy import event, select

from wms import db, paths, seal
from wms.db import init_db, make_engine, session_scope
from wms.models import Movement, Product
from wms.services import catalog, label_content, label_templates, labels, maintenance, shelf_life, stock, zpl

ANA, KUCUK = "ANA:A1-1", "KUCUK:STOK"


@pytest.fixture
def eng(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 'y.db'}")
    init_db(e)
    with session_scope(e) as s:
        for a in (ANA, KUCUK):
            stock.add_location(s, a)
    yield e
    e.dispose()


def product(s, name="Örnek konnektör"):
    p = catalog.save_product(s, None, {"name": name}).id
    stock.set_product_addresses(s, p, [ANA, KUCUK])
    return p


def test_a_large_lot_can_be_divided_more_than_99_times(eng):
    """The 100th part got a code that no scanner could read, and from the 101st on the lot could not be divided at all."""
    with session_scope(eng) as s:
        p = product(s)
        lot = stock.receive(s, p, 5000, to_addr=ANA).batch
    codes = []
    for _ in range(205):
        with session_scope(eng) as s:
            codes.append(stock.relocate(s, p, 10, ANA, KUCUK, batch=lot).batch)
    assert codes[:2] == [lot + "01", lot + "02"] and codes[98:101] == [lot + "99", lot + "00000100", lot + "00000101"]
    assert len(set(codes)) == 205
    with session_scope(eng) as s:
        for c in codes:
            assert stock.is_lot_code(c) and labels.parse_scan(c) == ("lot", c)
            assert stock.parent_batch(c) == lot and stock.root_batch(c) == lot
            assert stock.find_lot(s, c)["location"] == KUCUK
        # a part of a late part: its own parts start from 01 and do not count as parts of the first lot
        kid = stock._split(s, p, stock.get_location(s, KUCUK), codes[150], 3, {})
        assert kid == codes[150] + "01" and stock.parent_batch(kid) == codes[150] and stock.root_batch(kid) == lot
        assert stock.child_batch(s, lot) == lot + "00000206" and stock.child_batch(s, codes[150]) == codes[150] + "02"
        # first in, first out: parts of the same age leave in the order of their numbers
        order = [b for b, _q in stock.batches_at(s, p, stock.get_location(s, KUCUK).id) if b != kid]
        assert order == codes
        assert stock.balance(s, p, stock.get_location(s, ANA).id, lot) == 5000 - 2050
        assert stock.verify_balances(s) == [] and seal.verify(s)["ok"]


def test_every_code_is_read_back_the_same_way():
    root = "26120114100001"
    for code, parent in ((root, None), (root + "99", root), (root + "0102", root + "01"), (root + "00000100", root),
                         (root + "0000010007", root + "00000100"), (root + "0700000100", root + "07"),
                         (root + "0000010000000100", root + "00000100")):
        assert stock.is_lot_code(code) and stock.parent_batch(code) == parent and stock.root_batch(code) == root
        assert stock.LOT_CODE.match(code)
    for wrong in (root + "00", root + "100", root + "0000", root + "000001", "86900000123456"):
        assert not stock.is_lot_code(wrong), wrong
    assert stock.is_lot_code("261110-1232-01-1") and stock.parent_batch("261110-1232-01-1") == "261110-1232-01"


def test_old_format_lots_are_divided_without_a_limit(eng):
    with session_scope(eng) as s:
        p = product(s)
        stock.receive(s, p, 300, batch="201110-1232-01", to_addr=ANA)
        codes = [stock.relocate(s, p, 1, ANA, KUCUK, batch="201110-1232-01").batch for _ in range(105)]
        assert codes[0] == "201110-1232-01-1" and codes[-1] == "201110-1232-01-105"
        assert stock.child_batch(s, "201110-1232-0") == "201110-1232-0-1"            # a similar code is another lot
        assert stock.verify_balances(s) == []


def test_limits_are_said_clearly_and_nothing_is_written(eng, monkeypatch):
    with session_scope(eng) as s:
        p = product(s)
        t = datetime(2026, 1, 2, 3, 4)
        lot = stock.receive(s, p, 50, to_addr=ANA, ts=t).batch
        monkeypatch.setattr(stock, "MAX_LOTS_A_DAY", 1)
        with pytest.raises(stock.StockError, match="parti kodu sayısı doldu"):
            stock.receive(s, p, 5, ts=t)
        assert stock.next_batch(s, datetime(2026, 1, 3, 3, 4)).endswith("0001")
        stock.relocate(s, p, 1, ANA, KUCUK, batch=lot)
        monkeypatch.setattr(stock, "MAX_PARTS", 1)
        n = len(s.scalars(select(Movement.id)).all())
        with pytest.raises(stock.StockError, match="kez bölünebilir"):
            stock.relocate(s, p, 1, ANA, KUCUK, batch=lot)
        assert len(s.scalars(select(Movement.id)).all()) == n and stock.verify_balances(s) == []


def test_saving_does_not_read_the_whole_ledger(eng):
    """Every query of a receipt, a division and a move must use an index: otherwise each year makes saving slower."""
    with session_scope(eng) as s:
        p = product(s)
        lot = stock.receive(s, p, 50, to_addr=ANA).batch
    seen = []

    def watch(_conn, _cur, sql, params, _ctx, _many):
        if sql.lstrip().upper().startswith("SELECT") and re.search(r"\bFROM movement\b", sql):
            seen.append((sql, params))
    event.listen(eng, "before_cursor_execute", watch)
    try:
        with session_scope(eng) as s:
            got = stock.receive(s, p, 20).batch
            stock.putaway(s, p, 20, "ANA:GIRIS", ANA, batch=got)
            part = stock.relocate(s, p, 4, ANA, KUCUK, batch=lot).batch
            stock.to_area(s, p, 2, KUCUK, batch=part)
            stock.area_take(s, p, stock.DEFAULT_AREA, 1, consume=True)
    finally:
        event.remove(eng, "before_cursor_execute", watch)
    assert seen
    slow = set()
    with eng.connect() as c:
        for sql, params in seen:
            if sql.endswith("FROM movement ORDER BY id DESC LIMIT 1"):           # the last seal: reads one row
                continue
            for row in c.exec_driver_sql("EXPLAIN QUERY PLAN " + sql, params):
                if re.match(r"SCAN movement\b", row[3]):
                    slow.add((row[3], " ".join(sql.split())[:300]))
    assert slow == set(), "\n".join(map(str, slow))


def test_labels_of_late_parts_stay_readable():
    """The bars must not get thinner than on the labels printed so far, and the QR code not denser."""
    root = "26120114100001"
    for t in label_templates.PRESETS:
        bars, qr = [], []
        for code in (root + "99", root + "00000100", root + "00999999"):
            d = {**label_content.SAMPLES["lot"], "batch": code, "payload": labels.item_payload("KNV-0001", code, 10, "X-1")}
            bars.append(re.findall(r"\^BY(\d+)", zpl.label_zpl(t, d)))
            qr.append(len(label_content.qr_matrix(d["payload"])))
        assert bars[0] == bars[1] == bars[2] and qr[0] == qr[1] == qr[2], t.name


# ---------------------------------------------------------------- backups in the second place
@pytest.mark.parametrize("lost_after", [0, 1, 11, 40])
def test_empty_backups_cannot_push_out_every_good_one(eng, tmp_path, monkeypatch, lost_after):
    """The data is lost on any day of the month, nobody notices, and an empty backup is copied every day for over a
    year. The LAST good state must still be there: the files are opened, their presence alone proves nothing."""
    usb = tmp_path / "usb"
    usb.mkdir()
    monkeypatch.setattr(db, "PHOTO_DIR", tmp_path / "foto")
    db.PHOTO_DIR.mkdir()
    (db.PHOTO_DIR / "p1.jpg").write_bytes(b"good picture")
    with session_scope(eng) as s:
        p = product(s, "Değerli kayıt")
    folder = usb / paths.MIRROR_FOLDER
    day = [datetime(2027, 1, 20, 8)]

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return day[0]
    monkeypatch.setattr(db, "datetime", Clock)
    for _ in range(lost_after + 1):
        with session_scope(eng) as s:
            stock.receive(s, p, 1)
        db.mirror_backup(eng, usb)
        last_good = f"{day[0]:%Y%m%d}"
        day[0] += timedelta(days=1)
    empty = make_engine(f"sqlite:///{tmp_path / 'empty.db'}")
    init_db(empty)
    (db.PHOTO_DIR / "p1.jpg").unlink()
    for _ in range(70 if lost_after != 11 else 420):
        db.mirror_backup(empty, usb)
        day[0] += timedelta(days=1)
    empty.dispose()
    found = {}
    for f in paths.backup_files(folder):
        with closing(sqlite3.connect(f)) as c:
            found[paths._stamp(f)[:8]] = c.execute("SELECT COUNT(*) FROM movement").fetchone()[0]
    assert len(found) <= db.MIRROR_KEEP + db.MIRROR_MONTHS + 1
    assert found[last_good] == lost_after + 1 == max(found.values())
    assert (folder / "foto" / "p1.jpg").read_bytes() == b"good picture"


def test_a_normal_history_keeps_no_extra_backup(eng, tmp_path, monkeypatch):
    monkeypatch.setattr(db, "PHOTO_DIR", tmp_path / "none")
    day = [datetime(2027, 1, 1, 8)]

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return day[0]
    monkeypatch.setattr(db, "datetime", Clock)
    with session_scope(eng) as s:
        p = product(s)
    for _ in range(75):
        with session_scope(eng) as s:
            stock.receive(s, p, 1, ts=day[0])
        db.mirror_backup(eng, tmp_path)
        day[0] += timedelta(days=1)
    assert len(paths.backup_files(tmp_path / paths.MIRROR_FOLDER)) == db.MIRROR_KEEP + 1     # + the end of January


def test_one_backup_of_each_of_the_last_months_stays(eng, tmp_path, monkeypatch):
    monkeypatch.setattr(db, "PHOTO_DIR", tmp_path / "none")
    folder = tmp_path / paths.MIRROR_FOLDER
    folder.mkdir()
    for d in range(500):
        day = date(2025, 1, 1) + timedelta(days=d)
        (folder / f"{paths.BACKUP_PREFIX}{day:%Y%m%d}_080000.db").write_bytes(b"x")
    new = db.mirror_backup(eng, tmp_path)
    left = [paths._stamp(f)[:8] for f in paths.backup_files(folder)]
    assert new.exists() and len(left) <= db.MIRROR_KEEP + db.MIRROR_MONTHS
    months = sorted({x[:6] for x in left})
    assert len(months) == db.MIRROR_MONTHS and "20260131" in left and "20260130" not in left      # the last one of the month


def test_the_copied_folder_is_the_one_the_application_uses():
    from wms.config import DATA_DIR
    assert db.PHOTO_DIR == DATA_DIR / "foto" == maintenance.PHOTO_DIR


def test_copied_pictures_are_never_replaced_or_left_half_written(tmp_path, monkeypatch):
    src, dst = tmp_path / "foto", tmp_path / "copy"
    src.mkdir()
    monkeypatch.setattr(db, "PHOTO_DIR", src)
    (src / "a.jpg").write_bytes(b"aaaa")
    (src / "empty.jpg").write_bytes(b"")
    assert db._mirror_photos(dst) == 1 and db._mirror_photos(dst) == 0
    (src / "a.jpg").write_bytes(b"damaged")
    (src / "b.jpg").write_bytes(b"bbbb")
    import shutil
    real = shutil.copyfile

    def full_disk(a, b):
        real(a, b)
        raise OSError("disk full")
    monkeypatch.setattr(shutil, "copyfile", full_disk)
    with pytest.raises(OSError):
        db._mirror_photos(dst)
    assert sorted(f.name for f in dst.iterdir()) == ["a.jpg"]
    monkeypatch.setattr(shutil, "copyfile", real)
    assert db._mirror_photos(dst) == 1
    assert (dst / "a.jpg").read_bytes() == b"aaaa" and (dst / "b.jpg").read_bytes() == b"bbbb"


def test_expiry_dates_are_found_through_the_index(eng):
    with session_scope(eng) as s:
        p = product(s)
        stock.receive(s, p, 5, to_addr=ANA, expiry=date.today() + timedelta(days=5))
        assert [r["qty"] for r in shelf_life.expiring(s)] == [5] and s.get(Product, p) is not None
        assert maintenance.due_replacements(s) == []
    with eng.connect() as c:
        plan = " ".join(r[3] for r in c.exec_driver_sql(
            "EXPLAIN QUERY PLAN SELECT batch, min(expiry) FROM movement WHERE expiry IS NOT NULL AND batch != '' GROUP BY batch"))
        assert "ix_movement_expiry" in plan, plan
        assert c.exec_driver_sql("PRAGMA user_version").scalar() == db.SCHEMA_VERSION >= 33


def test_an_old_database_gets_the_index(eng):
    with eng.begin() as c:
        c.exec_driver_sql("DROP INDEX ix_movement_expiry")
        c.exec_driver_sql("PRAGMA user_version = 32")
    init_db(eng)
    with eng.connect() as c:
        assert c.exec_driver_sql("SELECT 1 FROM sqlite_master WHERE name = 'ix_movement_expiry'").scalar() == 1
        assert c.exec_driver_sql("PRAGMA user_version").scalar() == db.SCHEMA_VERSION
