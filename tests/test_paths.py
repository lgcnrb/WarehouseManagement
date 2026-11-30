"""English data-folder names and the one-time migration from the old Turkish names (wms/paths.py).
Stock accuracy first: a database must never be separated from its WAL or replaced by an empty one."""
import sqlite3
from contextlib import closing

import pytest

from wms import paths


@pytest.fixture
def homes(tmp_path, monkeypatch):
    old, new = tmp_path / ".depo_yonetimi", tmp_path / ".wms"
    monkeypatch.setattr(paths, "LEGACY_HOME", old)
    monkeypatch.setattr(paths, "DEFAULT_HOME", new)
    monkeypatch.delenv("WMS_HOME", raising=False)
    paths.migration_notes.clear()
    return old, new


def _db_with_wal(path, rows=50):
    """A database whose latest rows are only in the WAL (connection kept open while the caller checks)."""
    c = sqlite3.connect(str(path))
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA wal_autocheckpoint=0")
    c.execute("CREATE TABLE movement (id INTEGER PRIMARY KEY, qty REAL)")
    c.executemany("INSERT INTO movement (qty) VALUES (?)", [(i,) for i in range(rows)])
    c.commit()
    return c


def _count(path):
    with closing(sqlite3.connect(str(path))) as c:
        return c.execute("SELECT COUNT(*), SUM(qty) FROM movement").fetchone()


def _old_layout(old):
    (old / "yedekler" / "otomatik").mkdir(parents=True)
    (old / "yedekler" / "gecis_oncesi").mkdir()
    (old / "yedekler" / "guncelleme_oncesi_1.5.0").mkdir()
    (old / "yedekler" / "otomatik" / "depo_yedek_20261101_080000.db").write_bytes(b"x")
    (old / "logs").mkdir()
    (old / "hata.log").write_text("err", encoding="utf-8")
    (old / "cihaz_izni.kod").write_text("WMS3-X", encoding="utf-8")


def test_old_folder_is_migrated_with_all_committed_data(homes):
    old, new = homes
    old.mkdir()
    _old_layout(old)
    import shutil
    c = _db_with_wal(old.parent / "src.db")                     # a crash leaves the newest rows only in the WAL:
    shutil.copy(old.parent / "src.db", old / "depo.db")         # copy both files while the connection is open
    shutil.copy(old.parent / "src.db-wal", old / "depo.db-wal")
    c.close()
    assert (old / "depo.db-wal").stat().st_size > 0
    expect = (50, sum(range(50)))
    home = paths.data_home()
    assert home == new and not old.exists()
    assert (new / "warehouse.db").exists() and not (new / "depo.db").exists()
    assert _count(new / "warehouse.db") == expect
    assert (new / "error.log").read_text(encoding="utf-8") == "err"
    b = new / "backups"
    assert (b / "auto" / "depo_yedek_20261101_080000.db").exists()
    assert (b / "pre_migration").is_dir() and (b / "pre_update_1.5.0").is_dir()
    assert (new / "cihaz_izni.kod").exists()                    # moved into the app by license.py, not here
    assert paths.default_db(new) == new / "warehouse.db"


def test_database_with_unmerged_wal_keeps_its_name(homes, monkeypatch):
    old, new = homes
    new.mkdir()
    c = _db_with_wal(new / "depo.db")
    monkeypatch.setattr(paths, "_checkpointed", lambda db: False)   # e.g. another program holds it
    paths.migrate_home(new)
    c.close()
    assert (new / "depo.db").exists() and not (new / "warehouse.db").exists()
    assert paths.default_db(new) == new / "depo.db"                 # still used where it is: no empty database


def test_open_database_is_not_renamed(homes):
    old, new = homes
    new.mkdir()
    c = _db_with_wal(new / "fabrika_ornek.db")
    try:
        paths.migrate_home(new)
        assert (new / "fabrika_ornek.db").exists()                 # open (Windows file lock): left alone
        assert c.execute("SELECT COUNT(*) FROM movement").fetchone()[0] == 50
    finally:
        c.close()
    paths.migrate_home(new)                                         # next start, nobody holds it
    assert (new / "sample_factory.db").exists() and _count(new / "sample_factory.db")[0] == 50


def test_folder_in_use_by_old_version_is_used_untouched(homes, monkeypatch):
    old, new = homes
    old.mkdir()
    (old / "hata.log").write_text("x", encoding="utf-8")
    real = paths.os.replace

    def busy(a, b):
        if str(a) == str(old):
            raise PermissionError("in use")
        return real(a, b)
    monkeypatch.setattr(paths.os, "replace", busy)
    assert paths.data_home() == old and (old / "hata.log").exists() and not new.exists()


