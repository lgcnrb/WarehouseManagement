"""license.bin protection (wms/license_store.py): DPAPI-wrapped, hidden + system, useless when copied / edited."""
import sys

import pytest

from wms import license_store as store

DEV, OTHER = "AAAAA-BBBBB", "CCCCC-DDDDD"
win = pytest.mark.skipif(sys.platform != "win32", reason="Windows DPAPI / file attributes")


@pytest.fixture
def file(tmp_path, monkeypatch):
    f = tmp_path / "app" / "license.bin"
    monkeypatch.setattr(store, "FILE", f)
    monkeypatch.setattr(store, "LEGACY_FILES", [tmp_path / "old.kod"])
    monkeypatch.setattr(store, "REG_KEY", r"Software\WmsTestStore_" + tmp_path.name)
    monkeypatch.setattr(store, "SHARED_FILE", tmp_path / "programdata" / "license.bin")
    yield f
    if sys.platform == "win32":
        import winreg
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, store.REG_KEY)
        except OSError:
            pass


@win
def test_stored_form_is_dpapi_wrapped_visible_and_unreadable(file):
    assert store.write("WMS3-SECRET-CODE", DEV) == "file"
    raw = file.read_bytes()
    assert raw.startswith(store.MAGIC_DPAPI) and b"WMS3" not in raw and b"SECRET" not in raw
    assert store.read(DEV) == ("WMS3-SECRET-CODE", "file")
    assert store.open_blob(raw, OTHER) is None                     # wrong device: does not open
    import ctypes
    attrs = ctypes.windll.kernel32.GetFileAttributesW(str(file))
    assert not attrs & 0x2 and not attrs & 0x4                      # a normal, visible file in the program folder
    store._hide(file, True)                                         # hidden by 1.5.10 – 1.5.14 …
    store.read(DEV)
    assert not ctypes.windll.kernel32.GetFileAttributesW(str(file)) & 0x2    # … visible again after a read
    store._hide(file, True)
    store.write("WMS3-NEW", DEV)                                    # replacing a hidden file works
    assert store.read(DEV)[0] == "WMS3-NEW"


@win
def test_packaged_license_requires_local_windows_protection(file, monkeypatch):
    machine = b"pc-one:"

    def dpapi(data, device, protect):
        if protect:
            return machine + data
        return data[len(machine):] if data.startswith(machine) else None

    monkeypatch.setattr(store, "_requires_dpapi", lambda: True)
    monkeypatch.setattr(store, "_dpapi", dpapi)
    monkeypatch.setattr(store, "_reg_read", lambda: b"")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(store.seal("old format", DEV))
    assert store.read(DEV) == ("", "")
    assert store.write("new activation", DEV) == "file"
    assert store.read(DEV) == ("new activation", "file")
    machine = b"pc-two:"
    assert store.read(DEV) == ("", "")  # even retaining the original device code cannot unwrap the copied file
    monkeypatch.setattr(store, "_dpapi", lambda *_: None)
    old = file.read_bytes()
    with pytest.raises(OSError, match="Windows cihaz koruması"):
        store.write("replacement", DEV)
    assert file.read_bytes() == old


def test_edited_or_foreign_blob_does_not_open(file):
    store.write("WMS3-X", DEV)
    raw = bytearray(file.read_bytes())
    raw[-5] ^= 1
    assert store.open_blob(bytes(raw), DEV) is None
    assert store.open_blob(store.MAGIC_DPAPI + b"\x00" * 64, DEV) is None
    assert store.open_blob(b"junk", DEV) is None


@win
def test_older_plain_seal_is_read_and_upgraded(file):
    file.parent.mkdir(parents=True)
    file.write_bytes(store.seal("WMS3-OLD", DEV))                   # written by 1.5.2 – 1.5.9
    assert store.read(DEV) == ("WMS3-OLD", "file")
    assert file.read_bytes().startswith(store.MAGIC_DPAPI)          # upgraded in place


@win
def test_registry_copy_and_delete(file):
    assert store.keep_for_reinstall(DEV) is False                   # nothing stored yet
    store.write("WMS3-R", DEV)
    assert store.keep_for_reinstall(DEV) and store._reg_read().startswith(store.MAGIC_DPAPI)
    store.delete_all()
    assert not file.exists() and store.read(DEV) == ("", "")
