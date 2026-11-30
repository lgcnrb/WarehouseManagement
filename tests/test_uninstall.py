"""Fallback uninstaller (wms/uninstall.py): Smart App Control blocks the unsigned unins000.exe, the app removes itself.
Works only on a fake installation folder here; nothing real is touched."""
import sys
from pathlib import Path

import pytest

from wms import uninstall as un


def _fake_install(tmp_path: Path) -> Path:
    d = tmp_path / "Programs" / "WarehouseManagement"
    d.mkdir(parents=True)
    (d / "WarehouseManagement.exe").write_bytes(b"")
    (d / "unins000.dat").write_bytes(b"")
    (d / "unins000.exe").write_bytes(b"")
    return d


def test_install_dir_only_for_a_real_installation(tmp_path):
    d = _fake_install(tmp_path)
    assert un.install_dir(str(d / "WarehouseManagement.exe")) == d.resolve()
    (d / "unins000.dat").unlink()                        # portable zip / development: never deleted
    assert un.install_dir(str(d / "WarehouseManagement.exe")) is None
    assert un.install_dir(sys.executable) is None        # python.exe


def test_blocked_uninstaller_is_detected(tmp_path, monkeypatch):
    d = _fake_install(tmp_path)

    def blocked(*a, **k):
        raise OSError(4551, "An Application Control policy has blocked this file")
    monkeypatch.setattr(un.subprocess, "Popen", blocked)
    assert un.start_regular_uninstaller(d) is False
    started = []
    monkeypatch.setattr(un.subprocess, "Popen", lambda args, **k: started.append(args))
    assert un.start_regular_uninstaller(d) is True and started[0][0].endswith("unins000.exe")


def test_folder_is_deleted_by_cmd_after_exit(tmp_path, monkeypatch):
    d = _fake_install(tmp_path)
    got = []
    monkeypatch.setattr(un, "_run_detached", got.append)
    un.delete_folder_after_exit(d)
    assert got[0][0].lower().endswith("cmd.exe") and f'rd /s /q "{d}"' in got[0][-1]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows registry")
def test_registration_removed_only_for_this_installation(tmp_path, monkeypatch):
    import winreg
    d = _fake_install(tmp_path).resolve()
    base = r"Software\WmsTest_" + tmp_path.name
    monkeypatch.setattr(un, "UNINSTALL_KEY", base + r"\Uninstall")
    monkeypatch.setattr(un, "RUN_KEY", base + r"\Run")
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, un.UNINSTALL_KEY) as k:
            winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, str(d) + "\\")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, un.RUN_KEY) as k:
            winreg.SetValueEx(k, un.RUN_NAME, 0, winreg.REG_SZ, f'"{d}\\WarehouseManagement.exe" --tray')
        un.remove_registration(tmp_path / "other")                        # a different folder: nothing removed
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, un.UNINSTALL_KEY).Close()
        un.remove_registration(d)
        with pytest.raises(OSError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, un.UNINSTALL_KEY).Close()
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, un.RUN_KEY) as k, pytest.raises(OSError):
            winreg.QueryValueEx(k, un.RUN_NAME)
    finally:
        un._delete_reg_tree(winreg.HKEY_CURRENT_USER, base)


def test_installer_routes_uninstall_through_the_app():
    iss = (Path(__file__).resolve().parents[1] / "installer" / "WarehouseManagement.iss").read_text(encoding="utf-8-sig")
    assert 'Parameters: "--uninstall"' in iss and "'UninstallString'" in iss
    assert un.UNINSTALL_KEY.rsplit("\\", 1)[1] in iss        # same AppId as the installer

