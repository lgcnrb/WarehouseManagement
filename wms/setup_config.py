# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Choices made in the installer wizard: `<app folder>\\setup.ini` (UTF-8, written by installer/WarehouseManagement.iss).

    [Setup]
    Company=ABC Makina A.Ş.        shown in the app (sidebar, window title); can be changed later in Settings
    Database=warehouse             database file name → <data folder>\\warehouse.db
    Language=tr                    installer language (tr / en): the app's language until one is chosen in Settings

- Only an installed copy has this file; development runs and the portable zip use the defaults.
- The database name is a NAME, never a path (letters, digits, '-', '_'): the file always lives in the data folder.
  A `--db` argument or the WMS_DB environment variable still take precedence (network database).
- The company name seeds the `company_name` setting: applied when the installer value changes (first install, or a
  reinstall with another name); a name edited later in Settings is not overwritten by an unchanged installer value.
"""
import configparser
import re
import sys
from pathlib import Path

FILE_NAME = "setup.ini"
DEFAULT_DB = "warehouse"
MAX_COMPANY = 60
_DB_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")
_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}


def clean_db_name(name: str | None) -> str | None:
    """A safe database file name without extension, or None if it is empty / not allowed."""
    name = (name or "").strip()
    if name.lower().endswith(".db"):
        name = name[:-3]
    if not _DB_NAME.fullmatch(name) or name.lower() in _RESERVED:
        return None
    return name


def clean_company(name: str | None) -> str:
    name = " ".join((name or "").split())
    return "".join(ch for ch in name if ch.isprintable())[:MAX_COMPANY].strip()


def file() -> Path | None:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / FILE_NAME
    return None


def read(path: Path | None = None) -> dict:
    """{'company': str, 'database': str | None, 'language': 'tr' | 'en' | None} — empty values when there is no
    (readable) file."""
    out = {"company": "", "database": None, "language": None}
    path = path or file()
    if path is None:
        return out
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read_string(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, configparser.Error):
        return out
    if cp.has_section("Setup"):
        out["company"] = clean_company(cp.get("Setup", "Company", fallback=""))
        out["database"] = clean_db_name(cp.get("Setup", "Database", fallback=""))
        lang = cp.get("Setup", "Language", fallback="").strip().lower()
        out["language"] = lang if lang in ("tr", "en") else None
    return out


def database_file(home: Path, path: Path | None = None) -> Path | None:
    """The database file chosen in the installer, or None for the default (warehouse.db / an old depo.db)."""
    name = read(path)["database"]
    if not name or name.lower() == DEFAULT_DB:
        return None
    return home / f"{name}.db"


def apply_company(engine, path: Path | None = None) -> str:
    """Seeds / updates the company name from the installer and returns the current name ('' = none)."""
    from .db import get_setting, session_scope, set_setting
    setup = read(path)["company"]
    with session_scope(engine) as s:
        current = get_setting(s, "company_name", "")
        if setup and setup != get_setting(s, "company_name_setup", ""):
            set_setting(s, "company_name", setup)
            set_setting(s, "company_name_setup", setup)
            current = setup
    return current
