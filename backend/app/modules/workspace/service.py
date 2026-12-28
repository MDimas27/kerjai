"""Workspace use cases (FR-001; ARD §5.3).

Every mutation writes an audit event via the audit module's public service
(FR-100; INV-27). No hard delete path exists (FR-001 AC-5; TODO-DECISION(OD-20)).
"""

from __future__ import annotations

from collections.abc import Mapping
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.models_base import utcnow
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft, SecurityEventDraft
from app.modules.audit.service import AuditService
from app.modules.identity.models import UserSession
from app.modules.workspace.models import (
    STATUS_ACTIVE,
    STATUS_INACTIVE,
    Branch,
    Company,
    Workspace,
)
from app.modules.workspace.repository import (
    BranchRepository,
    CompanyRepository,
    WorkspaceRepository,
)
from app.modules.workspace.schemas import (
    BranchCreate,
    BranchUpdate,
    CompanyCreate,
    CompanyUpdate,
)


def _audit(
    db: Session,
    scope: TenantScope,
    *,
    action: str,
    entity: str,
    entity_id: str,
    before: Mapping[str, object] | None,
    after: Mapping[str, object] | None,
    reason: str | None = None,
) -> None:
    from app.core.errors import get_correlation_id

    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            before=dict(before) if before is not None else None,
            after=dict(after) if after is not None else None,
            reason=reason,
            request_id=get_correlation_id(),
            source="api",
        )
    )


def _company_snapshot(company: Company) -> dict[str, object]:
    return {
        "legal_name": company.legal_name,
        "display_name": company.display_name,
        "base_currency": company.base_currency,
        "timezone": company.timezone,
        "address": company.address,
        "status": company.status,
    }


def get_current_workspace(db: Session, scope: TenantScope) -> Workspace:
    ws = WorkspaceRepository(db).get(scope.workspace_id)
    if ws is None:
        raise AppError("NOT_FOUND", "Workspace tidak ditemukan.", 404)
    return ws


def update_workspace(db: Session, scope: TenantScope, name: str) -> Workspace:
    ws = get_current_workspace(db, scope)
    before = {"name": ws.name}
    ws.name = name
    _audit(
        db,
        scope,
        action="update",
        entity="workspace",
        entity_id=str(ws.id),
        before=before,
        after={"name": name},
    )
    db.commit()
    db.refresh(ws)
    return ws


def _revoke_workspace_sessions(
    db: Session, workspace_id: UUID, company_id: UUID | None = None
) -> None:
    """Revoke active sessions when a tenant is deactivated (FR-001 AC-1)."""

    stmt = (
        update(UserSession)
        .where(
            UserSession.workspace_id == workspace_id,
            UserSession.revoked_at.is_(None),
        )
        .values(revoked_at=utcnow(), revoked_reason="tenant_deactivated")
    )
    if company_id is not None:
        stmt = stmt.where(UserSession.company_id == company_id)
    db.execute(stmt)


def deactivate_workspace(db: Session, scope: TenantScope, reason: str) -> Workspace:
    """FR-001 AC-5: no hard delete; retention/export process pending OD-20.

    TODO-DECISION(OD-20): retention and export process not implemented.
    """

    ws = get_current_workspace(db, scope)
    if ws.status == STATUS_INACTIVE:
        return ws
    ws.status = STATUS_INACTIVE
    _revoke_workspace_sessions(db, ws.id)
    _audit(
        db,
        scope,
        action="deactivate",
        entity="workspace",
        entity_id=str(ws.id),
        before={"status": STATUS_ACTIVE},
        after={"status": STATUS_INACTIVE},
        reason=reason,
    )
    db.commit()
    db.refresh(ws)
    return ws


def operator_reactivate(
    db: Session,
    workspace_id: UUID,
    company_id: UUID | None,
    reason: str,
) -> tuple[Workspace, Company | None]:
    """Operator-only reactivation using bootstrap token (F2).

    Deactivation revokes sessions and blocks login, so reactivation cannot use
    a user session. This path requires the operator bootstrap token and is
    fully audited (source=bootstrap).
    """

    ws = db.get(Workspace, workspace_id)
    if ws is None:
        raise AppError("NOT_FOUND", "Workspace tidak ditemukan.", 404)
    company: Company | None = None
    if company_id is not None:
        company = db.get(Company, company_id)
        if company is None or company.workspace_id != workspace_id:
            raise AppError("NOT_FOUND", "Company tidak ditemukan.", 404)
    before = {
        "workspace_status": ws.status,
        "company_status": company.status if company else None,
    }
    ws.status = STATUS_ACTIVE
    if company is not None:
        company.status = STATUS_ACTIVE
    audit = AuditService(db)
    audit.write(
        AuditEventDraft(
            actor="operator",
            workspace_id=workspace_id,
            company_id=company_id,
            action="reactivate",
            entity="workspace" if company_id is None else "company",
            entity_id=str(company_id or workspace_id),
            before=before,
            after={
                "workspace_status": ws.status,
                "company_status": company.status if company else None,
            },
            reason=reason,
            source="bootstrap",
        )
    )
    audit.write_security(
        SecurityEventDraft(
            event_type="TENANT_REACTIVATED",
            workspace_id=workspace_id,
            company_id=company_id,
            details={"reason": reason, "source": "bootstrap"},
        )
    )
    db.commit()
    db.refresh(ws)
    if company is not None:
        db.refresh(company)
    return ws, company


