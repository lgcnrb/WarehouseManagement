# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""User authentication, user management and the audit log."""
import json
import secrets
from datetime import datetime, timedelta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import log as applog
from ..config import LEGACY_ROLES, LOAD_ACTION, LOAD_INFO_ACTION, LOCK_MINUTES, MAX_FAILED_LOGINS, MIN_PASSWORD, ROLES
from ..errors import DomainError
from ..models import AuditLog, User
from ..security import hash_password, verify_password
from .. import authz


class AuthError(DomainError):
    pass


_DUMMY_HASH = hash_password("zamanlama-esitleme-0")
_log = applog.get("oturum")


def audit(s: Session, username: str, action: str, detail: str = ""):
    s.add(AuditLog(username=username, action=action, detail=detail[:300]))
    _log.info("AUDIT %s | %s | %s", action, username, detail)


def user_count(s: Session) -> int:
    return s.scalar(select(func.count()).select_from(User)) or 0


def _check_password_policy(password: str):
    if len(password) < MIN_PASSWORD:
        raise AuthError(f"Parola en az {MIN_PASSWORD} karakter olmalı")
    if password.isdigit() or password.isalpha():
        raise AuthError("Parola hem harf hem rakam içermeli")


def user_dict(u: User) -> dict:
    locked = bool(u.locked_until and u.locked_until > datetime.now())
    role = LEGACY_ROLES.get(u.role, u.role)            # old MANAGER → ENGINEER (database before the migration)
    return {"id": u.id, "username": u.username, "full_name": u.full_name or u.username, "role": role,
            "role_label": ROLES.get(role, role), "active": u.active, "must_change": u.must_change,
            "locked": locked, "locked_until": u.locked_until if locked else None, "failed_count": u.failed_count,
            "last_login": u.last_login, "created_at": u.created_at, "status": user_status(u, locked),
            "web_access": bool(u.web_access), "pages": json.loads(u.pages_json) if u.pages_json else None}


@authz.needs("users", AuthError)
def set_user_pages(s: Session, user_id: int, pages: list[str] | None, actor: str = ""):
    """The pages a user sees (None = the role's default). Only pages the role may open are kept."""
    from ..navigation import ALWAYS, permitted
    u = s.get(User, user_id)
    if u is None:
        raise AuthError("Kullanıcı bulunamadı")
    if pages is not None:
        allowed = permitted(LEGACY_ROLES.get(u.role, u.role))
        pages = [k for k in allowed if k in set(pages) | set(ALWAYS)]
    new = json.dumps(pages) if pages is not None else None
    if new != u.pages_json:
        u.pages_json = new
        audit(s, actor, "USER_UPDATE", f"{u.username}: açık sayfalar "
              + (", ".join(pages) if pages is not None else "rol varsayılanı"))


def user_status(u: User, locked: bool | None = None) -> str:
    """Status at a glance: Inactive > Locked > Password pending > Active."""
    if not u.active:
        return "Pasif"
    if locked if locked is not None else (u.locked_until and u.locked_until > datetime.now()):
        return "Kilitli"
    if u.must_change:
        return "Parola bekliyor"
    return "Aktif"


def generate_password(length: int = 10) -> str:
    """Temporary password that follows the rules and is easy to read (no confusable 0/O, 1/l/I)."""
    alpha, digits = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ", "23456789"
    while True:
        pw = "".join(secrets.choice(alpha + digits) for _ in range(max(length, MIN_PASSWORD)))
        if any(c in digits for c in pw) and any(c in alpha for c in pw):
            return pw


