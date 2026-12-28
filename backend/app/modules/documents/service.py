"""Document storage services (FR-090; INV-06/25/27/29; ARD §9.1).

TODO-DECISION(OD-20): deactivate-only; retention_policy/legal_hold are seams.
TODO-DECISION(OD-21): classification is optional metadata only.
TODO-DECISION(Q10): max_upload_bytes / allowed_upload_mimes are config
placeholders until the PO sets production values.
FR-090 AC-3: malware scanning seam (malware_scan_status=NOT_SCANNED).
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from io import BytesIO
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, get_correlation_id
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.documents.models import (
    MALWARE_NOT_SCANNED,
    STATUS_ACTIVE,
    STATUS_INACTIVE,
    Document,
    DocumentVersion,
)
from app.modules.documents.repository import DocumentsRepository
from app.modules.documents.schemas import DocumentUpdate
from app.modules.documents.storage import LocalDiskStorage


def _storage() -> LocalDiskStorage:
    return LocalDiskStorage(get_settings().document_storage_root)


def _company_id(scope: TenantScope) -> UUID:
    if scope.company_id is None:
        raise AppError("TENANT_SCOPE_VIOLATION", "Scope company tidak tersedia.", 403)
    return scope.company_id


def _normalize_mime(content_type: str | None) -> str:
    return (content_type or "").split(";")[0].strip().lower()


def _audit(
    db: Session,
    scope: TenantScope,
    *,
    action: str,
    document_id: UUID,
    before: Mapping[str, object] | None = None,
    after: Mapping[str, object] | None = None,
    reason: str | None = None,
) -> None:
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action=action,
            entity="document",
            entity_id=str(document_id),
            before=dict(before) if before is not None else None,
            after=dict(after) if after is not None else None,
            reason=reason,
            request_id=get_correlation_id(),
            source="api",
        )
    )


def _doc_snapshot(doc: Document) -> dict[str, object]:
    return {
        "name": doc.name,
        "description": doc.description,
        "classification": doc.classification,
        "status": doc.status,
    }


def upload_document(
    db: Session,
    scope: TenantScope,
    *,
    name: str,
    description: str | None,
    classification: str | None,
    filename: str,
    content_type: str | None,
    data: bytes,
    idempotency_key: str,
) -> tuple[Document, bool]:
    """Create a document; requires Idempotency-Key (FR-090; INV-06; docs/05 §2)."""

    key = idempotency_key.strip()
    if not key:
        raise AppError(
            "VALIDATION_FAILED",
            "Header Idempotency-Key wajib untuk upload dokumen.",
            422,
            [{"field": "Idempotency-Key", "issue": "required"}],
        )
    clean_name = name.strip()
    if not clean_name:
        raise AppError(
            "VALIDATION_FAILED",
            "Nama dokumen wajib diisi.",
            422,
            [{"field": "name", "issue": "required"}],
        )
    settings = get_settings()
    mime = _normalize_mime(content_type)
    if mime not in settings.allowed_upload_mime_set:
        raise AppError(
            "VALIDATION_FAILED",
            "Tipe file tidak diizinkan.",
            422,
            [{"field": "file", "issue": "mime_not_allowed"}],
        )
    if not data:
        raise AppError(
            "VALIDATION_FAILED",
            "File kosong tidak diizinkan.",
            422,
            [{"field": "file", "issue": "empty"}],
        )
    if len(data) > settings.max_upload_bytes:
        raise AppError(
            "VALIDATION_FAILED",
            "Ukuran file melebihi batas.",
            422,
            [{"field": "file", "issue": "too_large"}],
        )
    checksum = hashlib.sha256(data).hexdigest()
    payload_hash = hashlib.sha256(
        f"{clean_name}|{filename}|{mime}|{checksum}".encode()
    ).hexdigest()

    company_id = _company_id(scope)
    repo = DocumentsRepository(db)
    existing = repo.find_by_idempotency_key(scope.workspace_id, company_id, key)
    if existing is not None:
        if existing.upload_payload_hash == payload_hash:
            return existing, True
        raise AppError(
            "IDEMPOTENCY_CONFLICT",
            "Idempotency-Key sudah digunakan untuk payload berbeda.",
            409,
        )

    stored = _storage().save(BytesIO(data), mime=mime)
    try:
        doc = Document(
            workspace_id=scope.workspace_id,
            company_id=company_id,
            branch_id=scope.branch_id,
            name=clean_name,
            description=description,
            mime_type=mime,
            size_bytes=stored.size_bytes,
            checksum_sha256=stored.checksum_sha256,
            storage_key=stored.key,
            version=1,
            status=STATUS_ACTIVE,
            classification=classification,
            malware_scan_status=MALWARE_NOT_SCANNED,
            upload_idempotency_key=key,
            upload_payload_hash=payload_hash,
            uploaded_by=scope.user_id,
            source="api",
        )
        repo.add(doc)
        repo.add_version(
            DocumentVersion(
                document_id=doc.id,
                version=1,
                storage_key=stored.key,
                size_bytes=stored.size_bytes,
                checksum_sha256=stored.checksum_sha256,
                mime_type=mime,
                created_by=scope.user_id,
            )
        )
        _audit(
            db,
            scope,
            action="upload",
            document_id=doc.id,
            after={
                "name": doc.name,
                "mime_type": doc.mime_type,
                "size_bytes": doc.size_bytes,
                "checksum_sha256": doc.checksum_sha256,
                "version": doc.version,
                "malware_scan_status": doc.malware_scan_status,
            },
        )
        db.commit()
        db.refresh(doc)
        return doc, False
    except Exception:
        db.rollback()
        raise


def list_documents(
    db: Session,
    scope: TenantScope,
    *,
    q: str | None,
    status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[Document], int]:
    return DocumentsRepository(db).list_documents(
        scope.workspace_id,
        _company_id(scope),
        q=q,
        status=status,
        page=page,
        page_size=page_size,
    )


def get_document(db: Session, scope: TenantScope, document_id: UUID) -> Document:
    doc = DocumentsRepository(db).get(
        scope.workspace_id, _company_id(scope), document_id
    )
    if doc is None:
        raise AppError("NOT_FOUND", "Dokumen tidak ditemukan.", 404)
    return doc


def view_document(db: Session, scope: TenantScope, document_id: UUID) -> Document:
    doc = get_document(db, scope, document_id)
    _audit(
        db,
        scope,
        action="view",
        document_id=doc.id,
        after={"name": doc.name, "version": doc.version},
    )
    db.commit()
    return doc


def list_versions(db: Session, scope: TenantScope, document_id: UUID) -> list[DocumentVersion]:
    doc = get_document(db, scope, document_id)
    return DocumentsRepository(db).list_versions(doc.id)


def download_document(
    db: Session, scope: TenantScope, document_id: UUID
) -> tuple[Document, bytes]:
    doc = get_document(db, scope, document_id)
    if doc.status != STATUS_ACTIVE:
        raise AppError("NOT_FOUND", "Dokumen tidak ditemukan.", 404)
    try:
        with _storage().open(doc.storage_key) as handle:
            data = handle.read()
    except (FileNotFoundError, ValueError) as exc:
        raise AppError("NOT_FOUND", "File dokumen tidak ditemukan.", 404) from exc
    # FR-090 AC-6: audit download (default safe: all downloads audited).
    _audit(
        db,
        scope,
        action="download",
        document_id=doc.id,
        after={
            "name": doc.name,
            "size_bytes": doc.size_bytes,
            "checksum_sha256": doc.checksum_sha256,
        },
    )
    db.commit()
    return doc, data


def update_metadata(
    db: Session, scope: TenantScope, document_id: UUID, data: DocumentUpdate
) -> Document:
    doc = get_document(db, scope, document_id)
    changes = data.model_dump(exclude_unset=True)
    if "name" in changes and changes["name"] is None:
        raise AppError(
            "VALIDATION_FAILED",
            "Nama dokumen tidak boleh null.",
            422,
            [{"field": "name", "issue": "null_not_allowed"}],
        )
    before = _doc_snapshot(doc)
    if "name" in changes:
        doc.name = str(changes["name"]).strip()
    if "description" in changes:
        doc.description = changes["description"]
    if "classification" in changes:
        # TODO-DECISION(OD-21): metadata only, no routing policy.
        doc.classification = changes["classification"]
    _audit(
        db,
        scope,
        action="update",
        document_id=doc.id,
        before=before,
        after=_doc_snapshot(doc),
    )
    db.commit()
    db.refresh(doc)
    return doc


def deactivate_document(
    db: Session, scope: TenantScope, document_id: UUID, reason: str
) -> Document:
    """Soft deactivate only; no DELETE (FR-090 AC-5; TODO-DECISION(OD-20))."""

    doc = get_document(db, scope, document_id)
    if doc.status == STATUS_INACTIVE:
        return doc
    before = _doc_snapshot(doc)
    doc.status = STATUS_INACTIVE
    _audit(
        db,
        scope,
        action="deactivate",
        document_id=doc.id,
        before=before,
        after=_doc_snapshot(doc),
        reason=reason,
    )
    db.commit()
    db.refresh(doc)
    return doc
