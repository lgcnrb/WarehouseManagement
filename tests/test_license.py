"""Device lock: the code is the vendor's signature (Ed25519), specific to the device and the customer name, does not
pass on another computer; the app holds no secret able to make codes; the licensee is shown in the app; earlier codes
stay valid; vendor tool."""
import json
import os
import sys
from pathlib import Path

import pytest

from wms import ed25519
from wms import license as lic

SEED = bytes(range(32))
TOOLS = Path(__file__).resolve().parents[1] / "tools"


def sign(device: str, customer: str | None = "Örnek Makina Ltd. Şti.", seed: bytes = SEED) -> str:
    return lic.format_code(ed25519.sign(seed, lic.message(device, customer)), customer)


@pytest.fixture(autouse=True)
def vendor_key(monkeypatch):
    """Tests use their own vendor key: the real private key is not needed."""
    monkeypatch.setattr(lic, "LICENSE_PUBKEY", ed25519.public_key(SEED).hex())


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(lic.store, "FILE", tmp_path / "app" / "license.bin")
    monkeypatch.setattr(lic.store, "LEGACY_FILES", [tmp_path / "data" / "cihaz_izni.kod"])
    monkeypatch.setattr(lic.store, "REG_KEY", r"Software\WmsTest_" + tmp_path.name)
    monkeypatch.setattr(lic.store, "SHARED_FILE", tmp_path / "programdata" / "license.bin")
    monkeypatch.setenv("WMS_LICENSE", "1")
    return tmp_path


@pytest.fixture
def vendor(tmp_path, monkeypatch):
    sys.path.insert(0, str(TOOLS))
    import activation_codes as V
    monkeypatch.setattr(V, "DIR", tmp_path)
    monkeypatch.setattr(V, "LOG_FILE", tmp_path / "cihazlar.json")
    monkeypatch.setattr(V, "KEY_FILE", tmp_path / "lisans_anahtari.key")
    return V


def test_signed_code_bound_to_device_and_customer():
    dev = lic.device_code()
    assert len(dev) == 11 and dev[5] == "-" and dev == lic.device_code()        # stable
    code = sign(dev)
    assert code.startswith("WMS3-")
    assert lic.verify(code, dev) == {"customer": "Örnek Makina Ltd. Şti.", "kind": "v3"}
    assert lic.check_code(code.lower().replace("-", " \n"), dev)                 # spelling / line layout does not matter
    assert not lic.check_code(code, "AAAAA-BBBBB")                               # another computer
    i = len(code) // 2                                                           # fails if a single character changes
    assert not lic.check_code(code[:i] + ("A" if code[i] != "A" else "B") + code[i + 1:], dev)
    assert not lic.check_code(sign(dev, seed=os.urandom(32)), dev)              # signature with another key
    assert not lic.check_code(code[:-3], dev) and not lic.check_code("", dev) and not lic.check_code(dev, dev)
    with pytest.raises(ValueError):
        lic.message("123", "X")


def test_customer_name_cannot_be_changed():
    """The name is part of the signature: changing the name in the code (keeping the signature) and re-encoding fails."""
    dev = lic.device_code()
    _name, sig = lic.parse(sign(dev, "Gerçek Müşteri"))
    forged = lic.format_code(sig, "Sahte Müşteri")
    assert lic.parse(forged)[0] == "Sahte Müşteri" and not lic.check_code(forged, dev)
    raw = bytearray(lic._b32(lic._norm(sign(dev, "ABC"))[len(lic.PREFIX):]))
    assert raw[0] == 3 and len(raw) == 1 + 3 + 64
    raw[0] = 200                                                                 # corrupt length byte
    assert lic.parse(lic._group(lic.PREFIX, bytes(raw))) is None


def test_customer_name_rules():
    assert lic.norm_customer("  ÖRNEK   Ltd ") == "ÖRNEK Ltd"
    assert lic.norm_customer("Çağrı İş Makİne") == "Çağrı İş Makİne"           # Turkish letters are preserved
    for bad in ("", "   ", "x" * 61, "Ad\x00Soyad"):
        with pytest.raises(ValueError):
            lic.norm_customer(bad)
    c = sign(lic.device_code(), "Şık Ürün Ğ")
    assert lic.verify(c)["customer"] == "Şık Ürün Ğ"


def test_older_formats_still_valid():
    """WMS2 (signed without name) and v1 (only device + code in the LEGACY list) stay valid."""
    dev = lic.device_code()
    v2 = sign(dev, None)
    assert v2.startswith("WMS2-") and lic.verify(v2, dev) == {"customer": "", "kind": "v2"}
    assert not lic.check_code(v2, "AAAAA-BBBBB")
    assert lic.verify("CJV2-IFE2-42CX-AVXW", "HHZSR-GCGUR")["kind"] == "v1"
    assert lic.check_code("cjv2 ife2 42cx avxw", "HHZSR-GCGUR")
    assert not lic.check_code("CJV2-IFE2-42CX-AVXW", "AAAAA-BBBBB")
    assert not lic.check_code("CJV2-IFE2-42CX-AVXX", "HHZSR-GCGUR")


