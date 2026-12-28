"""S-2 integration tests: backup service fail-closed + status (FR-102)."""

import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.backup import service
from app.modules.backup.models import BackupRun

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


def _env(tmp_path: Path, override_settings, *, db_name: str = "app.sqlite"):
    db_file = tmp_path / db_name
    db_file.write_bytes(b"sqlite-fixture-bytes")
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "doc-1.txt").write_bytes(b"hello doc")
    override_settings(
        KERJAI_BACKUP_ROOT=str(tmp_path / "backups"),
        KERJAI_DOCUMENT_STORAGE_ROOT=str(docs),
        KERJAI_DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        KERJAI_BACKUP_ENCRYPTION_ALGORITHM="none",
        KERJAI_BACKUP_ENCRYPTION_KEY_PATH="",
    )
    return docs


def test_run_backup_fails_closed_without_encryption_and_is_idempotent(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    _env(tmp_path, override_settings)
    scope = _scope()
    run, replay = service.run_backup(db_session, scope, idempotency_key="key-1")
    assert replay is False
    assert run.kind == "BACKUP"
    assert run.status == "FAILED"
    assert run.encryption_status == "NONE"
    assert run.verification_status == "FAILED"
    assert run.error_summary is not None and "TODO-DECISION(OQ1)" in run.error_summary
    assert run.storage_location is not None
    assert (tmp_path / "backups" / run.storage_location).is_file()
    assert run.checksum_sha256 and len(run.checksum_sha256) == 64
    assert run.duration_ms is not None and run.duration_ms >= 0
    assert run.started_at is not None and run.finished_at is not None

    replay_run, replay_flag = service.run_backup(db_session, scope, idempotency_key="key-1")
    assert replay_flag is True
    assert replay_run.id == run.id
    assert len(db_session.execute(select(BackupRun)).scalars().all()) == 1

    run2, replay2 = service.run_backup(db_session, scope, idempotency_key="key-2")
    assert replay2 is False
    assert run2.id != run.id

    events = db_session.execute(
        select(AuditEvent).where(
            AuditEvent.entity == "backup_run", AuditEvent.action == "backup"
        )
    ).scalars().all()
    assert len(events) == 2
    assert all(e.workspace_id == scope.workspace_id for e in events)


def test_status_and_list_reflect_failed_run_without_rpo_claims(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    _env(tmp_path, override_settings)
    initial = service.get_status(db_session)
    assert initial.backup_component_status == "NOT_CONFIGURED"
    assert initial.last_backup is None

    scope = _scope()
    run, _ = service.run_backup(db_session, scope, idempotency_key="status-1")
    status = service.get_status(db_session)
    assert status.last_backup is not None and status.last_backup.id == run.id
    assert status.backup_component_status == "DEGRADED"
    assert status.last_restore_drill is None

    items, total = service.list_runs(
        db_session, kind="BACKUP", status="FAILED", page=1, page_size=25
    )
    assert total == 1 and items[0].id == run.id
    items2, total2 = service.list_runs(
        db_session, kind="RESTORE_DRILL", status=None, page=1, page_size=25
    )
    assert total2 == 0 and items2 == []

    health_status, detail = service.get_backup_health(db_session)
    assert health_status == "DEGRADED"
    assert "OD-08" in detail


def test_run_backup_with_missing_database_file_is_safe_failure(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    override_settings(
        KERJAI_BACKUP_ROOT=str(tmp_path / "backups"),
        KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path / "docs"),
        KERJAI_DATABASE_URL=f"sqlite:///{(tmp_path / 'missing.db').as_posix()}",
    )
    run, _ = service.run_backup(db_session, _scope(), idempotency_key="missing-1")
    assert run.status == "FAILED"
    assert run.error_summary is not None and "SQLite" in run.error_summary
    assert "password" not in run.error_summary.lower()

def test_status_ok_requires_verified_and_encrypted(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    from app.core.models_base import utcnow
    from app.modules.backup.models import BackupRun

    _env(tmp_path, override_settings)
    db_session.add(
        BackupRun(
            kind="BACKUP",
            status="VERIFIED",
            started_at=utcnow(),
            encryption_status="NONE",
            verification_status="PASSED",
        )
    )
    db_session.commit()
    status = service.get_status(db_session)
    assert status.backup_component_status == "DEGRADED"


def test_concurrent_idempotency_race_replays(
    db_session: Session, override_settings, tmp_path: Path, monkeypatch
) -> None:
    _env(tmp_path, override_settings)
    scope = _scope()
    first, _ = service.run_backup(db_session, scope, idempotency_key="race-key")

    from app.modules.backup.repository import BackupRepository

    original = BackupRepository.get_by_idempotency_key
    calls = {"n": 0}

    def raced(self, key: str):
        calls["n"] += 1
        if calls["n"] == 1:
            return None
        return original(self, key)

    monkeypatch.setattr(BackupRepository, "get_by_idempotency_key", raced)
    replay_run, replay_flag = service.run_backup(
        db_session, scope, idempotency_key="race-key"
    )
    assert replay_flag is True
    assert replay_run.id == first.id
    assert len(db_session.execute(select(BackupRun)).scalars().all()) == 1
