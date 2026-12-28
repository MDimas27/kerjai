"""Scope-aware repositories for workspace/company/branch (INV-25)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.workspace.models import Branch, Company, Workspace


class WorkspaceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, workspace_id: UUID) -> Workspace | None:
        return self.db.get(Workspace, workspace_id)


class CompanyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_workspace(
        self, workspace_id: UUID, company_id: UUID | None = None
    ) -> list[Company]:
        stmt = select(Company).where(Company.workspace_id == workspace_id)
        if company_id is not None:
            stmt = stmt.where(Company.id == company_id)
        stmt = stmt.order_by(Company.created_at.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get(self, workspace_id: UUID, company_id: UUID) -> Company | None:
        stmt = select(Company).where(
            Company.workspace_id == workspace_id, Company.id == company_id
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def add(self, company: Company) -> Company:
        self.db.add(company)
        self.db.flush()
        return company


class BranchRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_workspace(
        self, workspace_id: UUID, company_id: UUID | None = None
    ) -> list[Branch]:
        stmt = select(Branch).where(Branch.workspace_id == workspace_id)
        if company_id is not None:
            stmt = stmt.where(Branch.company_id == company_id)
        stmt = stmt.order_by(Branch.created_at.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get(
        self, workspace_id: UUID, branch_id: UUID, company_id: UUID | None = None
    ) -> Branch | None:
        stmt = select(Branch).where(Branch.workspace_id == workspace_id, Branch.id == branch_id)
        if company_id is not None:
            stmt = stmt.where(Branch.company_id == company_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def add(self, branch: Branch) -> Branch:
        self.db.add(branch)
        self.db.flush()
        return branch
