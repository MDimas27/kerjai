"""System health schemas (FR-101 AC-1/AC-2; INV-33)."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class HealthStatus(StrEnum):
    OK = "OK"
    DEGRADED = "DEGRADED"
    DOWN = "DOWN"
    # INV-33: components not yet present in the R0 stack must be reported
    # honestly instead of pretending to be healthy.
    NOT_CONFIGURED = "NOT_CONFIGURED"


class ComponentHealth(BaseModel):
    name: str
    status: HealthStatus
    detail: str | None = None


class VersionsInfo(BaseModel):
    app: str
    python: str
    alembic_head: str | None = None


class HealthReport(BaseModel):
    overall_status: HealthStatus
    generated_at: datetime
    components: list[ComponentHealth]
    versions: VersionsInfo


class DiagnosticSnapshot(HealthReport):
    environment: str
    # Redacted config snapshot - never contains secrets (FR-101 AC-3; INV-28).
    config: dict[str, Any]
