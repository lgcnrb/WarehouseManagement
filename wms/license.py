# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Device lock: the app only runs on permitted computers.

- Device code: derived from the Windows machine id (MachineGuid), e.g. 7KQ4M-2XHTA. Different on every computer.
- Activation code ('WMS3-…'): the vendor's Ed25519 SIGNATURE over (device code + customer name); the customer name is
  carried inside the code and is part of the signature — the app shows it as 'Licensed to'; if it is changed the
  code no longer passes. The app contains only the PUBLIC key: even if the app is decrypted no code can be produced
  from it; only the owner of the private key (the vendor, tools/activation_codes.py) can make codes. A code does not
  pass on another computer: a copied app (or data folder) does not open.
- Earlier formats stay valid: 'WMS2-…' (signed, no customer name) and old short codes (XXXX-XXXX-XXXX-XXXX, v1; only
  the device + code pairs in the LEGACY list — the v1 secret is not in the app).
- The activation is kept inside the app (license_store.py: binary license.bin next to the exe).
- Only enforced in the packaged (protected) build; development and tests are not affected (try with WMS_LICENSE=1)."""
import base64
import binascii
import hashlib
import os
import sys
import unicodedata

from . import ed25519
from . import license_store as store

_TYPO = str.maketrans({"0": "O", "1": "I", "8": "B"})      # characters confused when typing by hand
PREFIX = "WMS3"                                           # new codes
PREFIX_V2 = "WMS2"                                        # signed codes without a customer name (2026-11-13)
MAX_CUSTOMER = 60                                         # customer name at most 60 bytes (UTF-8)
_B32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"

# The vendor's license public key (Ed25519). Private key: on the vendor computer in the vendor folder next to
# the project, wms_vendor\license_signing.key (tools/activation_codes.py, tools/vendor_paths.py). If this value changes, all issued WMS2 / WMS3 codes become invalid.
LICENSE_PUBKEY = "7a22836e49a053c2dd6848dec181a6c0765fe2bac7e33b0e685533ffb2025988"

# codes issued in the v1 (short, symmetric) era: sha256("wms-v1|" + device + "|" + code) → licensee.
# Only these pairs are valid.
LEGACY = {
    "4cc5e9f13405e0c6e5e3a0ea5faeaa6ccf2b90a11cb7c13a7435847afb0f99e8": "",   # HHZSR-GCGUR · 2026-11-09 · development PC
}


# ------------------------------------------------------------------ cihaz kodu
def _machine_id() -> str:
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0,
                                winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
                return str(winreg.QueryValueEx(k, "MachineGuid")[0])
        except OSError:
            pass
    import uuid
    return f"{uuid.getnode():012x}"


def device_code() -> str:
    """This computer's code (e.g. 7KQ4M-2XHTA): the activation code is made for it."""
    raw = base64.b32encode(hashlib.sha256(b"wms-cihaz|" + _machine_id().encode()).digest()).decode()[:10]
    return f"{raw[:5]}-{raw[5:]}"


def _norm(text: str) -> str:
    return "".join(ch for ch in (text or "").upper() if ch.isascii() and ch.isalnum()).translate(_TYPO)


def norm_device(device: str) -> str:
    """Checks the device code and normalises it to 'XXXXX-XXXXX'. ValueError if wrong."""
    dev = _norm(device)
    if len(dev) != 10 or any(c not in _B32 for c in dev):
        raise ValueError(f"Cihaz kodu hatalı: {(device or '').strip()} (ör. 7KQ4M-2XHTA)")
    return f"{dev[:5]}-{dev[5:]}"


def norm_customer(name: str) -> str:
    """Normalises the customer name (Unicode NFC, single spaces). ValueError if empty or too long."""
    name = " ".join(unicodedata.normalize("NFC", name or "").split())
    if not name:
        raise ValueError("Müşteri / firma adı gerekli (lisansa yazılır)")
    if len(name.encode("utf-8")) > MAX_CUSTOMER:
        raise ValueError(f"Müşteri adı çok uzun (en çok {MAX_CUSTOMER} bayt); kısaltın")
    if any(unicodedata.category(c).startswith("C") for c in name):
        raise ValueError("Müşteri adında görünmeyen karakter var")
    return name


# ------------------------------------------------------------------ activation code
def message(device: str, customer: str | None = None) -> bytes:
    """The signed message (the vendor tool and the app use exactly the same). customer None: old WMS2 format."""
    dev = _norm(norm_device(device)).encode("ascii")
    if customer is None:
        return b"wms-cihaz-izni|v2|" + dev
    return b"wms-cihaz-izni|v3|" + dev + b"|" + norm_customer(customer).encode("utf-8")


