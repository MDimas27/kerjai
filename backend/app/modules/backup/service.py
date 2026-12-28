"""Backup services (FR-102; US-072; INV-27/28/33; ARD §12.4).

Fail-closed encryption policy (TODO-DECISION(OQ1)): no backup is marked
VERIFIED until encrypted + verified. RPO/RTO targets and schedule are NOT
defined here (OD-08) - only actual measured durations are stored.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, get_correlation_id
from app.core.models_base import utcnow
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.backup import archive
from app.modules.backup.drill import restore_archive_isolated
from app.modules.backup.models import (
    ENCRYPTION_ENCRYPTED,
    ENCRYPTION_NONE,
    KIND_BACKUP,
    KIND_RESTORE_DRILL,
    STATUS_FAILED,
    STATUS_RUNNING,
    STATUS_VERIFIED,
    VERIFICATION_FAILED,
    VERIFICATION_PASSED,
    VERIFICATION_PENDING,
    BackupRun,
)
from app.modules.backup.repository import BackupRepository
from app.modules.backup.schemas import BackupRunRead, BackupStatusRead
from app.modules.backup.verify import verify_archive


def _safe_rollback(db: Session) -> None:
    try:
        db.rollback()
    except Exception:
        pass


def _alembic_head(db: Session) -> str | None:
    try:
        row = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).first()
        return str(row[0]) if row is not None else None
    except Exception:
        _safe_rollback(db)
        return None


def _error_text(exc: Exception) -> str:
    if isinstance(exc, archive.BackupError):
        return exc.safe_message
    # Never leak internal exception text (may contain URLs/secrets) - INV-28.
    return "Operasi backup gagal; lihat log server untuk detail ter-redaksi."


def _finish(
    run: BackupRun,
    *,
    started: datetime,
    status: str,
    verification_status: str,
    verification_detail: str | None = None,
    error_summary: str | None = None,
    result_summary: dict[str, object] | None = None,
) -> None:
    finished = utcnow()
    run.status = status
    run.finished_at = finished
    run.duration_ms = max(0, int((finished - started).total_seconds() * 1000))
    run.verification_status = verification_status
    run.verification_detail = verification_detail
    run.error_summary = error_summary
    run.result_summary = result_summary


def _audit(
    db: Session,
    scope: TenantScope,
    *,
    action: str,
    run: BackupRun,
    status: str,
    extra: Mapping[str, object] | None = None,
) -> None:
    after: dict[str, object] = {
        "kind": run.kind,
        "status": status,
        "verification_status": run.verification_status,
        "encryption_status": run.encryption_status,
    }
    if extra:
        after.update(dict(extra))
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action=action,
            entity="backup_run",
            entity_id=str(run.id),
            before=None,
            after=after,
            request_id=get_correlation_id(),
            source="api",
        )
    )


def _validate_idempotency_key(key: str) -> str:
    clean = key.strip()
    if not clean:
        raise AppError(
            "VALIDATION_FAILED",
            "Header Idempotency-Key wajib untuk aksi backup.",
            422,
            [{"field": "Idempotency-Key", "issue": "required"}],
        )
    if len(clean) > 128:
        raise AppError(
            "VALIDATION_FAILED",
            "Idempotency-Key maksimal 128 karakter.",
            422,
            [{"field": "Idempotency-Key", "issue": "too_long"}],
        )
    return clean


def _scope_matches(run: BackupRun, scope: TenantScope) -> bool:
    return run.workspace_id == scope.workspace_id and run.company_id == scope.company_id


def _conflict() -> AppError:
    return AppError(
        "IDEMPOTENCY_CONFLICT",
        "Idempotency-Key sudah digunakan untuk operasi/scope lain.",
        409,
        [{"field": "Idempotency-Key", "issue": "conflict"}],
    )


def _replay_or_conflict(
    existing: BackupRun, kind: str, scope: TenantScope
) -> tuple[BackupRun, bool]:
    if existing.kind != kind or not _scope_matches(existing, scope):
        raise _conflict()
    return existing, True


def run_backup(
    db: Session, scope: TenantScope, *, idempotency_key: str
) -> tuple[BackupRun, bool]:
    """Create backup archive; fail-closed until encryption is implemented (OQ1)."""

    key = _validate_idempotency_key(idempotency_key)
    repo = BackupRepository(db)
    existing = repo.get_by_idempotency_key(key)
    if existing is not None:
        return _replay_or_conflict(existing, KIND_BACKUP, scope)

    settings = get_settings()
    # Resolve alembic head BEFORE creating the run so a failed metadata query
    # (which triggers a rollback) cannot discard the pending BackupRun row.
    alembic_head = _alembic_head(db)
    started = utcnow()
    run = BackupRun(
        kind=KIND_BACKUP,
        status=STATUS_RUNNING,
        started_at=started,
        encryption_status=ENCRYPTION_NONE,
        verification_status=VERIFICATION_PENDING,
        idempotency_key=key,
        workspace_id=scope.workspace_id,
        company_id=scope.company_id,
        actor_user_id=scope.user_id,
        request_id=get_correlation_id(),
        source="api",
    )
    try:
        repo.add(run)
    except IntegrityError:
        # F-06: concurrent duplicate key -> replay or IDEMPOTENCY_CONFLICT.
        db.rollback()
        raced = repo.get_by_idempotency_key(key)
        if raced is not None:
            return _replay_or_conflict(raced, KIND_BACKUP, scope)
        raise _conflict() from None

    try:
        result = archive.build_archive(
            database_url=settings.database_url,
            docs_root=settings.document_storage_root,
            backup_root=settings.backup_root,
            app_version=settings.app_version,
            alembic_head=alembic_head,
        )
    except Exception as exc:
        _finish(
            run,
            started=started,
            status=STATUS_FAILED,
            verification_status=VERIFICATION_FAILED,
            verification_detail="Backup gagal dibuat.",
            error_summary=_error_text(exc),
        )
    else:
        run.storage_location = result.path.name
        run.size_bytes = result.size_bytes
        run.checksum_sha256 = result.checksum_sha256
        algorithm = settings.backup_encryption_algorithm.strip().lower()
        key_path = settings.backup_encryption_key_path.strip()
        if algorithm in ("", "none") or not key_path:
            # FR-102 AC-1/AC-6 + INV-28: fail closed; raw archive kept for operator.
            _finish(
                run,
                started=started,
                status=STATUS_FAILED,
                verification_status=VERIFICATION_FAILED,
                verification_detail="Verifikasi tidak dijalankan karena backup belum terenkripsi.",
                error_summary=(
                    "Enkripsi backup belum dikonfigurasi (TODO-DECISION(OQ1)); "
                    "backup tidak dianggap berhasil."
                ),
            )
        else:
            # TODO-DECISION(OQ1): S-6 encryption is BLOCKED until PO decides;
            # fail closed instead of creating plaintext "verified" backups.
            _finish(
                run,
                started=started,
                status=STATUS_FAILED,
                verification_status=VERIFICATION_FAILED,
                verification_detail="Enkripsi backup belum diimplementasikan.",
                error_summary=(
                    "Algoritma enkripsi backup belum diimplementasikan (TODO-DECISION(OQ1))."
                ),
            )

    _audit(
        db,
        scope,
        action="backup",
        run=run,
        status=run.status,
        extra={
            "size_bytes": run.size_bytes,
            "duration_ms": run.duration_ms,
            "storage_location": run.storage_location,
        },
    )
    db.commit()
    db.refresh(run)
    return run, False


def run_restore_drill(
    db: Session, scope: TenantScope, *, idempotency_key: str
) -> tuple[BackupRun, bool]:
    """Isolated restore drill (FR-102 AC-3/AC-4; US-072; TS-13).

    Requires a VERIFIED + ENCRYPTED backup; until OQ1/S-6 is decided that
    prerequisite never exists, so the drill fails closed with a safe message.
    """

    key = _validate_idempotency_key(idempotency_key)
    repo = BackupRepository(db)
    existing = repo.get_by_idempotency_key(key)
    if existing is not None:
        return _replay_or_conflict(existing, KIND_RESTORE_DRILL, scope)

    settings = get_settings()
    started = utcnow()
    run = BackupRun(
        kind=KIND_RESTORE_DRILL,
        status=STATUS_RUNNING,
        started_at=started,
        encryption_status=ENCRYPTION_NONE,
        verification_status=VERIFICATION_PENDING,
        idempotency_key=key,
        workspace_id=scope.workspace_id,
        company_id=scope.company_id,
        actor_user_id=scope.user_id,
        request_id=get_correlation_id(),
        source="api",
    )
    try:
        repo.add(run)
    except IntegrityError:
        db.rollback()
        raced = repo.get_by_idempotency_key(key)
        if raced is not None:
            return _replay_or_conflict(raced, KIND_RESTORE_DRILL, scope)
        raise _conflict() from None

    backup = repo.latest_verified_encrypted_backup()
    if backup is None:
        _finish(
            run,
            started=started,
            status=STATUS_FAILED,
            verification_status=VERIFICATION_FAILED,
            verification_detail="Prasyarat restore drill tidak terpenuhi.",
            error_summary=(
                "Belum ada backup terverifikasi+terenkripsi "
                "(enkripsi pending — TODO-DECISION(OQ1))."
            ),
        )
    else:
        archive_path = Path(settings.backup_root) / str(backup.storage_location)
        try:
            ok, detail = verify_archive(archive_path, backup.checksum_sha256)
        except Exception:
            ok, detail = False, "Verifikasi arsip backup gagal dibaca."
        if not ok:
            _finish(
                run,
                started=started,
                status=STATUS_FAILED,
                verification_status=VERIFICATION_FAILED,
                verification_detail=detail,
                error_summary="Verifikasi arsip backup untuk restore drill gagal.",
            )
        else:
            try:
                summary = restore_archive_isolated(archive_path)
            except Exception as exc:
                _finish(
                    run,
                    started=started,
                    status=STATUS_FAILED,
                    verification_status=VERIFICATION_FAILED,
                    verification_detail="Restore drill gagal.",
                    error_summary=_error_text(exc),
                )
            else:
                _finish(
                    run,
                    started=started,
                    status=STATUS_VERIFIED,
                    verification_status=VERIFICATION_PASSED,
                    verification_detail="Restore drill terisolasi lulus.",
                    result_summary=summary,
                )

    _audit(
        db,
        scope,
        action="restore_drill",
        run=run,
        status=run.status,
        extra={
            "backup_run_id": str(backup.id) if backup is not None else None,
            "duration_ms": run.duration_ms,
        },
    )
    db.commit()
    db.refresh(run)
    return run, False


def get_status(db: Session) -> BackupStatusRead:
    repo = BackupRepository(db)
    last_backup = repo.latest(KIND_BACKUP)
    last_drill = repo.latest(KIND_RESTORE_DRILL)
    if last_backup is None:
        component = "NOT_CONFIGURED"
    elif (
        last_backup.status == STATUS_VERIFIED
        and last_backup.encryption_status == ENCRYPTION_ENCRYPTED
    ):
        component = "OK"
    else:
        component = "DEGRADED"
    return BackupStatusRead(
        last_backup=BackupRunRead.model_validate(last_backup) if last_backup else None,
        last_restore_drill=BackupRunRead.model_validate(last_drill) if last_drill else None,
        backup_component_status=component,
    )


def get_backup_health(db: Session) -> tuple[str, str]:
    """Health status without RPO thresholds (OD-08; INV-33)."""

    repo = BackupRepository(db)
    latest = repo.latest(KIND_BACKUP)
    if latest is None:
        return (
            "NOT_CONFIGURED",
            "Belum ada backup tercatat (TODO-DECISION(OD-08)).",
        )
    if latest.status == STATUS_VERIFIED and latest.encryption_status == ENCRYPTION_ENCRYPTED:
        return ("OK", "Backup terverifikasi terakhir tersedia.")
    return (
        "DEGRADED",
        "Backup terakhir tidak terverifikasi/gagal (TODO-DECISION(OD-08)).",
    )


def list_runs(
    db: Session,
    *,
    kind: str | None,
    status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[BackupRun], int]:
    return BackupRepository(db).list_runs(
        kind=kind, status=status, page=page, page_size=page_size
    )
