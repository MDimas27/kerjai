"""S-9 tests: audit query, masking, permission-gated export, security log (FR-100 AC-4/5)."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.workspace.models import Company, Workspace


def _seed(db: Session) -> tuple[TenantScope, TenantScope]:
    ws_a = Workspace(name="WS Audit A")
    ws_b = Workspace(name="WS Audit B")
    db.add_all([ws_a, ws_b])
    db.flush()
    co_a = Company(
        workspace_id=ws_a.id, legal_name="PT A", display_name="A",
        base_currency="IDR", timezone="Asia/Jakarta",
    )
    co_b = Company(
        workspace_id=ws_b.id, legal_name="PT B", display_name="B",
        base_currency="IDR", timezone="Asia/Jakarta",
    )
    db.add_all([co_a, co_b])
    db.commit()
    scope_a = TenantScope(
        workspace_id=ws_a.id, company_id=co_a.id, branch_id=None,
        user_id=uuid.uuid4(),
        permissions=frozenset({"audit.view", "audit.export"}),
        actor_email="auditor@example.com",
    )
    scope_b = TenantScope(
        workspace_id=ws_b.id, company_id=co_b.id, branch_id=None,
        user_id=uuid.uuid4(),
        permissions=frozenset({"audit.view", "audit.export"}),
        actor_email="auditor-b@example.com",
    )
    return scope_a, scope_b


def _write(db: Session, scope: TenantScope, entity: str, action: str) -> None:
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action=action,
            entity=entity,
            entity_id=str(uuid.uuid4()),
            before={"name": "lama"},
            after={"name": "baru"},
            request_id="corr-audit-1",
        )
    )


def test_audit_query_scoped_filters_and_read_masking(
    db_session: Session, make_client
) -> None:
    scope_a, scope_b = _seed(db_session)
    _write(db_session, scope_a, "company", "update")
    _write(db_session, scope_a, "user", "assign_role")
    _write(db_session, scope_b, "company", "update")
    # simulate a legacy row containing unmasked sensitive data; read path must mask
    db_session.add(
        AuditEvent(
            workspace_id=scope_a.workspace_id,
            company_id=scope_a.company_id,
            actor="x@example.com",
            action="update",
            entity="user",
            entity_id="u-1",
            before={"password": "plain", "safe": 1},
            after={"token": "tok"},
            request_id="corr-audit-1",
        )
    )
    db_session.commit()

    client = make_client(scope_a)
    listing = client.get("/api/v1/audit/events")
    assert listing.status_code == 200, listing.text
    body = listing.json()
    assert body["meta"]["total"] == 3  # workspace A only (cross-tenant isolated)
    assert all(e["workspace_id"] == str(scope_a.workspace_id) for e in body["data"])

    filtered = client.get("/api/v1/audit/events?action=update&entity=company")
    assert filtered.status_code == 200
    assert filtered.json()["meta"]["total"] == 1
    assert filtered.json()["meta"]["filters_applied"] == {
        "action": "update",
        "entity": "company",
    }
    by_corr = client.get("/api/v1/audit/events?correlation_id=corr-audit-1")
    assert by_corr.status_code == 200
    assert by_corr.json()["meta"]["total"] == 3

    # masking on read
    masked_item = next(e for e in by_corr.json()["data"] if e["entity_id"] == "u-1")
    assert masked_item["before"]["password"] == "***"
    assert masked_item["before"]["safe"] == 1
    assert masked_item["after"]["token"] == "***"


def test_audit_query_requires_permission_and_export_permission(
    db_session: Session, make_client
) -> None:
    scope_a, _ = _seed(db_session)
    _write(db_session, scope_a, "company", "update")

    no_view = TenantScope(
        workspace_id=scope_a.workspace_id, company_id=scope_a.company_id,
        branch_id=None, user_id=scope_a.user_id, permissions=frozenset(),
    )
    assert make_client(no_view).get("/api/v1/audit/events").status_code == 403

    view_only = TenantScope(
        workspace_id=scope_a.workspace_id, company_id=scope_a.company_id,
        branch_id=None, user_id=scope_a.user_id, permissions=frozenset({"audit.view"}),
    )
    client = make_client(view_only)
    assert client.get("/api/v1/audit/events").status_code == 200
    export_denied = client.get("/api/v1/audit/events?format=csv")
    assert export_denied.status_code == 403

    exporter = make_client(scope_a)
    exported = exporter.get("/api/v1/audit/events?format=csv")
    assert exported.status_code == 200
    assert "text/csv" in exported.headers["content-type"]
    assert "occurred_at" in exported.text
    bad_format = exporter.get("/api/v1/audit/events?format=xml")
    assert bad_format.status_code == 422


def test_security_events_visible_in_workspace_scope(
    override_settings, client_factory, db_session: Session
) -> None:
    override_settings(
        KERJAI_BOOTSTRAP_TOKEN="boot-token",
        KERJAI_BOOTSTRAP_ADMIN_PASSWORD="BootstrapPassw0rd!",
        KERJAI_PASSWORD_MIN_LENGTH="12",
    )
    owner = client_factory()
    bootstrap = owner.post(
        "/api/v1/auth/setup/bootstrap",
        headers={"X-Bootstrap-Token": "boot-token"},
        json={
            "email": "owner@example.com",
            "display_name": "Owner",
            "workspace_name": "WS Security",
            "company": {
                "legal_name": "PT Security",
                "display_name": "Security",
                "base_currency": "IDR",
                "timezone": "Asia/Jakarta",
            },
        },
    )
    assert bootstrap.status_code == 201, bootstrap.text
    assert owner.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "BootstrapPassw0rd!"},
    ).status_code == 200
    resp = owner.get("/api/v1/audit/security-events?event_type=LOGIN_SUCCESS")
    assert resp.status_code == 200, resp.text
    assert resp.json()["meta"]["total"] == 1
    assert resp.json()["data"][0]["event_type"] == "LOGIN_SUCCESS"
    assert resp.json()["data"][0]["actor_email"] == "owner@example.com"
    _ = TestClient

def test_audit_export_writes_export_event(db_session: Session, make_client) -> None:
    scope_a, _ = _seed(db_session)
    _write(db_session, scope_a, "company", "update")
    client = make_client(scope_a)
    exported = client.get("/api/v1/audit/events?format=csv")
    assert exported.status_code == 200
    export_event = db_session.execute(
        select(AuditEvent).where(AuditEvent.action == "export")
    ).scalar_one()
    assert export_event.entity == "audit_event"
    assert export_event.actor == scope_a.actor_label
    assert export_event.after is not None and export_event.after["count"] == 1
    assert export_event.request_id

def test_security_events_requires_audit_view_permission(
    db_session: Session, make_client
) -> None:
    scope_a, _ = _seed(db_session)
    export_only = TenantScope(
        workspace_id=scope_a.workspace_id,
        company_id=scope_a.company_id,
        branch_id=None,
        user_id=scope_a.user_id,
        permissions=frozenset({"audit.export"}),
    )
    resp = make_client(export_only).get("/api/v1/audit/security-events")
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "PERMISSION_DENIED"
