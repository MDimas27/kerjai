"""S-3 integration tests: restore drill service (FR-102 AC-3/AC-4; TS-13)."""

import sqlite3
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.models_base import utcnow
from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.backup import archive, crypto, service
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
    key_path = crypto.write_key_file(tmp_path / "keys" / "backup.key")
    override_settings(
        KERJAI_BACKUP_ROOT=str(tmp_path / "backups"),
        KERJAI_DOCUMENT_STORAGE_ROOT=str(docs),
        KERJAI_DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        KERJAI_BACKUP_ENCRYPTION_ALGORITHM="aes-256-gcm",
        KERJAI_BACKUP_ENCRYPTION_KEY_PATH=str(key_path),
    )
    return key_path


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
    assert run.error_summary == "Belum ada backup terverifikasi+terenkripsi."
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
    key_path = _env(tmp_path, override_settings)
    result = archive.build_archive(
        database_url=f"sqlite:///{(tmp_path / 'app.sqlite').as_posix()}",
        docs_root=str(tmp_path / "docs"),
        backup_root=str(tmp_path / "backups"),
        app_version="0.1.0",
        alembic_head="0009_backup_run",
    )
    enc_path = crypto.encrypt_file(
        result.path,
        result.path.with_name(result.path.name + ".enc"),
        key_path,
        backup_root=tmp_path / "backups",
    )
    result.path.unlink()
    synthetic = BackupRun(
        kind=KIND_BACKUP,
        status=STATUS_VERIFIED,
        started_at=utcnow(),
        encryption_status=ENCRYPTION_ENCRYPTED,
        encryption_algorithm="aes-256-gcm",
        verification_status="PASSED",
        storage_location=enc_path.name,
        checksum_sha256=archive.sha256_file(enc_path),
        size_bytes=enc_path.stat().st_size,
        result_summary={"archive_checksum_sha256": result.checksum_sha256},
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
    assert run.result_summary["decrypted"] is True
    assert run.duration_ms is not None and run.duration_ms >= 0
    actions = {
        e.action
        for e in db_session.execute(select(AuditEvent)).scalars().all()
    }
    assert {"restore_drill", "decrypt"} <= actions
    # live documents untouched
    assert (tmp_path / "docs" / "drill-doc.txt").read_bytes() == b"drill-doc"


def test_restore_drill_requires_checksums_on_backup_row(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    from app.modules.backup import archive

    _env(tmp_path, override_settings)
    backup_root = tmp_path / "backups"
    backup_root.mkdir(parents=True, exist_ok=True)
    dummy = backup_root / "dummy.enc"
    dummy.write_bytes(b"dummy-encrypted-file")

    db_session.add(
        BackupRun(
            kind=KIND_BACKUP,
            status=STATUS_VERIFIED,
            started_at=utcnow(),
            encryption_status=ENCRYPTION_ENCRYPTED,
            encryption_algorithm="aes-256-gcm",
            verification_status="PASSED",
            storage_location=dummy.name,
            checksum_sha256=None,
            result_summary={"archive_checksum_sha256": "a" * 64},
        )
    )
    db_session.commit()
    run1, _ = service.run_restore_drill(db_session, _scope(), idempotency_key="no-enc-cs")
    assert run1.status == "FAILED"
    assert run1.error_summary == "Checksum arsip backup terenkripsi tidak tersedia."

    from app.core.models_base import utcnow as _utcnow

    db_session.add(
        BackupRun(
            kind=KIND_BACKUP,
            status=STATUS_VERIFIED,
            started_at=_utcnow(),
            encryption_status=ENCRYPTION_ENCRYPTED,
            encryption_algorithm="aes-256-gcm",
            verification_status="PASSED",
            storage_location=dummy.name,
            checksum_sha256=archive.sha256_file(dummy),
            result_summary=None,
        )
    )
    db_session.commit()
    run2, _ = service.run_restore_drill(db_session, _scope(), idempotency_key="no-plain-cs")
    assert run2.status == "FAILED"
    assert run2.error_summary == "Checksum arsip backup tidak tersedia untuk restore drill."
