"""CSV import schemas (FR-004 AC-4/AC-5)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ImportRowError(BaseModel):
    row: int
    field: str | None = None
    issue: str
    value: Any = None


class ImportPreviewResponse(BaseModel):
    preview_id: UUID
    resource: str
    total_rows: int
    valid_rows: int
    error_rows: int
    errors: list[ImportRowError]
    duplicate_candidates: list[ImportRowError]


class ImportCommitRequest(BaseModel):
    preview_id: UUID


class ImportCommitResponse(BaseModel):
    preview_id: UUID
    status: str
    created: int
    ids: list[str]
    idempotency_key: str
    replayed: bool = False


class ImportBatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resource: str
    status: str
    filename: str | None
    committed_at: datetime | None


class ImportRequestMeta(BaseModel):
    idempotency_key: str = Field(min_length=1, max_length=128)
