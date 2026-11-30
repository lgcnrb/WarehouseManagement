import os
import sys
import tempfile
from pathlib import Path

# Tests must NEVER write to the user's real data folder (~/.depo_yonetimi: backups, logs, device permit):
# the data folder is moved to a temporary place before wms is imported.
os.environ["WMS_HOME"] = tempfile.mkdtemp(prefix="wms_test_home_")
os.environ.pop("WMS_DB", None)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wms_loader  # noqa: E402

wms_loader.prefer_pure_sqlalchemy()     # unsigned *_cy.pyd must not be blocked by Windows Smart App Control

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

os.environ["WMS_SETTINGS_ORG"] = "WarehouseManagement_Test"   # tests must not write to the user's real settings


@pytest.fixture(scope="session", autouse=True)
def _clean_test_settings():
    """The test settings key starts empty for every session and is deleted at the end."""
    from PyQt6.QtCore import QSettings
    QSettings("WarehouseManagement_Test", "WMS").clear()
    yield
    QSettings("WarehouseManagement_Test", "WMS").clear()

from wms.db import init_db, make_engine, session_scope  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _qapp():
    """A single QApplication lives for the whole session. If it were garbage-collected and recreated between tests,
    module-level Qt objects (the theme `T`) would be deleted."""
    try:
        from PyQt6.QtWidgets import QApplication
    except ImportError:
        yield None
        return
    app = QApplication.instance() or QApplication([])
    yield app


_SLOT_ERRORS: list[str] = []


def _slot_hook(t, v, tb):
    """An uncaught exception in a Qt signal handler silently kills the process in PyQt (0xC0000409): instead it is
    recorded and the current test fails with it — so it is visible which test and which line."""
    import traceback
    _SLOT_ERRORS.append("".join(traceback.format_exception(t, v, tb)))


sys.excepthook = _slot_hook


@pytest.fixture(autouse=True)
def _no_slot_errors():
    _SLOT_ERRORS.clear()
    yield
    if _SLOT_ERRORS:
        errs, _SLOT_ERRORS[:] = list(_SLOT_ERRORS), []
        pytest.fail("Sinyal işleyicisinde yakalanmamış hata:\n" + "\n".join(errs), pytrace=False)


@pytest.fixture(autouse=True)
def _no_blocking_dialogs(monkeypatch):
    """A modal dialog opened in a headless test would block the test forever. If an unexpected confirmation / warning
    dialog opens, the test fails instead of hanging; a test that expects a dialog overrides this with its own
    monkeypatch."""
    try:
        from PyQt6.QtWidgets import QMessageBox
    except ImportError:
        return

    def unexpected(*a, **k):
        raise AssertionError(f"Beklenmeyen pencere açıldı: {a[1:3] if len(a) > 2 else a}")
    for name in ("question", "warning", "critical", "information"):
        monkeypatch.setattr(QMessageBox, name, unexpected)
    from PyQt6.QtWidgets import QInputDialog                  # input dialogs too (asking for a reason / quantity)
    for name in ("getItem", "getInt", "getDouble", "getText"):
        monkeypatch.setattr(QInputDialog, name, unexpected)


@pytest.fixture(autouse=True)
def _dispose_engines(monkeypatch):
    """Engines created by the test itself are disposed too (no open sqlite handle / ResourceWarning left)."""
    import wms.db as dbmod
    made = []
    real = dbmod.make_engine

    def tracking(*a, **k):
        e = real(*a, **k)
        made.append(e)
        return e
    monkeypatch.setattr(dbmod, "make_engine", tracking)
    yield
    for e in made:
        e.dispose()


@pytest.fixture()
def engine(tmp_path):
    eng = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(eng)
    yield eng
    eng.dispose()          # close the connection pool (no open sqlite handle left)


@pytest.fixture()
def s(engine):
    with session_scope(engine) as session:
        yield session
