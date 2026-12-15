# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Reset, when something went wrong with the first load. Two kinds:
- UNDO: the database goes back to the full backup taken just before the first load.
- EVERYTHING: an empty database; the active administrators and the basic settings stay.
After both, the first load is possible again.

The sealed ledger is never edited. A new database is prepared beside the live one and verified, the live one is saved
(snapshot: two verified copies with the photos), and only then the new one replaces it in one SQLite step. If the
result is not sound, the saved database is put back. The reset is written to the new database's audit log.
`restore` is the normal "restore a backup", with the administrator's password."""
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from .. import authz, money, seal
from .. import log as applog
from ..db import (DATA_REV, get_setting, health_check, init_db, inspect_backup, make_engine, replace_content,
                  restore_database, session_scope, set_setting)
from ..errors import DomainError
from ..models import Location, Machine, Movement, Product, StockBalance, User, UserMessage, UserSession
from . import auth, full_load, label_templates, mailer, maintenance, sessions, snapshot, stock

UNDO, EVERYTHING = "undo", "everything"
WORD = "SIFIRLA"
ACTION = "RESET"
# settings that have nothing to do with the stock data; everything else starts with its default
KEEP = ("company_name", "company_name_setup", money.SETTING, "session_idle_min", "warning_factor", "expiry_warn_days",
        "backup_mirror_dir", "update_dir", "report_weekly", "report_weekday", label_templates._KEY,
        label_templates._CURRENT, label_templates._BUILTIN_CONTENT, *mailer.KEYS)
_log = applog.get("reset")


class ResetError(DomainError):
    pass


@authz.needs("settings", ResetError)
def summary(s: Session) -> dict:
    """What would be removed; load: the first load that can be taken back (None if there was none)."""
    count = lambda m, *where: s.scalar(select(func.count()).select_from(m).where(*where))
    admins = (User.role == "ADMIN", User.active.is_(True))
    return {"products": count(Product), "shelves": count(Location, Location.kind == "NORMAL"), "lots": count(StockBalance),
            "movements": count(Movement), "machines": count(Machine), "photos": len(snapshot._photos()),
            "users": count(User), "admins": count(User, *admins), "load": full_load.record(s),
            "after_load": count(Movement, Movement.ref != full_load.LOAD_REF)}


def _refuse_if_others(s: Session, own_session: int | None):
    others = [x for x in sessions.open_sessions(s) if x["id"] != own_session]
    if others:
        who = ", ".join(sorted({f"{x['username']} ({x['platform_text']})" for x in others}))
        raise ResetError(f"Başka açık oturum var: {who}. Önce hepsi çıkış yapsın")


def _problems(engine) -> list[str]:
    out = health_check(engine)
    with session_scope(engine) as s:
        if stock.verify_balances(s):
            out.append("defter ile bakiye farklı")
        for chain in (seal.MOVEMENT, seal.AUDIT):
            if not seal.verify(s, chain)["ok"]:
                out.append(f"mühür doğrulanamadı: {chain.table}")
    return out


def _accounts(s: Session, only_admins: bool) -> list[dict]:
    q = select(User).order_by(User.id)
    if only_admins:
        q = q.where(User.role == "ADMIN", User.active.is_(True))
    cols = [c.name for c in User.__table__.c if c.name != "id"]
    return [{c: getattr(u, c) for c in cols} for u in s.scalars(q)]


def _prepare(path: Path, accounts: list[dict], settings: dict | None, revision: int, user: str, detail: str):
    """Finishes the new database: today's accounts (passwords changed since the backup stay valid, a user closed since
    then stays closed), no open session, the audit record; and verifies it. settings None: the backup's own stay."""
    new = make_engine(f"sqlite:///{path.as_posix()}")
    try:
        init_db(new)
        with session_scope(new) as s:
            # A restored inbox belongs to the original account, even when user IDs are reassigned.
            identities = {u.id: (u.username, u.created_at) for u in s.scalars(select(User))}
            preserved = [(identities.get(m.sender_id), identities.get(m.recipient_id),
                          {c.name: getattr(m, c.name) for c in UserMessage.__table__.c
                           if c.name not in ("sender_id", "recipient_id")}, m.reply_to)
                         for m in s.scalars(select(UserMessage))]
            s.execute(delete(User))
            s.flush()
            restored = [User(**a) for a in accounts]
            s.add_all(restored)
            s.flush()
            ids = {(u.username, u.created_at): u.id for u in restored}
            messages = {data["id"]: (UserMessage(sender_id=ids.get(sender), recipient_id=ids[recipient], **data), parent)
                        for sender, recipient, data, parent in preserved if recipient in ids}
            s.add_all(msg for msg, _ in messages.values())
            s.flush()
            for msg, parent in messages.values():
                if parent in messages:
                    msg.reply_to = parent
            s.execute(update(UserSession).where(UserSession.ended_at.is_(None))
                      .values(ended_at=datetime.now(), end_reason="sıfırlama"))
            for k, v in (settings or {}).items():
                set_setting(s, k, v)
            s.flush()
            auth.audit(s, user, ACTION, detail)
            s.flush()
            set_setting(s, DATA_REV, str(revision))          # higher than before: every open screen notices
        problems = _problems(new)
        with session_scope(new) as s:
            if not full_load.status(s)["open"]:
                problems.append("ilk yükleme açılmadı")
    finally:
        new.dispose()
    if problems:
        raise ResetError("Yeni veritabanı doğrulanamadı, hiçbir şey değişmedi: " + " · ".join(problems))


