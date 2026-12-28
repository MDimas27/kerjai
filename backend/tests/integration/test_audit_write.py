"""S-3 tests: audit write path, masking, append-only (FR-100 AC-2/3/5; INV-27)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.audit.models import AuditEvent, SecurityEvent
from app.modules.audit.schemas import AuditEventDraft, SecurityEventDraft
from app.modules.audit.service import AuditService
from app.shared.masking import MASK, mask_sensitive


def test_audit_event_record_fields_and_masking(db_session: Session) -> None:
    service = AuditService(db_session)
    event = service.write(
        AuditEventDraft(
            actor="admin@example.com",
            action="update",
            entity="user",
            entity_id="u-1",
            before={"email": "a@example.com", "password_hash": "argon2$secret"},
            after={"email": "b@example.com", "password": "plain-secret", "token": "abc"},
            reason="profile correction",
            request_id="corr-123",
            source="api",
        )
    )
    db_session.commit()

    stored = db_session.execute(select(AuditEvent).where(AuditEvent.id == event.id)).scalar_one()
    assert stored.actor == "admin@example.com"
    assert stored.action == "update"
    assert stored.entity == "user"
    assert stored.entity_id == "u-1"
    assert stored.reason == "profile correction"
    assert stored.request_id == "corr-123"
    assert stored.source == "api"
    assert stored.occurred_at is not None
    assert stored.before is not None and stored.before["password_hash"] == MASK
    assert stored.after is not None and stored.after["password"] == MASK
    assert stored.after["token"] == MASK
    assert stored.after["email"] == "b@example.com"


def test_security_event_write_and_masking(db_session: Session) -> None:
    service = AuditService(db_session)
    service.write_security(
        SecurityEventDraft(
            event_type="LOGIN_FAILED",
            actor_email="unknown@example.com",
            details={"reason": "bad_password", "attempt_token": "x"},
            request_id="corr-9",
        )
    )
    db_session.commit()
    stored = db_session.execute(select(SecurityEvent)).scalar_one()
    assert stored.event_type == "LOGIN_FAILED"
    assert stored.details is not None and stored.details["attempt_token"] == MASK


def test_audit_service_has_no_delete_or_update_path() -> None:
    assert not hasattr(AuditService, "delete")
    assert not hasattr(AuditService, "update")
    assert not hasattr(AuditService, "remove")


def test_mask_sensitive_nested() -> None:
    payload = {"outer": [{"api_key": "k", "safe": 1}], "password": "x"}
    masked = mask_sensitive(payload)
    assert masked["outer"][0]["api_key"] == MASK
    assert masked["outer"][0]["safe"] == 1
    assert masked["password"] == MASK

def test_audit_events_forbid_orm_mutation(db_session: Session) -> None:
    import pytest

    service = AuditService(db_session)
    event = service.write(
        AuditEventDraft(actor="a@example.com", action="create", entity="x", entity_id="1")
    )
    db_session.commit()
    event.reason = "changed"
    with pytest.raises(RuntimeError):
        db_session.commit()
    db_session.rollback()
    stored = db_session.execute(select(AuditEvent)).scalar_one()
    db_session.delete(stored)
    with pytest.raises(RuntimeError):
        db_session.commit()
    db_session.rollback()
