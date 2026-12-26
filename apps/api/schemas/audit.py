"""The change log, as the owner reads it."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

AuditKind = Literal["price", "stock", "payment", "cancelled", "staff", "party", "settings"]


class AuditChange(BaseModel):
    field: str
    old: str | None = None
    new: str | None = None


class AuditEntry(BaseModel):
    id: UUID
    changed_at: datetime
    # system: no one signed in. not_recorded: from before names were kept. other: the platform.
    actor_type: Literal["staff", "system", "not_recorded", "other"]
    actor_name: str | None = None
    table: str
    action: Literal["INSERT", "UPDATE", "DELETE"]
    subject: str | None = None
    changes: list[AuditChange]


class AuditPage(BaseModel):
    total: int
    items: list[AuditEntry]
