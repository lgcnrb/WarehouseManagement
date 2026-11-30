# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Self-test of the packaged app when the exe cannot be run (Windows Smart App Control may block a new unsigned
exe): the loader and the key are extracted from the exe, and the encrypted app.bin in the package is loaded with
them WITHOUT SOURCE CODE, the same way the exe does (package-bound key + runtime guard); then the same checks as
--selftest run. It also verifies that the archive does not open once a file in the package is changed.

    <build python> tools/verify_package.py dist/WarehouseManagement/WarehouseManagement.exe report.txt
Exit code 0 = success."""
import marshal
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    exe, report = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    from PyInstaller.archive.readers import CArchiveReader
    a = CArchiveReader(str(exe))
    z = a.open_embedded_archive(next(n for n in a.toc if n.endswith(".pyz")))
    tmp = Path(tempfile.mkdtemp(prefix="wms_verify_"))
    for name in ("wms_loader", "_wmskey"):
        (tmp / f"{name}.code").write_bytes(marshal.dumps(z.extract(name)))
    root = exe.parent
    body = f"""
import marshal, os, sys, types, tempfile
os.environ["WMS_HOME"] = tempfile.mkdtemp(); os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
for name in ("wms_loader", "_wmskey"):
    m = types.ModuleType(name)
    exec(marshal.loads(open(os.path.join(r"{tmp}", name + ".code"), "rb").read()), m.__dict__)
    sys.modules[name] = m
import importlib.util
if importlib.util.find_spec("wms") is not None:
    sys.exit("kaynak kod görünüyor: doğrulama geçersiz")
L, key = sys.modules["wms_loader"], sys.modules["_wmskey"].key()
blob = open(os.path.join(r"{root}", "_internal", "app.bin"), "rb").read()
names = L.manifest(r"{root}")
if not names or L.fingerprint(r"{root}", names) == L.fingerprint(r"{root}", names[:-1]):
    sys.exit("paket bildirimi boş / özet çalışmıyor")
try:                                   # anahtar pakete bağlı mı: paket klasörü olmadan açılmamalı
    L.unseal(blob, key)
    sys.exit("arşiv pakete bağlı değil (bind adımı çalışmamış)")
except ValueError:
    pass
L.install_package(r"{root}", key)      # exe'nin kullandığı yol: bağlı anahtar + çalışma nöbeti
try:                                   # nöbet: çözülmüş kod dışarı dökülemez
    import wms.config
    marshal.dumps(wms.config.can.__code__)
    sys.exit("kod dökümü engellenmedi")
except RuntimeError:
    pass
from wms.selftest import run
sys.exit(run(r"{report}"))
"""
    # -I: the project folder and PYTHONPATH are not on the path — the app can only load from the packaged archive
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.call([sys.executable, "-I", "-X", "utf8", "-c", body], cwd=str(tmp), env=env)


if __name__ == "__main__":
    sys.exit(main())
