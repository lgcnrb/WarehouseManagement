# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Application log: ~/.wms/logs/wms.log (5 MB × 10 files, rotating).

Written in English whatever the UI language (Turkish messages go through the UI dictionary; names, codes and notes
typed by users stay as entered). What is written: sign-in / sign-out, every stock movement, cancellations, warnings and errors shown to the user,
unexpected errors (with traceback), backups, exports, label prints, setting changes.
The audit log (AuditLog) and the movement ledger in the database are kept separately; this file is for diagnosis
and can be read even when the database cannot be opened.
"""
import logging
from logging.handlers import RotatingFileHandler

from .config import DATA_DIR

LOG_DIR = DATA_DIR / "logs"
LOG_FILE = LOG_DIR / "wms.log"
_configured = False


class _English(logging.Filter):
    """The log file is in English: Turkish texts that reach a line (messages shown to the user, audit details,
    operation names) go through the UI dictionary; data (product / machine names, codes, notes) stays as entered."""

    def filter(self, record):
        try:
            from . import i18n
            msg = record.getMessage()
            new = i18n.en(msg)
            if new != msg:
                record.msg, record.args = new, None
        except Exception:  # noqa: BLE001 — logging must never fail because of the translation
            pass
        return True


def setup() -> logging.Logger:
    global _configured
    log = logging.getLogger("wms")
    if _configured:
        return log
    log.setLevel(logging.INFO)
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        h = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=10, encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%Y-%m-%d %H:%M:%S"))
        h.addFilter(_English())
        log.addHandler(h)
    except OSError:          # if the log cannot be written the app still runs
        log.addHandler(logging.NullHandler())
    _configured = True
    return log


def get(name: str = "") -> logging.Logger:
    return logging.getLogger(f"wms.{name}" if name else "wms")