def test_app_holds_no_code_generating_secret():
    """The app holds only the public key: no code-making function and no symmetric secret."""
    src = Path(lic.__file__).read_text(encoding="utf-8")
    assert not hasattr(lic, "activation_code") and not hasattr(lic, "_SECRET")
    assert "hmac" not in src and "sign(" not in src


def test_real_public_key_is_valid():
    import re
    real = re.search(r'^LICENSE_PUBKEY = "([0-9a-f]{64})"', Path(lic.__file__).read_text(encoding="utf-8"), re.M)
    assert real and ed25519._decompress(bytes.fromhex(real.group(1))) is not None   # valid point on the curve


def test_locked_until_activated_and_owner_shown(env):
    st = lic.status()
    assert st["state"] == "locked" and not st["ok"] and st["customer"] == ""
    with pytest.raises(ValueError):
        lic.activate(sign("AAAAA-BBBBB"))                                        # another PC's code
    with pytest.raises(ValueError):
        lic.activate("   ")
    assert not lic.store.FILE.exists()
    assert lic.activate(sign(lic.device_code()).lower())["customer"] == "Örnek Makina Ltd. Şti."
    st = lic.status()
    assert st["state"] == "active" and st["ok"] and st["customer"] == "Örnek Makina Ltd. Şti."
    blob = lic.store.FILE.read_bytes()                                          # binary, not readable text
    assert blob.startswith((lic.store.MAGIC, lic.store.MAGIC_DPAPI)) and b"WMS3" not in blob
    assert lic.store.read(lic.device_code())[0].startswith("WMS3-")             # stored in a normalised form


def test_wrong_code_keeps_existing_activation(env):
    lic.activate(sign(lic.device_code()))
    before = lic.store.FILE.read_bytes()
    with pytest.raises(ValueError):
        lic.activate(sign("AAAAA-BBBBB"))
    assert lic.store.FILE.read_bytes() == before and lic.status()["ok"]


def test_copied_to_other_pc_is_locked(env, monkeypatch):
    lic.activate(sign(lic.device_code()))
    monkeypatch.setattr(lic, "_machine_id", lambda: "baska-bilgisayar-guid")     # the copy on another PC
    assert lic.status()["state"] == "locked" and lic.status()["customer"] == ""