@authz.needs("users", AuthError)
def create_user(s: Session, username: str, full_name: str, role: str, password: str,
                actor: str = "", must_change: bool = False, web_access: bool = False) -> User:
    username = username.strip().lower()
    if len(username) < 3 or not username.replace("_", "").replace(".", "").isalnum():
        raise AuthError("Kullanıcı adı en az 3 karakter olmalı (harf, rakam, . veya _)")
    if role not in ROLES:
        raise AuthError("Geçersiz rol")
    _check_password_policy(password)
    if s.scalar(select(User).where(User.username == username)):
        raise AuthError("Bu kullanıcı adı zaten kayıtlı")
    u = User(username=username, full_name=full_name.strip(), role=role,
             password_hash=hash_password(password), must_change=must_change, web_access=web_access)
    s.add(u)
    s.flush()
    audit(s, actor or username, "USER_CREATE", f"{username} ({role})")
    return u


def _check_password(s: Session, u: User, password: str, wrong: AuthError):
    """Raises `wrong`; failed attempts are counted and lock the account for a while (sign-in and confirmation alike)."""
    now = datetime.now()
    if u.locked_until and u.locked_until > now:
        mins = int((u.locked_until - now).total_seconds() // 60) + 1
        raise AuthError(f"Çok fazla hatalı deneme. Hesap {mins} dk sonra tekrar denenebilir")
    if not verify_password(password, u.password_hash):
        u.failed_count += 1
        if u.failed_count >= MAX_FAILED_LOGINS:
            u.locked_until = now + timedelta(minutes=LOCK_MINUTES)
            u.failed_count = 0
            audit(s, u.username, "LOGIN_LOCKED", "hatalı parola sınırı aşıldı")
        s.commit()   # the counter must persist even though an error is raised
        _log.warning("WRONG PASSWORD | %s (attempt %s)", u.username, u.failed_count or MAX_FAILED_LOGINS)
        raise wrong


def confirm_admin(s: Session, username: str, password: str) -> dict:
    """Before a step that cannot be taken back (first load, reset, restore): the signed-in administrator enters the
    password again. The role is read from the database, not from the window."""
    u = s.scalar(select(User).where(User.username == (username or "").strip().lower()))
    if u is None or not u.active or u.role != "ADMIN":
        verify_password(password, _DUMMY_HASH)
        raise AuthError("Bu işlemi yalnız yönetici yapabilir")
    _check_password(s, u, password, AuthError("Parola hatalı"))
    u.failed_count, u.locked_until = 0, None
    s.commit()
    return user_dict(u)


def authenticate(s: Session, username: str, password: str) -> dict:
    """Returns the user dict on success. Failed attempts are counted, the account is locked temporarily."""
    u = s.scalar(select(User).where(User.username == username.strip().lower()))
    generic = AuthError("Kullanıcı adı veya parola hatalı")
    if not u:
        verify_password(password, _DUMMY_HASH)   # same timing for a non-existent user: the name must not leak through timing
        _log.warning("LOGIN FAILED | unknown username: %s", username.strip().lower()[:40])
        raise generic
    now = datetime.now()
    _check_password(s, u, password, generic)
    if not u.active:   # only told when the password is correct; so the account state cannot be learned without the password
        raise AuthError("Bu hesap devre dışı. Yöneticinizle görüşün")
    u.failed_count, u.locked_until, u.last_login = 0, None, now
    audit(s, u.username, "LOGIN", "")
    s.commit()
    return user_dict(u)


def change_password(s: Session, user_id: int, old: str | None, new: str, actor: str = ""):
    u = s.get(User, user_id)
    if old is not None and not verify_password(old, u.password_hash):
        raise AuthError("Mevcut parola hatalı")
    _check_password_policy(new)
    if verify_password(new, u.password_hash):
        raise AuthError("Yeni parola eskisiyle aynı olamaz")
    u.password_hash, u.must_change = hash_password(new), False
    audit(s, actor or u.username, "PASSWORD_CHANGE", u.username)


@authz.needs("users", AuthError)
def reset_password(s: Session, user_id: int, new: str, actor: str):
    u = _get(s, user_id)
    _check_password_policy(new)
    u.password_hash, u.must_change, u.failed_count, u.locked_until = hash_password(new), True, 0, None
    audit(s, actor, "PASSWORD_RESET", u.username)


def admin_reset_by_username(s: Session, target_username: str, admin_username: str, admin_password: str,
                            new_password: str) -> str:
    """Forgot-password recovery: verifies administrator credentials first (no user enumeration before auth),
    then resets the target user's password with must_change=True and unlocks any lockout."""
    admin = confirm_admin(s, admin_username, admin_password)
    uname = (target_username or "").strip().lower()
    if not uname:
        raise AuthError("Sıfırlanacak kullanıcı adını girin")
    target = s.scalar(select(User).where(User.username == uname))
    if target is None:
        raise AuthError("Sıfırlanacak kullanıcı bulunamadı")
    with authz.acting("ADMIN", admin["username"]):
        reset_password(s, target.id, new_password, actor=admin["username"])
    return target.username


def _get(s: Session, user_id: int) -> User:
    u = s.get(User, user_id)
    if u is None:
        raise AuthError("Kullanıcı bulunamadı")
    return u


def _guard_last_admin(s: Session, u: User):
    if u.role == "ADMIN" and u.active:
        n = s.scalar(select(func.count()).select_from(User).where(User.role == "ADMIN", User.active.is_(True)))
        if n <= 1:
            raise AuthError("Son aktif yönetici devre dışı bırakılamaz, silinemez veya rolü değiştirilemez")


@authz.needs("users", AuthError)
def update_user(s: Session, user_id: int, full_name: str, role: str, active: bool, actor: str,
                must_change: bool | None = None, web_access: bool | None = None):
    """Name, role, status. Nobody can deactivate their own account / remove their own admin role (no lock-out)."""
    u = _get(s, user_id)
    if role not in ROLES:
        raise AuthError("Geçersiz rol")
    if u.username == actor and (not active or (u.role == "ADMIN" and role != "ADMIN")):
        raise AuthError("Kendi hesabınızı pasife alamaz veya yönetici rolünüzü kaldıramazsınız")
    if u.role == "ADMIN" and (role != "ADMIN" or not active):
        _guard_last_admin(s, u)
    changes = []
    if u.role != role:
        changes.append(f"rol {ROLES.get(u.role, u.role)} → {ROLES[role]}")
    if u.active != active:
        changes.append("aktifleştirildi" if active else "pasife alındı")
    if (u.full_name or "") != full_name.strip():
        changes.append("ad değişti")
    u.full_name, u.role, u.active = full_name.strip(), role, active
    if must_change is not None and u.must_change != must_change:
        u.must_change = must_change
        changes.append("ilk girişte parola değiştirmeli" if must_change else "parola zorunluluğu kaldırıldı")
    if web_access is not None and bool(u.web_access) != web_access:
        u.web_access = web_access
        changes.append("web erişimi verildi" if web_access else "web erişimi kaldırıldı")
    audit(s, actor, "USER_UPDATE", f"{u.username}: {', '.join(changes) or 'değişiklik yok'}")


@authz.needs("users", AuthError)
def set_active(s: Session, user_id: int, active: bool, actor: str):
    u = _get(s, user_id)
    update_user(s, user_id, u.full_name or "", u.role, active, actor)


@authz.needs("users", AuthError)
def unlock_user(s: Session, user_id: int, actor: str):
    u = _get(s, user_id)
    u.locked_until, u.failed_count = None, 0
    audit(s, actor, "USER_UNLOCK", u.username)


@authz.needs("users", AuthError)
def delete_user(s: Session, user_id: int, actor: str):
    """Only an account that has never done an operation is deleted (so a username from the history is not reused and
    records do not get mixed up). An account with operations is deactivated."""
    from ..models import Movement
    u = _get(s, user_id)
    if u.username == actor:
        raise AuthError("Kendi hesabınızı silemezsiniz")
    _guard_last_admin(s, u)
    if s.scalar(select(Movement.id).where(Movement.user == u.username).limit(1)):
        raise AuthError(f"{u.username} stok işlemi yapmış; geçmiş korunsun diye silinemez. Pasife alabilirsiniz")
    name = u.username
    s.delete(u)
    audit(s, actor, "USER_DELETE", name)


def list_users(s: Session) -> list[dict]:
    """Users + number of stock operations in the last 30 days."""
    from ..models import Movement
    since = datetime.now() - timedelta(days=30)
    counts = dict(s.execute(select(Movement.user, func.count()).where(Movement.ts >= since)
                            .group_by(Movement.user)).all())
    out = []
    for u in s.scalars(select(User).order_by(User.username)):
        d = user_dict(u)
        d["moves_30d"] = counts.get(u.username, 0)
        out.append(d)
    return out


def user_activity(s: Session, username: str, limit: int = 40) -> list[dict]:
    """The user's recent stock operations and account events, merged by time."""
    from ..units import fmt
    from . import reports
    moves = [{"ts": r["ts"], "kind": "Stok", "text": f"{r['type_label']} · {r['sku']} · "
              f"{fmt(r['qty'])} {r['unit']} · {r['from']} → {r['to']}"} for r in reports.movement_rows(s, limit, user=username)]
    logs = [{"ts": r.ts, "kind": "Hesap", "text": f"{AUDIT_LABELS.get(r.action, r.action)} {r.detail}".strip()}
            for r in s.scalars(select(AuditLog).where(AuditLog.username == username)
                               .order_by(AuditLog.id.desc()).limit(limit))]
    return sorted(moves + logs, key=lambda x: x["ts"], reverse=True)[:limit]


AUDIT_LABELS = {
    "LOGIN": "Giriş yaptı", "LOGOUT": "Oturum kapandı", "LOGIN_LOCKED": "Hesap kilitlendi", "USER_CREATE": "Kullanıcı oluşturdu",
    "USER_UPDATE": "Kullanıcı güncelledi", "USER_DELETE": "Kullanıcı sildi", "USER_UNLOCK": "Kilit açtı",
    "PASSWORD_CHANGE": "Parola değişti", "PASSWORD_RESET": "Parola sıfırladı", "PRODUCT_SAVE": "Ürün kaydetti", "PRODUCT_ENRICH": "Ürün iyileştirdi", "LOCATION_SAVE": "Adres değiştirdi",
    "PRODUCT_ACTIVE": "Ürün durumu", "MACHINE_SAVE": "Makine değiştirdi", "PICKLIST": "Liste değiştirdi", "SETTING": "Ayar değiştirdi", "IMPORT": "Excel aktardı",
    "DEMO_SEED": "Demo verisi yüklendi", "UPDATE_START": "Güncelleme başlattı",
    LOAD_ACTION: "İlk yükleme yaptı", LOAD_INFO_ACTION: "Stoksuz yükleme yaptı", "RESET": "Sıfırlama yaptı",
    "UPDATE_REJECTED": "Güncelleme reddedildi (imza)",
    "WEB_LOGIN": "Web girişi", "WEB_LOGIN_DENIED": "Web girişi reddedildi", "WEB_SERVER": "Web sunucusu",
    "WEB_SESSION_END": "Web oturumu kapatıldı",
}


def list_audit(s: Session, limit: int = 500, username: str = "", text: str = "") -> list[dict]:
    q = select(AuditLog).order_by(AuditLog.id.desc())
    if username:
        q = q.where(AuditLog.username == username)
    t = text.strip().lower()
    out = []
    for r in s.scalars(q if t else q.limit(limit)):
        row = {"ts": r.ts, "username": r.username, "action": r.action,
               "action_label": AUDIT_LABELS.get(r.action, r.action), "detail": r.detail}
        if t and t not in f"{r.username} {row['action_label']} {r.detail}".lower():
            continue
        out.append(row)
        if len(out) >= limit:
            break
    return out
