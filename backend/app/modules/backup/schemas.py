"""Backup API schemas (FR-102; US-072). No secrets in any payload."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BackupRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    duration_ms: int | None
    size_bytes: int | None
    checksum_sha256: str | None
    encryption_status: str
    encryption_algorithm: str | None
    storage_location: str | None
    verification_status: str
    verification_detail: str | None
    error_summary: str | None
    result_summary: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


class BackupStatusRead(BaseModel):
    last_backup: BackupRunRead | None
    last_restore_drill: BackupRunRead | None
    # Without RPO targets (OD-08) formula: VERIFIED+ENCRYPTED->OK;
    # FAILED/other->DEGRADED; no run->NOT_CONFIGURED.
    backup_component_status: str
