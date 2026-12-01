# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Full backup: the database and every photo in one verified zip, in two places. It is taken before the first load and
before a reset. The second copy is outside the data folder: deleting that folder must not delete every backup."""
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .. import log as applog
from .. import paths
from ..config import DATA_DIR
from ..db import SCHEMA_VERSION, backup_database, inspect_backup
from ..errors import DomainError
from . import maintenance

DB_IN_ZIP, PHOTOS_IN_ZIP, INFO = "database.db", "foto/", "info.json"
SECOND = "Yedekler"
_log = applog.get("snapshot")


class SnapshotError(DomainError):
    pass


def folders() -> list[Path]:
    return [DATA_DIR / paths.BACKUPS / paths.FULL, paths.load_dir(DATA_DIR) / SECOND]


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _photos() -> list[Path]:
    return sorted(f for f in maintenance.PHOTO_DIR.iterdir() if f.is_file()) if maintenance.PHOTO_DIR.is_dir() else []


def verify(path: Path) -> dict:
    """Opens the zip completely: checksums of all files, and the database inside is a sound one of this app."""
    try:
        with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory(prefix="wms_snap_") as tmp:
            bad = z.testzip()
            if bad:
                raise SnapshotError(f"Yedekteki dosya bozuk: {bad}")
            info = json.loads(z.read(INFO))
            db = Path(tmp) / "check.db"
            with z.open(DB_IN_ZIP) as src, open(db, "wb") as dst:
                shutil.copyfileobj(src, dst)
            found = inspect_backup(db)
            photos = sum(n.startswith(PHOTOS_IN_ZIP) for n in z.namelist())
    except (zipfile.BadZipFile, KeyError, ValueError, OSError) as e:
        raise SnapshotError(f"Yedek doğrulanamadı: {e}") from e
    if photos != info["photos"] or any(found[k] != info[k] for k in ("products", "movements", "users")):
        raise SnapshotError("Yedek doğrulanamadı: içindekiler eksik")
    return info


def create(engine, reason: str) -> dict:
    """Returns {name, sha, path, second}. SnapshotError / OSError: nothing may be changed without this backup."""
    first, second = folders()
    photos = _photos()
    try:
        for d in (first, second):
            d.mkdir(parents=True, exist_ok=True)
        need = 2 * (Path(engine.url.database).stat().st_size + sum(f.stat().st_size for f in photos)) + 50 * 1024 * 1024
        for d in (first, second):
            if shutil.disk_usage(d).free < need:
                raise SnapshotError(f"Yedek için diskte yer yok: {d}")
        name = f"WMS_{reason}_{datetime.now():%Y%m%d_%H%M%S_%f}.zip"
        part = first / (name + ".part")
        try:
            with tempfile.TemporaryDirectory(prefix="wms_snap_") as tmp:
                db = backup_database(engine, tmp)
                found = inspect_backup(db)
                info = {"reason": reason, "created": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "schema": SCHEMA_VERSION,
                        "photos": len(photos), **{k: found[k] for k in ("products", "movements", "users")}}
                with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED) as z:
                    z.write(db, DB_IN_ZIP)
                    for f in photos:
                        z.write(f, PHOTOS_IN_ZIP + f.name, zipfile.ZIP_STORED)      # JPEG: already compressed
                    z.writestr(INFO, json.dumps(info))
            verify(part)
            os.replace(part, first / name)
        finally:
            part.unlink(missing_ok=True)
        sha = file_hash(first / name)
        copy = second / (name + ".part")
        try:
            shutil.copyfile(first / name, copy)
            if file_hash(copy) != sha:
                raise SnapshotError("İkinci yedek kopyası doğrulanamadı")
            os.replace(copy, second / name)
        finally:
            copy.unlink(missing_ok=True)
    except (OSError, ValueError, sqlite3.Error) as e:
        raise SnapshotError(f"Yedek alınamadı, hiçbir şey değişmedi: {e}") from e
    _log.info("FULL BACKUP | %s | %s products, %s movements, %s photos | sha256=%s", name, info["products"],
              info["movements"], info["photos"], sha)
    return {"name": name, "sha": sha, "path": first / name, "second": second / name}


def find(name: str, sha: str) -> Path:
    """The backup with this name whose content is unchanged, from either place."""
    if Path(name).name != name:
        raise SnapshotError("Geçersiz yedek adı")
    for d in folders():
        f = d / name
        if f.is_file() and file_hash(f) == sha:
            verify(f)
            return f
    raise SnapshotError(f"Yükleme öncesi yedek bulunamadı veya değişmiş: {name}")


def extract_db(path: Path, dest: Path):
    with zipfile.ZipFile(path) as z, z.open(DB_IN_ZIP) as src, open(dest, "wb") as dst:
        shutil.copyfileobj(src, dst)
    with closing(sqlite3.connect(str(dest))) as c:
        if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise SnapshotError("Yedekteki veritabanı bozuk")


def restore_photos(path: Path) -> int:
    """Puts back the photos that are missing (names are unique: a present file is the same photo). Returns the count."""
    maintenance.PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    n = 0
    with zipfile.ZipFile(path) as z:
        for item in z.namelist():
            name = item.removeprefix(PHOTOS_IN_ZIP)
            if not item.startswith(PHOTOS_IN_ZIP) or not name or Path(name).name != name:
                continue
            dest = maintenance.PHOTO_DIR / name
            if dest.exists():
                continue
            part = dest.with_name(name + ".part")
            with z.open(item) as src, open(part, "wb") as dst:
                shutil.copyfileobj(src, dst)
            os.replace(part, dest)
            n += 1
    return n
