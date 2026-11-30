# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Where the device activation is kept: inside the app, next to the exe, as a binary file (`license.bin`).

- It belongs to the installation, not to the data folder: cleaning / moving the data folder does not lose it, an update
  (installer over the old version) keeps it, uninstalling removes it together with the program.
- The file is not readable text and is protected twice:
  1. the activation code is encrypted with a key derived from this computer's device code and carries a check value;
  2. on Windows that is wrapped with DPAPI (machine scope): Windows encrypts it with a secret of this Windows
     installation that never leaves it. Copied to another computer (or read by another program elsewhere), or edited,
     it does not open. The code inside is device-bound and signed anyway (license.py).
- The file is a normal, visible file in the program folder (as in 1.5.2 – 1.5.9; user, 2026-11-17). Versions 1.5.10 –
  1.5.14 made it hidden + system: such a file is made visible again the first time the app reads it.
- An all-users install in Program Files is not writable for a normal user: the activation then goes to the registry
  (HKCU\\Software\\WarehouseManagement, value License), in the same binary form.
- Development run: the file is in the data folder (there is no installation folder).
- Older versions kept the plain code in the data folder (cihaz_izni.kod): it is read and moved here once.
"""
import hashlib
import hmac
import os
import sys
from tempfile import NamedTemporaryFile
from pathlib import Path

from .config import DATA_DIR

FILE_NAME = "license.bin"
MAGIC = b"WMSL\x01"
MAGIC_DPAPI = b"WMSL\x02"                       # MAGIC_DPAPI + DPAPI(seal(...))
REG_KEY = r"Software\WarehouseManagement"      # (an activation parked under the old key moves with paths.migrate_settings)
REG_VALUE = "License"


def _default_file() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / FILE_NAME
    return DATA_DIR / FILE_NAME


FILE = _default_file()
# all-users install in Program Files (not writable for users): one copy for every Windows user of this computer
SHARED_FILE = Path(os.environ.get("PROGRAMDATA") or r"C:\ProgramData") / "WarehouseManagement" / FILE_NAME
LEGACY_FILES = [DATA_DIR / "cihaz_izni.kod"]


# ------------------------------------------------------------------ binary form
def _key(device: str) -> bytes:
    return hashlib.sha256(b"wms-license-store|v1|" + device.encode("ascii", "ignore")).digest()


def _stream(key: bytes, nonce: bytes, n: int) -> bytes:
    out, i = bytearray(), 0
    while len(out) < n:
        out += hashlib.sha256(key + nonce + i.to_bytes(4, "big")).digest()
        i += 1
    return bytes(out[:n])


def _tag(key: bytes, body: bytes) -> bytes:
    return hmac.new(key, body, hashlib.sha256).digest()[:16]


def seal(code: str, device: str) -> bytes:
    key, nonce = _key(device), os.urandom(16)
    data = code.encode("utf-8")
    body = MAGIC + nonce + bytes(a ^ b for a, b in zip(data, _stream(key, nonce, len(data))))
    return body + _tag(key, body)


def unseal(blob: bytes, device: str) -> str | None:
    """The code, or None if the blob is not ours / damaged / made on another computer."""
    if not blob or len(blob) < len(MAGIC) + 16 + 16 or not blob.startswith(MAGIC):
        return None
    key, body, tag = _key(device), blob[:-16], blob[-16:]
    if not hmac.compare_digest(_tag(key, body), tag):
        return None
    nonce, ct = body[len(MAGIC):len(MAGIC) + 16], body[len(MAGIC) + 16:]
    try:
        return bytes(a ^ b for a, b in zip(ct, _stream(key, nonce, len(ct)))).decode("utf-8")
    except UnicodeDecodeError:
        return None


# ------------------------------------------------------------------ Windows DPAPI layer
def _entropy(device: str) -> bytes:
    return b"wms-license-dpapi|" + device.encode("ascii", "ignore")


def _dpapi(data: bytes, device: str, protect: bool) -> bytes | None:
    """CryptProtectData / CryptUnprotectData, machine scope, no UI. None if unavailable or it fails."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def mk(b):
        buf = ctypes.create_string_buffer(b, len(b))
        return Blob(len(b), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    src, _k1 = mk(data)
    ent, _k2 = mk(_entropy(device))
    out = Blob()
    flags = 0x1 | 0x4                                      # CRYPTPROTECT_UI_FORBIDDEN | CRYPTPROTECT_LOCAL_MACHINE
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, ctypes.byref(ent), None, None, flags, ctypes.byref(out)):
        return None
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel32.LocalFree(out.pbData)


def _requires_dpapi() -> bool:
    return sys.platform == "win32" and bool(getattr(sys, "frozen", False))


