# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Team chat and private messages between active warehouse accounts."""
from datetime import datetime

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import aliased

from ..db import message_search_key
from ..errors import DomainError
from ..models import TeamChatEntry, TeamChatMessage, User, UserMessage
from . import chat_attachments

MAX_BODY = 1500
MAX_ENTRY = 500
PAGE_SIZE = 30


def _account(s, username):
    user = s.scalar(select(User).where(User.username == username, User.active.is_(True)))
    if user is None:
        raise DomainError("Kullanıcı hesabı etkin değil.")
    return user


def _name(user):
    return user.full_name or user.username


def unread_count(s, username):
    recipient = select(User.id).where(User.username == username, User.active.is_(True)).scalar_subquery()
    return s.scalar(select(func.count()).select_from(UserMessage).where(
        UserMessage.recipient_id == recipient, UserMessage.read_at.is_(None)))


def general_unread(s, user):
    m = TeamChatMessage
    return s.scalar(select(func.count()).select_from(m).where(
        m.id > user.general_chat_seen, or_(m.sender_id.is_(None), m.sender_id != user.id)))


def notification_counts(s, username):
    user = s.scalar(select(User).where(User.username == username, User.active.is_(True)))
    if user is None:
        return {"general": 0, "private": 0, "notes": 0}
    m = UserMessage
    notes = s.scalar(select(func.count()).select_from(m).where(m.recipient_id == user.id, m.read_at.is_(None),
                     m.kind.in_(("note", "warning")), m.reply_to.is_(None)))
    return {"general": general_unread(s, user), "private": unread_count(s, username), "notes": notes}


def notification_feed(s, username, after=None):
    """Read-only session cursor. Existing history seeds the cursor without replaying old notifications."""
    user = s.scalar(select(User).where(User.username == username, User.active.is_(True)))
    if user is None:
        return {"cursor": {"general": 0, "private": 0}, "items": []}
    general, private = TeamChatMessage, UserMessage
    received = private.recipient_id == user.id
    edge = {"general": s.scalar(select(func.max(general.id))) or 0,
            "private": s.scalar(select(func.max(private.id)).where(received)) or 0}
    events = []
    if after is not None:
        general_rows = list(s.scalars(select(general).where(general.id > max(after["general"], user.general_chat_seen),
            general.id <= edge["general"], or_(general.sender_id.is_(None), general.sender_id != user.id))
            .order_by(general.id.desc()).limit(PAGE_SIZE)))
        private_rows = list(s.scalars(select(private).where(
            received, private.read_at.is_(None), private.id > after["private"], private.id <= edge["private"])
            .order_by(private.id.desc()).limit(PAGE_SIZE)))
        for rows, shared in ((general_rows, True), (private_rows, False)):
            files = chat_attachments.metadata(s, [row.id for row in rows], general=shared)
            for row in rows:
                route = "general" if shared else row.sender_id or "inbox"
                body = " ".join(row.body.split()) or files.get(row.id, {}).get("name", "")
                events.append((row.created_at, row.id, {"channel": route, "name": row.sender_name, "text": body[:120]}))
    latest = {}
    for _when, _ident, event in sorted(events, key=lambda item: item[:2]):
        channel = event["channel"]
        previous = latest.pop(channel, None)
        latest[channel] = {**event, "count": 1 + (previous["count"] if previous else 0)}
    return {"cursor": edge, "items": list(latest.values())[-4:]}


def mark_general_read(s, username, through):
    user = _account(s, username)
    latest = s.scalar(select(func.max(TeamChatMessage.id))) or 0
    seen = min(through, latest)
    if seen > user.general_chat_seen:
        s.execute(update(User).where(User.id == user.id, User.general_chat_seen < seen).values(general_chat_seen=seen))


def attachment(s, username, ident):
    return chat_attachments.download(s, _account(s, username).id, ident)