def list_companies(db: Session, scope: TenantScope) -> list[Company]:
    return CompanyRepository(db).list_for_workspace(scope.workspace_id, scope.company_id)


def get_company(db: Session, scope: TenantScope, company_id: UUID) -> Company:
    if scope.company_id is not None and company_id != scope.company_id:
        # Cross-company access in the same workspace is denied (INV-25; TS-01).
        raise AppError("NOT_FOUND", "Company tidak ditemukan.", 404)
    company = CompanyRepository(db).get(scope.workspace_id, company_id)
    if company is None:
        # Cross-tenant access is denied by scope filter (INV-25; TS-01).
        raise AppError("NOT_FOUND", "Company tidak ditemukan.", 404)
    return company


def create_company(db: Session, scope: TenantScope, data: CompanyCreate) -> Company:
    repo = CompanyRepository(db)
    company = Company(
        workspace_id=scope.workspace_id,
        legal_name=data.legal_name,
        display_name=data.display_name,
        base_currency=data.base_currency,
        timezone=data.timezone,
        address=data.address,
        status=STATUS_ACTIVE,
    )
    repo.add(company)
    _audit(
        db,
        scope,
        action="create",
        entity="company",
        entity_id=str(company.id),
        before=None,
        after=_company_snapshot(company),
    )
    db.commit()
    db.refresh(company)
    return company


def update_company(
    db: Session, scope: TenantScope, company_id: UUID, data: CompanyUpdate
) -> Company:
    company = get_company(db, scope, company_id)
    before = _company_snapshot(company)
    changes = data.model_dump(exclude_unset=True)
    for required_field in ("legal_name", "display_name", "base_currency", "timezone"):
        if required_field in changes and changes[required_field] is None:
            raise AppError(
                "VALIDATION_FAILED",
                "Field wajib tidak boleh null.",
                422,
                [{"field": required_field, "issue": "null_not_allowed"}],
            )
    for field, value in changes.items():
        setattr(company, field, value)
    after = _company_snapshot(company)
    _audit(
        db,
        scope,
        action="update",
        entity="company",
        entity_id=str(company.id),
        before=before,
        after=after,
    )
    db.commit()
    db.refresh(company)
    return company


def deactivate_company(
    db: Session, scope: TenantScope, company_id: UUID, reason: str
) -> Company:
    company = get_company(db, scope, company_id)
    if company.status == STATUS_INACTIVE:
        return company
    company.status = STATUS_INACTIVE
    _revoke_workspace_sessions(db, scope.workspace_id, company.id)
    _audit(
        db,
        scope,
        action="deactivate",
        entity="company",
        entity_id=str(company.id),
        before={"status": STATUS_ACTIVE},
        after={"status": STATUS_INACTIVE},
        reason=reason,
    )
    db.commit()
    db.refresh(company)
    return company


def list_branches(db: Session, scope: TenantScope) -> list[Branch]:
    return BranchRepository(db).list_for_workspace(scope.workspace_id, scope.company_id)


def create_branch(db: Session, scope: TenantScope, data: BranchCreate) -> Branch:
    # Company must belong to the session workspace AND active company scope (INV-25).
    if scope.company_id is not None and data.company_id != scope.company_id:
        raise AppError("TENANT_SCOPE_VIOLATION", "Scope tidak sesuai dengan sesi.", 403)
    company = get_company(db, scope, data.company_id)
    if company.status != STATUS_ACTIVE:
        raise AppError("VALIDATION_FAILED", "Company tidak aktif.", 422)
    branch = Branch(
        workspace_id=scope.workspace_id,
        company_id=company.id,
        name=data.name,
        status=STATUS_ACTIVE,
    )
    BranchRepository(db).add(branch)
    _audit(
        db,
        scope,
        action="create",
        entity="branch",
        entity_id=str(branch.id),
        before=None,
        after={"company_id": str(branch.company_id), "name": branch.name, "status": branch.status},
    )
    db.commit()
    db.refresh(branch)
    return branch


def update_branch(
    db: Session, scope: TenantScope, branch_id: UUID, data: BranchUpdate
) -> Branch:
    branch = BranchRepository(db).get(scope.workspace_id, branch_id, scope.company_id)
    if branch is None:
        raise AppError("NOT_FOUND", "Branch tidak ditemukan.", 404)
    before = {"name": branch.name}
    branch.name = data.name
    _audit(
        db,
        scope,
        action="update",
        entity="branch",
        entity_id=str(branch.id),
        before=before,
        after={"name": branch.name},
    )
    db.commit()
    db.refresh(branch)
    return branch
