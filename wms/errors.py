# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Common error classes.

DomainError: business-rule violation (not enough stock, no permission, invalid code…). The message can be shown to
the user as is; it does not count as an "unexpected error". All rule errors in the service layer derive from it.

DataGuardError: an operation blocked by the database guard triggers — indicates a bug in the application code or an
attempt to modify the database from outside. Messages start with "WMS:"."""


class DomainError(Exception):
    """Business-rule error that can be shown to the user."""


class DataGuardError(DomainError):
    """A database-level guard (movement ledger / negative stock) stopped the operation."""


class SchemaVersionError(DomainError):
    """The database has a newer schema than this application version."""


GUARD_PREFIX = "WMS:"


def guard_message(exc: BaseException) -> str | None:
    """Extracts the trigger message (WMS: …) from the exception chain; None if there is none."""
    seen = set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        text = str(getattr(exc, "orig", None) or exc)
        if GUARD_PREFIX in text:
            return text[text.index(GUARD_PREFIX) + len(GUARD_PREFIX):].strip().split("\n")[0]
        exc = exc.__cause__ or exc.__context__
    return None
