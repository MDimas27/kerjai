"""Audit repositories. Append-only by construction (FR-100 AC-3; INV-27)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditEvent, SecurityEvent


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_audit_event(self, event: AuditEvent) -> AuditEvent:
        self.db.add(event)
        self.db.flush()
        return event

    def add_security_event(self, event: SecurityEvent) -> SecurityEvent:
        self.db.add(event)
        self.db.flush()
        return event
