"""Authentication dependency (implemented fully in S-5).

At S-4 the router is testable via `app.dependency_overrides[get_current_scope]`.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.core.tenant_context import TenantScope


def get_current_scope(db: Annotated[Session, Depends(get_db)]) -> TenantScope:
    # Placeholder until S-5 wires server-side session lookup.
    raise AppError("UNAUTHENTICATED", "Autentikasi diperlukan.", 401)
