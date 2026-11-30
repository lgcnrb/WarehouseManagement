# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Support: system information and support pack (zip).

When a problem is reported, Settings → "Create support pack" produces a single file: versions, database status,
printers, label templates, operation logs and error records. A copy of the database is only added on request (it
contains stock data). Password hashes are never included.
"""
import json
import platform
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from sqlalchemy import func, select

from .. import log as applog
from .. import paths
from ..config import APP_NAME, DATA_DIR, VERSION


def _versions() -> list[tuple[str, str]]:
    out = [("Python", sys.version.split()[0] + (" (paketlenmiş)" if getattr(sys, "frozen", False) else ""))]
    try:
        from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR
        out.append(("PyQt / Qt", f"{PYQT_VERSION_STR} / {QT_VERSION_STR}"))
    except ImportError:
        pass
    for mod in ("sqlalchemy", "openpyxl", "qrcode", "PIL"):
        try:
            m = __import__(mod)
            out.append((mod, getattr(m, "__version__", "?")))
        except ImportError:
            out.append((mod, "YOK"))
    return out


def system_info(engine) -> list[tuple[str, str]]:
    """List of (title, value); shown on screen and written to the pack. Never raises; states missing information."""
    from ..db import SCHEMA_VERSION, health_check, schema_version, session_scope
    from ..models import LabelJob, Movement, Product, User
    rows = [("Uygulama", f"{APP_NAME} {VERSION}"),
            ("Oluşturulma", datetime.now().strftime("%d.%m.%Y %H:%M:%S")),
            ("İşletim sistemi", f"{platform.platform()} ({platform.machine()})")]
    rows += _versions()
    db = engine.url.database or ""
    size = Path(db).stat().st_size / 1e6 if db and db != ":memory:" and Path(db).exists() else 0
    rows += [("Veri klasörü", str(DATA_DIR)), ("Veritabanı", f"{db}  ({size:.1f} MB)"),
             ("Şema sürümü", f"{schema_version(engine)} (uygulama {SCHEMA_VERSION})")]
    try:
        with session_scope(engine) as s:
            cnt = lambda m: s.scalar(select(func.count()).select_from(m))
            last = s.scalar(select(func.max(Movement.ts)))
            rows += [("Kayıtlar", f"{cnt(Product)} ürün · {cnt(Movement)} hareket · {cnt(User)} kullanıcı · "
                                  f"{cnt(LabelJob)} etiket baskısı"),
                     ("Son hareket", last.strftime("%d.%m.%Y %H:%M") if last else "—")]
            from . import label_templates as lt
            t = lt.current(s)
            rows.append(("Etiket şablonu", f"{t.name} · {t.w_mm:g}×{t.h_mm:g} mm · {t.sheet} · {t.dpi} dpi · "
                                           f"{'ZPL' if t.method == 'zpl' else 'sürücü'}"
                                           + (f" · {t.printer}" if t.printer else "")))
    except Exception as e:                                # create the pack even if information cannot be gathered
        rows.append(("Veritabanı okuma", f"HATA: {e}"))
    try:
        problems = health_check(engine)
        rows.append(("Sağlık kontrolü", "sorun yok" if not problems else " / ".join(problems)))
    except Exception as e:
        rows.append(("Sağlık kontrolü", f"HATA: {e}"))
    try:
        from . import rawprint
        rows += [("Yazıcılar", ", ".join(rawprint.printers()) or "yok"),
                 ("Varsayılan yazıcı", rawprint.default_printer() or "yok")]
    except Exception as e:
        rows.append(("Yazıcılar", f"okunamadı: {e}"))
    autos = paths.backup_files(DATA_DIR / paths.BACKUPS / paths.AUTO)
    rows.append(("Son otomatik yedek", autos[-1].name if autos else "yok"))
    return rows


def info_text(rows: list[tuple[str, str]]) -> str:
    w = max(len(k) for k, _ in rows)
    return "\n".join(f"{k.ljust(w)} : {v}" for k, v in rows)


def make_bundle(engine, dest: str | Path, include_db: bool = False) -> Path:
    """Writes the support pack to dest (if dest is a folder, the file name is automatic). Returns the zip path."""
    dest = Path(dest)
    if dest.is_dir():
        dest = dest / f"support_pack_{datetime.now():%Y%m%d_%H%M%S}.zip"
    from ..db import backup_database, session_scope
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("system_info.txt", info_text(system_info(engine)))
        for f in sorted(applog.LOG_DIR.glob("wms.log*")) if applog.LOG_DIR.exists() else []:
            z.write(f, f"logs/{f.name}")
        err = DATA_DIR / paths.ERROR_LOG
        if err.exists():
            z.write(err, paths.ERROR_LOG)
        try:
            from . import label_templates as lt
            with session_scope(engine) as s:
                z.writestr("label_templates.json", json.dumps(
                    [t.__dict__ for t in lt.load(s)], ensure_ascii=False, indent=1, default=str))
        except Exception as e:
            z.writestr("label_templates.json", json.dumps({"error": str(e)}))
        if include_db:
            with tempfile.TemporaryDirectory() as td:
                b = backup_database(engine, td)
                import sqlite3
                from contextlib import closing
                with closing(sqlite3.connect(b)) as c:      # password hashes are cleared in the copy
                    c.execute("UPDATE app_user SET password_hash = ''")
                    c.commit()
                    c.execute("VACUUM")                      # deleted values must not remain in the file
                z.write(b, f"database/{paths.DB_NAME}")
    applog.get("destek").info("SUPPORT PACK | %s (database %s)", dest, "dahil" if include_db else "hariç")
    return dest
