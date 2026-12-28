"""Documents API router (FR-090; INV-25/26/29; docs/05)."""

from __future__ import annotations

from typing import Annotated, Any
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, Query, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import permission_guard
from app.core.tenant_context import TenantScope
from app.modules.documents import service
from app.modules.documents.schemas import (
    DocumentDeactivateRequest,
    DocumentRead,
    DocumentUpdate,
    DocumentVersionRead,
)
from app.modules.identity.deps import get_current_scope
from app.shared.pagination import PageParams, meta_for

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])
DbSession = Annotated[Session, Depends(get_db)]


def _guard(code: str):  # type: ignore[no-untyped-def]
    return permission_guard(code, get_current_scope)


@router.post("", response_model=DocumentRead, status_code=201)
def upload_document(
    response: Response,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("document.create"))],
    file: Annotated[UploadFile, File()],
    name: Annotated[str, Form()],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    description: Annotated[str | None, Form()] = None,
    classification: Annotated[str | None, Form()] = None,
) -> DocumentRead:
    # F#1: bounded read (INV-29) - never read unbounded upload into memory.
    limit = get_settings().max_upload_bytes
    data = file.file.read(limit + 1)
    doc, replayed = service.upload_document(
        db,
        scope,
        name=name,
        description=description,
        classification=classification,
        filename=file.filename or "",
        content_type=file.content_type,
        data=data,
        idempotency_key=idempotency_key,
    )
    if replayed:
        response.status_code = 200
    return DocumentRead.model_validate(doc)


@router.get("")
def list_documents(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("document.view"))],
    q: str | None = None,
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
) -> dict[str, Any]:
    items, total = service.list_documents(
        db, scope, q=q, status=status, page=page, page_size=page_size
    )
    filters: dict[str, Any] = {}
    if q:
        filters["q"] = q
    if status:
        filters["status"] = status
    return {
        "data": [DocumentRead.model_validate(d).model_dump(mode="json") for d in items],
        "meta": meta_for(total, PageParams(page=page, page_size=page_size), filters),
    }


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    document_id: UUID,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("document.view"))],
) -> DocumentRead:
    return DocumentRead.model_validate(service.view_document(db, scope, document_id))


@router.get("/{document_id}/versions", response_model=list[DocumentVersionRead])
def list_versions(
    document_id: UUID,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("document.view"))],
) -> list[DocumentVersionRead]:
    return [
        DocumentVersionRead.model_validate(v)
        for v in service.list_versions(db, scope, document_id)
    ]


@router.get("/{document_id}/download")
def download_document(
    document_id: UUID,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("document.export"))],
) -> Response:
    doc, data = service.download_document(db, scope, document_id)
    filename = quote(doc.name)
    return Response(
        content=data,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
            "X-Checksum-SHA256": doc.checksum_sha256,
        },
    )


@router.patch("/{document_id}", response_model=DocumentRead)
def update_document(
    document_id: UUID,
    payload: DocumentUpdate,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("document.update"))],
) -> DocumentRead:
    return DocumentRead.model_validate(
        service.update_metadata(db, scope, document_id, payload)
    )


@router.post("/{document_id}/deactivate", response_model=DocumentRead)
def deactivate_document(
    document_id: UUID,
    payload: DocumentDeactivateRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("document.admin"))],
) -> DocumentRead:
    return DocumentRead.model_validate(
        service.deactivate_document(db, scope, document_id, payload.reason)
    )