def _photo_names(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as z:
        return {n.removeprefix(snapshot.PHOTOS_IN_ZIP) for n in z.namelist() if n.startswith(snapshot.PHOTOS_IN_ZIP)}


def run(engine, username: str, password: str, word: str, mode: str, own_session: int | None = None,
        progress=None) -> dict:
    """Returns {backup, photos_left}. The caller stops the web server first and closes the application afterwards."""
    step = progress or (lambda text: None)
    with session_scope(engine) as s:
        user = auth.confirm_admin(s, username, password)
    if word != WORD:
        raise ResetError(f"Onay için {WORD} yazın")
    if mode not in (UNDO, EVERYTHING):
        raise ResetError("Geçersiz istek")
    with authz.acting(user["role"], user["username"]):
        authz.require("settings", ResetError)
        with session_scope(engine) as s:
            _refuse_if_others(s, own_session)
            revision = get_setting(s, DATA_REV, "0")
            load = full_load.record(s)
            accounts = _accounts(s, mode == EVERYTHING)
            settings = {k: v for k in KEEP if (v := get_setting(s, k, ""))} if mode == EVERYTHING else None
        before = None
        if mode == UNDO:
            if load is None:
                raise ResetError("Geri alınacak ilk yükleme yok")
            before = snapshot.find(load["name"], load["sha"])
        step("Yedek alınıyor…")
        backup = snapshot.create(engine, "sifirlama_oncesi")
        step("Yeni veritabanı hazırlanıyor…")
        with tempfile.TemporaryDirectory(prefix="wms_reset_", ignore_cleanup_errors=True) as tmp:
            new, old = Path(tmp) / "new.db", Path(tmp) / "old.db"
            if before is not None:
                snapshot.extract_db(before, new)
            what = "ilk yükleme geri alındı" if mode == UNDO else "her şey sıfırlandı"
            _prepare(new, accounts, settings, int(revision or 0) + 1, user["username"],
                     f"{what} · yedek={backup['name']} sha={backup['sha']}")
            snapshot.extract_db(backup["path"], old)
            if before is not None:
                snapshot.restore_photos(before)
            with session_scope(engine) as s:
                _refuse_if_others(s, own_session)
                if get_setting(s, DATA_REV, "0") != revision:
                    raise ResetError("Yedekten sonra başka bir kayıt yapıldı; hiçbir şey değişmedi. Yeniden deneyin")
            step("Veritabanı değiştiriliyor…")
            try:
                replace_content(engine, new)
            except Exception as e:                           # one transaction: the live content is unchanged. It is
                _log.exception("RESET NOT DONE | %s", mode)  # not written back: someone's new record would be lost
                raise ResetError(f"Sıfırlama yapılamadı, veriler değişmedi: {e}") from e
            try:
                problems = _problems(engine)
            except Exception as e:  # noqa: BLE001 — replaced but cannot be checked: the old one must come back
                problems = [str(e)]
            if problems:
                _log.error("RESET FAILED | %s | %s", mode, problems)
                try:
                    replace_content(engine, old)
                except Exception as e:
                    _log.exception("OLD DATABASE NOT PUT BACK")
                    raise ResetError(f"Sıfırlama yarım kaldı. Uygulamayı kullanmayın; yedek: {backup['path']}") from e
                raise ResetError("Sıfırlama yapılamadı, önceki veriler yerine kondu: " + " · ".join(problems))
        # photos: only those that are in the new backup and not needed any more
        left = 0
        for name in _photo_names(backup["path"]) - (_photo_names(before) if before is not None else set()):
            try:
                (maintenance.PHOTO_DIR / name).unlink(missing_ok=True)
            except OSError:                                  # open in another program; harmless
                left += 1
    _log.warning("RESET | %s | %s | backup=%s", mode, user["username"], backup["name"])
    return {"backup": backup, "photos_left": left}


def restore(engine, username: str, password: str, path: str | Path, own_session: int | None = None) -> Path:
    """Restores a normal database backup; returns the safety backup of the state before it."""
    with session_scope(engine) as s:
        user = auth.confirm_admin(s, username, password)
    with authz.acting(user["role"], user["username"]):
        authz.require("settings", ResetError)
        try:
            inspect_backup(path)
        except ValueError as e:
            raise ResetError(f"Yedek kullanılamaz: {e}") from e
        text = f"yedekten geri yükleme: {Path(path).name}"
        with session_scope(engine) as s:
            _refuse_if_others(s, own_session)
            auth.audit(s, user["username"], "SETTING", text)
        safety = restore_database(engine, path)
        with session_scope(engine) as s:                     # also in the database that is used from now on
            auth.audit(s, user["username"], "SETTING", text)
    return safety
