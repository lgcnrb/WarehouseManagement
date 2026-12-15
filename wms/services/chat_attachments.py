# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Bounded attachments kept in the warehouse backup and scoped to their parent message."""
import base64
import binascii
from io import BytesIO
from pathlib import PureWindowsPath

from PIL import Image, UnidentifiedImageError
from sqlalchemy import or_, select

from ..errors import DomainError
from ..models import ChatAttachment, UserMessage

MAX_BYTES = 5 * 1024 * 1024
MAX_REQUEST = ((MAX_BYTES + 2) // 3) * 4 + 16 * 1024
FORMATS = {".png": ("PNG", "image/png"), ".jpg": ("JPEG", "image/jpeg"), ".jpeg": ("JPEG", "image/jpeg"),
           ".gif": ("GIF", "image/gif"), ".webp": ("WEBP", "image/webp")}


def pack(name, data):
    filename = PureWindowsPath(str(name)).name.strip()
    if filename in ("", ".", "..") or len(filename) > 160 or not filename.isprintable() or any(ch in filename for ch in ':*?"<>|'):
        raise DomainError("Dosya adı geçersiz.")
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_BYTES:
        raise DomainError("Dosya 5 MB sınırını aşamaz ve boş olamaz.")
    extension = PureWindowsPath(filename).suffix.lower()
    media = "application/octet-stream"
    if extension in FORMATS:
        expected, media = FORMATS[extension]
        try:
            with Image.open(BytesIO(data), formats=[expected]) as image:
                if image.width * image.height > 12_000_000:
                    raise DomainError("Fotoğraf 12 megapiksel sınırını aşamaz.")
                image.verify()
        except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
            raise DomainError("Fotoğraf okunamadı.") from None
    return ChatAttachment(name=filename, media_type=media, size=len(data), data=data)


def unpack(payload):
    if payload is None:
        return None
    if not isinstance(payload, dict) or not isinstance(encoded := payload.get("data"), str):
        raise DomainError("Dosya okunamadı.")
    if len(encoded) > MAX_REQUEST - 16 * 1024:
        raise DomainError("Dosya 5 MB sınırını aşamaz ve boş olamaz.")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise DomainError("Dosya okunamadı.") from None
    return pack(payload.get("name") or "", data)


def metadata(s, ids, *, general=False):
    if not ids:
        return {}
    parent = ChatAttachment.general_id if general else ChatAttachment.private_id
    rows = s.execute(select(parent, ChatAttachment.id, ChatAttachment.name, ChatAttachment.media_type,
                            ChatAttachment.size).where(parent.in_(ids)))
    return {parent_id: {"id": ident, "name": name, "image": media.startswith("image/"), "size": size}
            for parent_id, ident, name, media, size in rows}


def download(s, user_id, ident):
    item = s.scalar(select(ChatAttachment).outerjoin(UserMessage, ChatAttachment.private_id == UserMessage.id)
                    .where(ChatAttachment.id == ident, or_(ChatAttachment.general_id.is_not(None),
                          UserMessage.sender_id == user_id, UserMessage.recipient_id == user_id)))
    return (item.name, item.media_type, item.data) if item is not None else None