def mailbox(s, username, box="inbox", before=0, *, query="", kind="", unread=False, partner=None):
    user = _account(s, username)
    if box not in ("inbox", "sent", "conversation", "notes", "general"):
        raise DomainError("Geçersiz posta kutusu.")
    recipients = _contacts(s, user.id)
    counts = notification_counts(s, username)
    if box == "general":
        stmt = select(TeamChatMessage)
        if before > 0:
            stmt = stmt.where(TeamChatMessage.id < before)
        rows = list(s.scalars(stmt.order_by(TeamChatMessage.id.desc()).limit(PAGE_SIZE + 1)))
        attachments = chat_attachments.metadata(s, [row.id for row in rows[:PAGE_SIZE]], general=True)
        return {"items": [{"id": row.id, "name": row.sender_name, "body": row.body,
                           "at": row.created_at.isoformat(timespec="minutes"), "mine": row.sender_id == user.id,
                           "attachment": attachments.get(row.id)}
                          for row in rows[:PAGE_SIZE]],
                "next": rows[PAGE_SIZE - 1].id if len(rows) > PAGE_SIZE else 0, "recipients": recipients, "counts": counts}
    received = box in ("inbox", "notes")
    conversation = box == "conversation"
    m = UserMessage
    column = m.recipient_id if received else m.sender_id
    parent = aliased(UserMessage)
    name = m.sender_name if received else m.recipient_name
    sent_to_partner = and_(m.sender_id == user.id, m.recipient_id == partner)
    from_partner = and_(m.recipient_id == user.id, m.sender_id == partner)
    scope = or_(sent_to_partner, from_partner) if conversation and partner else (
        m.id.is_(None) if conversation else column == user.id)
    stmt = select(m, parent.body).outerjoin(parent, and_(
        m.reply_to == parent.id, parent.recipient_id == m.sender_id, parent.sender_id == m.recipient_id,
    )).where(scope)
    if before > 0:
        stmt = stmt.where(m.id < before)
    if box == "notes":
        stmt = stmt.where(m.reply_to.is_(None), m.kind.in_(("note", "warning")))
    if kind:
        if kind not in ("chat", "note", "warning"):
            raise DomainError("Geçersiz mesaj türü.")
        stmt = stmt.where(m.kind == kind)
    if unread and (received or conversation):
        stmt = stmt.where(m.recipient_id == user.id, m.read_at.is_(None))
    for word in message_search_key(str(query)[:160]).split():
        fields = (m.sender_name, m.recipient_name, m.body) if conversation else (name, m.body)
        stmt = stmt.where(or_(*(func.wms_message_search(field).contains(word, autoescape=True) for field in fields)))
    rows = s.execute(stmt.order_by(m.id.desc()).limit(PAGE_SIZE + 1)).all()
    attachments = chat_attachments.metadata(s, [msg.id for msg, _ in rows[:PAGE_SIZE]])
    active_recipient_ids = {u["id"] for u in recipients}
    return {
        "items": [{"id": msg.id, "name": msg.sender_name if received or conversation else msg.recipient_name, "kind": msg.kind,
                   "body": msg.body, "at": msg.created_at.isoformat(timespec="minutes"), "read": msg.read_at is not None,
                   "mine": msg.sender_id == user.id,
                   "attachment": attachments.get(msg.id),
                   "reply_from": msg.sender_id if msg.recipient_id == user.id and msg.sender_id in active_recipient_ids else None,
                   "quote": (" ".join(original.split())[:180] if original else "")} for msg, original in rows[:PAGE_SIZE]],
        "next": rows[PAGE_SIZE - 1][0].id if len(rows) > PAGE_SIZE else 0,
        "recipients": recipients,
        "unread": counts["private"], "counts": counts,
    }


def _contacts(s, user_id):
    users = s.scalars(select(User).where(User.active.is_(True), User.id != user_id)
                      .order_by(User.full_name, User.username))
    m = UserMessage
    unread = dict(s.execute(select(m.sender_id, func.count()).where(
        m.recipient_id == user_id, m.read_at.is_(None)).group_by(m.sender_id)).all())
    return [{"id": user.id, "name": _name(user), "username": user.username, "unread": unread.get(user.id, 0)}
            for user in users]


def _message_text(body, attachment=None):
    minimum = 0 if attachment is not None else 1
    if not isinstance(body, str) or not minimum <= len(body := body.strip()) <= MAX_BODY:
        raise DomainError("Mesaj 1–1500 karakter olmalı.")
    return body


