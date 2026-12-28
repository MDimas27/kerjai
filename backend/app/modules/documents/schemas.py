"""Document API schemas (FR-090). storage_key is never exposed (INV-29)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    classification: str | None = Field(default=None, max_length=100)


class DocumentDeactivateRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    company_id: UUID
    branch_id: UUID | None
    name: str
    description: str | None
    mime_type: str
    size_bytes: int
    checksum_sha256: str
    version: int
    status: str
    classification: str | None
    malware_scan_status: str
    retention_policy: str | None
    legal_hold: bool
    created_at: datetime
    updated_at: datetime


class DocumentVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    version: int
    size_bytes: int
    checksum_sha256: str
    mime_type: str
    created_by: UUID | None
    created_at: datetime


class DocumentLinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    entity_type: str
    entity_id: UUID
    created_at: datetime