def test_external_db_path_with_old_names_is_mapped(homes):
    old, new = homes
    new.mkdir()
    _db_with_wal(new / "sample_factory.db").close()
    url = f"sqlite:///{(old / 'fabrika_ornek.db').as_posix()}"       # e.g. the WMS_DB environment variable
    assert paths.resolve_db(url) == f"sqlite:///{(new / 'sample_factory.db').as_posix()}"
    _db_with_wal(new / "depo.db").close()                           # folder moved, file not renamed yet
    assert paths.resolve_db(f"sqlite:///{(old / 'depo.db').as_posix()}").endswith("/.wms/depo.db")
    unknown = f"sqlite:///{(old / 'nothing.db').as_posix()}"
    assert paths.resolve_db(unknown) == unknown and paths.resolve_db("sqlite:///:memory:") == "sqlite:///:memory:"


def test_fresh_install_uses_english_names(homes):
    old, new = homes
    assert paths.data_home() == new and not old.exists()
    assert paths.default_db(new) == new / "warehouse.db"


def test_backup_list_sorts_old_and_new_names_by_date(tmp_path):
    for n in ("depo_yedek_20261101_080000.db", "wms_backup_20261103_080000.db", "depo_yedek_20261102_080000.db"):
        (tmp_path / n).write_bytes(b"x")
    assert [f.name[-18:-3] for f in paths.backup_files(tmp_path)] == [
        "20261101_080000", "20261102_080000", "20261103_080000"]


def test_rotation_counts_old_and_new_backups(tmp_path, monkeypatch):
    from wms import db
    from wms.db import init_db, make_engine
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    eng = make_engine(f"sqlite:///{(tmp_path / 'w.db').as_posix()}")
    init_db(eng)
    folder = tmp_path / "backups" / "pre_migration"
    folder.mkdir(parents=True)
    for i in range(6):
        (folder / f"depo_yedek_2000010{i}_000000.db").write_bytes(b"x")
    db._kept_backup(eng, paths.PRE_MIGRATION, keep=5)
    left = paths.backup_files(folder)
    assert len(left) == 5 and left[-1].name.startswith("wms_backup_")
    eng.dispose()

def test_old_registry_settings_move_to_the_new_key_once():
    """Versions up to 1.5.4 kept preferences (and a parked activation) under HKCU\\Software\\DepoYonetimi."""
    import os
    import winreg
    from wms import paths
    old, new = f"WmsTestOld_{os.getpid()}", f"WmsTestNew_{os.getpid()}"
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"Software\\{old}\\WMS") as k:
            winreg.SetValueEx(k, "theme", 0, winreg.REG_SZ, "dark")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"Software\\{old}") as k:
            winreg.SetValueEx(k, "License", 0, winreg.REG_BINARY, b"WMSL\x01x")
        assert paths.migrate_settings(old, new) is True
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"Software\\{new}\\WMS") as k:
            assert winreg.QueryValueEx(k, "theme")[0] == "dark"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"Software\\{new}") as k:
            assert bytes(winreg.QueryValueEx(k, "License")[0]) == b"WMSL\x01x"
        with pytest.raises(OSError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"Software\\{old}")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"Software\\{old}\\WMS") as k:      # an old version ran again
            winreg.SetValueEx(k, "theme", 0, winreg.REG_SZ, "light")
        assert paths.migrate_settings(old, new) is False                                    # the new key is not overwritten
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"Software\\{new}\\WMS") as k:
            assert winreg.QueryValueEx(k, "theme")[0] == "dark"
    finally:
        for key in (old, new):
            paths._delete_reg_tree(winreg, f"Software\\{key}")


def test_old_startup_entry_becomes_the_new_one(monkeypatch):
    import os
    import winreg
    from wms import autostart
    monkeypatch.setattr(autostart, "NAME", f"WmsTestNew_{os.getpid()}")
    monkeypatch.setattr(autostart, "LEGACY_NAME", f"WmsTestOld_{os.getpid()}")
    assert autostart.migrate_legacy() is False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, autostart.KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, autostart.LEGACY_NAME, 0, winreg.REG_SZ, r'"C:\old\DepoYonetimi.exe" --tray')
        assert autostart.migrate_legacy() is True and autostart.is_enabled()
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, autostart.KEY) as k:
            assert winreg.QueryValueEx(k, autostart.NAME)[0] == autostart.command()
            with pytest.raises(OSError):
                winreg.QueryValueEx(k, autostart.LEGACY_NAME)
    finally:
        autostart.set_enabled(False)


def test_installer_moves_an_old_installation():
    from pathlib import Path
    iss = (Path(__file__).resolve().parents[1] / "installer" / "WarehouseManagement.iss").read_text(encoding="utf-8-sig")
    for need in ("UsePreviousAppDir=no", "AppMutex=WarehouseManagement_Running,DepoYonetimi_Calisiyor",
                 "MigrateOldInstall", "\\DepoYonetimi.exe", "license.bin", "DefaultDirName={autopf}\\WarehouseManagement"):
        assert need in iss, need
