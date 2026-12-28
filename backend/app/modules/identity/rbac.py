"""RBAC resolution and role assignment (FR-002 AC-2..AC-6)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, get_correlation_id
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft
from app.modules.audit.service import AuditService
from app.modules.identity.models import (
    MEMBERSHIP_ACTIVE,
    Membership,
    Role,
    RoleAssignment,
    RolePermission,
    User,
    UserSession,
)


def effective_permissions(db: Session, user: User, session: UserSession) -> frozenset[str]:
    """Resolved from DB on every request (FR-002 AC-5)."""

    membership_conditions = [
        Membership.user_id == user.id,
        Membership.workspace_id == session.workspace_id,
        Membership.status == MEMBERSHIP_ACTIVE,
    ]
    if session.company_id is not None:
        membership_conditions.append(Membership.company_id == session.company_id)
    stmt = (
        select(RolePermission.permission_code)
        .join(RoleAssignment, RoleAssignment.role_id == RolePermission.role_id)
        .join(
            Membership,
            (Membership.user_id == RoleAssignment.user_id)
            & (Membership.workspace_id == RoleAssignment.workspace_id),
        )
        .where(
            *membership_conditions,
            RoleAssignment.user_id == user.id,
            RoleAssignment.workspace_id == session.workspace_id,
            or_(
                RoleAssignment.company_id.is_(None),
                RoleAssignment.company_id == session.company_id,
            ),
        )
    )
    return frozenset(db.execute(stmt).scalars().all())


def requires_mfa(db: Session, user_id: UUID, session: UserSession) -> bool:
    """MFA policy seam (FR-003 AC-3; TODO-DECISION(OD-22)).

    Returns True when any role assigned in the active scope has require_mfa.
    No MFA factor mechanism is enforced until PO decides OD-22.
    """

    stmt = (
        select(Role.require_mfa)
        .join(RoleAssignment, RoleAssignment.role_id == Role.id)
        .where(
            RoleAssignment.user_id == user_id,
            RoleAssignment.workspace_id == session.workspace_id,
            Role.require_mfa.is_(True),
            or_(
                RoleAssignment.company_id.is_(None),
                RoleAssignment.company_id == session.company_id,
            ),
        )
        .limit(1)
    )
    return db.execute(stmt).first() is not None


def list_roles(db: Session) -> list[tuple[Role, list[str]]]:
    roles = db.execute(select(Role).order_by(Role.name.asc())).scalars().all()
    result: list[tuple[Role, list[str]]] = []
    for role in roles:
        perms = (
            db.execute(
                select(RolePermission.permission_code).where(
                    RolePermission.role_id == role.id
                )
            )
            .scalars()
            .all()
        )
        result.append((role, sorted(perms)))
    return result


def _user_in_scope(db: Session, scope: TenantScope, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AppError("NOT_FOUND", "User tidak ditemukan.", 404)
    conditions = [
        Membership.user_id == user.id,
        Membership.workspace_id == scope.workspace_id,
        Membership.status == MEMBERSHIP_ACTIVE,
    ]
    if scope.company_id is not None:
        conditions.append(Membership.company_id == scope.company_id)
    membership = db.execute(select(Membership).where(*conditions)).scalars().first()
    if membership is None:
        raise AppError("NOT_FOUND", "User tidak ditemukan.", 404)
    return user


def _role_permissions(db: Session, role_id: UUID) -> set[str]:
    return set(
        db.execute(
            select(RolePermission.permission_code).where(
                RolePermission.role_id == role_id
            )
        )
        .scalars()
        .all()
    )


def list_user_roles(
    db: Session, scope: TenantScope, user_id: UUID
) -> list[tuple[RoleAssignment, Role]]:
    _user_in_scope(db, scope, user_id)
    conditions = [
        RoleAssignment.user_id == user_id,
        RoleAssignment.workspace_id == scope.workspace_id,
    ]
    if scope.company_id is not None:
        conditions.append(
            or_(
                RoleAssignment.company_id.is_(None),
                RoleAssignment.company_id == scope.company_id,
            )
        )
    rows = db.execute(
        select(RoleAssignment, Role)
        .join(Role, Role.id == RoleAssignment.role_id)
        .where(*conditions)
        .order_by(RoleAssignment.created_at.asc())
    ).all()
    return [(a, r) for a, r in rows]


def validate_roles_for_scope(
    db: Session, scope: TenantScope, role_codes: list[str]
) -> list[Role]:
    """Validate existence and delegated-admin subset for ALL roles before any write.

    F3: callers (e.g. invite with role_codes) validate first so failures cannot
    leave partially created users/assignments.
    """

    roles: list[Role] = []
    seen: set[str] = set()
    for role_code in role_codes:
        if role_code in seen:
            continue
        seen.add(role_code)
        role = db.execute(select(Role).where(Role.code == role_code)).scalar_one_or_none()
        if role is None:
            raise AppError("NOT_FOUND", "Role tidak ditemukan.", 404)
        role_perms = _role_permissions(db, role.id)
        # FR-002 AC-6: delegated administration guard active by default.
        if not role_perms.issubset(set(scope.permissions)):
            raise AppError(
                "PERMISSION_DENIED",
                "Anda tidak dapat memberikan privilege di luar kewenangan sendiri.",
                403,
            )
        roles.append(role)
    return roles


def assign_role(
    db: Session,
    scope: TenantScope,
    user_id: UUID,
    role_code: str,
    company_id: UUID | None = None,
    reason: str | None = None,
    *,
    commit: bool = True,
) -> tuple[RoleAssignment, Role]:
    user = _user_in_scope(db, scope, user_id)
    role = db.execute(select(Role).where(Role.code == role_code)).scalar_one_or_none()
    if role is None:
        raise AppError("NOT_FOUND", "Role tidak ditemukan.", 404)
    role_perms = _role_permissions(db, role.id)
    # FR-002 AC-6: delegated administration guard active by default (safe default).
    if not role_perms.issubset(set(scope.permissions)):
        raise AppError(
            "PERMISSION_DENIED",
            "Anda tidak dapat memberikan privilege di luar kewenangan sendiri.",
            403,
        )
    target_company = company_id or scope.company_id
    if target_company is not None and target_company != scope.company_id:
        raise AppError("TENANT_SCOPE_VIOLATION", "Scope tidak sesuai dengan sesi.", 403)
    existing = db.execute(
        select(RoleAssignment).where(
            RoleAssignment.user_id == user.id,
            RoleAssignment.role_id == role.id,
            RoleAssignment.workspace_id == scope.workspace_id,
            RoleAssignment.company_id == target_company,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing, role
    before_roles = _assigned_role_codes(db, scope, user.id)
    assignment = RoleAssignment(
        user_id=user.id,
        role_id=role.id,
        workspace_id=scope.workspace_id,
        company_id=target_company,
    )
    db.add(assignment)
    db.flush()
    after_roles = sorted(set(before_roles) | {role.code})
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action="assign_role",
            entity="user",
            entity_id=str(user.id),
            before={"roles": sorted(before_roles)},
            after={"roles": after_roles, "role_code": role.code},
            reason=reason,
            request_id=get_correlation_id(),
            source="api",
        )
    )
    # FR-002 AC-4: role assignment is audited.
    if commit:
        db.commit()
    else:
        db.flush()
    return assignment, role


def _assigned_role_codes(db: Session, scope: TenantScope, user_id: UUID) -> list[str]:
    stmt = (
        select(Role.code)
        .join(RoleAssignment, RoleAssignment.role_id == Role.id)
        .where(
            RoleAssignment.user_id == user_id,
            RoleAssignment.workspace_id == scope.workspace_id,
        )
    )
    if scope.company_id is not None:
        stmt = stmt.where(
            or_(
                RoleAssignment.company_id.is_(None),
                RoleAssignment.company_id == scope.company_id,
            )
        )
    return list(db.execute(stmt).scalars().all())


def role_exists(db: Session, role_code: str) -> bool:
    stmt = select(Role.id).where(Role.code == role_code)
    return db.execute(stmt).first() is not None


def permissions_for_role(db: Session, role_code: str) -> set[str]:
    role = db.execute(select(Role).where(Role.code == role_code)).scalar_one_or_none()
    if role is None:
        return set()
    return _role_permissions(db, role.id)


__all__ = [
    "assign_role",
    "effective_permissions",
    "list_roles",
    "list_user_roles",
    "permissions_for_role",
    "requires_mfa",
    "role_exists",
    "validate_roles_for_scope",
]
