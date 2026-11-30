# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Signs the update setup file (Ed25519). build.ps1 runs this after it has produced the installer.

    python tools/sign_update.py keygen                 # create the private key (once) and print the public key
    python tools/sign_update.py pub                    # print the public key
    python tools/sign_update.py sign dist/WarehouseManagement-Setup-1.5.2.exe    # → ….exe.sig

The private key is NOT in the project folder but in the vendor folder next to it: wms_vendor\\update_signing.key
(another path can be given with WMS_UPDATE_KEY). BACK THIS FILE UP and never share it: if it is lost, installed
copies will not accept a new version through the 'Update' button (a manual install always works); if it leaks,
someone else can publish updates in your name. The public key lives in wms/services/updates.py (UPDATE_PUBKEY).
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import wms_loader  # noqa: E402

wms_loader.prefer_pure_sqlalchemy()
from wms import ed25519  # noqa: E402
from wms.services import updates  # noqa: E402


def key_path() -> Path:
    import vendor_paths
    return Path(os.environ.get("WMS_UPDATE_KEY") or vendor_paths.find("update_signing.key"))


def load_seed() -> bytes:
    p = key_path()
    if not p.is_file():
        raise SystemExit(f"Gizli anahtar yok: {p}\nÜretmek için: python tools/sign_update.py keygen")
    seed = bytes.fromhex(p.read_text(encoding="ascii").strip())
    if len(seed) != 32:
        raise SystemExit(f"Gizli anahtar bozuk: {p}")
    return seed


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    if cmd == "keygen":
        p = key_path()
        if p.exists():
            print(f"Anahtar zaten var: {p}")
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(os.urandom(32).hex(), encoding="ascii")
            print(f"Gizli anahtar üretildi: {p}  (YEDEKLEYİN, paylaşmayın)")
        print("Açık anahtar (wms/services/updates.py → UPDATE_PUBKEY):", ed25519.public_key(load_seed()).hex())
        return 0
    if cmd == "keypath":                         # for build.ps1
        print(key_path())
        return 0
    if cmd == "pub":
        print(ed25519.public_key(load_seed()).hex())
        return 0
    if cmd == "sign" and len(argv) == 2:
        f = Path(argv[1]).resolve()
        seed = load_seed()
        pub = ed25519.public_key(seed).hex()
        if pub != updates.UPDATE_PUBKEY:
            raise SystemExit("Gizli anahtar uygulamadaki açık anahtarla eşleşmiyor (UPDATE_PUBKEY).\n"
                             f"  anahtar dosyası : {pub}\n  uygulama        : {updates.UPDATE_PUBKEY}\n"
                             "Kurulu uygulamalar bu imzayı kabul etmez; doğru anahtar dosyasını kullanın.")
        sig = f.with_name(f.name + ".sig")
        sig.write_text(ed25519.sign(seed, updates.signature_message(f)).hex(), encoding="ascii")
        err = updates.verify_installer(f)
        if err:
            raise SystemExit(f"İmza doğrulanamadı: {err}")
        print(f"İmzalandı: {sig}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
