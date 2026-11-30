"""Code protection: the encrypted archive runs without source code, a modified archive is rejected, local names are hidden."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture(scope="module")
def archive(tmp_path_factory):
    import protect_build
    import wms_loader
    d = tmp_path_factory.mktemp("prot")
    key = os.urandom(32)
    (d / "app.bin").write_bytes(wms_loader.seal(protect_build.collect(), key))
    (d / "_wmskey.py").write_text(protect_build.key_module(key), encoding="utf-8")
    shutil.copy(ROOT / "wms_loader.py", d / "wms_loader.py")
    return d, key


def _run(d: Path, body: str) -> subprocess.CompletedProcess:
    """Separate process WITHOUT the source folder on the path (-I): wms can only come from the archive."""
    code = ("import sys; sys.path.insert(0, %r)\n" % str(d)) + body
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYTHONIOENCODING="utf-8", WMS_HOME=str(d / "home"))
    return subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code], cwd=str(d), capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=300)


def test_protected_archive_runs_without_sources(archive):
    d, _key = archive
    r = _run(d, """
import importlib.util
assert importlib.util.find_spec("wms") is None            # kaynak yok
import wms_loader
from _wmskey import key
assert wms_loader.install(r"%s", key())
from wms.db import init_db, make_engine, session_scope
from wms.services import catalog, counting, stock
assert stock.__spec__.origin == "wms" and not hasattr(stock, "__file__") or "wms/" not in getattr(stock, "__file__", "")
e = make_engine("sqlite://"); init_db(e)
with session_scope(e) as s:
    p = catalog.save_product(s, None, {"brand": "X", "code": "A", "name": "Parça"})
    stock.add_location(s, "ANA:A1-1")
    rcv = stock.receive(s, p.id, 5, user="t").batch
    lot = stock.putaway(s, p.id, 5, "ANA:GIRIS", "ANA:A1-1", batch=rcv, user="t").batch
    cid = counting.open_counts(s, ["ANA:A1-1"], "muh")[0]
    counting.submit(s, cid, [(p.id, lot, 4)], "op")
    counting.approve(s, cid, "muh")
    assert stock.verify_balances(s) == [] and stock.balance(s, p.id, stock.get_location(s, "ANA:A1-1").id) == 4
# yerel değişken adları gizli, argüman adları korunmuş
fn = stock.putaway.__wrapped__                             # yetki sarmalayıcısının içindeki asıl fonksiyon
v = fn.__code__.co_varnames
assert v[:4] == ("s", "product_id", "qty", "from_addr")
assert all(n.startswith("_") for n in v[fn.__code__.co_argcount + 1:]), v
assert fn.__doc__ is None                                  # açıklama metinleri pakete girmez
import wms.ui.pages.operations, wms.ui.main_window            # arayüz modülleri de yüklenir
print("OK")
""" % (d / "app.bin"))
    assert r.returncode == 0 and "OK" in r.stdout, r.stderr[-3000:]


def test_tampered_archive_is_rejected(archive, tmp_path):
    d, key = archive
    bad = tmp_path / "app.bin"
    blob = bytearray((d / "app.bin").read_bytes())
    blob[len(blob) // 2] ^= 0x01                               # a single bit
    bad.write_bytes(bytes(blob))
    import wms_loader
    with pytest.raises(ValueError):
        wms_loader.unseal(bytes(blob), key)
    with pytest.raises(ValueError):
        wms_loader.unseal((d / "app.bin").read_bytes(), os.urandom(32))    # another key
    r = _run(d, f"""
import wms_loader
from _wmskey import key
try:
    wms_loader.install(r"{bad}", key())
except RuntimeError as e:
    print("REDDEDILDI", e)
