"""Opaque cursors for "show more". They encode a position, never a page number."""

import base64
import uuid
from datetime import datetime

from app.core.exceptions import AppError

BAD_CURSOR = AppError(400, "bad_cursor", "This list has changed. Reload and try again.")


def encode(created_at: datetime, item_id: uuid.UUID) -> str:
    return base64.urlsafe_b64encode(f"{created_at.isoformat()}|{item_id}".encode()).decode()


def decode(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        when, item_id = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
        return datetime.fromisoformat(when), uuid.UUID(item_id)
    except ValueError as exc:
        raise BAD_CURSOR from exc


def encode_offset(offset: int) -> str:
    return base64.urlsafe_b64encode(f"offset|{offset}".encode()).decode()


def decode_offset(cursor: str | None) -> int:
    if not cursor:
        return 0
    try:
        kind, value = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
        if kind != "offset" or int(value) < 0:
            raise ValueError
        return int(value)
    except ValueError as exc:
        raise BAD_CURSOR from exc
