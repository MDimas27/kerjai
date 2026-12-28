"""Audit query & masking (FR-100 AC-4/AC-5; US-070/US-071; INV-27)."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent, SecurityEvent
from app.shared.masking import mask_sensitive


def _audit_filters(
    stmt: Any,
    scope: TenantScope,
    *,
    entity: str | None,
    action: str | None,
    actor: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    correlation_id: str | None,
) -> Any:
    stmt = stmt.where(AuditEvent.workspace_id == scope.workspace_id)
    if scope.company_id is not None:
        stmt = stmt.where(
            or_(
                AuditEvent.company_id == scope.company_id,
                AuditEvent.company_id.is_(None),
            )
        )
    if entity:
        stmt = stmt.where(AuditEvent.entity == entity)
    if action:
        stmt = stmt.where(AuditEvent.action == action)
    if actor:
        stmt = stmt.where(AuditEvent.actor == actor)
    if date_from:
        stmt = stmt.where(AuditEvent.occurred_at >= date_from)
    if date_to:
        stmt = stmt.where(AuditEvent.occurred_at <= date_to)
    if correlation_id:
        stmt = stmt.where(AuditEvent.request_id == correlation_id)
    return stmt


def list_audit_events(
    db: Session,
    scope: TenantScope,
    *,
    entity: str | None = None,
    action: str | None = None,
    actor: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    correlation_id: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[AuditEvent], int]:
    base = select(AuditEvent)
    count = select(func.count(AuditEvent.id))
    base = _audit_filters(
        base, scope, entity=entity, action=action, actor=actor,
        date_from=date_from, date_to=date_to, correlation_id=correlation_id,
    )
    count = _audit_filters(
        count, scope, entity=entity, action=action, actor=actor,
        date_from=date_from, date_to=date_to, correlation_id=correlation_id,
    )
    total = int(db.execute(count).scalar_one())
    stmt = (
        base.order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.execute(stmt).scalars().all()), total


def list_security_events(
    db: Session,
    scope: TenantScope,
    *,
    event_type: str | None = None,
    actor_email: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[SecurityEvent], int]:
    conditions = [SecurityEvent.workspace_id == scope.workspace_id]
    if scope.company_id is not None:
        conditions.append(
            or_(
                SecurityEvent.company_id == scope.company_id,
                SecurityEvent.company_id.is_(None),
            )
        )
    if event_type:
        conditions.append(SecurityEvent.event_type == event_type)
    if actor_email:
        conditions.append(SecurityEvent.actor_email == actor_email)
    if date_from:
        conditions.append(SecurityEvent.occurred_at >= date_from)
    if date_to:
        conditions.append(SecurityEvent.occurred_at <= date_to)
    total = int(
        db.execute(select(func.count(SecurityEvent.id)).where(*conditions)).scalar_one()
    )
    stmt = (
        select(SecurityEvent)
        .where(*conditions)
        .order_by(SecurityEvent.occurred_at.desc(), SecurityEvent.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.execute(stmt).scalars().all()), total


def _masked_event_dict(event: AuditEvent) -> dict[str, Any]:
    return {
        "id": str(event.id),
        "workspace_id": str(event.workspace_id) if event.workspace_id else None,
        "company_id": str(event.company_id) if event.company_id else None,
        "actor_user_id": str(event.actor_user_id) if event.actor_user_id else None,
        "actor": event.actor,
        "action": event.action,
        "entity": event.entity,
        "entity_id": event.entity_id,
        "occurred_at": event.occurred_at.isoformat(),
        "before": mask_sensitive(event.before),
        "after": mask_sensitive(event.after),
        "reason": event.reason,
        "request_id": event.request_id,
        "source": event.source,
    }


def _masked_security_dict(event: SecurityEvent) -> dict[str, Any]:
    return {
        "id": str(event.id),
        "event_type": event.event_type,
        "user_id": str(event.user_id) if event.user_id else None,
        "actor_email": event.actor_email,
        "workspace_id": str(event.workspace_id) if event.workspace_id else None,
        "company_id": str(event.company_id) if event.company_id else None,
        "details": mask_sensitive(event.details),
        "request_id": event.request_id,
        "occurred_at": event.occurred_at.isoformat(),
    }


def audit_events_csv(events: list[AuditEvent]) -> str:
    """CSV export for authorized roles only (US-071 AC-3)."""

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "id", "occurred_at", "actor", "action", "entity", "entity_id",
            "reason", "request_id", "source", "before", "after",
        ]
    )
    import json

    for event in events:
        item = _masked_event_dict(event)
        writer.writerow(
            [
                item["id"], item["occurred_at"], item["actor"], item["action"],
                item["entity"], item["entity_id"], item["reason"],
                item["request_id"], item["source"],
                json.dumps(item["before"], default=str),
                json.dumps(item["after"], default=str),
            ]
        )
    return out.getvalue()


def require_export_permission(scope: TenantScope) -> None:
    if "audit.export" not in scope.permissions:
        raise AppError("PERMISSION_DENIED", "Anda tidak memiliki izin untuk aksi ini.", 403)