""")
    assert "REDDEDILDI" in r.stdout, r.stdout + r.stderr


def _package(archive, tmp_path):
    """Fake package folder (exe + _internal) and an archive bound to that package."""
    import wms_loader
    d, key = archive
    mods = wms_loader.unseal((d / "app.bin").read_bytes(), key)
    root = tmp_path / "paket"
    internal = root / "_internal"
    (internal / "lib").mkdir(parents=True)
    (root / "WarehouseManagement.exe").write_bytes(os.urandom(4096))
    (internal / "python313.dll").write_bytes(os.urandom(2048))
    (internal / "QtCore.pyd").write_bytes(os.urandom(2048))
    (internal / "base_library.zip").write_bytes(os.urandom(2048))
    (internal / "lib" / "izinli.py").write_text("DEGER = 7\n", encoding="utf-8")
    (internal / "not.txt").write_text("x", encoding="utf-8")
    blob = wms_loader.seal(mods, key, str(root))
    (internal / "app.bin").write_bytes(blob)
    return root, internal, blob, mods


def test_archive_is_bound_to_package_files(archive, tmp_path):
    """The key is bound to the executable files in the package: if one changes / is deleted the archive does not open."""
    import wms_loader
    _d, key = archive
    root, internal, blob, mods = _package(archive, tmp_path)
    names = wms_loader.manifest(str(root))
    assert set(names) == {"WarehouseManagement.exe", "_internal/python313.dll", "_internal/QtCore.pyd",
                          "_internal/base_library.zip", "_internal/lib/izinli.py"}       # no app.bin and no data file
    with pytest.raises(ValueError):
        wms_loader.unseal(blob, key)                               # does not open without the package folder
    assert wms_loader.unseal(blob, key, str(root)).keys() == mods.keys()
    (internal / "not.txt").write_text("y", encoding="utf-8")      # an unbound file changes / is added: no problem
    (internal / "eski_surumden_kalan.dll").write_bytes(b"1")
    wms_loader._open(blob, key, str(root))
    for rel in names:                                              # one of the bound files changes: the key no longer matches
        f = root / rel
        orig = f.read_bytes()
        f.write_bytes(orig[:-1] + bytes([orig[-1] ^ 1]))
        with pytest.raises(ValueError):
            wms_loader._open(blob, key, str(root))
        f.write_bytes(orig)
    wms_loader._open(blob, key, str(root))
    (root / "WarehouseManagement.exe").unlink()                           # a missing file is rejected too
    with pytest.raises(ValueError):
        wms_loader._open(blob, key, str(root))


def test_modules_stay_encrypted_until_import(archive):
    """The in-memory index is encrypted; a module is only decrypted when it is imported."""
    import marshal
    import wms_loader
    d, key = archive
    index, inner = wms_loader._open((d / "app.bin").read_bytes(), key)
    is_pkg, ct = index["wms.services.stock"]
    assert isinstance(ct, bytes) and not is_pkg
    try:                                                           # not plain code: no code object comes out without decrypting
        raw = marshal.loads(ct)
    except Exception:                                              # noqa: BLE001 — random bytes mostly raise
        raw = None
    assert not hasattr(raw, "co_code")
    assert b"putaway" not in ct and b"wms.services" not in ct                  # (short sequences can occur by chance)
    code = wms_loader._code("wms.services.stock", ct, inner)
    assert "putaway" in code.co_names


def test_package_install_and_runtime_guard(archive, tmp_path):
    """Package path (used by the exe): the bound archive loads; the guard catches code dumps, foreign .py and tracing."""
    d, _key = archive
    root, internal, _blob, _mods = _package(archive, tmp_path)
    r = _run(d, f"""
import marshal, sys
import wms_loader
from _wmskey import key
hits = []
sys.dont_write_bytecode = True
assert wms_loader.install_package(r"{root}", key(), protect=False)
wms_loader.guard(r"{internal}", [r"{internal / 'lib' / 'izinli.py'}"], on_violation=hits.append, interval=0.0)
import wms.config
from wms.services import stock
assert wms_loader.is_protected() and stock.__spec__.origin == "wms"
try:
    marshal.dumps(stock.putaway.__code__)
    print("DOKUM-YAPILDI")
except RuntimeError:
    print("DOKUM-ENGELLENDI")
assert marshal.loads(marshal.dumps({{"a": [1, 2]}})) == {{"a": [1, 2]}}     # veri serbest
sys.path.insert(0, r"{internal / 'lib'}")
import izinli
assert izinli.DEGER == 7 and hits == [], hits                      # bildirimdeki açık .py çalışır
with open(r"{internal / 'lib' / 'yabanci.py'}", "w") as f:
    f.write("X = 1\\n")
import yabanci
assert hits == ["file"], hits                                      # pakete sonradan bırakılan .py yakalanır
del hits[:]
sys.settrace(lambda *a: None)
import json.tool                                                    # sonraki olayda algılanır
sys.settrace(None)
assert "trace" in hits, hits
print("OK")
""")
    assert r.returncode == 0 and "OK" in r.stdout and "DOKUM-ENGELLENDI" in r.stdout, r.stdout + r.stderr[-3000:]
    # if a file in the package is changed, the package path rejects too
    exe = root / "WarehouseManagement.exe"
    exe.write_bytes(exe.read_bytes() + b"\0")
    r = _run(d, f"""
import wms_loader
from _wmskey import key
try:
    wms_loader.install_package(r"{root}", key(), protect=False)
except ValueError as e:
    print("REDDEDILDI", e)
""")
    assert "REDDEDILDI" in r.stdout, r.stdout + r.stderr


def test_pure_sqlalchemy_loader_ignores_bytecode_cache(tmp_path):
    """A loose .py is loaded from source without the cache: a planted fake .pyc does not run, no new one is written."""
    import importlib.util
    import py_compile
    import wms_loader
    pkg = tmp_path / "sqlalchemy" / "util"
    pkg.mkdir(parents=True)
    src = pkg / "_demo_cy.py"
    src.write_text("KAYNAK = 'gercek'\n", encoding="utf-8")
    fake = tmp_path / "sahte.py"
    fake.write_text("KAYNAK = 'sahte'\n", encoding="utf-8")
    cache = Path(importlib.util.cache_from_source(str(src)))
    cache.parent.mkdir()
    py_compile.compile(str(fake), cfile=str(cache), doraise=True)
    st = src.stat()
    os.utime(cache, (st.st_atime, st.st_mtime))
    before = cache.read_bytes()
    spec = wms_loader._PureCy.find_spec("sqlalchemy.util._demo_cy", [str(pkg)])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.KAYNAK == "gercek" and mod.__file__ == str(src) and cache.read_bytes() == before


def test_dev_mode_is_untouched():
    import wms_loader
    assert wms_loader.install() is False and not wms_loader.is_protected()   # not packaged: source as usual
