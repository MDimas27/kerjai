"""Auth & user management routers (FR-002 AC-1; FR-003; INV-25/26)."""

from __future__ import annotations

import secrets
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.permissions import permission_guard
from app.core.security import clear_session_cookies, set_session_cookies
from app.core.tenant_context import TenantScope
from app.modules.identity import rbac, service
from app.modules.identity.deps import get_current_scope, get_current_session
from app.modules.identity.models import User, UserSession
from app.modules.identity.permission_registry import all_permissions
from app.modules.identity.repository import MembershipRepository
from app.modules.identity.schemas import (
    AcceptInviteRequest,
    BootstrapRequest,
    BootstrapResponse,
    LoginRequest,
    LoginResponse,
    MembershipRead,
    MeResponse,
    ReactivateRequest,
    ReactivateResponse,
    RoleAssignmentRead,
    RoleAssignmentRequest,
    RoleRead,
    UserInviteRequest,
    UserInviteResponse,
    UserRead,
    UserStatusRequest,
    WorkspaceSelectionRequest,
)
from app.modules.workspace.repository import CompanyRepository, WorkspaceRepository

auth_router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
identity_router = APIRouter(prefix="/api/v1/identity", tags=["identity"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentAuth = Annotated[tuple[UserSession, User], Depends(get_current_session)]


def _guard(code: str):  # type: ignore[no-untyped-def]
    return permission_guard(code, get_current_scope)


def _memberships_payload(db: Session, user: User) -> list[MembershipRead]:
    out: list[MembershipRead] = []
    ws_repo = WorkspaceRepository(db)
    co_repo = CompanyRepository(db)
    for m in MembershipRepository(db).list_active_for_user(user.id):
        ws = ws_repo.get(m.workspace_id)
        co = co_repo.get(m.workspace_id, m.company_id) if m.company_id else None
        # N-3: only expose memberships whose workspace/company are active.
        if ws is None or ws.status != "ACTIVE":
            continue
        if m.company_id is not None and (co is None or co.status != "ACTIVE"):
            continue
        out.append(
            MembershipRead(
                workspace_id=m.workspace_id,
                workspace_name=ws.name if ws else "",
                company_id=m.company_id,
                company_display_name=co.display_name if co else None,
                status=m.status,
            )
        )
    return out


def _me_payload(db: Session, session: UserSession, user: User) -> MeResponse:
    ws_repo = WorkspaceRepository(db)
    co_repo = CompanyRepository(db)
    ws = ws_repo.get(session.workspace_id)
    co = co_repo.get(session.workspace_id, session.company_id) if session.company_id else None
    perms = service.effective_permissions(db, user, session)
    return MeResponse(
        user=UserRead.model_validate(user),
        workspace_id=session.workspace_id,
        workspace_name=ws.name if ws else None,
        company_id=session.company_id,
        company_display_name=co.display_name if co else None,
        permissions=sorted(perms),
        csrf_token=session.csrf_token,
        mfa_required=rbac.requires_mfa(db, user.id, session),
        mfa_enforced=False,
    )


@auth_router.post("/setup/bootstrap", response_model=BootstrapResponse, status_code=201)
def bootstrap(
    payload: BootstrapRequest,
    db: DbSession,
    x_bootstrap_token: Annotated[str | None, Header(alias="X-Bootstrap-Token")] = None,
) -> BootstrapResponse:
    user = service.bootstrap(db, x_bootstrap_token or "", payload)
    membership = MembershipRepository(db).list_active_for_user(user.id)[0]
    return BootstrapResponse(
        workspace_id=membership.workspace_id,
        company_id=membership.company_id or UUID(int=0),
        user_id=user.id,
        email=user.email,
    )


@auth_router.post("/setup/reactivate", response_model=ReactivateResponse)
def reactivate_tenant(
    payload: ReactivateRequest,
    db: DbSession,
    x_bootstrap_token: Annotated[str | None, Header(alias="X-Bootstrap-Token")] = None,
) -> ReactivateResponse:
    """Operator-only reactivation (F2) - deactivation blocks all user sessions."""

    settings = get_settings()
    if not settings.bootstrap_token or not secrets.compare_digest(
        x_bootstrap_token or "", settings.bootstrap_token
    ):
        raise AppError("FORBIDDEN", "Operasi operator tidak tersedia.", 403)
    from app.modules.workspace import service as workspace_service

    ws, company = workspace_service.operator_reactivate(
        db, payload.workspace_id, payload.company_id, payload.reason
    )
    return ReactivateResponse(
        workspace_status=ws.status,
        company_status=company.status if company is not None else None,
    )


@auth_router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, response: Response, db: DbSession) -> LoginResponse:
    result = service.login(db, payload)
    set_session_cookies(response, result.raw_token, result.session.csrf_token)
    return LoginResponse(
        user=UserRead.model_validate(result.user),
        memberships=_memberships_payload(db, result.user),
        csrf_token=result.session.csrf_token,
    )


@auth_router.post("/logout")
def logout(response: Response, db: DbSession, auth: CurrentAuth) -> dict[str, str]:
    session, user = auth
    service.logout(db, session, user)
    clear_session_cookies(response)
    return {"status": "ok"}


@auth_router.post("/refresh", response_model=MeResponse)
def refresh(response: Response, db: DbSession, auth: CurrentAuth) -> MeResponse:
    session, user = auth
    new_session, raw_token = service.rotate_session(db, session, user)
    set_session_cookies(response, raw_token, new_session.csrf_token)
    return _me_payload(db, new_session, user)


@auth_router.get("/me", response_model=MeResponse)
def me(db: DbSession, auth: CurrentAuth) -> MeResponse:
    session, user = auth
    return _me_payload(db, session, user)


@auth_router.post("/workspace-selection", response_model=MeResponse)
def workspace_selection(
    payload: WorkspaceSelectionRequest, db: DbSession, auth: CurrentAuth
) -> MeResponse:
    session, user = auth
    updated = service.select_workspace(
        db, session, user, payload.workspace_id, payload.company_id
    )
    return _me_payload(db, updated, user)


@auth_router.post("/accept-invite", response_model=UserRead)
def accept_invite(payload: AcceptInviteRequest, db: DbSession) -> UserRead:
    user = service.accept_invite(db, payload)
    return UserRead.model_validate(user)


@identity_router.get("/users", response_model=list[UserRead])
def list_users(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("user.view"))],
) -> list[UserRead]:
    return [UserRead.model_validate(u) for u in service.list_users(db, scope)]