def test_tampered_code_file_locks(env):
    lic.activate(sign(lic.device_code()))
    lic.store._hide(lic.store.FILE, False)                                      # (hidden + system: unhide to edit)
    lic.store.FILE.write_text("AAAA-BBBB-CCCC-DDDD")
    assert not lic.status()["ok"]
    lic.activate(sign(lic.device_code()))
    blob = bytearray(lic.store.FILE.read_bytes())
    blob[len(blob) // 2] ^= 1                                                   # one bit of the encrypted content
    lic.store._hide(lic.store.FILE, False)
    lic.store.FILE.write_bytes(bytes(blob))
    assert not lic.status()["ok"]


def test_dev_mode_not_enforced(monkeypatch):
    monkeypatch.delenv("WMS_LICENSE", raising=False)
    assert lic.status()["state"] == "dev" and lic.status()["ok"]


def test_dialog_activates_and_shows_owner(env):
    from PyQt6.QtWidgets import QApplication, QLabel
    from wms.ui.license_dialog import LicenseDialog
    app = QApplication.instance() or QApplication([])
    d = LicenseDialog(None, lic.status())
    d.key.setPlainText("YANL-IŞKO-DXXX-XXXX")
    d.activate()
    assert d.err.text() and d.result() == 0
    d.key.setPlainText("  " + sign(lic.device_code()) + "\n")                   # as if copied from an email
    d.activate()
    assert d.result() == 1 and d.st["customer"] == "Örnek Makina Ltd. Şti."
    d2 = LicenseDialog(None, lic.status())                                       # active: the licensee is shown
    assert any(w.text() == "Örnek Makina Ltd. Şti." for w in d2.findChildren(QLabel))
    app.processEvents()


def test_vendor_tool(vendor, tmp_path):
    V = vendor
    dev = lic.device_code()
    with pytest.raises(ValueError, match="key not found"):
        V.issue(dev, "Müşteri")
    (tmp_path / "lisans_anahtari.key").write_text(os.urandom(32).hex())         # wrong key: no code is made
    with pytest.raises(ValueError, match="does not match"):
        V.issue(dev, "Müşteri")
    (tmp_path / "lisans_anahtari.key").write_text(SEED.hex())
    assert V.keygen() == lic.LICENSE_PUBKEY                                      # does not touch an existing key
    assert (tmp_path / "lisans_anahtari.key").read_text() == SEED.hex()
    with pytest.raises(ValueError, match="Müşteri"):
        V.issue(dev, "  ")                                                       # customer name required
    r = V.issue(dev.lower(), "Örnek Makina Ltd. Şti.", "ofis")
    assert r["code"] == sign(dev) and r["device"] == dev and r["customer"] == "Örnek Makina Ltd. Şti."
    assert lic.verify(r["code"], dev)["customer"] == "Örnek Makina Ltd. Şti."
    V.issue(dev, "Örnek Makina Ltd. Şti.")                                      # same device + customer: a single record
    assert len(V.records()) == 1 and V.records()[0]["note"] == "ofis"
    V.issue(dev, "Başka Firma")                                                  # new owner: separate row
    assert len(V.records()) == 2
    mail = V.email_text(r)
    assert r["code"] in mail and "Örnek Makina" in mail and dev in mail and "'Paste' (Yapıştır)" in mail
    with pytest.raises(ValueError):
        V.issue("xx", "A")


def test_vendor_tool_window(vendor, tmp_path):
    from PyQt6.QtWidgets import QApplication
    V = vendor
    (tmp_path / "lisans_anahtari.key").write_text(SEED.hex())
    w, app = V.gui()
    w.dev.setText("AAAAA-BBBBB")
    w.make()                                                                     # no customer name: error, no code
    assert not w.code.toPlainText() and not w.cp.isEnabled() and w.msg.isVisible()
    w.cust.setText("Deneme A.Ş.")
    w.make()
    assert w.code.toPlainText() == sign("AAAAA-BBBBB", "Deneme A.Ş.") and w.cp.isEnabled()
    assert w.table.rowCount() == 1 and w.table.item(0, 2).text() == "Deneme A.Ş."
    w._copy_row(0)
    assert QApplication.clipboard().text() == w.code.toPlainText()             # the full code is copied
    w.find.setText("yok-boyle")
    assert w.table.rowCount() == 0
    w.close()
    app.processEvents()


def test_vendor_tool_keeps_old_records(vendor, tmp_path):
    """Old (v1 / WMS2) records are never deleted or changed; a new code for the same device is added as a separate row."""
    V = vendor
    (tmp_path / "lisans_anahtari.key").write_text(SEED.hex())
    old = [{"date": "2026-11-09 20:54", "device": "HHZSR-GCGUR", "code": "CJV2-IFE2-42CX-AVXW", "note": "eski"},
           {"date": "2026-11-13 12:30", "device": "HHZSR-GCGUR", "code": sign("HHZSR-GCGUR", None), "note": "ÖRNEK"}]
    (tmp_path / "cihazlar.json").write_text(json.dumps(old), encoding="utf-8")
    V.issue("HHZSR-GCGUR", "ÖRNEK")
    rows = V.records()
    assert rows[:2] == old and len(rows) == 3 and rows[2]["code"].startswith("WMS3-")
    assert V.customer_of(rows[1]) == "ÖRNEK"                                    # in an old record the name is in the 'note' field

def test_activation_lives_in_the_app_not_in_the_data_folder(env):
    """Cleaning the data folder must not lose the activation (user, 2026-11-14)."""
    lic.activate(sign(lic.device_code()))
    assert lic.store.FILE.parent.name == "app" and not (env / "data").exists()
    assert lic.status()["ok"]


def test_old_plain_code_file_is_moved_into_the_app(env):
    old = env / "data" / "cihaz_izni.kod"
    old.parent.mkdir()
    old.write_text(sign(lic.device_code()), encoding="utf-8")
    st = lic.status()
    assert st["ok"] and st["customer"] == "Örnek Makina Ltd. Şti."
    assert lic.store.FILE.exists() and not old.exists()
    assert lic.status()["ok"]


def test_invalid_old_code_file_is_left_alone(env):
    old = env / "data" / "cihaz_izni.kod"
    old.parent.mkdir()
    old.write_text("AAAA-BBBB-CCCC-DDDD", encoding="utf-8")
    assert not lic.status()["ok"] and old.exists() and not lic.store.FILE.exists()


def test_read_only_app_folder_falls_back_to_registry(env, monkeypatch):
    import winreg
    real_replace = lic.store.os.replace

    def denied(a, b):
        if Path(b) == lic.store.FILE:
            raise PermissionError("Program Files")
        return real_replace(a, b)
    monkeypatch.setattr(lic.store.os, "replace", denied)
    try:
        lic.activate(sign(lic.device_code()))                              # Program Files: the machine-wide copy
        assert not lic.store.FILE.exists() and lic.store.read(lic.device_code())[1] == "shared"
        assert lic.status()["ok"]
        lic.store.delete_all()
        monkeypatch.setattr(lic.store, "SHARED_FILE", Path("Z:/no/such/drive/license.bin"))   # not writable either
        lic.activate(sign(lic.device_code()))
        assert lic.store.read(lic.device_code())[1] == "registry" and lic.status()["ok"]
    finally:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, lic.store.REG_KEY)
        except OSError:
            pass


def test_store_blob_is_bound_to_the_device():
    blob = lic.store.seal("WMS3-ABC", "AAAAA-BBBBB")
    assert lic.store.unseal(blob, "AAAAA-BBBBB") == "WMS3-ABC"
    assert lic.store.unseal(blob, "CCCCC-DDDDD") is None and lic.store.unseal(b"junk", "AAAAA-BBBBB") is None
