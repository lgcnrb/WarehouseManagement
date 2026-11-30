# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Web UI access log: written by the web server (in batches, off the request path), read by the Web server page.
Sign-ins (also failed / refused), operations, counts, errors; who, from which IP and device, result, duration."""
import re
from datetime import datetime, timedelta

from sqlalchemy import case, delete, func, or_, select
from sqlalchemy.orm import Session

from ..models import WebAccessLog

RETENTION_DAYS = 90

# action → label shown on the screen (the stored code never changes)
ACTION_LABELS = {
    "PAGE": "Sayfa açıldı", "LOGIN": "Giriş", "LOGIN_FAILED": "Hatalı giriş", "LOGIN_DENIED": "Giriş reddedildi (izin yok)",
    "LOGOUT": "Çıkış", "SESSION_ENDED": "Oturum yönetici tarafından kapatıldı", "ME": "Oturum kontrolü",
    "SEARCH": "Ürün arama", "PRODUCT": "Ürün bilgisi", "PHOTO": "Fotoğraf", "SCAN": "Etiket okutma",
    "SOURCES": "Kaynak listesi", "TARGETS": "Hedef listesi", "OPTIONS": "Makine listesi",
    "OP_TRANSFER": "Taşı / transfer", "OP_AREA_OUT": "Alana ver", "OP_ISSUE": "Tüket", "OP_AREA_CLOSE": "Alandan iade",
    "UNDO": "Geri al", "COUNTS": "Sayım listesi", "COUNT": "Sayım satırları", "COUNT_SUBMIT": "Sayım gönderildi",
    "I18N": "Dil dosyası", "DASHBOARD": "Gösterge paneli", "STOCK": "Stok durumu", "MOVEMENTS": "Hareketler",
    "CATALOG": "Ürünler", "REPORTS": "Raporlar", "REPORT": "Rapor", "REPORT_XLSX": "Rapor Excel indirildi",
    "VIEW": "Sayfa verisi", "WRITE": "Kayıt", "EXPORT": "Excel indirildi", "LABELS_PDF": "Etiket PDF'i", "DENIED": "İstek reddedildi", "NOT_FOUND": "Bulunamadı", "ERROR": "Hata",
}
# "interesting" actions: writes, sign-in events and errors (the 'Önemli' filter on the screen)
IMPORTANT = {"LOGIN", "LOGIN_FAILED", "LOGIN_DENIED", "LOGOUT", "SESSION_ENDED", "WRITE", "OP_TRANSFER", "OP_AREA_OUT",
             "OP_ISSUE", "OP_AREA_CLOSE", "UNDO", "COUNT_SUBMIT", "DENIED", "ERROR"}


def device_name(agent: str) -> str:
    """'Android · Chrome', 'iPhone · Safari', 'Windows · Edge'… from the User-Agent header (shown, not trusted)."""
    a = agent or ""
    os_ = ("iPhone" if "iPhone" in a else "iPad" if "iPad" in a else "Android" if "Android" in a else
           "Windows" if "Windows" in a else "Mac" if "Mac OS" in a else "Linux" if "Linux" in a else "")
    br = ("Edge" if "Edg/" in a or "EdgA/" in a else "Samsung" if "SamsungBrowser" in a else
          "Firefox" if "Firefox/" in a or "FxiOS" in a else "Chrome" if "Chrome/" in a or "CriOS" in a else
          "Safari" if "Safari/" in a else "")
    if not os_ and not br:
        m = re.match(r"[\w.-]+", a)
        return (m.group(0) if m else "")[:60]
    return " · ".join(x for x in (os_, br) if x)


def write(s: Session, rows: list[dict]) -> int:
    for r in rows:
        s.add(WebAccessLog(ts=r.get("ts") or datetime.now(), username=(r.get("username") or "")[:40],
                           ip=(r.get("ip") or "")[:45], device=(r.get("device") or "")[:60],
                           method=(r.get("method") or "")[:8], path=(r.get("path") or "")[:80],
                           action=(r.get("action") or "")[:40], status=int(r.get("status") or 0),
                           ms=int(r.get("ms") or 0), detail=(r.get("detail") or "")[:200]))
    return len(rows)


def prune(s: Session, days: int = RETENTION_DAYS) -> int:
    res = s.execute(delete(WebAccessLog).where(WebAccessLog.ts < datetime.now() - timedelta(days=days)))
    return res.rowcount or 0


def query(s: Session, since: datetime | None = None, until: datetime | None = None, user: str = "",
          kind: str = "all", text: str = "", limit: int = 2000) -> list[dict]:
    """kind: all | important (sign-ins, writes, errors) | errors (status ≥ 400) | logins."""
    q = select(WebAccessLog).order_by(WebAccessLog.id.desc())
    if since:
        q = q.where(WebAccessLog.ts >= since)
    if until:
        q = q.where(WebAccessLog.ts < until)
    if user:
        q = q.where(WebAccessLog.username == user)
    if kind == "important":
        q = q.where(WebAccessLog.action.in_(IMPORTANT))
    elif kind == "errors":
        q = q.where(WebAccessLog.status >= 400)
    elif kind == "logins":
        q = q.where(WebAccessLog.action.in_(("LOGIN", "LOGIN_FAILED", "LOGIN_DENIED", "LOGOUT", "SESSION_ENDED")))
    t = text.strip()
    if t:
        like = f"%{t}%"
        q = q.where(or_(WebAccessLog.ip.like(like), WebAccessLog.detail.like(like), WebAccessLog.path.like(like),
                        WebAccessLog.username.like(like), WebAccessLog.device.like(like)))
    return [{"id": r.id, "ts": r.ts, "username": r.username, "ip": r.ip, "device": r.device, "method": r.method,
             "path": r.path, "action": r.action, "action_label": ACTION_LABELS.get(r.action, r.action),
             "status": r.status, "ms": r.ms, "detail": r.detail} for r in s.scalars(q.limit(limit))]


def summary(s: Session, since: datetime) -> dict:
    """Counts for the status cards: requests, operations, failed sign-ins, errors, distinct users / IPs."""
    base = select(func.count(WebAccessLog.id)).where(WebAccessLog.ts >= since)
    ops = ("OP_TRANSFER", "OP_AREA_OUT", "OP_ISSUE", "OP_AREA_CLOSE", "UNDO", "COUNT_SUBMIT")
    return {
        "requests": s.scalar(base) or 0,
        "operations": s.scalar(base.where(WebAccessLog.action.in_(ops), WebAccessLog.status < 400)) or 0,
        "failed_logins": s.scalar(base.where(WebAccessLog.action.in_(("LOGIN_FAILED", "LOGIN_DENIED")))) or 0,
        "errors": s.scalar(base.where(WebAccessLog.status >= 500)) or 0,
        "users": s.scalar(select(func.count(func.distinct(WebAccessLog.username)))
                          .where(WebAccessLog.ts >= since, WebAccessLog.username != "")) or 0,
        "ips": s.scalar(select(func.count(func.distinct(WebAccessLog.ip))).where(WebAccessLog.ts >= since)) or 0,
    }


def users(s: Session) -> list[str]:
    return [u for u in s.scalars(select(WebAccessLog.username).where(WebAccessLog.username != "")
                                 .distinct().order_by(WebAccessLog.username))]


def endpoint_stats(s: Session, days: int) -> dict:
    """Aggregate the full period in SQL, independent of the access-log viewer's row limit."""
    now = datetime.now()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start = midnight - timedelta(days=days - 1)
    log = WebAccessLog
    period = (log.ts >= start, log.ts <= now, log.path.startswith("/api/"))
    client = func.sum(case((log.status.between(400, 499), 1), else_=0))
    server = func.sum(case((log.status >= 500, 1), else_=0))
    unfinished = func.sum(case((log.status == 0, 1), else_=0))
    count = func.count(log.id)
    query = select(log.method, log.path, count, client, server, unfinished,
                   func.sum(log.ms), func.max(log.ms), func.max(log.ts)).where(*period)
    endpoints = []
    elapsed = requests = failures = 0
    for method, path, n, c, e, u, ms, peak, last in s.execute(query.group_by(log.method, log.path)):
        endpoints.append(dict(method=method, path=path, requests=n, client=c, server=e,
                              unfinished=u, avg=round(ms / n), peak=peak, last=last))
        elapsed += ms
        requests += n
        failures += c + e + u
    unit = "%Y-%m-%d %H" if days == 1 else "%Y-%m-%d"
    bucket = func.strftime(unit, log.ts)
    groups = {key: (n, c + e + u) for key, n, c, e, u in s.execute(
        select(bucket, count, client, server, unfinished).where(*period).group_by(bucket))}
    step = timedelta(hours=1) if days == 1 else timedelta(days=1)
    timeline = []
    cursor = start
    while cursor <= now:
        n, errors = groups.get(cursor.strftime(unit), (0, 0))
        timeline.append(dict(label=cursor.strftime("%H:%M" if days == 1 else "%d.%m"), total=n, errors=errors))
        cursor += step
    return dict(endpoints=endpoints, timeline=timeline, requests=requests, errors=failures,
                avg=round(elapsed / requests) if requests else None,
                time=now.strftime("%Y-%m-%d %H:%M"), zone="UTC" + now.astimezone().isoformat()[-6:])
