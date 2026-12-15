# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reset: password, word, two verified copies, a separately prepared database; a failure leaves everything as it was."""
import sqlite3
import time
from contextlib import closing

import pytest
from sqlalchemy import select

from load_helpers import PASSWORD, content, counts, database, form, picture_file, sound
from load_helpers import run as load
from wms import authz, db
from wms.db import get_setting, session_scope, set_setting
from wms.errors import DomainError
from wms.models import AuditLog, Product, User
from wms.services import auth, full_load, maintenance, reset, sessions, snapshot, stock


@pytest.fixture
def e(tmp_path, monkeypatch):
    yield from database(tmp_path, monkeypatch)


def do(engine, mode, password=PASSWORD, word=reset.WORD, **kw):
    return reset.run(engine, "yonetici", password, word, mode, **kw)


def photos():
    return sorted(f.name for f in maintenance.PHOTO_DIR.iterdir()) if maintenance.PHOTO_DIR.exists() else []


def state(engine):
    with session_scope(engine) as s:
        return counts_in(s), photos()


def counts_in(s):
    return [len(s.scalars(select(m)).all()) for m in (Product, User, AuditLog)] + [s.scalar(select(stock.Movement.id).limit(1))]


def loaded(engine, tmp_path, qty=5):
    folder = tmp_path / "Resimler"
    picture_file(folder, "K-1.jpg")
    return load(engine, form(engine, tmp_path, [{"main": "A-1", "main_qty": qty}, {"main": "A-2", "main_qty": 7}]), folder=folder)


def test_load_undo_and_load_again(e, tmp_path):
    with session_scope(e) as s:
        set_setting(s, "company_name", "Örnek Firma")
    loaded(e, tmp_path, qty=50)                                # a wrong quantity
    old_photos = photos()
    with session_scope(e) as s:                                # work goes on before the mistake is seen
        pid = s.scalar(select(Product.id))
        stock.receive(s, pid, 3, user="yonetici")
        auth.create_user(s, "yeni", "Yeni", "OPERATOR", PASSWORD)
        s.scalar(select(User).where(User.username == "operator")).active = False
        info = reset.summary(s)
    assert (info["products"], info["movements"], info["after_load"], info["photos"]) == (2, 3, 1, 1) and info["load"]
    out = do(e, reset.UNDO)
    assert content(e) == {} and counts(e)[0] == 0 and photos() == []
    assert len(old_photos) == 1 and snapshot.verify(out["backup"]["path"])["movements"] == 3
    with session_scope(e) as s:
        assert full_load.status(s)["open"] and get_setting(s, "company_name") == "Örnek Firma"
        users = {u.username: u.active for u in s.scalars(select(User))}
        assert users == {"yonetici": True, "operator": False, "yeni": True}        # today's accounts, not the backup's
        assert out["backup"]["sha"] in s.scalar(select(AuditLog.detail).where(AuditLog.action == reset.ACTION))
        assert auth.authenticate(s, "yonetici", PASSWORD)["role"] == "ADMIN"
    sound(e)
    loaded(e, tmp_path, qty=5)
    assert sorted(content(e).values()) == [5, 7] and len(photos()) == 1
    sound(e)


def test_undo_brings_back_the_photos_from_before_the_load(e, tmp_path):
    maintenance.PHOTO_DIR.mkdir()
    (maintenance.PHOTO_DIR / "before.jpg").write_bytes(b"1")
    loaded(e, tmp_path)
    (maintenance.PHOTO_DIR / "before.jpg").unlink()
    do(e, reset.UNDO)
    assert photos() == ["before.jpg"]


def test_each_load_is_taken_back_to_the_state_before_it(e, tmp_path):
    load(e, form(e, tmp_path, [{"main": "A-1"}]))                     # no stock
    load(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 5}]))
    do(e, reset.UNDO)
    assert content(e) == {} and counts(e)[0] == 1                     # the data of the first one is still there
    load(e, form(e, tmp_path, [{"main": "A-1", "main_qty": 6}]))
    assert list(content(e).values()) == [6]
    do(e, reset.UNDO)
    do(e, reset.UNDO)
    assert counts(e)[0] == 0
    sound(e)


