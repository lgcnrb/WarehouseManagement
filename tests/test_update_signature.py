"""Update security: 'Update' only runs a setup file that carries the publisher's signature (Ed25519).
Rejected if someone who can write to the network folder changes the file, plants a fake, or renames an old version
as new."""
import os

import pytest

from wms import ed25519
from wms.services import updates

# RFC 8032 §7.1 (TEST 1, TEST 2): private seed, public key, message, signature
VECTORS = [
    ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
     "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24"
     "655141438e7a100b"),
    ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
     "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aee"
     "b00d291612bb0c00"),
]


@pytest.mark.parametrize("seed,pub,msg,sig", VECTORS)
def test_ed25519_matches_rfc8032(seed, pub, msg, sig):
    s, p, m, g = bytes.fromhex(seed), bytes.fromhex(pub), bytes.fromhex(msg), bytes.fromhex(sig)
    assert ed25519.public_key(s) == p and ed25519.sign(s, m) == g
    assert ed25519.verify(p, m, g)
    assert not ed25519.verify(p, m + b"x", g)                                  # different message
    assert not ed25519.verify(p, m, g[:-1] + bytes([g[-1] ^ 1]))               # corrupt signature
    assert not ed25519.verify(p, m, g[:63]) and not ed25519.verify(p[:31], m, g)
    assert not ed25519.verify(bytes(32), m, g) and not ed25519.verify(p, m, bytes(64))


@pytest.fixture
def publisher(monkeypatch):
    seed = os.urandom(32)
    monkeypatch.setattr(updates, "UPDATE_PUBKEY", ed25519.public_key(seed).hex())
    return seed


def _sign(seed, f):
    f.with_name(f.name + ".sig").write_text(ed25519.sign(seed, updates.signature_message(f)).hex(), encoding="ascii")


def test_only_signed_installer_is_accepted(tmp_path, publisher):
    f = tmp_path / "DepoYonetimi-Kurulum-9.9.9.exe"
    f.write_bytes(os.urandom(50_000))
    assert "İmza dosyası yok" in updates.verify_installer(f)                   # unsigned
    with pytest.raises(updates.UpdateError):
        updates.stage(str(f))
    _sign(publisher, f)
    assert updates.verify_installer(f) is None
    local = updates.stage(str(f))                                              # the local copy is verified and returned
    assert local.read_bytes() == f.read_bytes() and local.parent != tmp_path and local.name == f.name

    f.write_bytes(f.read_bytes()[:-1] + b"\x00\x01")                           # content changed
    assert "İmza geçersiz" in updates.verify_installer(f)
    with pytest.raises(updates.UpdateError):
        updates.stage(str(f))


def test_rename_wrong_key_and_garbage_are_rejected(tmp_path, publisher):
    old = tmp_path / "DepoYonetimi-Kurulum-1.0.0.exe"
    old.write_bytes(os.urandom(20_000))
    _sign(publisher, old)
    # renaming an old (signed) setup as a new version: the name is part of the signature
    new = tmp_path / "DepoYonetimi-Kurulum-9.0.0.exe"
    new.write_bytes(old.read_bytes())
    new.with_name(new.name + ".sig").write_text(old.with_name(old.name + ".sig").read_text(), encoding="ascii")
    assert "İmza geçersiz" in updates.verify_installer(new)
    # signature with another key
    _sign(os.urandom(32), new)
    assert "İmza geçersiz" in updates.verify_installer(new)
    # corrupt signature file / name not in setup-file format
    new.with_name(new.name + ".sig").write_text("zz-bozuk", encoding="ascii")
    assert "bozuk" in updates.verify_installer(new)
    other = tmp_path / "setup.exe"
    other.write_bytes(b"x")
    _sign(publisher, other)
    assert updates.verify_installer(other) is not None


def test_embedded_public_key_is_valid():
    key = bytes.fromhex(updates.UPDATE_PUBKEY)
    assert len(key) == 32 and ed25519._decompress(key) is not None            # valid point on the curve

def test_new_and_old_installer_names_and_release_notes(tmp_path, publisher, monkeypatch):
    """1.5.2: 'WarehouseManagement-Setup-X.exe' (new) and 'DepoYonetimi-Kurulum-X.exe' (read by 1.5.1 and older) are both
    accepted; release notes from release.txt, falling back to the old surum.txt."""
    from wms import i18n
    monkeypatch.setattr(i18n, "LANG", "tr")
    for name in ("WarehouseManagement-Setup-9.1.0.exe", "DepoYonetimi-Setup-9.0.5.exe", "DepoYonetimi-Kurulum-9.0.0.exe"):
        f = tmp_path / name
        f.write_bytes(b"MZ" + name.encode())
        _sign(publisher, f)
        assert updates.verify_installer(f) is None
    (tmp_path / "surum.txt").write_text("9.1.0\neski not", encoding="utf-8")
    r = updates.check(str(tmp_path), "1.5.2")
    assert r["version"] == "9.1.0" and r["installer"].endswith("Setup-9.1.0.exe") and r["notes"] == "eski not"
    (tmp_path / "release.txt").write_text("9.1.0\nyeni not", encoding="utf-8")
    assert updates.check(str(tmp_path), "1.5.2")["notes"] == "yeni not"
