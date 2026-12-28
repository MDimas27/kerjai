"""Audit schemas / DTOs (FR-100)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AuditEventDraft(BaseModel):
    actor: str
    action: str
    entity: str
    entity_id: str | None = None
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    reason: str | None = None
    request_id: str | None = None
    source: str = "api"
    workspace_id: UUID | None = None
    company_id: UUID | None = None
    actor_user_id: UUID | None = None


class SecurityEventDraft(BaseModel):
    event_type: str
    user_id: UUID | None = None
    actor_email: str | None = None
    workspace_id: UUID | None = None
    company_id: UUID | None = None
    details: dict[str, Any] | None = None
    request_id: str | None = None


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID | None
    company_id: UUID | None
    actor_user_id: UUID | None = Field(default=None)
    actor: str
    action: str
    entity: str
    entity_id: str | None
    occurred_at: datetime
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    reason: str | None
    request_id: str | None
    source: str


class SecurityEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_type: str
    user_id: UUID | None
    actor_email: str | None
    workspace_id: UUID | None
    company_id: UUID | None
    details: dict[str, Any] | None
    request_id: str | None
    occurred_at: datetime
