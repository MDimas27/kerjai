"""CSV import: preview, validation, duplicate candidates, idempotent commit (FR-004 AC-4/AC-5)."""

from __future__ import annotations

import csv
import hashlib
import io
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, get_correlation_id
from app.core.models_base import utcnow
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.master_data import models, service

ALLOWED_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "text/plain",
}
ALLOWED_EXTENSIONS = (".csv",)

REQUIRED_COLUMNS: dict[str, set[str]] = {
    "uoms": {"code", "name"},
    "currencies": {"code", "name"},
    "warehouses": {"code", "name"},
    "items": {"code", "name", "base_uom_code"},
    "customers": {"code", "name"},
    "suppliers": {"code", "name"},
    "tax-codes": {"code", "name"},
}
OPTIONAL_COLUMNS: dict[str, set[str]] = {
    "warehouses": {"address"},
    "items": {"description"},
    "customers": {"email", "phone", "address"},
    "suppliers": {"email", "phone", "address"},
}


def _audit(
    db: Session,
    scope: TenantScope,
    *,
    action: str,
    entity_id: str,
    after: dict[str, Any],
) -> None:
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action=action,
            entity="master_import",
            entity_id=entity_id,
            before=None,
            after=after,
            request_id=get_correlation_id(),
            source="api",
        )
    )


def _existing_codes(
    db: Session, scope: TenantScope, resource: str
) -> set[str]:
    cfg = service.get_config(resource)
    stmt = select(cfg.model.code).where(
        cfg.model.workspace_id == scope.workspace_id,
        cfg.model.company_id == scope.company_id,
    )
    return {c.upper() for c in db.execute(stmt).scalars().all()}


def _resolve_uom_code(db: Session, scope: TenantScope, code: str) -> UUID:
    normalized = code.strip().upper()
    uom = db.execute(
        select(models.Uom).where(
            models.Uom.workspace_id == scope.workspace_id,
            models.Uom.company_id == scope.company_id,
            models.Uom.code == normalized,
            models.Uom.status == models.STATUS_ACTIVE,
        )
    ).scalar_one_or_none()
    if uom is None:
        raise AppError(
            "VALIDATION_FAILED",
            f"base_uom_code tidak ditemukan/aktif: {code}",
            422,
            [{"field": "base_uom_code", "issue": "not_found_or_inactive"}],
        )
    return uom.id


def preview_import(
    db: Session,
    scope: TenantScope,
    resource: str,
    filename: str,
    content_type: str | None,
    content: bytes,
) -> models.MasterImportBatch:
    settings = get_settings()
    if resource not in REQUIRED_COLUMNS:
        raise AppError("NOT_FOUND", "Resource tidak mendukung import.", 404)
    if len(content) > settings.max_import_bytes:
        raise AppError("VALIDATION_FAILED", "Ukuran file melebihi batas.", 422)
    if not filename.lower().endswith(ALLOWED_EXTENSIONS) or (
        content_type and content_type.split(";")[0].strip() not in ALLOWED_CONTENT_TYPES
    ):
        raise AppError(
            "VALIDATION_FAILED",
            "File harus CSV yang valid.",
            422,
            [{"field": "file", "issue": "invalid_type"}],
        )
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AppError("VALIDATION_FAILED", "File harus ber-encoding UTF-8.", 422) from exc
    reader = csv.DictReader(io.StringIO(text))
    headers = {h.strip() for h in (reader.fieldnames or []) if h}
    missing = REQUIRED_COLUMNS[resource] - headers
    if missing:
        raise AppError(
            "VALIDATION_FAILED",
            "Kolom wajib tidak ditemukan.",
            422,
            [{"field": m, "issue": "missing_column"} for m in sorted(missing)],
        )

    cfg = service.get_config(resource)
    existing_codes = _existing_codes(db, scope, resource)
    seen_codes: set[str] = set()
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []

    for index, raw in enumerate(reader, start=2):
        if raw is None or all((v or "").strip() == "" for v in raw.values()):
            continue
        cleaned = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
        code = cleaned.get("code", "").upper()
        row_errors: list[dict[str, Any]] = []
        if not code:
            row_errors.append(
                {"row": index, "field": "code", "issue": "required", "value": None}
            )
        else:
            if code in seen_codes:
                err = {
                    "row": index,
                    "field": "code",
                    "issue": "duplicate_code_in_file",
                    "value": code,
                }
                row_errors.append(err)
                duplicates.append(err)
            elif code in existing_codes:
                err = {
                    "row": index,
                    "field": "code",
                    "issue": "duplicate_code_existing",
                    "value": code,
                }
                row_errors.append(err)
                duplicates.append(err)
            seen_codes.add(code)

        payload: dict[str, Any] = {"code": code, "name": cleaned.get("name", "")}
        for column in OPTIONAL_COLUMNS.get(resource, set()):
            if cleaned.get(column):
                payload[column] = cleaned[column]
        if resource == "items":
            try:
                payload["base_uom_id"] = str(
                    _resolve_uom_code(db, scope, cleaned.get("base_uom_code", ""))
                )
            except AppError:
                row_errors.append(
                    {
                        "row": index,
                        "field": "base_uom_code",
                        "issue": "not_found_or_inactive",
                        "value": cleaned.get("base_uom_code"),
                    }
                )
        try:
            service.validate_payload(cfg.create_schema, payload)
        except AppError as exc:
            for detail in exc.details:
                row_errors.append(
                    {
                        "row": index,
                        "field": detail.get("field"),
                        "issue": detail.get("issue"),
                        "value": payload.get(str(detail.get("field"))),
                    }
                )
        if row_errors:
            errors.extend(row_errors)
        else:
            rows.append(payload)

    batch = models.MasterImportBatch(
        workspace_id=scope.workspace_id,
        company_id=scope.company_id,
        resource=resource,
        status="PREVIEWED",
        filename=filename,
        rows=rows,
        errors=errors,
        duplicate_candidates=duplicates,
    )
    db.add(batch)
    db.flush()
    _audit(
        db,
        scope,
        action="import_preview",
        entity_id=str(batch.id),
        after={
            "resource": resource,
            "filename": filename,
            "total_rows": len(rows) + len({e["row"] for e in errors}),
            "errors": len(errors),
        },
    )
    db.commit()
    db.refresh(batch)
    return batch