@identity_router.post("/users", response_model=UserInviteResponse, status_code=201)
def invite_user(
    payload: UserInviteRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("user.create"))],
) -> UserInviteResponse:
    if payload.role_codes and "role.admin" not in scope.permissions:
        raise AppError(
            "PERMISSION_DENIED", "Anda tidak memiliki izin untuk aksi ini.", 403
        )
    user, raw_token, expires_at = service.invite_user(db, scope, payload)
    assigned_roles = list(payload.role_codes) if user is not None else []
    return UserInviteResponse(
        user=UserRead.model_validate(user) if user is not None else None,
        invite_token=raw_token,
        invite_url=f"/accept-invite?token={raw_token}",
        expires_at=expires_at,
        roles=assigned_roles,
    )


@identity_router.post("/users/{user_id}/activate", response_model=UserRead)
def activate_user(
    user_id: UUID,
    payload: UserStatusRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("user.update"))],
) -> UserRead:
    return UserRead.model_validate(
        service.set_user_status(db, scope, user_id, "activate", payload.reason)
    )


@identity_router.post("/users/{user_id}/deactivate", response_model=UserRead)
def deactivate_user(
    user_id: UUID,
    payload: UserStatusRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("user.update"))],
) -> UserRead:
    return UserRead.model_validate(
        service.set_user_status(db, scope, user_id, "deactivate", payload.reason)
    )


@identity_router.post("/users/{user_id}/lock", response_model=UserRead)
def lock_user(
    user_id: UUID,
    payload: UserStatusRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("user.update"))],
) -> UserRead:
    return UserRead.model_validate(
        service.set_user_status(db, scope, user_id, "lock", payload.reason)
    )


@identity_router.get("/roles", response_model=list[RoleRead])
def list_roles(
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("role.view"))],
) -> list[RoleRead]:
    return [
        RoleRead(
            code=role.code,
            name=role.name,
            permissions=perms,
            require_mfa=role.require_mfa,
        )
        for role, perms in rbac.list_roles(db)
    ]


@identity_router.get("/permissions", response_model=list[str])
def list_permissions(
    scope: Annotated[TenantScope, Depends(_guard("role.view"))],
) -> list[str]:
    return all_permissions()


@identity_router.get("/users/{user_id}/role-assignments", response_model=list[RoleAssignmentRead])
def list_user_role_assignments(
    user_id: UUID,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("user.view"))],
) -> list[RoleAssignmentRead]:
    return [
        RoleAssignmentRead(
            id=assignment.id,
            role_code=role.code,
            user_id=assignment.user_id,
            workspace_id=assignment.workspace_id,
            company_id=assignment.company_id,
        )
        for assignment, role in rbac.list_user_roles(db, scope, user_id)
    ]


@identity_router.post(
    "/users/{user_id}/role-assignments",
    response_model=RoleAssignmentRead,
    status_code=201,
)
def assign_role(
    user_id: UUID,
    payload: RoleAssignmentRequest,
    db: DbSession,
    scope: Annotated[TenantScope, Depends(_guard("role.admin"))],
) -> RoleAssignmentRead:
    assignment, role = rbac.assign_role(
        db, scope, user_id, payload.role_code, payload.company_id, payload.reason
    )
    return RoleAssignmentRead(
        id=assignment.id,
        role_code=role.code,
        user_id=assignment.user_id,
        workspace_id=assignment.workspace_id,
        company_id=assignment.company_id,
    )
