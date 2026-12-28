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
    assert run.error_summary is not None and "belum dikonfigurasi" in run.error_summary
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


def _make_sqlite_db(path: Path) -> None:
    import sqlite3

    conn = sqlite3.connect(path)
    try:
        conn.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO demo (name) VALUES ('x')")
        conn.commit()
    finally:
        conn.close()


def _env_encrypted(tmp_path: Path, override_settings):
    from app.modules.backup import crypto

    db_file = tmp_path / "app.sqlite"
    _make_sqlite_db(db_file)
    docs = tmp_path / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "doc-1.txt").write_bytes(b"hello encrypted backup")
    key_path = crypto.write_key_file(tmp_path / "keys" / "backup.key")
    override_settings(
        KERJAI_BACKUP_ROOT=str(tmp_path / "backups"),
        KERJAI_DOCUMENT_STORAGE_ROOT=str(docs),
        KERJAI_DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        KERJAI_BACKUP_ENCRYPTION_ALGORITHM="aes-256-gcm",
        KERJAI_BACKUP_ENCRYPTION_KEY_PATH=str(key_path),
    )
    return key_path


def test_run_backup_with_encryption_is_verified_encrypted_and_removes_plaintext(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    from app.modules.backup import archive

    _env_encrypted(tmp_path, override_settings)
    run, replay = service.run_backup(db_session, _scope(), idempotency_key="enc-1")
    assert replay is False
    assert run.status == "VERIFIED"
    assert run.encryption_status == "ENCRYPTED"
    assert run.encryption_algorithm == "aes-256-gcm"
    assert run.verification_status == "PASSED"
    assert run.error_summary is None
    assert run.storage_location is not None and run.storage_location.endswith(".enc")
    enc_file = tmp_path / "backups" / run.storage_location
    assert enc_file.is_file()
    assert run.checksum_sha256 == archive.sha256_file(enc_file)
    assert run.size_bytes == enc_file.stat().st_size
    assert enc_file.read_bytes()[:4] != b"\x1f\x8b\x08\x00"
    assert b"manifest.json" not in enc_file.read_bytes()
    assert not (tmp_path / "backups" / run.storage_location.removesuffix(".enc")).exists()
    assert run.result_summary is not None
    assert len(run.result_summary["archive_checksum_sha256"]) == 64
    status = service.get_status(db_session)
    assert status.backup_component_status == "OK"
    health_status, _ = service.get_backup_health(db_session)
    assert health_status == "OK"
    events = db_session.execute(
        select(AuditEvent).where(AuditEvent.action == "backup")
    ).scalars().all()
    assert events[-1].after["encryption_status"] == "ENCRYPTED"
    assert events[-1].after["verification_status"] == "PASSED"


def test_restore_drill_decrypts_encrypted_backup_with_key_recovery_copy(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    import shutil

    key_path = _env_encrypted(tmp_path, override_settings)
    backup, _ = service.run_backup(db_session, _scope(), idempotency_key="enc-drill-1")
    assert backup.status == "VERIFIED"

    recovery_key = tmp_path / "recovery" / "backup-key-copy.key"
    recovery_key.parent.mkdir(parents=True)
    shutil.copy2(key_path, recovery_key)
    override_settings(KERJAI_BACKUP_ENCRYPTION_KEY_PATH=str(recovery_key))

    scope = _scope()
    drill, _ = service.run_restore_drill(db_session, scope, idempotency_key="enc-drill-2")
    assert drill.status == "VERIFIED"
    assert drill.verification_status == "PASSED"
    assert drill.error_summary is None
    assert drill.result_summary is not None
    assert drill.result_summary["decrypted"] is True
    assert drill.result_summary["database_validation"] == "sqlite_integrity_ok"
    assert drill.result_summary["documents_restored"] == 1
    assert drill.result_summary["integrity"] == "passed"
    assert drill.duration_ms is not None and drill.duration_ms >= 0
    assert (tmp_path / "docs" / "doc-1.txt").read_bytes() == b"hello encrypted backup"
    actions = {
        e.action
        for e in db_session.execute(select(AuditEvent)).scalars().all()
    }
    assert {"backup", "restore_drill", "decrypt"} <= actions


def test_restore_drill_with_wrong_key_fails_safely(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    from app.modules.backup import crypto

    _env_encrypted(tmp_path, override_settings)
    service.run_backup(db_session, _scope(), idempotency_key="enc-wrong-1")
    wrong_key = crypto.write_key_file(tmp_path / "keys" / "wrong.key")
    override_settings(KERJAI_BACKUP_ENCRYPTION_KEY_PATH=str(wrong_key))

    drill, _ = service.run_restore_drill(db_session, _scope(), idempotency_key="enc-wrong-2")
    assert drill.status == "FAILED"
    assert drill.verification_status == "FAILED"
    assert drill.error_summary == "Dekripsi arsip backup gagal: key salah atau arsip rusak."
    assert wrong_key.read_text(encoding="ascii").strip() not in drill.error_summary
    decrypt_events = db_session.execute(
        select(AuditEvent).where(AuditEvent.action == "decrypt")
    ).scalars().all()
    assert decrypt_events and decrypt_events[-1].after["status"] == "FAILED"


def test_backup_invalid_encryption_config_fails_safely(
    db_session: Session, override_settings, tmp_path: Path
) -> None:
    _env_encrypted(tmp_path, override_settings)
    override_settings(KERJAI_BACKUP_ENCRYPTION_KEY_PATH=str(tmp_path / "missing.key"))
    run_missing, _ = service.run_backup(db_session, _scope(), idempotency_key="cfg-1")
    assert run_missing.status == "FAILED"
    assert run_missing.storage_location is None
    assert run_missing.error_summary == "File key enkripsi backup tidak ditemukan."

    inside_key = tmp_path / "backups" / "inside.key"
    inside_key.parent.mkdir(parents=True, exist_ok=True)
    inside_key.write_text("00" * 32, encoding="ascii")
    override_settings(KERJAI_BACKUP_ENCRYPTION_KEY_PATH=str(inside_key))
    run_inside, _ = service.run_backup(db_session, _scope(), idempotency_key="cfg-2")
    assert run_inside.status == "FAILED"
    assert run_inside.storage_location is None
    assert "di luar direktori backup" in (run_inside.error_summary or "")

    override_settings(KERJAI_BACKUP_ENCRYPTION_ALGORITHM="rot13")
    run_unknown, _ = service.run_backup(db_session, _scope(), idempotency_key="cfg-3")
    assert run_unknown.status == "FAILED"
    assert run_unknown.storage_location is None
    assert run_unknown.error_summary == "Algoritma enkripsi backup tidak didukung."
