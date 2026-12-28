"""Backup API router (FR-102; INV-25/26/27; docs/05)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import permission_guard
from app.core.tenant_context import TenantScope
from app.modules.backup import service
from app.modules.backup.schemas import BackupRunRead, BackupStatusRead
from app.modules.identity.deps import get_current_scope
from app.shared.pagination import PageParams, meta_for

router = APIRouter(prefix="/api/v1/backup", tags=["backup"])
DbSession = Annotated[Session, Depends(get_db)]


def _guard(code: str):  # type: ignore[no-untyped-def]
    return permission_guard(code, get_current_scope)


@router.get("/status", response_model=BackupStatusRead)
def get_backup_status(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("backup.view"))],
) -> BackupStatusRead:
    return service.get_status(db)


@router.get("/runs")
def list_backup_runs(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("backup.view"))],
    kind: Literal["BACKUP", "RESTORE_DRILL"] | None = None,
    status: Literal["RUNNING", "VERIFIED", "FAILED"] | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
) -> dict[str, Any]:
    items, total = service.list_runs(
        db, kind=kind, status=status, page=page, page_size=page_size
    )
    filters: dict[str, Any] = {}
    if kind:
        filters["kind"] = kind
    if status:
        filters["status"] = status
    return {
        "data": [BackupRunRead.model_validate(run).model_dump(mode="json") for run in items],
        "meta": meta_for(total, PageParams(page=page, page_size=page_size), filters),
    }


@router.post(
    "/runs",
    response_model=BackupRunRead,
    status_code=201,
    responses={200: {"model": BackupRunRead, "description": "Idempotent replay"}},
)
def trigger_backup(
    response: Response,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("backup.run"))],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> BackupRunRead:
    run, replayed = service.run_backup(db, scope, idempotency_key=idempotency_key)
    if replayed:
        response.status_code = 200
    return BackupRunRead.model_validate(run)


@router.post(
    "/restore-drill",
    response_model=BackupRunRead,
    status_code=201,
    responses={200: {"model": BackupRunRead, "description": "Idempotent replay"}},
)
def trigger_restore_drill(
    response: Response,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("backup.run"))],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
) -> BackupRunRead:
    run, replayed = service.run_restore_drill(
        db, scope, idempotency_key=idempotency_key
    )
    if replayed:
        response.status_code = 200
    return BackupRunRead.model_validate(run)
