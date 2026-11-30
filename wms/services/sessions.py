# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Signed-in sessions (desktop window or web browser), kept in the database so every computer sharing it and the web
server see them. A user other than an administrator is signed in on ONE platform / device at a time: signing in
elsewhere is refused while the other session is alive, or — when the user chooses so — ends it ("take over"); the
other side notices on its next heartbeat and signs out. Administrators are never limited.

Alive = seen recently: the desktop sends a heartbeat every minute, an open web page polls every few seconds. A session
that stops (window killed, browser closed) frees itself after a few minutes."""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import DomainError
from ..models import UserSession

ALIVE = {"desktop": timedelta(minutes=3), "web": timedelta(minutes=5)}
HEARTBEAT_S = 60
PLATFORM_TEXT = {"desktop": "Masaüstü", "web": "Web"}


class SessionBusy(DomainError):
    def __init__(self, text: str, other: dict):
        super().__init__(text)
        self.other = other


def _alive(r: UserSession, now: datetime) -> bool:
    return r.ended_at is None and r.last_seen >= now - ALIVE.get(r.platform, ALIVE["web"])


def describe(r: UserSession) -> dict:
    return {"id": r.id, "platform": r.platform, "platform_text": PLATFORM_TEXT.get(r.platform, r.platform),
            "device": r.device, "ip": r.ip, "since": r.started_at, "seen": r.last_seen}


def busy_text(other: dict) -> str:
    where = " · ".join(x for x in (other["platform_text"], other["device"]) if x)
    return (f"Bu kullanıcı şu anda başka bir yerde açık: {where} (son etkinlik {other['seen']:%H:%M}). "
            "Kullanıcı aynı anda yalnız bir yerden girebilir.")


def start(s: Session, user: dict, platform: str, device: str = "", ip: str = "", takeover: bool = False) -> int:
    """Registers a new session; SessionBusy if the (non-administrator) user is alive elsewhere and takeover is off.
    Returns the session id (heartbeat / end)."""
    now = datetime.now()
    rows = list(s.scalars(select(UserSession).where(UserSession.username == user["username"],
                                                    UserSession.ended_at.is_(None))))
    alive = [r for r in rows if _alive(r, now)]
    for r in rows:
        if r not in alive:
            r.ended_at, r.end_reason = now, "süresi doldu"
        elif r.platform == platform and r.device == (device or "")[:120]:
            r.ended_at, r.end_reason = now, "aynı cihazdan yeniden giriş"     # crash / re-login: no question
            alive.remove(r)
    if alive and user.get("role") != "ADMIN":
        if not takeover:
            other = describe(alive[0])
            raise SessionBusy(busy_text(other), other)
        for r in alive:
            r.ended_at, r.end_reason = now, f"{PLATFORM_TEXT.get(platform, platform)} girişiyle kapatıldı"
        from . import auth
        auth.audit(s, user["username"], "SESSION_TAKEOVER",
                   f"{', '.join(PLATFORM_TEXT.get(r.platform, r.platform) + ' · ' + r.device for r in alive)} → "
                   f"{PLATFORM_TEXT.get(platform, platform)} · {device}")
    r = UserSession(username=user["username"], platform=platform, device=(device or "")[:120], ip=(ip or "")[:60],
                    started_at=now, last_seen=now)
    s.add(r)
    s.flush()
    return r.id


def touch(s: Session, sid: int | None) -> bool:
    """Heartbeat: False when the session was ended elsewhere (taken over) — the caller signs out."""
    if not sid:
        return True
    r = s.get(UserSession, sid)
    if r is None or r.ended_at is not None:
        return False
    r.last_seen = datetime.now()
    return True


def end(s: Session, sid: int | None, reason: str = "çıkış"):
    r = s.get(UserSession, sid) if sid else None
    if r is not None and r.ended_at is None:
        r.ended_at, r.end_reason = datetime.now(), reason[:80]


def ended_reason(s: Session, sid: int | None) -> str:
    r = s.get(UserSession, sid) if sid else None
    return r.end_reason if r is not None else ""


def open_sessions(s: Session) -> list[dict]:
    """Alive sessions of every user (newest activity first)."""
    now = datetime.now()
    rows = s.scalars(select(UserSession).where(UserSession.ended_at.is_(None)).order_by(UserSession.last_seen.desc()))
    return [dict(describe(r), username=r.username) for r in rows if _alive(r, now)]