def _group(prefix: str, raw: bytes) -> str:
    s = base64.b32encode(raw).decode().rstrip("=")
    return prefix + "-" + "-".join(s[i:i + 8] for i in range(0, len(s), 8))


def format_code(sig: bytes, customer: str | None = None) -> str:
    """Signature (+ customer name) → 'WMS3-XXXXXXXX-…' (base32, groups of 8; meant for copy-paste)."""
    if customer is None:
        return _group(PREFIX_V2, sig)
    name = norm_customer(customer).encode("utf-8")
    return _group(PREFIX, bytes([len(name)]) + name + sig)


def _b32(body: str) -> bytes | None:
    try:
        return base64.b32decode(body + "=" * (-len(body) % 8))
    except (ValueError, binascii.Error):
        return None


def parse(code: str) -> tuple[str | None, bytes] | None:
    """Decodes the code: (customer name | None [WMS2], signature). None if the format is not recognised."""
    s = _norm(code)
    if s.startswith(PREFIX_V2):
        raw = _b32(s[len(PREFIX_V2):])
        return (None, raw) if raw is not None and len(raw) == 64 else None
    if s.startswith(PREFIX):
        raw = _b32(s[len(PREFIX):])
        if raw is None or len(raw) < 1 + 1 + 64:
            return None
        n = raw[0]
        if len(raw) != 1 + n + 64:
            return None
        try:
            name = raw[1:1 + n].decode("utf-8")
        except UnicodeDecodeError:
            return None
        return name, raw[1 + n:]
    return None


def _legacy(code: str, device: str) -> str | None:
    c = _norm(code)
    if len(c) != 16:
        return None
    return LEGACY.get(hashlib.sha256(f"wms-v1|{_norm(device)}|{c}".encode()).hexdigest())


def verify(code: str, device: str | None = None) -> dict | None:
    """If the code is valid for this device {'customer': name ('' = old code without name), 'kind': 'v3' | 'v2' | 'v1'},
    otherwise None."""
    device = device or device_code()
    try:
        norm_device(device)
    except ValueError:
        return None
    p = parse(code)
    if p is not None:
        customer, sig = p
        try:
            msg = message(device, customer)
        except ValueError:                                # signed, but the name breaks the rules: invalid
            return None
        if ed25519.verify(bytes.fromhex(LICENSE_PUBKEY), msg, sig):
            return {"customer": customer or "", "kind": "v2" if customer is None else "v3"}
        return None
    owner = _legacy(code, device)
    return None if owner is None else {"customer": owner, "kind": "v1"}


def check_code(code: str, device: str | None = None) -> bool:
    """Is the code valid for this device (WMS3 / WMS2 signature or a previously issued v1 code)."""
    return verify(code, device) is not None


# ------------------------------------------------------------------ durum
def enforced() -> bool:
    """Require activation for a frozen/protected build or an explicit development test."""
    if getattr(sys, "frozen", False) or os.environ.get("WMS_LICENSE") == "1":
        return True
    try:
        import wms_loader
        return wms_loader.is_protected()
    except ImportError:
        return False


def _saved(dev: str) -> str:
    code, where = store.read(dev)
    if where == "legacy" and code.strip() and verify(code, dev):   # older version: move it into the app once
        try:
            store.write(code.strip(), dev)
            if store.read(dev)[1] in ("file", "shared", "registry"):
                store.forget_legacy()
        except OSError:
            pass
    return code


def status() -> dict:
    """state: active | locked | dev. ok = may the app open on this computer. customer: licensee ('' = none)."""
    dev = device_code()
    saved = _saved(dev)
    found = verify(saved, dev) if saved.strip() else None
    customer = found["customer"] if found else ""
    if not enforced():
        return {"device": dev, "state": "dev", "ok": True, "customer": customer,
                "message": "Geliştirme sürümü (cihaz kilidi yok)"}
    if found:
        return {"device": dev, "state": "active", "ok": True, "customer": customer, "message": "Bu bilgisayar etkin"}
    return {"device": dev, "state": "locked", "ok": False, "customer": "",
            "message": "Bu bilgisayar için izin yok. Cihaz kodunu satıcınıza iletin, verilen kodu girin."}


def activate(code: str) -> dict:
    """Verifies and stores the code; returns {'customer', 'kind'}. ValueError if it is not this computer's code
    (nothing is stored, an existing activation is kept)."""
    if not (code or "").strip():
        raise ValueError("Etkinleştirme kodunu girin")
    dev = device_code()
    found = verify(code, dev)
    if found is None:
        raise ValueError("Kod bu bilgisayar için geçerli değil (cihaz kodunu doğru ilettiğinizden emin olun)")
    p = parse(code)
    text = format_code(p[1], p[0]) if p is not None else _norm(code)
    store.write(text, dev)                                      # atomic; OSError if it cannot be stored anywhere
    store.forget_legacy()
    return found
