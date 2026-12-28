"""S-4 integration tests: Backup API (FR-102; INV-25/26/27; TS-01/TS-13)."""

import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent

ALL_BACKUP = frozenset({"backup.view", "backup.run"})


def _scope(perms: frozenset[str] = ALL_BACKUP) -> TenantScope:
    return TenantScope(
        workspace_id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=perms,
        actor_email="itadmin@example.com",
    )


def _env(tmp_path: Path, override_settings) -> None:
    db_file = tmp_path / "app.sqlite"
    db_file.write_bytes(b"sqlite-api-fixture")
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "doc.txt").write_bytes(b"doc-content")
    override_settings(
        KERJAI_BACKUP_ROOT=str(tmp_path / "backups"),
        KERJAI_DOCUMENT_STORAGE_ROOT=str(docs),
        KERJAI_DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        KERJAI_BACKUP_ENCRYPTION_ALGORITHM="none",
        KERJAI_BACKUP_ENCRYPTION_KEY_PATH="",
    )


def test_backup_auth_and_permission_matrix(
    auth_client: TestClient, make_client, override_settings, tmp_path: Path
) -> None:
    _env(tmp_path, override_settings)
    assert auth_client.get("/api/v1/backup/status").status_code == 401
    assert auth_client.get("/api/v1/backup/runs").status_code == 401
    assert (
        auth_client.post(
            "/api/v1/backup/runs", headers={"Idempotency-Key": "auth-1"}
        ).status_code
        == 401
    )
    assert (
        auth_client.post(
            "/api/v1/backup/restore-drill", headers={"Idempotency-Key": "auth-2"}
        ).status_code
        == 401
    )

    no_perms = make_client(_scope(frozenset()))
    assert no_perms.get("/api/v1/backup/status").status_code == 403
    assert no_perms.get("/api/v1/backup/runs").status_code == 403
    assert (
        no_perms.post(
            "/api/v1/backup/runs", headers={"Idempotency-Key": "no-perm"}
        ).status_code
        == 403
    )

    viewer = make_client(_scope(frozenset({"backup.view"})))
    assert viewer.get("/api/v1/backup/status").status_code == 200
    assert viewer.get("/api/v1/backup/runs").status_code == 200
    assert (
        viewer.post(
            "/api/v1/backup/runs", headers={"Idempotency-Key": "viewer-1"}
        ).status_code
        == 403
    )
    assert (
        viewer.post(
            "/api/v1/backup/restore-drill", headers={"Idempotency-Key": "viewer-2"}
        ).status_code
        == 403
    )

    runner = make_client(_scope(frozenset({"backup.run"})))
    assert runner.get("/api/v1/backup/status").status_code == 403
    assert (
        runner.post(
            "/api/v1/backup/runs", headers={"Idempotency-Key": "runner-1"}
        ).status_code
        == 201
    )


