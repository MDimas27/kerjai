"""Authentication dependencies resolved from the server-side session (INV-25)."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import SESSION_COOKIE
from app.core.tenant_context import TenantScope
from app.modules.identity.models import User, UserSession
from app.modules.identity.service import authenticate_token, effective_permissions


def _authenticate(
    request: Request, db: Session
) -> tuple[UserSession, User]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise AppError("UNAUTHENTICATED", "Autentikasi diperlukan.", 401)
    return authenticate_token(db, token)


def get_current_session(
    request: Request, db: Annotated[Session, Depends(get_db)]
) -> tuple[UserSession, User]:
    return _authenticate(request, db)


def get_current_scope(
    request: Request, db: Annotated[Session, Depends(get_db)]
) -> TenantScope:
    session, user = _authenticate(request, db)
    permissions = effective_permissions(db, user, session)
    return TenantScope(
        workspace_id=session.workspace_id,
        company_id=session.company_id,
        branch_id=session.branch_id,
        user_id=user.id,
        permissions=permissions,
        actor_email=user.email,
    )
