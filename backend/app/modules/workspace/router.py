"""Workspace/Company/Branch API routers (FR-001; INV-25/26; docs/05)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import permission_guard
from app.core.tenant_context import TenantScope
from app.modules.identity.deps import get_current_scope
from app.modules.workspace import service
from app.modules.workspace.schemas import (
    BranchCreate,
    BranchRead,
    BranchUpdate,
    CompanyCreate,
    CompanyRead,
    CompanyUpdate,
    ReasonRequest,
    WorkspaceRead,
    WorkspaceUpdate,
)

router = APIRouter(prefix="/api/v1", tags=["workspace"])
DbSession = Annotated[Session, Depends(get_db)]


def _guard(code: str):  # type: ignore[no-untyped-def]
    return permission_guard(code, get_current_scope)


@router.get("/workspace", response_model=WorkspaceRead)
def get_workspace(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("workspace.view"))],
) -> WorkspaceRead:
    return WorkspaceRead.model_validate(service.get_current_workspace(db, scope))


@router.patch("/workspace", response_model=WorkspaceRead)
def update_workspace(
    payload: WorkspaceUpdate,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("workspace.update"))],
) -> WorkspaceRead:
    return WorkspaceRead.model_validate(service.update_workspace(db, scope, payload.name))


@router.post("/workspace/deactivate", response_model=WorkspaceRead)
def deactivate_workspace(
    payload: ReasonRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("workspace.admin"))],
) -> WorkspaceRead:
    return WorkspaceRead.model_validate(service.deactivate_workspace(db, scope, payload.reason))


@router.post("/workspace/activate", response_model=WorkspaceRead)
def activate_workspace(
    payload: ReasonRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("workspace.admin"))],
) -> WorkspaceRead:
    return WorkspaceRead.model_validate(service.activate_workspace(db, scope, payload.reason))


@router.get("/companies", response_model=list[CompanyRead])
def list_companies(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("company.view"))],
) -> list[CompanyRead]:
    return [CompanyRead.model_validate(c) for c in service.list_companies(db, scope)]


@router.post("/companies", response_model=CompanyRead, status_code=201)
def create_company(
    payload: CompanyCreate,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("company.create"))],
) -> CompanyRead:
    return CompanyRead.model_validate(service.create_company(db, scope, payload))


@router.get("/companies/{company_id}", response_model=CompanyRead)
def get_company(
    company_id: UUID,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("company.view"))],
) -> CompanyRead:
    return CompanyRead.model_validate(service.get_company(db, scope, company_id))


@router.patch("/companies/{company_id}", response_model=CompanyRead)
def update_company(
    company_id: UUID,
    payload: CompanyUpdate,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("company.update"))],
) -> CompanyRead:
    return CompanyRead.model_validate(service.update_company(db, scope, company_id, payload))


@router.post("/companies/{company_id}/deactivate", response_model=CompanyRead)
def deactivate_company(
    company_id: UUID,
    payload: ReasonRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("company.admin"))],
) -> CompanyRead:
    return CompanyRead.model_validate(
        service.deactivate_company(db, scope, company_id, payload.reason)
    )


@router.post("/companies/{company_id}/activate", response_model=CompanyRead)
def activate_company(
    company_id: UUID,
    payload: ReasonRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("company.admin"))],
) -> CompanyRead:
    return CompanyRead.model_validate(
        service.activate_company(db, scope, company_id, payload.reason)
    )


@router.get("/branches", response_model=list[BranchRead])
def list_branches(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("branch.view"))],
) -> list[BranchRead]:
    return [BranchRead.model_validate(b) for b in service.list_branches(db, scope)]


@router.post("/branches", response_model=BranchRead, status_code=201)
def create_branch(
    payload: BranchCreate,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("branch.create"))],
) -> BranchRead:
    return BranchRead.model_validate(service.create_branch(db, scope, payload))


@router.patch("/branches/{branch_id}", response_model=BranchRead)
def update_branch(
    branch_id: UUID,
    payload: BranchUpdate,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("branch.update"))],
) -> BranchRead:
    return BranchRead.model_validate(service.update_branch(db, scope, branch_id, payload))