def test_everything_keeps_only_administrators_and_basic_settings(e, tmp_path):
    loaded(e, tmp_path)
    with session_scope(e) as s:
        set_setting(s, "company_name", "Örnek Firma")
        set_setting(s, "session_idle_min", "15")
        set_setting(s, "something_else", "1")
        rev = int(get_setting(s, "data_rev", "0"))
    out = do(e, reset.EVERYTHING)
    with session_scope(e) as s:
        assert [u.username for u in s.scalars(select(User))] == ["yonetici"]
        assert get_setting(s, "company_name") == "Örnek Firma" and get_setting(s, "session_idle_min") == "15"
        assert get_setting(s, "something_else", "") == "" and int(get_setting(s, "data_rev")) > rev
        assert full_load.status(s)["open"]
    assert counts(e)[0] == 0 and counts(e)[2] == 0 and photos() == []
    sound(e)
    with pytest.raises(reset.ResetError, match="ilk yükleme yok"):
        do(e, reset.UNDO)
    # nothing is lost: the saved database and the photo are in both copies
    for path in (out["backup"]["path"], out["backup"]["second"]):
        assert snapshot.verify(path)["movements"] == 2 and snapshot.verify(path)["photos"] == 1


def test_download_reset_and_load_the_same_file(e, tmp_path):
    loaded(e, tmp_path)
    path = tmp_path / "all.xlsx"
    with session_scope(e) as s:
        full_load.workbook(s, str(path), pictures=True)
    before = content(e)
    do(e, reset.EVERYTHING)
    out = load(e, path.read_bytes())
    assert content(e) == before and out["photos_saved"] == 1       # the stock codes as well
    sound(e)


def test_nothing_happens_without_password_and_word(e, tmp_path, monkeypatch):
    loaded(e, tmp_path)
    before = state(e)
    monkeypatch.setattr(snapshot, "create", lambda *a, **k: pytest.fail("backup without confirmation"))
    with pytest.raises(auth.AuthError, match="yalnız yönetici"):
        reset.run(e, "operator", PASSWORD, reset.WORD, reset.EVERYTHING)
    for word in ("", "sıfırla", "SIFIRLA "):
        with pytest.raises(reset.ResetError, match="SIFIRLA"):
            do(e, reset.EVERYTHING, word=word)
    with pytest.raises(reset.ResetError, match="Geçersiz"):
        do(e, "x")
    assert state(e) == before
    with pytest.raises(auth.AuthError, match="Parola hatalı"):
        do(e, reset.EVERYTHING, password="yanlis")
    with authz.acting("ENGINEER", "x"), session_scope(e) as s, pytest.raises(DomainError, match="Yetkiniz yok"):
        reset.summary(s)
    assert state(e)[0][0] == before[0][0]


def test_refused_while_someone_else_is_signed_in(e, tmp_path):
    loaded(e, tmp_path)
    with session_scope(e) as s:
        own = sessions.start(s, {"username": "yonetici", "role": "ADMIN"}, "desktop", "PC")
        other = sessions.start(s, {"username": "operator", "role": "OPERATOR"}, "web", "Telefon")
    with pytest.raises(reset.ResetError, match=r"operator \(Web\)"):
        do(e, reset.UNDO, own_session=own)
    assert len(content(e)) == 2
    with session_scope(e) as s:
        sessions.end(s, other)
    do(e, reset.UNDO, own_session=own)
    with session_scope(e) as s:
        assert sessions.open_sessions(s) == []


@pytest.mark.parametrize("mode", [reset.UNDO, reset.EVERYTHING])
def test_failures_leave_everything_as_it_was(e, tmp_path, monkeypatch, mode):
    loaded(e, tmp_path)
    before = (content(e), state(e))

    def broken(*a, **k):
        raise snapshot.SnapshotError("disk dolu")
    with monkeypatch.context() as m:                            # no backup
        m.setattr(snapshot, "create", broken)
        with pytest.raises(snapshot.SnapshotError):
            do(e, mode)
    assert (content(e), state(e)) == before
    with monkeypatch.context() as m:                            # the new database is not sound
        m.setattr(reset, "_problems", lambda engine: ["bozuk"])
        with pytest.raises(reset.ResetError, match="hiçbir şey değişmedi"):
            do(e, mode)
    assert (content(e), state(e)) == before
    real, calls = reset._problems, []

    def bad_after_swap(engine):
        calls.append(engine.url.database)
        return ["bozuk"] if engine is e else real(engine)
    with monkeypatch.context() as m:                            # not sound after the change: put back
        m.setattr(reset, "_problems", bad_after_swap)
        with pytest.raises(reset.ResetError, match="yerine kondu"):
            do(e, mode)
    assert len(calls) == 2 and (content(e), state(e)) == before
    create = snapshot.create

    def someone_writes(engine, reason):
        out = create(engine, reason)
        with session_scope(engine) as s:
            stock.add_location(s, "ANA:X-1")
        return out
    with monkeypatch.context() as m:                            # a record after the backup would be lost
        m.setattr(snapshot, "create", someone_writes)
        with pytest.raises(reset.ResetError, match="Yedekten sonra"):
            do(e, mode)
    assert (content(e), state(e)) == before
    sound(e)