def protect(code: str, device: str) -> bytes:
    """Wrap the device seal with DPAPI. Packaged Windows installs require the wrapper."""
    inner = seal(code, device)
    wrapped = _dpapi(inner, device, True)
    if not wrapped and _requires_dpapi():
        raise OSError("Windows cihaz koruması kullanılamıyor; etkinleştirme güvenli biçimde kaydedilemedi.")
    return MAGIC_DPAPI + wrapped if wrapped else inner


def open_blob(data: bytes, device: str) -> str | None:
    """Reads both forms (older versions stored the plain seal)."""
    if data.startswith(MAGIC_DPAPI):
        inner = _dpapi(data[len(MAGIC_DPAPI):], device, False)
        return unseal(inner, device) if inner else None
    return unseal(data, device)


def _hide(path: Path, on: bool) -> None:
    """Hidden + system attributes (not shown in Explorer); cleared before the file is replaced."""
    if sys.platform != "win32":
        return
    import ctypes
    try:
        ctypes.windll.kernel32.SetFileAttributesW(str(path), 0x2 | 0x4 if on else 0x80)   # HIDDEN|SYSTEM / NORMAL
    except Exception:                                       # noqa: BLE001 — cosmetic, never a reason to fail
        pass


# ------------------------------------------------------------------ registry fallback
def _reg_read() -> bytes:
    if sys.platform != "win32":
        return b""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
            v, kind = winreg.QueryValueEx(k, REG_VALUE)
            return bytes(v) if kind == winreg.REG_BINARY else b""
    except OSError:
        return b""


def _reg_write(blob: bytes) -> bool:
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_KEY) as k:
            winreg.SetValueEx(k, REG_VALUE, 0, winreg.REG_BINARY, blob)
        return True
    except OSError:
        return False


# ------------------------------------------------------------------ read / write
def read(device: str) -> tuple[str, str]:
    """Return the code and storage location ('file', 'shared', 'registry', 'legacy', or '')."""
    try:
        raw = FILE.read_bytes()
        _hide(FILE, False)                                  # hidden by 1.5.10 – 1.5.14: visible again
        code = _open_stored(raw, device)
        if code:
            if sys.platform == "win32" and not raw.startswith(MAGIC_DPAPI):
                try:                                        # stored by an older version: upgrade to the DPAPI form
                    write(code, device)
                except OSError:
                    pass
            return code, "file"
    except OSError:
        pass
    try:
        code = _open_stored(SHARED_FILE.read_bytes(), device)
        if code:
            return code, "shared"
    except OSError:
        pass
    code = _open_stored(_reg_read(), device)
    if code:
        return code, "registry"
    if _requires_dpapi():
        return "", ""
    for f in LEGACY_FILES:
        try:
            text = f.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if text:
            return text, "legacy"
    return "", ""


def _open_stored(blob: bytes, device: str) -> str | None:
    if _requires_dpapi() and not blob.startswith(MAGIC_DPAPI):
        return None
    return open_blob(blob, device)


def _write_file(path: Path, blob: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False) as handle:
            temp = Path(handle.name)
            handle.write(blob)
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            _hide(path, False)
        os.replace(temp, path)
    finally:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass


def write(code: str, device: str) -> str:
    """Store the code atomically in the installation, shared folder, or registry."""
    blob = protect(code, device)
    for path, where in ((FILE, "file"), (SHARED_FILE, "shared")):
        try:
            _write_file(path, blob)
            return where
        except OSError:
            pass
    if _reg_write(blob):
        return "registry"
    raise OSError("Etkinleştirme kaydedilemedi (uygulama klasörü ve kayıt defteri yazılamıyor)")


def forget_legacy() -> None:
    """After the code has been moved into the app: the old plain-text file in the data folder is removed."""
    for f in LEGACY_FILES:
        try:
            f.unlink(missing_ok=True)
        except OSError:
            pass

# ------------------------------------------------------------------ uninstall (wms/uninstall.py)
def blob(device: str) -> bytes:
    """The stored activation in binary form (for a backup / to keep it across a reinstall); b'' if there is none."""
    code, _where = read(device)
    return protect(code.strip(), device) if code.strip() else b""


def keep_for_reinstall(device: str) -> bool:
    """Uninstall with 'keep my data and licence': license.bin goes away with the program folder, so the activation
    is parked in the registry (read() finds it there after a reinstall)."""
    data = blob(device)
    return bool(data) and _reg_write(data)


def delete_all() -> None:
    """Uninstall with 'delete data and licence': file, registry value and the old plain-text file."""
    for f in [FILE, FILE.with_name(FILE.name + ".tmp"), SHARED_FILE, *LEGACY_FILES]:
        try:
            if f.exists():
                _hide(f, False)
            f.unlink(missing_ok=True)
        except OSError:
            pass
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, REG_VALUE)
        except OSError:
            pass
