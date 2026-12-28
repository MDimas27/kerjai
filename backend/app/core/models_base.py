"""Shared SQLAlchemy mixins (INV-01; ARD §6.2-§6.3).

Tenant-owned rows carry workspace/company scope plus optional branch, so the
schema is ready for multi-company expansion without enabling it (OD-04 OPEN,
TODO-DECISION(OD-04)).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Uuid
from sqlalchemy.orm import Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


def ensure_utc(dt: datetime) -> datetime:
    """SQLite may return naive datetimes; treat stored timestamps as UTC."""

    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class TenantMixin:
    """Scope columns derived from the authenticated session (INV-25)."""

    workspace_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    # TODO-DECISION(OD-04): branch_id is nullable structure ready for multi-branch;
    # single-company behavior remains active until PO decides.
    branch_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
