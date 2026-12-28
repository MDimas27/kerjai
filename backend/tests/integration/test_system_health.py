"""S-2 integration tests: System Health API (FR-101; INV-25/26/27/28)."""

import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent, SecurityEvent
from app.modules.system_health import service
from app.modules.system_health.schemas import ComponentHealth, HealthStatus


def _scope(permissions: frozenset[str]) -> TenantScope:
    return TenantScope(
        workspace_id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=permissions,
        actor_email="admin@example.com",
    )


def test_health_endpoint_reports_components(
    make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))
    client = make_client(_scope(frozenset({"system.view"})))
    resp = client.get("/api/v1/system/health")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["overall_status"] == "OK"
    names = [c["name"] for c in body["components"]]
    assert names == [
        "database",
        "storage",
        "queue",
        "ai_runtime",
        "cloud_connection",
        "backup",
        "license",
        "version",
    ]
    by_name = {c["name"]: c["status"] for c in body["components"]}
    assert by_name["database"] == "OK"
    assert by_name["storage"] == "OK"
    assert by_name["queue"] == "NOT_CONFIGURED"
    assert by_name["backup"] == "NOT_CONFIGURED"
    assert by_name["ai_runtime"] == "NOT_CONFIGURED"
    assert by_name["cloud_connection"] == "NOT_CONFIGURED"
    assert by_name["license"] == "NOT_CONFIGURED"
    assert "python" in body["versions"] and "app" in body["versions"]


def test_auth_and_permission_matrix(
    auth_client: TestClient, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))
    assert auth_client.get("/api/v1/system/health").status_code == 401

    no_perms = make_client(_scope(frozenset()))
    assert no_perms.get("/api/v1/system/health").status_code == 403
    assert no_perms.get("/api/v1/system/health/diagnostics").status_code == 403

    viewer = make_client(_scope(frozenset({"system.view"})))
    assert viewer.get("/api/v1/system/health").status_code == 200
    assert viewer.get("/api/v1/system/health/diagnostics").status_code == 403

    exporter = make_client(_scope(frozenset({"system.export"})))
    assert exporter.get("/api/v1/system/health").status_code == 403
    assert exporter.get("/api/v1/system/health/diagnostics").status_code == 200


def test_diagnostics_audited_and_redacted(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(
        KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path),
        KERJAI_BOOTSTRAP_TOKEN="supersecret-token",
        KERJAI_BOOTSTRAP_ADMIN_PASSWORD="supersecret-pass",
        KERJAI_DATABASE_URL="postgresql+psycopg://user:supersecret-db@localhost/db",
    )
    scope = _scope(frozenset({"system.view", "system.export"}))
    resp = make_client(scope).get("/api/v1/system/health/diagnostics")
    assert resp.status_code == 200, resp.text
    text_body = resp.text
    assert "supersecret" not in text_body
    body = resp.json()
    assert body["environment"] == "development"
    assert "***" in body["config"]["database_url"]
    events = db_session.execute(
        select(AuditEvent).where(
            AuditEvent.action == "export", AuditEvent.entity == "system_health"
        )
    ).scalars().all()
    assert len(events) == 1
    assert events[0].workspace_id == scope.workspace_id
    assert events[0].actor == "admin@example.com"


def test_down_component_sets_overall_down_and_alerts(
    db_session: Session, make_client, override_settings, tmp_path: Path, monkeypatch
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))

    def fake_db(db: Session) -> ComponentHealth:
        return ComponentHealth(name="database", status=HealthStatus.DOWN, detail="x")

    monkeypatch.setattr(service, "_evaluate_database", fake_db)
    resp = make_client(_scope(frozenset({"system.view"}))).get("/api/v1/system/health")
    assert resp.status_code == 200
    assert resp.json()["overall_status"] == "DOWN"
    alerts = db_session.execute(
        select(SecurityEvent).where(SecurityEvent.event_type == "HEALTH_CRITICAL")
    ).scalars().all()
    assert alerts

def test_evaluate_health_returns_down_when_db_probe_raises(
    db_session: Session, make_client, override_settings, tmp_path: Path, monkeypatch
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path))

    def boom(db: Session) -> ComponentHealth:
        raise RuntimeError("probe crashed")

    monkeypatch.setattr(service, "_evaluate_database", boom)
    resp = make_client(_scope(frozenset({"system.view"}))).get("/api/v1/system/health")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["overall_status"] == "DOWN"
    by_name = {c["name"]: c["status"] for c in body["components"]}
    assert by_name["database"] == "DOWN"
    alerts = db_session.execute(
        select(SecurityEvent).where(SecurityEvent.event_type == "HEALTH_CRITICAL")
    ).scalars().all()
    assert alerts