def preview_summary(batch: models.MasterImportBatch) -> dict[str, Any]:
    error_rows = len({e["row"] for e in batch.errors})
    return {
        "preview_id": batch.id,
        "resource": batch.resource,
        "total_rows": len(batch.rows) + error_rows,
        "valid_rows": len(batch.rows),
        "error_rows": error_rows,
        "errors": batch.errors,
        "duplicate_candidates": batch.duplicate_candidates,
    }


def commit_import(
    db: Session,
    scope: TenantScope,
    resource: str,
    preview_id: UUID,
    idempotency_key: str,
) -> dict[str, Any]:
    if not idempotency_key or not idempotency_key.strip():
        raise AppError(
            "VALIDATION_FAILED",
            "Header Idempotency-Key wajib untuk commit import.",
            422,
            [{"field": "Idempotency-Key", "issue": "required"}],
        )
    key = idempotency_key.strip()

    def _find_batch() -> models.MasterImportBatch | None:
        stmt = select(models.MasterImportBatch).where(
            models.MasterImportBatch.id == preview_id,
            models.MasterImportBatch.workspace_id == scope.workspace_id,
            models.MasterImportBatch.company_id == scope.company_id,
        )
        return db.execute(stmt).scalar_one_or_none()

    batch = _find_batch()
    if batch is None or batch.resource != resource:
        raise AppError("NOT_FOUND", "Preview import tidak ditemukan.", 404)

    if batch.status == "COMMITTED":
        if batch.idempotency_key == key:
            result = dict(batch.result or {})
            result["replayed"] = True
            return result
        raise AppError(
            "IDEMPOTENCY_CONFLICT",
            "Preview ini sudah di-commit dengan idempotency key berbeda.",
            409,
        )

    existing_key = db.execute(
        select(models.MasterImportBatch.id).where(
            models.MasterImportBatch.workspace_id == scope.workspace_id,
            models.MasterImportBatch.company_id == scope.company_id,
            models.MasterImportBatch.idempotency_key == key,
        )
    ).first()
    if existing_key is not None:
        raise AppError(
            "IDEMPOTENCY_CONFLICT",
            "Idempotency-Key sudah digunakan untuk import lain.",
            409,
        )

    if batch.errors:
        raise AppError(
            "VALIDATION_FAILED",
            "Preview masih memiliki error; perbaiki file terlebih dahulu.",
            422,
            batch.errors,
        )

    created_ids: list[str] = []
    try:
        for row in batch.rows:
            obj = service.create_entity(db, scope, resource, row, commit=False)
            created_ids.append(str(obj.id))
        batch.status = "COMMITTED"
        batch.idempotency_key = key
        batch.payload_hash = hashlib.sha256(
            (preview_id.hex + "|" + key).encode("utf-8")
        ).hexdigest()
        batch.committed_at = utcnow()
        result = {
            "preview_id": str(batch.id),
            "status": "COMMITTED",
            "created": len(created_ids),
            "ids": created_ids,
            "idempotency_key": key,
            "replayed": False,
        }
        batch.result = result
        _audit(
            db,
            scope,
            action="import_commit",
            entity_id=str(batch.id),
            after={"resource": resource, "created": len(created_ids), "key": key},
        )
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
