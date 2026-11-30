# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Authorisation in the service layer.

Restricting buttons / pages in the UI is not enough on its own (a new screen, a forgotten check, a future script).
So every writing service function also checks its own permission:

    @authz.needs("operate", StockError)
    def receive(s, ...): ...

Who is acting: the UI opens its database session with ctx.scope(); for the duration of that session the signed-in
user's role is held in this module (acting). Without a role the operation is a SYSTEM job (background task, setup
wizard, Excel import, schema migration, tests) and is allowed — these are not triggered by user input.

The permission table lives in one place: config.PERMISSIONS. A rejected operation writes nothing to the database (the
check is the first line) and raises the service's own error type (StockError, CountError…); the UI already shows it."""
import contextvars
import functools
from contextlib import contextmanager

from .config import PERMISSION_LABELS, ROLES, can

_ACTOR: contextvars.ContextVar[tuple[str, str] | None] = contextvars.ContextVar("wms_actor", default=None)
REGISTRY: dict[str, str] = {}               # "module.function" → permission (used by the test matrix)


@contextmanager
def acting(role: str | None, username: str = ""):
    """Service calls inside this block are made with `role`'s permissions (None: system job)."""
    token = _ACTOR.set((role, username) if role else None)
    try:
        yield
    finally:
        _ACTOR.reset(token)


def actor() -> tuple[str, str] | None:
    """(role, username), or None for a system job."""
    return _ACTOR.get()


def allowed(perm: str) -> bool:
    a = _ACTOR.get()
    return a is None or can(a[0], perm)


def require(perm: str, exc: type[Exception]):
    """Raises `exc` (the service's error type) if the permission is missing."""
    a = _ACTOR.get()
    if a is not None and not can(a[0], perm):
        role, user = a
        raise exc(f"Yetkiniz yok: {PERMISSION_LABELS.get(perm, perm)} ({user or '-'} · {ROLES.get(role, role)})")


def needs(perm: str, exc: type[Exception]):
    """Permission decorator for a service function: the check runs before the body, without touching the database."""
    def deco(fn):
        REGISTRY[f"{fn.__module__.rsplit('.', 1)[-1]}.{fn.__name__}"] = perm

        @functools.wraps(fn)
        def wrapper(*a, **k):
            require(perm, exc)
            return fn(*a, **k)
        wrapper.__wms_perm__ = perm
        return wrapper
    return deco
