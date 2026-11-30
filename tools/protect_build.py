# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Protected build step (build.ps1 runs it before PyInstaller).

    python tools/protect_build.py [output folder=build]           # 1) before PyInstaller
    python tools/protect_build.py bind dist/WarehouseManagement           # 2) after PyInstaller + signing

Step 1 produces:
  build/app.bin    — all application modules: compiled with -OO, local variable names obfuscated, compressed,
                     encrypted and sealed with a random key unique to this build (wms_loader).
  build/_wmskey.py — the key (split into parts and hidden). Goes into the exe compiled by PyInstaller.
Step 2 (bind) binds the archive to the final package files and rewrites it as dist/…/_internal/app.bin (wms_loader).
Source file names are written as 'wms/…' instead of full paths (developer machine paths do not enter the package);
line numbers are kept: error records are still useful for support."""
import os
import random
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import wms_loader  # noqa: E402

wms_loader.prefer_pure_sqlalchemy()             # wms.seal imports SQLAlchemy (unsigned *_cy.pyd may be blocked)


def obfuscate(code: types.CodeType) -> types.CodeType:
    """Renames local variables to _0, _1… Argument names (keyword calls), closure cells (names used by inner
    functions) and global / attribute names are unchanged: behaviour stays the same."""
    nargs = (code.co_argcount + code.co_kwonlyargcount + bool(code.co_flags & 0x04)
             + bool(code.co_flags & 0x08))
    cells = set(code.co_cellvars)
    names = list(code.co_varnames)
    for i in range(nargs, len(names)):
        if names[i] not in cells:
            names[i] = f"_{i}"
    consts = tuple(obfuscate(c) if isinstance(c, types.CodeType) else c for c in code.co_consts)
    return code.replace(co_varnames=tuple(names), co_consts=consts)


def collect(src_root: Path = ROOT / "wms") -> dict:
    mods = {}
    for p in sorted(src_root.rglob("*.py")):
        rel = p.relative_to(src_root.parent)
        parts = list(rel.with_suffix("").parts)
        is_pkg = parts[-1] == "__init__"
        if is_pkg:
            parts = parts[:-1]
        name = ".".join(parts)
        code = compile(p.read_text(encoding="utf-8-sig"), rel.as_posix(), "exec", optimize=2, dont_inherit=True)
        mods[name] = (is_pkg, obfuscate(code))
    for name in list(mods):                     # folders without __init__.py (namespace packages): empty package
        parts = name.split(".")
        for i in range(1, len(parts)):
            pkg = ".".join(parts[:i])
            if pkg not in mods:
                mods[pkg] = (True, compile("", pkg.replace(".", "/") + "/__init__.py", "exec", optimize=2))
    keys = seal_keys_module()                   # ledger / audit seal keys: from the key file, never from the source
    if keys is not None:
        mods["wms._seal_keys"] = (False, keys)
    return mods


def seal_keys_module(required: bool = False):
    """Compiles wms._seal_keys from the seal key file (wms/seal.py KEY_FILE). None if the file is missing (tests on
    a fresh clone); with required=True (a real build) a missing / malformed file stops the build: an app built
    without the real keys would report every existing customer database as tampered."""
    from wms import seal
    try:
        mov, aud = seal.read_key_file()
    except (OSError, ValueError, KeyError, TypeError) as e:
        if required:
            raise SystemExit(f"Mühür anahtar dosyası yok / bozuk: {seal.KEY_FILE} ({e}).\n"
                             "Bu dosya olmadan derlenen uygulama mevcut veritabanlarını 'değiştirilmiş' sayar. "
                             "Yedeğinden geri koyun (bkz. docs/BUILD.md).") from None
        return None
    src = f"MOVEMENT = {mov.hex()!r}\nAUDIT = {aud.hex()!r}\n"
    return compile(src, "wms/_seal_keys.py", "exec", optimize=2, dont_inherit=True)


def key_module(key: bytes) -> str:
    """Writes the key not as a single constant but as a function computing it from shuffled parts."""
    rnd = random.SystemRandom()
    mask = bytes(rnd.randrange(256) for _ in key)
    a = bytes(k ^ m for k, m in zip(key, mask))
    order = list(range(len(key)))
    rnd.shuffle(order)
    pa = [a[i] for i in order]
    pm = [mask[i] for i in order]
    return ("def key():\n"
            f"    o = {order!r}\n"
            f"    a = {pa!r}\n"
            f"    m = {pm!r}\n"
            "    r = [0] * len(o)\n"
            "    for i, j in enumerate(o):\n"
            "        r[j] = a[i] ^ m[i]\n"
            "    return bytes(r)\n")


def bind(dist: Path, build: Path = ROOT / "build") -> int:
    """After PyInstaller (and code signing, if any): binds the archive to the final package. The key is then bound to
    the digest of the exe + python DLL + .pyd + base_library.zip + loose .py files; if any of them changes the
    archive does not open. The package files must NOT be changed AFTER this step (including signing the exe)."""
    ns: dict = {}
    exec((build / "_wmskey.py").read_text(encoding="utf-8"), ns)        # the same key that went into the exe
    key = ns["key"]()
    mods = wms_loader.unseal((build / "app.bin").read_bytes(), key)
    blob = wms_loader.seal(mods, key, str(dist))
    target = dist / "_internal" / "app.bin"
    target.write_bytes(blob)
    if wms_loader.unseal(blob, key, str(dist)).keys() != mods.keys():   # self-check
        raise SystemExit("bağlı app.bin doğrulanamadı")
    names = wms_loader.manifest(str(dist))
    size = sum((dist / n).stat().st_size for n in names) / 1e6
    print(f"arşiv pakete bağlandı: {len(names)} dosya ({size:.0f} MB) anahtara dahil → {target}")
    return 0


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "bind":
        return bind(Path(sys.argv[2]).resolve())
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build"
    out.mkdir(parents=True, exist_ok=True)
    key = os.urandom(32)
    seal_keys_module(required=True)             # a real build must carry the real seal keys
    mods = collect()
    blob = wms_loader.seal(mods, key)
    (out / "app.bin").write_bytes(blob)
    (out / "_wmskey.py").write_text(key_module(key), encoding="utf-8")
    if wms_loader.unseal(blob, key).keys() != mods.keys():          # self-check
        raise SystemExit("app.bin doğrulanamadı")
    print(f"korumalı arşiv: {len(mods)} modül, {len(blob) / 1024:.0f} KB → {out / 'app.bin'}")


if __name__ == "__main__":
    main()
