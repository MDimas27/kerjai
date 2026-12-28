"""Scope-aware document repository (INV-25; FR-090)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.documents.models import Document, DocumentVersion


class DocumentsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_documents(
        self,
        workspace_id: UUID,
        company_id: UUID,
        *,
        q: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> tuple[list[Document], int]:
        conditions = [
            Document.workspace_id == workspace_id,
            Document.company_id == company_id,
        ]
        if status:
            conditions.append(Document.status == status)
        if q:
            like = f"%{q.lower()}%"
            conditions.append(func.lower(Document.name).like(like))
        total = int(
            self.db.execute(select(func.count(Document.id)).where(*conditions)).scalar_one()
        )
        stmt = (
            select(Document)
            .where(*conditions)
            .order_by(Document.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.execute(stmt).scalars().all()), total

    def get(
        self, workspace_id: UUID, company_id: UUID, document_id: UUID
    ) -> Document | None:
        stmt = select(Document).where(
            Document.id == document_id,
            Document.workspace_id == workspace_id,
            Document.company_id == company_id,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def find_by_idempotency_key(
        self, workspace_id: UUID, company_id: UUID, key: str
    ) -> Document | None:
        stmt = select(Document).where(
            Document.workspace_id == workspace_id,
            Document.company_id == company_id,
            Document.upload_idempotency_key == key,
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def add(self, document: Document) -> Document:
        self.db.add(document)
        self.db.flush()
        return document

    def add_version(self, version: DocumentVersion) -> DocumentVersion:
        self.db.add(version)
        self.db.flush()
        return version

    def list_versions(self, document_id: UUID) -> list[DocumentVersion]:
        stmt = (
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version.desc())
        )
        return list(self.db.execute(stmt).scalars().all())
