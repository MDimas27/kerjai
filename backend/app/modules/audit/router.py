"""Audit query & export API (FR-100 AC-4/AC-5; US-070/US-071)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError, get_correlation_id
from app.core.permissions import permission_guard
from app.core.tenant_context import TenantScope
from app.modules.audit import query_service
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.identity.deps import get_current_scope
from app.shared.pagination import PageParams, meta_for

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])
DbSession = Annotated[Session, Depends(get_db)]


def _guard(code: str):  # type: ignore[no-untyped-def]
    return permission_guard(code, get_current_scope)


@router.get("/events")
def get_audit_events(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("audit.view"))],
    entity: str | None = None,
    action: str | None = None,
    actor: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    correlation_id: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    format: str = Query("json"),
) -> Any:
    if format not in {"json", "csv"}:
        raise AppError("VALIDATION_FAILED", "Format tidak didukung.", 422)
    if format == "csv":
        query_service.require_export_permission(scope)
    events, total = query_service.list_audit_events(
        db,
        scope,
        entity=entity,
        action=action,
        actor=actor,
        date_from=date_from,
        date_to=date_to,
        correlation_id=correlation_id,
        page=page,
        page_size=page_size,
    )
    filters: dict[str, Any] = {
        k: v
        for k, v in {
            "entity": entity,
            "action": action,
            "actor": actor,
            "correlation_id": correlation_id,
        }.items()
        if v
    }
    if format == "csv":
        # FR-100 AC-1: export actions are audited (sensitive export, ARD §10.4).
        AuditService(db).write(
            AuditEventDraft(
                actor=scope.actor_label,
                actor_user_id=scope.user_id,
                workspace_id=scope.workspace_id,
                company_id=scope.company_id,
                action="export",
                entity="audit_event",
                before=None,
                after={
                    "format": "csv",
                    "filters": filters,
                    "count": len(events),
                },
                request_id=get_correlation_id(),
                source="api",
            )
        )
        db.commit()
        return Response(
            content=query_service.audit_events_csv(events),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=audit-events.csv"},
        )
    return {
        "data": [query_service._masked_event_dict(e) for e in events],
        "meta": meta_for(total, PageParams(page=page, page_size=page_size), filters),
    }


@router.get("/security-events")
def get_security_events(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("audit.view"))],
    event_type: str | None = None,
    actor_email: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
) -> dict[str, Any]:
    events, total = query_service.list_security_events(
        db,
        scope,
        event_type=event_type,
        actor_email=actor_email,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return {
        "data": [query_service._masked_security_dict(e) for e in events],
        "meta": meta_for(total, PageParams(page=page, page_size=page_size)),
    }