def test_backup_trigger_idempotency_status_list_and_audit(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    _env(tmp_path, override_settings)
    scope = _scope()
    client = make_client(scope)

    missing_key = client.post("/api/v1/backup/runs")
    assert missing_key.status_code == 422

    created = client.post("/api/v1/backup/runs", headers={"Idempotency-Key": "api-1"})
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["kind"] == "BACKUP"
    assert body["status"] == "FAILED"
    assert body["encryption_status"] == "NONE"
    assert body["verification_status"] == "FAILED"
    assert "belum dikonfigurasi" in (body["error_summary"] or "")
    assert body["storage_location"]
    assert body["size_bytes"] and body["checksum_sha256"]
    run_id = body["id"]

    replay = client.post("/api/v1/backup/runs", headers={"Idempotency-Key": "api-1"})
    assert replay.status_code == 200
    assert replay.json()["id"] == run_id

    status = client.get("/api/v1/backup/status")
    assert status.status_code == 200
    status_body = status.json()
    assert status_body["last_backup"]["id"] == run_id
    assert status_body["last_restore_drill"] is None
    assert status_body["backup_component_status"] == "DEGRADED"

    invalid_filter = client.get("/api/v1/backup/runs?kind=UNKNOWN")
    assert invalid_filter.status_code == 422

    listing = client.get("/api/v1/backup/runs?kind=BACKUP&status=FAILED")
    assert listing.status_code == 200
    assert listing.json()["meta"]["total"] == 1
    assert listing.json()["meta"]["filters_applied"] == {
        "kind": "BACKUP",
        "status": "FAILED",
    }

    drill = client.post(
        "/api/v1/backup/restore-drill", headers={"Idempotency-Key": "api-drill-1"}
    )
    assert drill.status_code == 201, drill.text
    drill_body = drill.json()
    assert drill_body["kind"] == "RESTORE_DRILL"
    assert drill_body["status"] == "FAILED"
    assert drill_body["error_summary"] == "Belum ada backup terverifikasi+terenkripsi."

    cross_kind = client.post(
        "/api/v1/backup/restore-drill", headers={"Idempotency-Key": "api-1"}
    )
    assert cross_kind.status_code == 409
    assert cross_kind.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    events = db_session.execute(
        select(AuditEvent).where(AuditEvent.entity == "backup_run")
    ).scalars().all()
    actions = {e.action for e in events}
    assert {"backup", "restore_drill"} <= actions
    assert all(e.workspace_id == scope.workspace_id for e in events)
    # no secret material leaked in API payloads
    combined = str(body) + str(drill_body)
    assert "password" not in combined.lower()

def test_idempotency_key_is_scoped_to_requester_scope(
    make_client, override_settings, tmp_path: Path
) -> None:
    _env(tmp_path, override_settings)
    scope_a = _scope()
    first = make_client(scope_a).post(
        "/api/v1/backup/runs", headers={"Idempotency-Key": "shared-key"}
    )
    assert first.status_code == 201
    other_scope = make_client(_scope())
    cross = other_scope.post(
        "/api/v1/backup/runs", headers={"Idempotency-Key": "shared-key"}
    )
    assert cross.status_code == 409
    assert cross.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_backup_api_encrypted_flow_verified_drill_and_audit(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    from app.modules.backup import crypto

    db_file = tmp_path / "app.sqlite"
    import sqlite3

    conn = sqlite3.connect(db_file)
    try:
        conn.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO demo (id) VALUES (1)")
        conn.commit()
    finally:
        conn.close()
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "doc.txt").write_bytes(b"doc-content")
    key_path = crypto.write_key_file(tmp_path / "keys" / "api.key")
    override_settings(
        KERJAI_BACKUP_ROOT=str(tmp_path / "backups"),
        KERJAI_DOCUMENT_STORAGE_ROOT=str(docs),
        KERJAI_DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        KERJAI_BACKUP_ENCRYPTION_ALGORITHM="aes-256-gcm",
        KERJAI_BACKUP_ENCRYPTION_KEY_PATH=str(key_path),
    )
    scope = _scope()
    client = make_client(scope)

    created = client.post("/api/v1/backup/runs", headers={"Idempotency-Key": "api-enc-1"})
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "VERIFIED"
    assert body["encryption_status"] == "ENCRYPTED"
    assert body["encryption_algorithm"] == "aes-256-gcm"
    assert body["verification_status"] == "PASSED"
    assert body["error_summary"] is None
    assert body["storage_location"].endswith(".enc")

    status = client.get("/api/v1/backup/status").json()
    assert status["backup_component_status"] == "OK"

    drill = client.post(
        "/api/v1/backup/restore-drill", headers={"Idempotency-Key": "api-enc-2"}
    )
    assert drill.status_code == 201, drill.text
    drill_body = drill.json()
    assert drill_body["status"] == "VERIFIED"
    assert drill_body["verification_status"] == "PASSED"
    assert drill_body["result_summary"]["decrypted"] is True
    combined = str(body) + str(drill_body)
    assert key_path.read_text(encoding="ascii").strip() not in combined
    actions = {
        e.action
        for e in db_session.execute(
            select(AuditEvent).where(AuditEvent.entity == "backup_run")
        ).scalars().all()
    }
    assert {"backup", "restore_drill", "decrypt"} <= actions
