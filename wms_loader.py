# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Code protection for the packaged app (makes reverse engineering and patching harder).

At build time (tools/protect_build.py) all application modules are compiled (-OO: docstrings and asserts removed),
local variable names are obfuscated, each module is compressed and encrypted separately and collected in a single
sealed archive (app.bin). The installation contains no wms/*.py or plain .pyc; ready-made tools that unpack the
PyInstaller archive cannot find the application code.

Layers:
  1. The key is bound to the package: encryption key = random per-build key + digest of the executable files in the
     package (exe, python DLL, .pyd, base_library.zip, loose .py). If one of these files is changed (code injection,
     patched DLL) the key no longer matches and the archive does not open — there is no "if" to skip.
  2. Seal (HMAC-SHA256): if a single byte of the archive changed the app does not open.
  3. Modules stay encrypted in memory too; each is decrypted only when it is imported (no bulk dump).
  4. Runtime guard (sys.addaudithook, cannot be removed): the app closes if a debugger / tracing (settrace,
     setprofile) is detected; dumping code objects (marshal.dumps) and running .py files planted in the package
     later are blocked.
  5. Loose .py files in the package are loaded from source without the cache (.pyc): no fake .pyc can be planted.
Does nothing in development (not packaged); the source code loads normally.

Note: No software protection is absolute; the goal is to make reading and changing the code expensive.
Only the Python standard library is used (an unsigned native module would be blocked by Windows Smart App Control)."""
import hashlib
import hmac
import marshal
import os
import sys
import zlib

MAGIC = b"WMSX2"
_HEAD = len(MAGIC) + 16 + 32 + 4                      # magic + nonce + seal + manifest length
_MODS: dict = {}                                       # name → (is package, encrypted code)
_STATE = {"on": False, "mk": b""}
# package files bound to the key: by extension + DLLs whose name starts with "python" (the interpreter)
_BIND_EXT = (".py", ".pyd", ".zip", ".exe")


# ------------------------------------------------------------------ encryption
def _keys(key: bytes) -> tuple[bytes, bytes]:
    return hashlib.sha256(b"enc|" + key).digest(), hashlib.sha256(b"mac|" + key).digest()


def _xor(data: bytes, stream: bytes) -> bytes:
    return (int.from_bytes(data, "little") ^ int.from_bytes(stream, "little")).to_bytes(len(data), "little")


def _stream(key: bytes, salt: bytes, n: int) -> bytes:
    return hashlib.shake_256(key + salt).digest(n)


# ------------------------------------------------------------------ binding to the package
def manifest(root: str) -> list[str]:
    """Build side: package files the key is bound to (root = the exe's folder), relative and sorted."""
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            low = f.lower()
            if low == "app.bin":
                continue
            if low.endswith(_BIND_EXT) or (low.startswith("python") and low.endswith(".dll")):
                out.append(os.path.relpath(os.path.join(base, f), root).replace("\\", "/"))
    return sorted(out, key=str.lower)


def fingerprint(root: str, names: list[str]) -> bytes:
    """Digest of the files in the manifest. A missing file also changes the digest (the key no longer matches)."""
    h = hashlib.blake2b(digest_size=32)
    for name in names:
        h.update(name.lower().encode("utf-8") + b"\0")
        try:
            with open(os.path.join(root, name), "rb") as f:
                while True:
                    chunk = f.read(1 << 20)
                    if not chunk:
                        break
                    h.update(chunk)
        except OSError:
            h.update(b"\xff<yok>")
        h.update(b"\1")
    return h.digest()


def bound_key(key: bytes, root: str, names: list[str]) -> bytes:
    return hashlib.sha256(b"bind|" + key + fingerprint(root, names)).digest()


# ------------------------------------------------------------------ archive
def seal(modules: dict, key: bytes, root: str | None = None) -> bytes:
    """Build side: {module name: (is package, code object)} → sealed, encrypted archive.
    If root is given the key is bound to the files in that package folder (the file list is written at the start
    of the archive)."""
    names = manifest(root) if root else []
    if root:
        key = bound_key(key, root, names)
    ek, mk = _keys(key)
    nonce = os.urandom(16)
    inner = hashlib.sha256(b"mod|" + key + nonce).digest()
    index = {}
    for name, (is_pkg, code) in modules.items():
        plain = zlib.compress(marshal.dumps(code), 9)
        index[name] = (is_pkg, _xor(plain, _stream(inner, name.encode("utf-8"), len(plain))))
    body = marshal.dumps(index)
    ct = _xor(body, _stream(ek, nonce, len(body)))
    man = "\n".join(names).encode("utf-8")
    head = len(man).to_bytes(4, "little") + man
    tag = hmac.new(mk, MAGIC + nonce + head + ct, hashlib.sha256).digest()
    return MAGIC + nonce + tag + head + ct


def _open(blob: bytes, key: bytes, root: str | None = None) -> tuple[dict, bytes]:
    """Verifies the seal; returns the encrypted module index and the module key. ValueError for a modified archive."""
    if not blob.startswith(MAGIC) or len(blob) < _HEAD:
        raise ValueError("arşiv biçimi tanınmadı")
    nonce, tag = blob[5:21], blob[21:53]
    mlen = int.from_bytes(blob[53:57], "little")
    if mlen > len(blob) - _HEAD:
        raise ValueError("arşiv biçimi tanınmadı")
    man, ct = blob[57:57 + mlen], blob[57 + mlen:]
    if man:
        if not root:
            raise ValueError("arşiv bir pakete bağlı; paket klasörü gerekli")
        key = bound_key(key, root, man.decode("utf-8").split("\n"))
    ek, mk = _keys(key)
    if not hmac.compare_digest(tag, hmac.new(mk, MAGIC + nonce + blob[53:57] + man + ct, hashlib.sha256).digest()):
        raise ValueError("bütünlük doğrulaması başarısız")
    index = marshal.loads(_xor(ct, _stream(ek, nonce, len(ct))))
    return index, hashlib.sha256(b"mod|" + key + nonce).digest()


def _code(name: str, ct: bytes, inner: bytes):
    return marshal.loads(zlib.decompress(_xor(ct, _stream(inner, name.encode("utf-8"), len(ct)))))


def unseal(blob: bytes, key: bytes, root: str | None = None) -> dict:
    """Verifies the seal and decrypts all modules (build / tests). ValueError for a modified archive."""
    index, inner = _open(blob, key, root)
    return {name: (is_pkg, _code(name, ct, inner)) for name, (is_pkg, ct) in index.items()}


# ------------------------------------------------------------------ runtime guard
def _fatal(msg: str):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, msg, "Depo Yönetimi", 0x10)
    except Exception:                                     # noqa: BLE001 — exit even if the message box cannot be shown
        pass
    os._exit(3)


def _debugger() -> bool:
    if sys.gettrace() is not None or sys.getprofile() is not None:
        return True
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        k = ctypes.windll.kernel32
        if k.IsDebuggerPresent():
            return True
        flag = ctypes.c_int(0)
        k.CheckRemoteDebuggerPresent(k.GetCurrentProcess(), ctypes.byref(flag))
        return bool(flag.value)
    except Exception:                                     # noqa: BLE001
        return False


def guard(internal: str, allowed: list[str], on_violation=None, interval: float = 3.0):
    """Installs the runtime guard (cannot be removed). internal: the package's file folder; allowed: loose .py files
    allowed to run there (full paths). on_violation(reason): default message box + exit (overridable for tests)."""
    import time
    code_type = type(guard.__code__)
    prefix = os.path.normcase(os.path.abspath(internal)) + os.sep
    ok_files = {os.path.normcase(os.path.abspath(p)) for p in allowed}
    seen: set = set()
    state = {"t": time.monotonic(), "busy": False, "trace": False}
    mono, normcase, abspath, isfile = time.monotonic, os.path.normcase, os.path.abspath, os.path.isfile
    gettrace, getprofile, debugger = sys.gettrace, sys.getprofile, _debugger
    msgs = {"trace": "Hata ayıklayıcı algılandı; uygulama bu ortamda çalışmaz.",
            "file": "Uygulama klasörüne yabancı bir dosya eklenmiş; güvenlik nedeniyle kapatılıyor.\n"
                    "Lütfen uygulamayı resmi kurulum dosyasıyla yeniden kurun."}
    violate = on_violation or (lambda why: _fatal(msgs[why]))

    def hook(event, args):
        if event == "marshal.dumps":                      # dumping code objects (taking decrypted code out)
            if type(args[0]) is code_type:
                raise RuntimeError("bu işlem desteklenmiyor")
            return
        if state["busy"]:
            return
        state["busy"] = True
        try:
            if event == "exec":                           # .py planted in the package later must not run
                fn = getattr(args[0], "co_filename", None)
                if isinstance(fn, str) and fn not in seen:
                    seen.add(fn)
                    if fn[-3:].lower() == ".py":
                        p = normcase(abspath(fn))
                        if p.startswith(prefix) and p not in ok_files and isfile(p):
                            violate("file")
            elif event == "sys.settrace" or event == "sys.setprofile":
                state["trace"] = True                     # the value settles after the event: checked at the next event
                return
            now = mono()
            if state["trace"] or now - state["t"] >= interval:
                state["t"], state["trace"] = now, False
                if gettrace() is not None or getprofile() is not None or debugger():
                    violate("trace")
        except RuntimeError:
            raise
        except Exception:                                 # noqa: BLE001 — the guard must never break the app
            pass
        finally:
            state["busy"] = False

    sys.addaudithook(hook)


# ------------------------------------------------------------------ import
class _Loader:
    @staticmethod
    def create_module(spec):
        return None

    @staticmethod
    def exec_module(module):
        name = module.__name__
        code = _code(name, _MODS[name][1], _STATE["mk"])  # decrypted only now
        module.__dict__.setdefault("__builtins__", __builtins__)
        exec(code, module.__dict__)


class _Finder:
    @staticmethod
    def find_spec(name, path=None, target=None):
        if name not in _MODS:
            return None
        from importlib.util import spec_from_loader
        return spec_from_loader(name, _Loader, origin="wms", is_package=_MODS[name][0])

    @staticmethod
    def invalidate_caches():
        pass


class _SourceLoader:
    """Loads a loose .py file from source without reading / writing the cache (.pyc): a fake .pyc planted next to it has
    no effect."""
    def __init__(self, path: str):
        self.path = path

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        with open(self.path, "rb") as f:
            src = f.read()
        module.__file__ = self.path
        exec(compile(src, self.path, "exec", dont_inherit=True), module.__dict__)


class _PureCy:
    """SQLAlchemy's compiled accelerators (*_cy.pyd) are unsigned; when Windows Smart App Control blocks them SQLAlchemy
    does not load at all. The pure-Python version in the same folder (*_cy.py) is chosen (same behaviour)."""
    @staticmethod
    def find_spec(name, path=None, target=None):
        if not (name.startswith("sqlalchemy.") and name.endswith("_cy")):
            return None
        from importlib.util import spec_from_loader
        for d in path or []:
            f = os.path.join(d, name.rsplit(".", 1)[1] + ".py")
            if os.path.exists(f):
                return spec_from_loader(name, _SourceLoader(f), origin=f)
        return None

    @staticmethod
    def invalidate_caches():
        pass


def prefer_pure_sqlalchemy():
    if _PureCy not in sys.meta_path:
        sys.meta_path.insert(0, _PureCy)


def _activate(index: dict, inner: bytes):
    _MODS.clear()
    _MODS.update(index)
    _STATE["mk"], _STATE["on"] = inner, True
    for name in [n for n in sys.modules if n == "wms" or n.startswith("wms.")]:
        del sys.modules[name]                             # the source version, if loaded, is taken out of use
    if _Finder not in sys.meta_path:
        sys.meta_path.insert(0, _Finder)


def install_package(root: str, key: bytes, protect: bool = True) -> bool:
    """Loads the encrypted archive from the package folder (root = the exe's folder; files in root/_internal): the key is
    bound to the package files. protect: the runtime guard is installed. ValueError for a corrupt / modified package."""
    prefer_pure_sqlalchemy()
    internal = os.path.join(root, "_internal")
    with open(os.path.join(internal, "app.bin"), "rb") as f:
        blob = f.read()
    index, inner = _open(blob, key, root)
    if protect:
        sys.dont_write_bytecode = True
        mlen = int.from_bytes(blob[53:57], "little")
        names = blob[57:57 + mlen].decode("utf-8").split("\n") if mlen else []
        guard(internal, [os.path.join(root, n) for n in names if n.lower().endswith(".py")])
    _activate(index, inner)
    return True


def install(archive: str | None = None, key: bytes | None = None, check_debugger: bool = True) -> bool:
    """Loads the encrypted archive in the packaged app. Without an archive (development) returns False and does nothing.
    If archive + key are given (tests), an archive not bound to a package is loaded directly."""
    prefer_pure_sqlalchemy()
    frozen = getattr(sys, "frozen", False)

    def fail(msg):                                        # in the package: message box + exit; in tests: an error
        if frozen:
            _fatal(msg)
        raise RuntimeError(msg)
    tampered = ("Uygulama dosyaları değiştirilmiş veya bozulmuş; güvenlik nedeniyle açılmıyor.\n"
                "Lütfen uygulamayı resmi kurulum dosyasıyla yeniden kurun.")
    if archive is None:
        if not frozen:
            return False
        if check_debugger and _debugger():
            _fatal("Hata ayıklayıcı algılandı; uygulama bu ortamda çalışmaz.")
        root = os.path.dirname(os.path.abspath(sys.executable))
        if not os.path.exists(os.path.join(root, "_internal", "app.bin")):
            fail("Uygulama dosyaları eksik (app.bin). Lütfen uygulamayı yeniden kurun.")
        try:
            from _wmskey import key as _k                 # randomly generated for every build
        except ImportError:
            fail("Uygulama dosyaları eksik (anahtar). Lütfen uygulamayı yeniden kurun.")
        try:
            return install_package(root, _k())
        except (OSError, ValueError, EOFError, zlib.error):
            fail(tampered)
    if not os.path.exists(archive):
        if frozen:
            fail("Uygulama dosyaları eksik (app.bin). Lütfen uygulamayı yeniden kurun.")
        return False
    try:
        with open(archive, "rb") as f:
            index, inner = _open(f.read(), key)
    except (OSError, ValueError, EOFError, zlib.error):
        fail(tampered)
    _activate(index, inner)
    return True


def is_protected() -> bool:
    return _STATE["on"]
