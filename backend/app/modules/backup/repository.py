"""Backup run repository (FR-102; deployment-level OQ5)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.backup.models import (
    ENCRYPTION_ENCRYPTED,
    KIND_BACKUP,
    STATUS_VERIFIED,
    BackupRun,
)


class BackupRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, run: BackupRun) -> BackupRun:
        self.db.add(run)
        self.db.flush()
        return run

    def get_by_idempotency_key(self, key: str) -> BackupRun | None:
        stmt = select(BackupRun).where(BackupRun.idempotency_key == key)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_runs(
        self,
        *,
        kind: str | None,
        status: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[BackupRun], int]:
        conditions = []
        if kind:
            conditions.append(BackupRun.kind == kind)
        if status:
            conditions.append(BackupRun.status == status)
        total_stmt = select(func.count(BackupRun.id))
        stmt = select(BackupRun)
        if conditions:
            total_stmt = total_stmt.where(*conditions)
            stmt = stmt.where(*conditions)
        total = int(self.db.execute(total_stmt).scalar_one())
        stmt = (
            stmt.order_by(BackupRun.started_at.desc(), BackupRun.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.execute(stmt).scalars().all()), total

    def latest(self, kind: str) -> BackupRun | None:
        stmt = (
            select(BackupRun)
            .where(BackupRun.kind == kind)
            .order_by(BackupRun.started_at.desc(), BackupRun.id.desc())
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def latest_verified_encrypted_backup(self) -> BackupRun | None:
        stmt = (
            select(BackupRun)
            .where(
                BackupRun.kind == KIND_BACKUP,
                BackupRun.status == STATUS_VERIFIED,
                BackupRun.encryption_status == ENCRYPTION_ENCRYPTED,
            )
            .order_by(BackupRun.started_at.desc(), BackupRun.id.desc())
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()
