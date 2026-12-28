"""Backup run model (FR-102; PRD §8 BackupRun).

TODO-DECISION(OQ1): encryption algorithm/key management/key recovery pending PO.
TODO-DECISION(OD-08): no RPO/RTO numbers or drill schedule claims.
TODO-DECISION(OD-20): no retention purge/offsite.
TODO-DECISION(OQ5): deployment-level rows (workspace/company nullable).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, DateTime, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models_base import TimestampMixin, UUIDPrimaryKeyMixin

KIND_BACKUP = "BACKUP"
KIND_RESTORE_DRILL = "RESTORE_DRILL"

STATUS_RUNNING = "RUNNING"
STATUS_VERIFIED = "VERIFIED"
STATUS_FAILED = "FAILED"

ENCRYPTION_NONE = "NONE"
ENCRYPTION_ENCRYPTED = "ENCRYPTED"

VERIFICATION_PENDING = "PENDING"
VERIFICATION_PASSED = "PASSED"
VERIFICATION_FAILED = "FAILED"


class BackupRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "backup_run"

    kind: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    checksum_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    encryption_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=ENCRYPTION_NONE
    )
    encryption_algorithm: Mapped[str | None] = mapped_column(String(64), nullable=True)
    storage_location: Mapped[str | None] = mapped_column(String(512), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=VERIFICATION_PENDING
    )
    verification_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(
        String(128), nullable=True, unique=True
    )
    # TODO-DECISION(OQ5): deployment-level backup rows; nullable scope context.
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True, index=True
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="api")
