"""S-3 integration tests: restore drill service (FR-102 AC-3/AC-4; TS-13)."""

import sqlite3
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.models_base import utcnow
from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.backup import archive, service
from app.modules.backup.models import (
    ENCRYPTION_ENCRYPTED,
    KIND_BACKUP,
    STATUS_VERIFIED,
    BackupRun,
)

ALL_BACKUP = frozenset({"backup.view", "backup.run"})


def _scope() -> TenantScope:
    return TenantScope(
        workspace_id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_BACKUP,
        actor_email="itadmin@example.com",
    )


def _env(tmp_path: Path, override_settings):
    db_file = tmp_path / "app.sqlite"
    conn = sqlite3.connect(db_file)
    try:
        conn.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY)")
        conn.execute("INSERT INTO demo (id) VALUES (1)")
        conn.commit()
    finally:
        conn.close()
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "drill-doc.txt").write_bytes(b"drill-doc")
    override_settings(
        KERJAI_BACKUP_ROOT=str(tmp_path / "backups"),
        KERJAI_DOCUMENT_STORAGE_ROOT=str(docs),
        KERJAI_DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        KERJAI_BACKUP_ENCRYPTION_ALGORITHM="none",
        KERJAI_BACKUP_ENCRYPTION_KEY_PATH="",
    )


def test_restore_drill_fails_closed_without_verified_encrypted_backup(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    _env(tmp_path, override_settings)
    scope = _scope()
    run, replay = service.run_restore_drill(db_session, scope, idempotency_key="drill-1")
    assert replay is False
    assert run.kind == "RESTORE_DRILL"
    assert run.status == "FAILED"
    assert run.verification_status == "FAILED"
    assert run.error_summary is not None and "TODO-DECISION(OQ1)" in run.error_summary
    assert run.duration_ms is not None

    replay_run, replay_flag = service.run_restore_drill(
        db_session, scope, idempotency_key="drill-1"
    )
    assert replay_flag is True and replay_run.id == run.id

    events = db_session.execute(
        select(AuditEvent).where(
            AuditEvent.entity == "backup_run", AuditEvent.action == "restore_drill"
        )
    ).scalars().all()
    assert len(events) == 1


def test_restore_drill_passes_with_synthetic_verified_encrypted_backup(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    _env(tmp_path, override_settings)
    result = archive.build_archive(
        database_url=f"sqlite:///{(tmp_path / 'app.sqlite').as_posix()}",
        docs_root=str(tmp_path / "docs"),
        backup_root=str(tmp_path / "backups"),
        app_version="0.1.0",
        alembic_head="0009_backup_run",
    )
    # Synthetic fixture only: in production no run becomes VERIFIED+ENCRYPTED
    # until S-6 encryption is approved and implemented (OQ1 BLOCKED).
    synthetic = BackupRun(
        kind=KIND_BACKUP,
        status=STATUS_VERIFIED,
        started_at=utcnow(),
        encryption_status=ENCRYPTION_ENCRYPTED,
        verification_status="PASSED",
        storage_location=result.path.name,
        checksum_sha256=result.checksum_sha256,
        size_bytes=result.size_bytes,
    )
    db_session.add(synthetic)
    db_session.commit()

    run, _ = service.run_restore_drill(db_session, _scope(), idempotency_key="drill-ok")
    assert run.status == "VERIFIED"
    assert run.verification_status == "PASSED"
    assert run.error_summary is None
    assert run.result_summary is not None
    assert run.result_summary["documents_restored"] == 1
    assert run.result_summary["database_validation"] == "sqlite_integrity_ok"
    assert run.result_summary["integrity"] == "passed"
    assert run.duration_ms is not None and run.duration_ms >= 0
    # live documents untouched
    assert (tmp_path / "docs" / "drill-doc.txt").read_bytes() == b"drill-doc"