def send_general(s, username, body, *, attachment=None):
    sender = _account(s, username)
    message = TeamChatMessage(sender_id=sender.id, sender_name=_name(sender), body=_message_text(body, attachment))
    s.add(message)
    if attachment is not None:
        s.flush()
        attachment.general_id = message.id
        s.add(attachment)


def board(s, username, view="tasks", before=0):
    _account(s, username)
    entry = TeamChatEntry
    if view not in ("notes", "tasks", "completed"):
        raise DomainError("Geçersiz liste.")
    stmt = select(entry).where(entry.kind == ("note" if view == "notes" else "task"))
    if view == "tasks":
        stmt = stmt.where(entry.completed_at.is_(None))
    elif view == "completed":
        stmt = stmt.where(entry.completed_at.is_not(None))
    if before > 0:
        stmt = stmt.where(entry.id < before)
    rows = list(s.scalars(stmt.order_by(entry.id.desc()).limit(PAGE_SIZE + 1)))
    return {"items": [{"id": row.id, "body": row.body, "author": row.author_name,
                       "at": row.created_at.isoformat(timespec="minutes"), "completed_by": row.completed_by,
                       "completed_at": row.completed_at.isoformat(timespec="minutes") if row.completed_at else None}
                      for row in rows[:PAGE_SIZE]],
            "next": rows[PAGE_SIZE - 1].id if len(rows) > PAGE_SIZE else 0}


def add_board_entry(s, username, kind, body):
    author = _account(s, username)
    if kind not in ("note", "task"):
        raise DomainError("Geçersiz liste.")
    if not isinstance(body, str) or not 1 <= len(body := body.strip()) <= MAX_ENTRY:
        raise DomainError("Not veya görev 1–500 karakter olmalı.")
    s.add(TeamChatEntry(kind=kind, body=body, author_name=_name(author)))


def set_task_done(s, username, entry_id, done):
    member = _account(s, username)
    if not isinstance(done, bool):
        raise DomainError("Geçersiz istek")
    task = TeamChatEntry
    # Requests carry the desired state so retrying a completion cannot reopen the task.
    changed = s.execute(update(task).where(task.id == entry_id, task.kind == "task",
        task.completed_at.is_(None) if done else task.completed_at.is_not(None)).values(
            completed_at=datetime.now() if done else None, completed_by=_name(member) if done else None))
    if not changed.rowcount and not s.scalar(select(task.id).where(task.id == entry_id, task.kind == "task")):
        raise DomainError("Yapılacak iş bulunamadı.")


def send(s, username, recipient_id, kind, body, *, reply_to=None, attachment=None):
    sender = _account(s, username)
    recipient = s.get(User, recipient_id) if recipient_id is not None else None
    if recipient is None or not recipient.active or recipient.id == sender.id:
        raise DomainError("Etkin bir alıcı seçin.")
    if kind not in ("chat", "note", "warning"):
        raise DomainError("Geçersiz mesaj türü.")
    body = _message_text(body, attachment)
    parent = None
    if reply_to is not None:
        parent = s.scalar(select(UserMessage).where(UserMessage.id == reply_to, UserMessage.recipient_id == sender.id,
                                                    UserMessage.sender_id == recipient.id))
        if parent is None:
            raise DomainError("Yanıtlanacak mesaj bulunamadı.")
        if parent.read_at is None:
            parent.read_at = datetime.now()
    message = UserMessage(sender_id=sender.id, recipient_id=recipient.id, sender_name=_name(sender),
                          recipient_name=_name(recipient), kind=kind, body=body, reply_to=reply_to)
    s.add(message)
    if attachment is not None:
        s.flush()
        attachment.private_id = message.id
        s.add(attachment)


def mark_read(s, username, message_id):
    recipient = _account(s, username)
    msg = s.scalar(select(UserMessage).where(UserMessage.id == message_id, UserMessage.recipient_id == recipient.id))
    if msg is None:
        raise DomainError("Mesaj bulunamadı.")
    if msg.read_at is None:
        msg.read_at = datetime.now()


def mark_conversation_read(s, username, partner, through):
    recipient = _account(s, username)
    m = UserMessage
    s.execute(update(m).where(m.recipient_id == recipient.id, m.sender_id == partner, m.id <= through,
                              m.read_at.is_(None)).values(read_at=datetime.now()))