def test_undo_is_refused_when_the_backup_is_missing_or_changed(e, tmp_path):
    out = loaded(e, tmp_path)
    before = content(e)
    out["backup"]["path"].unlink()
    data = bytearray(out["backup"]["second"].read_bytes())
    data[len(data) // 2] ^= 1
    out["backup"]["second"].write_bytes(data)
    with pytest.raises(snapshot.SnapshotError, match="bulunamadı veya değişmiş"):
        do(e, reset.UNDO)
    assert content(e) == before


def test_a_locked_database_is_not_changed_and_does_not_freeze(e, tmp_path, monkeypatch):
    """Another program holds the database: sqlite3's backup() would wait for ever. The other program's record stays."""
    loaded(e, tmp_path)
    before, real = content(e), db.replace_content
    monkeypatch.setattr(db, "REPLACE_TIMEOUT", 0.5)

    def locked(engine, source):
        with closing(sqlite3.connect(engine.url.database, isolation_level=None)) as other:
            other.execute("BEGIN IMMEDIATE")
            other.execute("INSERT INTO setting (key, value) VALUES ('from_other', '1')")
            try:
                real(engine, source)
            finally:
                other.execute("COMMIT")
    monkeypatch.setattr(reset, "replace_content", locked)
    started = time.monotonic()
    with pytest.raises(reset.ResetError, match="veriler değişmedi"):
        do(e, reset.EVERYTHING)
    assert time.monotonic() - started < 30 and content(e) == before and len(photos()) == 1
    with session_scope(e) as s:
        assert get_setting(s, "from_other") == "1"
    sound(e)


def test_restore_needs_the_password(e, tmp_path):
    from wms.db import backup_database
    path = backup_database(e, tmp_path / "bak")
    loaded(e, tmp_path)
    with pytest.raises(auth.AuthError):
        reset.restore(e, "yonetici", "yanlis", path)
    with pytest.raises(auth.AuthError):
        reset.restore(e, "operator", PASSWORD, path)
    assert len(content(e)) == 2
    (tmp_path / "x.db").write_bytes(b"x")
    with pytest.raises(reset.ResetError, match="kullanılamaz"):
        reset.restore(e, "yonetici", PASSWORD, tmp_path / "x.db")
    assert reset.restore(e, "yonetici", PASSWORD, path).is_file()
    assert content(e) == {}
    with session_scope(e) as s:
        assert "geri yükleme" in s.scalar(select(AuditLog.detail).order_by(AuditLog.id.desc()))
    sound(e)


def test_first_load_undo_retains_notes_from_the_backup(e, tmp_path):
    from wms.services import user_messages

    with session_scope(e) as s:
        target = s.scalar(select(User.id).where(User.username == "operator"))
        user_messages.send(s, "yonetici", target, "note", "İlk yüklemeden önceki not")
        original, = user_messages.mailbox(s, "operator")["items"]
        admin = s.scalar(select(User.id).where(User.username == "yonetici"))
        user_messages.send(s, "operator", admin, "note", "Aldım", reply_to=original["id"])
    loaded(e, tmp_path)
    do(e, reset.UNDO)
    with session_scope(e) as s:
        msg, = user_messages.mailbox(s, "operator")["items"]
        assert msg["body"] == "İlk yüklemeden önceki not" and msg["read"]
        reply, = user_messages.mailbox(s, "yonetici")["items"]
        assert reply["quote"] == msg["body"]
