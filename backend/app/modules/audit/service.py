"""Public audit service interface (FR-100; INV-27; ARD §5.2).

Other modules write audit/security events through this service only. It
intentionally exposes no update or delete operation.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditEvent, SecurityEvent
from app.modules.audit.repository import AuditRepository
from app.modules.audit.schemas import AuditEventDraft, SecurityEventDraft
from app.shared.masking import mask_sensitive


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuditRepository(db)

    def write(self, draft: AuditEventDraft) -> AuditEvent:
        """Queue an audit event on the caller's transaction (commit bersama)."""

        event = AuditEvent(
            workspace_id=draft.workspace_id,
            company_id=draft.company_id,
            actor_user_id=draft.actor_user_id,
            actor=draft.actor,
            action=draft.action,
            entity=draft.entity,
            entity_id=draft.entity_id,
            before=mask_sensitive(draft.before) if draft.before is not None else None,
            after=mask_sensitive(draft.after) if draft.after is not None else None,
            reason=draft.reason,
            request_id=draft.request_id,
            source=draft.source,
        )
        return self.repo.add_audit_event(event)

    def write_security(self, draft: SecurityEventDraft) -> SecurityEvent:
        event = SecurityEvent(
            event_type=draft.event_type,
            user_id=draft.user_id,
            actor_email=draft.actor_email,
            workspace_id=draft.workspace_id,
            company_id=draft.company_id,
            details=mask_sensitive(draft.details) if draft.details is not None else None,
            request_id=draft.request_id,
        )
        return self.repo.add_security_event(event)


def write_audit_event(db: Session, draft: AuditEventDraft) -> AuditEvent:
    return AuditService(db).write(draft)


def write_security_event(db: Session, draft: SecurityEventDraft) -> SecurityEvent:
    return AuditService(db).write_security(draft)
