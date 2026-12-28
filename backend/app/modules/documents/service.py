"""Document storage services (FR-090; INV-06/25/27/29; ARD §9.1).

TODO-DECISION(OD-20): deactivate-only; retention_policy/legal_hold are seams.
TODO-DECISION(OD-21): classification is optional metadata only.
TODO-DECISION(Q10): max_upload_bytes / allowed_upload_mimes are config
placeholders until the PO sets production values.
FR-090 AC-3: malware scanning seam (malware_scan_status=NOT_SCANNED).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from io import BytesIO
from typing import BinaryIO
from uuid import UUID

from sqlalchemy.exc import IntegrityError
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


# FR-090 AC-2: lightweight magic-byte check for formats with clear signatures.
MAGIC_PREFIXES: dict[str, tuple[bytes, ...]] = {
    "application/pdf": (b"%PDF-",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
}


def _check_magic_bytes(mime: str, data: bytes) -> None:
    prefixes = MAGIC_PREFIXES.get(mime)
    if prefixes and not data.startswith(prefixes):
        raise AppError(
            "VALIDATION_FAILED",
            "Isi file tidak sesuai dengan tipe yang dideklarasikan.",
            422,
            [{"field": "file", "issue": "content_mismatch"}],
        )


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
    if len(key) > 128:
        raise AppError(
            "VALIDATION_FAILED",
            "Idempotency-Key maksimal 128 karakter.",
            422,
            [{"field": "Idempotency-Key", "issue": "too_long"}],
        )
    clean_name = name.strip()
    if not clean_name:
        raise AppError(
            "VALIDATION_FAILED",
            "Nama dokumen wajib diisi.",
            422,
            [{"field": "name", "issue": "required"}],
        )
    if len(clean_name) > 255:
        raise AppError(
            "VALIDATION_FAILED",
            "Nama dokumen maksimal 255 karakter.",
            422,
            [{"field": "name", "issue": "too_long"}],
        )
    clean_classification = classification.strip() if classification is not None else None
    if clean_classification is not None and len(clean_classification) > 100:
        raise AppError(
            "VALIDATION_FAILED",
            "Klasifikasi maksimal 100 karakter.",
            422,
            [{"field": "classification", "issue": "too_long"}],
        )
    classification = clean_classification or None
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
    if settings.malware_scan_enabled:
        # FR-090 AC-3: no AV engine is integrated in R0; fail closed if enabled.
        raise AppError(
            "MALWARE_SCAN_UNAVAILABLE",
            "Pemindaian malware belum tersedia pada deployment ini.",
            503,
        )
    _check_magic_bytes(mime, data)
    checksum = hashlib.sha256(data).hexdigest()
    # F#2: idempotency payload fingerprint covers every user-supplied field.
    canonical = json.dumps(
        {
            "name": clean_name,
            "filename": filename,
            "mime": mime,
            "checksum": checksum,
            "description": description,
            "classification": classification,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    payload_hash = hashlib.sha256(canonical.encode()).hexdigest()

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
            [
                {
                    "field": "Idempotency-Key",
                    "issue": "conflict",
                    "existing_document_id": str(existing.id),
                }
            ],
        )

    storage = _storage()
    stored = storage.save(BytesIO(data), mime=mime)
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
    except IntegrityError:
        # F#3: race on idempotency key -> clean orphan file and map to conflict/replay.
        db.rollback()
        storage.delete(stored.key)
        raced = repo.find_by_idempotency_key(scope.workspace_id, company_id, key)
        if raced is not None:
            if raced.upload_payload_hash == payload_hash:
                return raced, True
            raise AppError(
                "IDEMPOTENCY_CONFLICT",
                "Idempotency-Key sudah digunakan untuk payload berbeda.",
                409,
                [
                    {
                        "field": "Idempotency-Key",
                        "issue": "conflict",
                        "existing_document_id": str(raced.id),
                    }
                ],
            ) from None
        raise
    except Exception:
        db.rollback()
        storage.delete(stored.key)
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
) -> tuple[Document, BinaryIO]:
    doc = get_document(db, scope, document_id)
    if doc.status != STATUS_ACTIVE:
        raise AppError("NOT_FOUND", "Dokumen tidak ditemukan.", 404)
    try:
        handle = _storage().open(doc.storage_key)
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
    return doc, handle


def update_metadata(
    db: Session, scope: TenantScope, document_id: UUID, data: DocumentUpdate
) -> Document:
    doc = get_document(db, scope, document_id)
    if doc.status != STATUS_ACTIVE:
        raise AppError(
            "STATE_TRANSITION_INVALID",
            "Dokumen nonaktif tidak dapat diubah.",
            409,
        )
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
        stripped_name = str(changes["name"]).strip()
        if not stripped_name:
            raise AppError(
                "VALIDATION_FAILED",
                "Nama dokumen wajib diisi.",
                422,
                [{"field": "name", "issue": "required"}],
            )
        doc.name = stripped_name
    if "description" in changes:
        doc.description = changes["description"]
    if "classification" in changes:
        # TODO-DECISION(OD-21): metadata only, no routing policy.
        classification_value = changes["classification"]
        if classification_value is not None:
            classification_value = str(classification_value).strip() or None
        doc.classification = classification_value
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
    clean_reason = reason.strip()
    if not clean_reason:
        raise AppError(
            "VALIDATION_FAILED",
            "Alasan penonaktifan wajib diisi.",
            422,
            [{"field": "reason", "issue": "required"}],
        )
    if doc.status == STATUS_INACTIVE:
        raise AppError(
            "STATE_TRANSITION_INVALID",
            "Dokumen sudah nonaktif.",
            409,
        )
    before = _doc_snapshot(doc)
    doc.status = STATUS_INACTIVE
    _audit(
        db,
        scope,
        action="deactivate",
        document_id=doc.id,
        before=before,
        after=_doc_snapshot(doc),
        reason=clean_reason,
    )
    db.commit()
    db.refresh(doc)
    return doc