@pytest.fixture
def boxes(monkeypatch):
    """The real run() with message boxes answered automatically (1.5.2 crashed here: wrong import, never executed)."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    QApplication.instance() or QApplication([])
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: shown.append(("warning", a[2])))
    monkeypatch.setattr(QMessageBox, "information", lambda *a: shown.append(("information", a[2])))
    monkeypatch.setattr(QMessageBox, "critical", lambda *a: shown.append(("critical", a[2])))
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a: shown.append(("question", a[2])) or QMessageBox.StandardButton.Yes)
    return shown


def test_run_removes_the_program_when_windows_blocks_the_uninstaller(tmp_path, monkeypatch, boxes):
    done = []
    monkeypatch.setattr(un, "remove_registration", lambda app_dir: done.append("registration"))
    monkeypatch.setattr(un, "remove_shortcuts", lambda: done.append("shortcuts"))
    monkeypatch.setattr(un, "delete_folder_after_exit", lambda app_dir: done.append("folder"))
    rc, calls = _run(monkeypatch, tmp_path, boxes, un.KEEP, blocked=True)
    assert rc == 0 and calls == ["keep", ("unins", True)]
    assert done == ["registration", "shortcuts", "folder"]
    assert [k for k, _ in boxes] == ["information"]


def test_run_uses_the_regular_uninstaller_when_allowed(tmp_path, monkeypatch, boxes):
    monkeypatch.setattr(un, "delete_folder_after_exit", lambda app_dir: pytest.fail("must not delete"))
    rc, calls = _run(monkeypatch, tmp_path, boxes, un.KEEP)
    assert rc == 0 and calls[-1] == ("unins", True)           # silent: the questions were asked in our window


def test_cancelled_dialog_changes_nothing(tmp_path, monkeypatch, boxes):
    from PyQt6.QtWidgets import QDialog
    d = _fake_install(tmp_path).resolve()
    monkeypatch.setattr(un, "install_dir", lambda exe=None: d)
    monkeypatch.setattr(un, "other_instance_running", lambda: False)
    monkeypatch.setattr(un, "start_regular_uninstaller", lambda *a, **k: pytest.fail("must not uninstall"))
    real = un.make_dialog

    def fake(*a):
        dlg = real(*a)
        dlg.exec = lambda: QDialog.DialogCode.Rejected
        return dlg
    monkeypatch.setattr(un, "make_dialog", fake)
    assert un.run() == 1 and boxes == []

def test_run_refuses_while_the_app_is_open_or_not_installed(tmp_path, monkeypatch, boxes):
    monkeypatch.setattr(un, "delete_folder_after_exit", lambda app_dir: pytest.fail("must not delete"))
    monkeypatch.setattr(un, "install_dir", lambda exe=None: None)                # development / portable copy
    assert un.run() == 1
    monkeypatch.setattr(un, "install_dir", lambda exe=None: _fake_install(tmp_path).resolve())
    monkeypatch.setattr(un, "other_instance_running", lambda: True)
    assert un.run() == 1 and [k for k, _ in boxes] == ["warning", "warning"]


# ------------------------------------------------------------------ data / licence options (1.5.4)
def _data_home(tmp_path):
    import sqlite3
    home = tmp_path / ".wms"
    (home / "backups" / "auto").mkdir(parents=True)
    (home / "logs").mkdir()
    (home / "logs" / "wms.log").write_text("log", encoding="utf-8")
    (home / "backups" / "auto" / "wms_backup_20261101_080000.db").write_bytes(b"backup")
    c = sqlite3.connect(str(home / "warehouse.db"))
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE movement (id INTEGER PRIMARY KEY, qty REAL)")
    c.executemany("INSERT INTO movement (qty) VALUES (?)", [(i,) for i in range(40)])
    c.commit()
    c.close()
    return home


def test_backup_zip_holds_all_data_and_the_licence(tmp_path):
    import sqlite3
    import zipfile
    home = _data_home(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    z = un.backup_data(home, out, b"WMSL\x01blob", stamp="20261114-060000")
    assert z.name == "WarehouseManagement-Backup-20261114-060000.zip" and not list(out.glob("*.part"))
    with zipfile.ZipFile(z) as f:
        names = set(f.namelist())
        assert {"data/warehouse.db", "data/logs/wms.log", "data/backups/auto/wms_backup_20261101_080000.db",
                "license.bin", "README.txt"} <= names
        assert f.read("license.bin") == b"WMSL\x01blob"
        f.extract("data/warehouse.db", tmp_path / "x")
    with sqlite3.connect(str(tmp_path / "x" / "data" / "warehouse.db")) as c:      # every committed row is in the backup
        assert c.execute("SELECT COUNT(*), SUM(qty) FROM movement").fetchone() == (40, sum(range(40)))


def test_backup_refuses_bad_targets_and_busy_database(tmp_path, monkeypatch):
    home = _data_home(tmp_path)
    with pytest.raises(un.BackupError):
        un.backup_data(home, tmp_path / "missing")
    with pytest.raises(un.BackupError):
        un.backup_data(home, home / "backups")                  # would be deleted together with the data
    from wms import paths
    monkeypatch.setattr(paths, "_checkpointed", lambda db: False)
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(un.BackupError):
        un.backup_data(home, out)
    assert not list(out.iterdir())


def test_only_a_real_data_folder_can_be_deleted(tmp_path):
    home = _data_home(tmp_path)
    assert not un.safe_data_dir(Path.home()) and not un.safe_data_dir(Path(Path.home().anchor))
    assert not un.safe_data_dir(tmp_path / "nothing")
    app_dir = home / "app"                                      # the program inside the data folder: never
    app_dir.mkdir()
    assert not un.safe_data_dir(home, app_dir) and un.delete_data(home, app_dir) == [str(home)] and home.exists()
    app_dir.rmdir()
    assert un.safe_data_dir(home, tmp_path / "Programs") and un.delete_data(home) == [] and not home.exists()


def _run(monkeypatch, tmp_path, boxes, mode, backup_dir=None, home=None, blocked=False):
    """run() with a chosen option; program removal and licence store are recorded, not executed."""
    from PyQt6.QtWidgets import QDialog
    from wms import config, license_store as store
    d = _fake_install(tmp_path).resolve()
    calls = []
    monkeypatch.setattr(un, "install_dir", lambda exe=None: d)
    monkeypatch.setattr(un, "other_instance_running", lambda: False)
    monkeypatch.setattr(config, "DATA_DIR", home or tmp_path / "none")
    monkeypatch.setattr(un, "start_regular_uninstaller", lambda app_dir, silent=False: calls.append(("unins", silent)) or not blocked)
    monkeypatch.setattr(un, "delete_settings", lambda: calls.append("settings"))
    monkeypatch.setattr(store, "keep_for_reinstall", lambda dev: calls.append("keep") or True)
    monkeypatch.setattr(store, "delete_all", lambda: calls.append("licence deleted"))
    monkeypatch.setattr(store, "blob", lambda dev: b"WMSL\x01blob")
    real = un.make_dialog

    def fake(app_dir, data_home, version):
        dlg = real(app_dir, data_home, version)
        dlg.mode, dlg.backup_dir = mode, backup_dir
        dlg.exec = lambda: QDialog.DialogCode.Accepted
        return dlg
    monkeypatch.setattr(un, "make_dialog", fake)
    return un.run(), calls


def test_keep_option_parks_the_licence_and_leaves_data(tmp_path, monkeypatch, boxes):
    home = _data_home(tmp_path)
    rc, calls = _run(monkeypatch, tmp_path, boxes, un.KEEP, home=home)
    assert rc == 0 and calls == ["keep", ("unins", True)] and (home / "warehouse.db").exists()


def test_backup_option_deletes_only_after_a_verified_backup(tmp_path, monkeypatch, boxes):
    home = _data_home(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    rc, calls = _run(monkeypatch, tmp_path, boxes, un.BACKUP, backup_dir=out, home=home)
    assert rc == 0 and calls == ["licence deleted", "settings", ("unins", True)]
    assert len(list(out.glob("WarehouseManagement-Backup-*.zip"))) == 1 and not home.exists()


def test_failed_backup_deletes_and_removes_nothing(tmp_path, monkeypatch, boxes):
    home = _data_home(tmp_path)
    rc, calls = _run(monkeypatch, tmp_path, boxes, un.BACKUP, backup_dir=tmp_path / "missing", home=home)
    assert rc == 1 and calls == [] and (home / "warehouse.db").exists()
    assert boxes[-1][0] == "critical"


def test_delete_option_removes_data_licence_and_settings(tmp_path, monkeypatch, boxes):
    home = _data_home(tmp_path)
    rc, calls = _run(monkeypatch, tmp_path, boxes, un.DELETE, home=home)
    assert rc == 0 and calls == ["licence deleted", "settings", ("unins", True)] and not home.exists()


def test_dialog_delete_needs_the_tick(tmp_path, boxes):
    dlg = un.make_dialog(_fake_install(tmp_path), _data_home(tmp_path), "1.5.4")
    assert dlg.radios[un.KEEP].isChecked() and dlg.go.isEnabled()
    dlg.radios[un.DELETE].setChecked(True)
    assert not dlg.go.isEnabled()
    dlg.sure.setChecked(True)
    assert dlg.go.isEnabled()
    dlg.radios[un.BACKUP].setChecked(True)
    assert dlg.go.isEnabled() and dlg.target.isEnabled()
