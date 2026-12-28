"""Uniqueness / numbering helpers (INV-07).

Unique codes are scoped by workspace + company (default safe for OD-04,
TODO-DECISION(Q7) - scope uniqueness to be confirmed by PO).
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError


def normalize_code(code: str) -> str:
    normalized = code.strip().upper()
    if not normalized:
        raise AppError("VALIDATION_FAILED", "Kode wajib diisi.", 422)
    return normalized


def ensure_unique_code(
    db: Session,
    model: Any,
    *,
    workspace_id: UUID,
    company_id: UUID,
    code: str,
    exclude_id: UUID | None = None,
) -> str:
    """Normalize and verify code uniqueness within (workspace_id, company_id)."""

    normalized = normalize_code(code)
    stmt = select(model.id).where(
        model.workspace_id == workspace_id,
        model.company_id == company_id,
        model.code == normalized,
    )
    if exclude_id is not None:
        stmt = stmt.where(model.id != exclude_id)
    if db.execute(stmt).first() is not None:
        raise AppError(
            "DUPLICATE_CODE",
            "Kode sudah digunakan pada scope ini.",
            409,
            [{"field": "code", "issue": "duplicate"}],
        )
    return normalized
