"""System health router (FR-101; INV-25/26/27; docs/05)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import get_correlation_id
from app.core.permissions import permission_guard
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.identity.deps import get_current_scope
from app.modules.system_health import service
from app.modules.system_health.schemas import DiagnosticSnapshot, HealthReport

router = APIRouter(prefix="/api/v1/system", tags=["system-health"])
DbSession = Annotated[Session, Depends(get_db)]


def _guard(code: str):  # type: ignore[no-untyped-def]
    return permission_guard(code, get_current_scope)


@router.get("/health", response_model=HealthReport)
def get_health(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("system.view"))],
) -> HealthReport:
    return service.evaluate_health(db)


@router.get("/health/diagnostics", response_model=DiagnosticSnapshot)
def get_diagnostics(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("system.export"))],
) -> DiagnosticSnapshot:
    snapshot = service.build_diagnostics(db)
    # FR-100 AC-1 / INV-27: diagnostic export is an audited export action.
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action="export",
            entity="system_health",
            before=None,
            after={"format": "json", "overall_status": snapshot.overall_status.value},
            request_id=get_correlation_id(),
            source="api",
        )
    )
    db.commit()
    return snapshot
