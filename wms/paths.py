# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Data folder layout (English names) and the one-time migration from the old Turkish names.

    %USERPROFILE%\\.wms\\                    (was .depo_yonetimi)
        warehouse.db                         (was depo.db)
        sample_factory.db                    (was fabrika_ornek.db)
        error.log                            (was hata.log)
        logs\\wms.log
        backups\\                            (was yedekler)
            auto\\  pre_migration\\  pre_restore\\  pre_update_<ver>\\     (otomatik, gecis_oncesi, …)
            wms_backup_<date>_<time>.db      (old files: depo_yedek_<date>_<time>.db — still listed and restored)

The migration runs once, at start-up, before anything is opened, and never deletes anything:
- the folder is renamed atomically; if that fails (an old version is still running) the old folder is used as it is
  and the migration is tried again at the next start;
- a database is renamed only after its WAL has been checkpointed into the main file (so the single rename moves
  all committed data); if that is not possible it keeps its old name and the path is still found (see `resolve_db`);
- a database path given from outside (WMS_DB, --db) that points to an old name is mapped to the new one.
"""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

LEGACY_HOME = Path.home() / ".depo_yonetimi"
DEFAULT_HOME = Path.home() / ".wms"

DB_NAME = "warehouse.db"
SAMPLE_DB_NAME = "sample_factory.db"
ERROR_LOG = "error.log"
BACKUPS = "backups"
AUTO, PRE_MIGRATION, PRE_RESTORE, PRE_UPDATE = "auto", "pre_migration", "pre_restore", "pre_update_"
PRE_IMPORT = "pre_import"                # before definitions are imported from Excel
BACKUP_PREFIX = "wms_backup_"
LEGACY_BACKUP_PREFIX = "depo_yedek_"
MIRROR_FOLDER = "WarehouseManagement_backups"
FULL = "full"                            # database + photos in one verified file (before the first load / a reset)
LOAD_FOLDER = "Yükleme Dosyaları"        # the user's Excel files and the second copy of the full backups


def load_dir(home: Path) -> Path:
    """Beside the data folder (home), never inside it: deleting the data folder must not delete the second backup."""
    return home.parent / (LOAD_FOLDER if home == DEFAULT_HOME else f"{LOAD_FOLDER} ({home.name})")

LEGACY_FILES = {"depo.db": DB_NAME, "fabrika_ornek.db": SAMPLE_DB_NAME, "hata.log": ERROR_LOG}
LEGACY_DIRS = {"yedekler": BACKUPS}
LEGACY_BACKUP_DIRS = {"otomatik": AUTO, "gecis_oncesi": PRE_MIGRATION, "geri_yukleme_oncesi": PRE_RESTORE}
LEGACY_PRE_UPDATE = "guncelleme_oncesi_"

migration_notes: list[str] = []          # written to the log once logging is up (app.run)


def _rename(src: Path, dst: Path) -> bool:
    if not src.exists() or dst.exists():
        return False
    try:
        os.replace(src, dst)
        migration_notes.append(f"{src} → {dst}")
        return True
    except OSError as e:
        migration_notes.append(f"NOT RENAMED {src} ({e})")
        return False


def _checkpointed(db: Path) -> bool:
    """Moves everything from the WAL into the main file and closes it. False if the database is in use."""
    wal = db.with_name(db.name + "-wal")
    if not wal.exists() or wal.stat().st_size == 0:
        return True
    try:
        with closing(sqlite3.connect(str(db), timeout=1)) as c:
            busy, _, _ = c.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            if busy:
                return False
    except sqlite3.Error:
        return False
    return not wal.exists() or wal.stat().st_size == 0


def _rename_db(src: Path, dst: Path) -> bool:
    if not src.exists() or dst.exists() or not _checkpointed(src):
        return False
    wal, shm = src.with_name(src.name + "-wal"), src.with_name(src.name + "-shm")
    try:                                            # both belong to the old name; the WAL is empty after the checkpoint
        if wal.exists():
            if wal.stat().st_size:                  # never separate a database from a WAL that still holds data
                return False
            wal.unlink()
        if shm.exists():
            shm.unlink()                            # fails while the database is open (Windows): nothing is renamed
    except OSError:
        return False
    return _rename(src, dst)


def migrate_home(home: Path) -> None:
    """Renames the old names inside the data folder (idempotent; anything that cannot be renamed stays usable)."""
    for old, new in LEGACY_FILES.items():
        (_rename_db if old.endswith(".db") else _rename)(home / old, home / new)
    for old, new in LEGACY_DIRS.items():
        _rename(home / old, home / new)
    b = home / BACKUPS
    for old, new in LEGACY_BACKUP_DIRS.items():
        _rename(b / old, b / new)
    if b.is_dir():
        for d in b.glob(LEGACY_PRE_UPDATE + "*"):
            _rename(d, b / (PRE_UPDATE + d.name[len(LEGACY_PRE_UPDATE):]))


def data_home() -> Path:
    env = os.environ.get("WMS_HOME")
    if env:
        home = Path(env)
    else:
        home = DEFAULT_HOME
        if not home.exists() and LEGACY_HOME.exists() and not _rename(LEGACY_HOME, home):
            return LEGACY_HOME                    # in use by an old version: keep working there untouched, retry next start
    if home.is_dir():
        migrate_home(home)
    return home


def resolve_db(url: str) -> str:
    """A sqlite URL that points to an old place (old folder and / or old file name) → where the file is now. Unchanged
    when the given file exists or nothing is found (a new database is then created where it says)."""
    if not url.startswith("sqlite:///") or ":memory:" in url:
        return url
    p = Path(url[len("sqlite:///"):])
    if p.exists():
        return url
    folders = [p.parent]
    try:
        folders.insert(0, DEFAULT_HOME / p.parent.resolve().relative_to(LEGACY_HOME.resolve()))
    except ValueError:
        pass
    for folder in folders:
        for name in (LEGACY_FILES.get(p.name, p.name), p.name):
            cand = folder / name
            if cand != p and cand.exists():
                migration_notes.append(f"database path {p} → {cand}")
                return f"sqlite:///{cand.as_posix()}"
    return url


def default_db(home: Path) -> Path:
    """warehouse.db; an old depo.db that could not be renamed yet is used where it is."""
    p, legacy = home / DB_NAME, home / "depo.db"
    return legacy if not p.exists() and legacy.exists() else p

def backup_files(folder: Path, recursive: bool = False) -> list[Path]:
    """Backups in a folder (new and old names), oldest first (sorted by the date in the name)."""
    pat = "**/" if recursive else ""
    files = list(folder.glob(f"{pat}{BACKUP_PREFIX}*.db")) + list(folder.glob(f"{pat}{LEGACY_BACKUP_PREFIX}*.db"))
    return sorted(files, key=lambda f: (_stamp(f), f.name))


def _stamp(f: Path) -> str:
    for pre in (BACKUP_PREFIX, LEGACY_BACKUP_PREFIX):
        if f.name.startswith(pre):
            return f.name[len(pre):]
    return f.name

# ------------------------------------------------------------------ registry (per-user preferences)
ORG = "WarehouseManagement"
LEGACY_ORG = "DepoYonetimi"                 # HKCU\Software\DepoYonetimi: versions up to 1.5.4


def _copy_reg_tree(winreg, src: str, dst: str) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, src) as k, winreg.CreateKey(winreg.HKEY_CURRENT_USER, dst) as d:
        i = 0
        while True:
            try:
                name, value, kind = winreg.EnumValue(k, i)
            except OSError:
                break
            winreg.SetValueEx(d, name, 0, kind, value)
            i += 1
        subs, i = [], 0
        while True:
            try:
                subs.append(winreg.EnumKey(k, i))
            except OSError:
                break
            i += 1
    for s in subs:
        _copy_reg_tree(winreg, src + "\\" + s, dst + "\\" + s)


def _delete_reg_tree(winreg, path: str) -> None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            subs, i = [], 0
            while True:
                try:
                    subs.append(winreg.EnumKey(k, i))
                except OSError:
                    break
                i += 1
        for s in subs:
            _delete_reg_tree(winreg, path + "\\" + s)
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
    except OSError:
        pass


def migrate_settings(old: str = LEGACY_ORG, new: str = ORG) -> bool:
    """Preferences (theme, language, window state) and a parked activation move from the old registry key to the new
    one, once: only when the new key does not exist yet; the old key is removed after a complete copy."""
    import sys
    if sys.platform != "win32":
        return False
    import winreg
    src, dst = "Software\\" + old, "Software\\" + new
    try:
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, dst).Close()
        return False                                   # already there (or migrated before)
    except OSError:
        pass
    try:
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, src).Close()
    except OSError:
        return False
    try:
        _copy_reg_tree(winreg, src, dst)
    except OSError as e:
        migration_notes.append(f"NOT MOVED registry {src} ({e})")
        _delete_reg_tree(winreg, dst)                  # no half copy: try again at the next start
        return False
    _delete_reg_tree(winreg, src)
    migration_notes.append(f"registry HKCU\\{src} → HKCU\\{dst}")
    return True
