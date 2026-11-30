"""Architecture rules that must stay true (2026-11-17).

Layers (an arrow = may import):
    ui (wms/ui, help, selftest, uninstall, app)  →  services  →  db / models / seal / paths / config
The core never imports Qt or the UI: business rules (stock, counting, licence…) work and are tested without a screen,
and a UI change cannot break the ledger. Lint must stay clean: an unused import / variable hides real mistakes."""
import ast
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WMS = ROOT / "wms"
CORE = ["models.py", "db.py", "config.py", "paths.py", "seal.py", "license.py", "license_store.py", "errors.py",
        "authz.py", "units.py", "security.py", "ed25519.py", "setup_config.py", "log.py"]


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = set()
    for n in ast.walk(tree):                         # also imports inside functions
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add(("." * n.level) + (n.module or ""))
    return out


# documented exceptions (file → allowed import, why)
ALLOWED = {
    "support.py": {"PyQt6.QtCore"},            # only reads the Qt version number for the support pack's system info
}
DATA_MIGRATIONS = {"db.py": {".services.stock", ".services.catalog"}}   # data migrations reuse the business rules
# (rebuild balances from the ledger, assign stock codes) instead of duplicating them in SQL


@pytest.mark.parametrize("path", [WMS / f for f in CORE] + sorted((WMS / "services").glob("*.py"))
                         + sorted((WMS / "web").glob("*.py")),                 # the web server runs without Qt too
                         ids=lambda p: p.relative_to(WMS).as_posix())
def test_core_and_services_never_import_qt_or_ui(path):
    bad = {m for m in _imports(path) if m.startswith("PyQt6") or m.lstrip(".").startswith("ui") or ".ui" in m}
    bad -= ALLOWED.get(path.name, set())
    assert not bad, f"{path.name} imports {bad}: business logic must not depend on the screen"


def test_models_and_db_do_not_import_services():
    for f in ("models.py", "db.py", "seal.py", "paths.py"):
        bad = {m for m in _imports(WMS / f) if "services" in m} - DATA_MIGRATIONS.get(f, set())
        assert not bad, f"{f} imports {bad}: the lower layer must not depend on the business layer"


def test_lint_is_clean():
    import importlib.util
    if importlib.util.find_spec("pyflakes"):
        py = sys.executable
    else:
        py = str(ROOT / ".venv-build" / "Scripts" / "python.exe")
        if not Path(py).exists():
            pytest.skip("pyflakes not installed")
    out = subprocess.run([py, "-m", "pyflakes", "wms", "tools", "tests", "run.py", "wms_loader.py"], cwd=ROOT,
                         capture_output=True, text=True, timeout=300)
    assert out.stdout.strip() == "", out.stdout[-3000:]

def test_every_program_file_carries_the_copyright_notice():
    """The copyright / licence notice heads every source file of the program (user, 2026-11-17)."""
    files = [p for p in WMS.rglob("*.py") if "__pycache__" not in p.parts]
    files += list((ROOT / "tools").glob("*.py")) + [ROOT / "run.py", ROOT / "wms_loader.py"]
    missing = [str(p.relative_to(ROOT)) for p in files
               if not p.read_text(encoding="utf-8").startswith("# Copyright (c) 2026 Selim Birincioğlu")]
    assert not missing, f"copyright header missing: {missing}"
    lic = (ROOT / "LICENSE").read_text(encoding="utf-8-sig")
    assert lic.startswith("MIT License\n\nCopyright (c) 2026 Selim Birincioğlu\n\nPermission is hereby granted, free of charge")
    old = [p.name for p in files for x in ("All rights " + "reserved", "proprietary " + "software", "kopyalanamaz ve " + "dağıtılamaz")
           if x in p.read_text(encoding="utf-8")]
    assert not old, f"notice of the previous licence: {old}"      # would contradict the MIT licence
