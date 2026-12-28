"""Identity & authentication use cases (FR-002 AC-1; FR-003; ARD §10.1).

TODO-DECISION(OD-22): MFA policy seam only; no MFA factor mechanism implemented.
TODO-DECISION(Q5): session/rate-limit values come from settings placeholders.
TODO-DECISION(Q6): invite via one-time token shown to admin; no email/SMTP.
"""

from __future__ import annotations

import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, get_correlation_id
from app.core.models_base import ensure_utc, utcnow
from app.core.security import (
    generate_token,
    hash_password,
    hash_token,
    rate_limiter,
    validate_password_policy,
    verify_password,
)
from app.core.tenant_context import TenantScope
from app.modules.audit.schemas import AuditEventDraft, SecurityEventDraft
from app.modules.audit.service import AuditService
from app.modules.identity.models import (
    MEMBERSHIP_ACTIVE,
    USER_ACTIVE,
    USER_INACTIVE,
    USER_INVITED,
    USER_LOCKED,
    InviteToken,
    Membership,
    RoleAssignment,
    User,
    UserSession,
)
from app.modules.identity.permission_registry import seed_roles
from app.modules.identity.repository import (
    InviteRepository,
    MembershipRepository,
    SessionRepository,
    UserRepository,
)
from app.modules.identity.schemas import (
    AcceptInviteRequest,
    BootstrapRequest,
    LoginRequest,
    UserInviteRequest,
)
from app.modules.workspace.models import STATUS_ACTIVE, Company, Workspace
from app.modules.workspace.repository import CompanyRepository
from app.modules.workspace.schemas import CompanyCreate


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _now() -> datetime:
    return utcnow()


def _expired(deadline: datetime, now: datetime) -> bool:
    return ensure_utc(deadline) <= now


def _aware(dt: datetime) -> datetime:
    return ensure_utc(dt)


@dataclass
class LoginResult:
    user: User
    session: UserSession
    raw_token: str
    memberships: list[Membership]


def _new_session(
    db: Session, user: User, membership: Membership
) -> tuple[UserSession, str]:
    settings = get_settings()
    now = _now()
    raw_token = generate_token()
    session = UserSession(
        user_id=user.id,
        workspace_id=membership.workspace_id,
        company_id=membership.company_id,
        branch_id=None,
        token_hash=hash_token(raw_token),
        csrf_token=generate_token(24),
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=settings.session_ttl_minutes),
    )
    SessionRepository(db).add(session)
    return session, raw_token


def _security(
    db: Session,
    event_type: str,
    *,
    user_id: UUID | None = None,
    email: str | None = None,
    workspace_id: UUID | None = None,
    company_id: UUID | None = None,
    details: dict[str, object] | None = None,
) -> None:
    AuditService(db).write_security(
        SecurityEventDraft(
            event_type=event_type,
            user_id=user_id,
            actor_email=email,
            workspace_id=workspace_id,
            company_id=company_id,
            details=details,
            request_id=get_correlation_id(),
        )
    )


def _tenant_is_active(db: Session, workspace_id: UUID, company_id: UUID | None) -> bool:
    workspace = db.get(Workspace, workspace_id)
    if workspace is None or workspace.status != STATUS_ACTIVE:
        return False
    if company_id is not None:
        company = db.get(Company, company_id)
        if company is None or company.status != STATUS_ACTIVE:
            return False
    return True


def _audit(
    db: Session,
    scope: TenantScope,
    *,
    action: str,
    entity: str,
    entity_id: str,
    before: Mapping[str, object] | None,
    after: Mapping[str, object] | None,
    reason: str | None = None,
) -> None:
    AuditService(db).write(
        AuditEventDraft(
            actor=scope.actor_label,
            actor_user_id=scope.user_id,
            workspace_id=scope.workspace_id,
            company_id=scope.company_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            before=dict(before) if before is not None else None,
            after=dict(after) if after is not None else None,
            reason=reason,
            request_id=get_correlation_id(),
            source="api",
        )
    )


def bootstrap(db: Session, token: str, data: BootstrapRequest) -> User:
    """One-time workspace/company/admin creation (FR-001, FR-003 AC-6).

    No shared default credential: the initial password must be supplied out of
    band via KERJAI_BOOTSTRAP_ADMIN_PASSWORD.
    """

    settings = get_settings()
    if not settings.bootstrap_token or not secrets.compare_digest(
        token, settings.bootstrap_token
    ):
        raise AppError("FORBIDDEN", "Bootstrap tidak tersedia.", 403)
    if not settings.bootstrap_admin_password:
        raise AppError(
            "BOOTSTRAP_NOT_CONFIGURED", "Bootstrap belum dikonfigurasi.", 503
        )
    user_repo = UserRepository(db)
    if user_repo.any_exists():
        raise AppError("ALREADY_INITIALIZED", "Workspace sudah diinisialisasi.", 409)
    validate_password_policy(settings.bootstrap_admin_password)

    workspace = Workspace(name=data.workspace_name)
    db.add(workspace)
    db.flush()
    company_data = CompanyCreate.model_validate(data.company.model_dump())
    company = Company(
        workspace_id=workspace.id,
        legal_name=company_data.legal_name,
        display_name=company_data.display_name,
        base_currency=company_data.base_currency,
        timezone=company_data.timezone,
        address=company_data.address,
    )
    CompanyRepository(db).add(company)
    user = User(
        email=_normalize_email(str(data.email)),
        display_name=data.display_name,
        password_hash=hash_password(settings.bootstrap_admin_password),
        status=USER_ACTIVE,
    )
    user_repo.add(user)
    membership = Membership(
        user_id=user.id,
        workspace_id=workspace.id,
        company_id=company.id,
        status=MEMBERSHIP_ACTIVE,
    )
    MembershipRepository(db).add(membership)
    # Seed the standard FR-002 AC-2 roles and make the bootstrap admin Owner.
    roles = seed_roles(db)
    db.add(
        RoleAssignment(
            user_id=user.id,
            role_id=roles["owner"].id,
            workspace_id=workspace.id,
            company_id=company.id,
        )
    )
    audit_scope = TenantScope(
        workspace_id=workspace.id,
        company_id=company.id,
        branch_id=None,
        user_id=user.id,
        actor_email=user.email,
    )
    _audit(
        db,
        audit_scope,
        action="bootstrap",
        entity="workspace",
        entity_id=str(workspace.id),
        before=None,
        after={"workspace": workspace.name, "company": company.display_name},
    )
    _security(
        db,
        "BOOTSTRAP_ADMIN_CREATED",
        user_id=user.id,
        email=user.email,
        workspace_id=workspace.id,
    )
    db.commit()
    db.refresh(user)
    # Role assignment for the bootstrap admin is wired in S-6 (RBAC seed).
    return user


def login(db: Session, data: LoginRequest) -> LoginResult:
    email = _normalize_email(str(data.email))
    rate_limiter.ensure_allowed(email)
    user = UserRepository(db).get_by_email(email)
    valid = (
        user is not None
        and user.status == USER_ACTIVE
        and user.password_hash is not None
        and verify_password(user.password_hash, data.password)
    )
    if not valid:
        rate_limiter.record_failure(email)
        failure_ws: UUID | None = None
        if user is not None:
            memberships = MembershipRepository(db).list_active_for_user(user.id)
            if memberships:
                failure_ws = memberships[0].workspace_id
        _security(
            db,
            "LOGIN_FAILED",
            user_id=user.id if user else None,
            email=email,
            workspace_id=failure_ws,
            details={"reason": "invalid_credentials_or_inactive"},
        )
        db.commit()
        # Generic error to avoid user enumeration.
        raise AppError("INVALID_CREDENTIALS", "Email atau password salah.", 401)
    assert user is not None
    rate_limiter.reset(email)
    all_memberships = MembershipRepository(db).list_active_for_user(user.id)
    if not all_memberships:
        _security(
            db,
            "LOGIN_FAILED",
            user_id=user.id,
            email=email,
            details={"reason": "no_active_membership"},
        )
        db.commit()
        raise AppError("NO_MEMBERSHIP", "Akun tidak memiliki akses workspace.", 403)
    memberships = [
        m
        for m in all_memberships
        if _tenant_is_active(db, m.workspace_id, m.company_id)
    ]
    if not memberships:
        _security(
            db,
            "LOGIN_FAILED",
            user_id=user.id,
            email=email,
            details={"reason": "tenant_inactive"},
        )
        db.commit()
        raise AppError("TENANT_INACTIVE", "Workspace atau company tidak aktif.", 403)
    session, raw_token = _new_session(db, user, memberships[0])
    _security(
        db,
        "LOGIN_SUCCESS",
        user_id=user.id,
        email=email,
        workspace_id=memberships[0].workspace_id,
    )
    from app.modules.identity import rbac

    if rbac.requires_mfa(db, user.id, session):
        # TODO-DECISION(OD-22): MFA seam only. Login is allowed temporarily with
        # an explicit security event until the PO decides the MFA mechanism.
        _security(
            db,
            "MFA_BYPASS",
            user_id=user.id,
            email=email,
            workspace_id=memberships[0].workspace_id,
            details={
                "reason": "mfa_mechanism_not_implemented",
                "todo": "TODO-DECISION(OD-22)",
            },
        )
    db.commit()
    db.refresh(session)
    return LoginResult(user=user, session=session, raw_token=raw_token, memberships=memberships)


def authenticate_token(db: Session, raw_token: str) -> tuple[UserSession, User]:
    settings = get_settings()
    repo = SessionRepository(db)
    session = repo.get_by_token_hash(hash_token(raw_token))
    now = _now()
    if session is None or session.revoked_at is not None:
        raise AppError("UNAUTHENTICATED", "Sesi tidak valid.", 401)
    if _expired(session.expires_at, now):
        session.revoked_at = now
        session.revoked_reason = "expired"
        db.commit()
        raise AppError("UNAUTHENTICATED", "Sesi telah berakhir.", 401)
    idle_deadline = _aware(session.last_seen_at) + timedelta(
        minutes=settings.session_idle_timeout_minutes
    )
    if idle_deadline <= now:
        session.revoked_at = now
        session.revoked_reason = "idle_timeout"
        db.commit()
        raise AppError("UNAUTHENTICATED", "Sesi tidak aktif.", 401)
    user = UserRepository(db).get(session.user_id)
    if user is None or user.status != USER_ACTIVE:
        raise AppError("UNAUTHENTICATED", "Sesi tidak valid.", 401)
    if not _tenant_is_active(db, session.workspace_id, session.company_id):
        raise AppError("TENANT_INACTIVE", "Workspace atau company tidak aktif.", 403)
    # F-03: session is only valid while the matching membership is active.
    membership = MembershipRepository(db).find_active(
        user.id, session.workspace_id, session.company_id
    )
    if membership is None:
        session.revoked_at = now
        session.revoked_reason = "membership_inactive"
        db.commit()
        raise AppError("UNAUTHENTICATED", "Sesi tidak valid.", 401)
    session.last_seen_at = now
    db.commit()
    return session, user


def logout(db: Session, session: UserSession, user: User) -> None:
    now = _now()
    if session.revoked_at is None:
        session.revoked_at = now
        session.revoked_reason = "logout"
        _security(
            db,
            "LOGOUT",
            user_id=user.id,
            email=user.email,
            workspace_id=session.workspace_id,
        )
        db.commit()


def rotate_session(
    db: Session, session: UserSession, user: User
) -> tuple[UserSession, str]:
    now = _now()
    session.revoked_at = now
    session.revoked_reason = "rotated"
    membership = MembershipRepository(db).find_active(
        user.id, session.workspace_id, session.company_id
    )
    if membership is None:
        raise AppError("NO_MEMBERSHIP", "Akun tidak memiliki akses workspace.", 403)
    new_session, raw_token = _new_session(db, user, membership)
    _security(
        db,
        "SESSION_ROTATED",
        user_id=user.id,
        email=user.email,
        workspace_id=session.workspace_id,
    )
    db.commit()
    db.refresh(new_session)
    return new_session, raw_token


def select_workspace(
    db: Session,
    session: UserSession,
    user: User,
    workspace_id: UUID,
    company_id: UUID | None,
) -> UserSession:
    membership = MembershipRepository(db).find_active(user.id, workspace_id, company_id)
    if membership is None:
        raise AppError("PERMISSION_DENIED", "Anda tidak memiliki akses ke workspace ini.", 403)
    if not _tenant_is_active(db, membership.workspace_id, membership.company_id):
        raise AppError("TENANT_INACTIVE", "Workspace atau company tidak aktif.", 403)
    session.workspace_id = membership.workspace_id
    session.company_id = membership.company_id
    session.branch_id = None
    db.commit()
    db.refresh(session)
    return session


def invite_user(
    db: Session, scope: TenantScope, data: UserInviteRequest
) -> tuple[User | None, str, datetime]:
    """Invite a user.

    M-6: existing email returns a neutral response (no cross-tenant account
    enumeration); no data is created and the returned token is a dummy.
    """

    settings = get_settings()
    email = _normalize_email(str(data.email))
    users = UserRepository(db)
    if users.get_by_email(email) is not None:
        expires_at = _now() + timedelta(hours=settings.invite_ttl_hours)
        _audit(
            db,
            scope,
            action="invite_noop",
            entity="user",
            entity_id="",
            before=None,
            after={"status": "noop"},
        )
        db.commit()
        return None, generate_token(), expires_at
    from app.modules.identity import rbac as rbac_mod

    # F3: validate ALL roles (existence + delegated-admin guard) BEFORE any write.
    valid_roles = rbac_mod.validate_roles_for_scope(db, scope, list(data.role_codes))
    now = _now()
    try:
        user = User(email=email, display_name=data.display_name, status=USER_INVITED)
        users.add(user)
        MembershipRepository(db).add(
            Membership(
                user_id=user.id,
                workspace_id=scope.workspace_id,
                company_id=scope.company_id,
                status=MEMBERSHIP_ACTIVE,
            )
        )
        raw_token = generate_token()
        expires_at = now + timedelta(hours=settings.invite_ttl_hours)
        InviteRepository(db).add(
            InviteToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                created_at=now,
                expires_at=expires_at,
            )
        )
        _audit(
            db,
            scope,
            action="invite",
            entity="user",
            entity_id=str(user.id),
            before=None,
            after={
                "email": email,
                "display_name": data.display_name,
                "status": USER_INVITED,
            },
        )
        for role in valid_roles:
            rbac_mod.assign_role(db, scope, user.id, role.code, commit=False)
        db.commit()
        db.refresh(user)
        return user, raw_token, expires_at
    except Exception:
        db.rollback()
        raise


def accept_invite(db: Session, data: AcceptInviteRequest) -> User:
    invite = InviteRepository(db).get_by_token_hash(hash_token(data.token))
    now = _now()
    if invite is None or invite.used_at is not None or _expired(invite.expires_at, now):
        raise AppError("INVALID_INVITE", "Undangan tidak valid atau kedaluwarsa.", 400)
    user = UserRepository(db).get(invite.user_id)
    if user is None or user.status != USER_INVITED:
        raise AppError("INVALID_INVITE", "Undangan tidak valid atau kedaluwarsa.", 400)
    validate_password_policy(data.password)
    user.password_hash = hash_password(data.password)
    user.status = USER_ACTIVE
    invite.used_at = now
    # F4: audit/security events must carry tenant scope (INV-01; FR-100 AC-2).
    memberships = MembershipRepository(db).list_active_for_user(user.id)
    membership = memberships[0] if memberships else None
    event_workspace_id = membership.workspace_id if membership else None
    event_company_id = membership.company_id if membership else None
    AuditService(db).write(
        AuditEventDraft(
            actor=user.email,
            actor_user_id=user.id,
            workspace_id=event_workspace_id,
            company_id=event_company_id,
            action="accept_invite",
            entity="user",
            entity_id=str(user.id),
            before={"status": USER_INVITED},
            after={"status": USER_ACTIVE},
            request_id=get_correlation_id(),
            source="api",
        )
    )
    _security(
        db,
        "INVITE_ACCEPTED",
        user_id=user.id,
        email=user.email,
        workspace_id=event_workspace_id,
        company_id=event_company_id,
    )
    db.commit()
    db.refresh(user)
    return user


def _get_user_in_scope(db: Session, scope: TenantScope, user_id: UUID) -> User:
    user = UserRepository(db).get(user_id)
    if user is None:
        raise AppError("NOT_FOUND", "User tidak ditemukan.", 404)
    membership = MembershipRepository(db).find_active(
        user.id, scope.workspace_id, scope.company_id
    )
    if membership is None:
        raise AppError("NOT_FOUND", "User tidak ditemukan.", 404)
    return user


def set_user_status(
    db: Session, scope: TenantScope, user_id: UUID, action: str, reason: str
) -> User:
    user = _get_user_in_scope(db, scope, user_id)
    before = {"status": user.status}
    if action == "activate":
        if user.password_hash is None:
            raise AppError(
                "STATE_TRANSITION_INVALID",
                "User belum menerima undangan; tidak dapat diaktifkan.",
                409,
            )
        if user.status == USER_ACTIVE:
            return user
        user.status = USER_ACTIVE
    elif action == "deactivate":
        if user.status != USER_ACTIVE:
            raise AppError(
                "STATE_TRANSITION_INVALID", "Hanya user aktif yang dapat dinonaktifkan.", 409
            )
        user.status = USER_INACTIVE
    elif action == "lock":
        if user.status == USER_LOCKED:
            return user
        user.status = USER_LOCKED
    else:  # pragma: no cover - router constrains actions
        raise AppError("VALIDATION_FAILED", "Aksi tidak dikenal.", 422)
    _audit(
        db,
        scope,
        action=f"user_{action}",
        entity="user",
        entity_id=str(user.id),
        before=before,
        after={"status": user.status},
        reason=reason,
    )
    if action == "lock":
        _security(
            db, "USER_LOCKED", user_id=user.id, email=user.email, workspace_id=scope.workspace_id
        )
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session, scope: TenantScope) -> list[User]:
    conditions = [Membership.workspace_id == scope.workspace_id]
    if scope.company_id is not None:
        conditions.append(Membership.company_id == scope.company_id)
    stmt = (
        select(User)
        .join(Membership, Membership.user_id == User.id)
        .where(*conditions)
        .order_by(User.created_at.asc())
    )
    return list(db.execute(stmt).scalars().unique().all())


def effective_permissions(db: Session, user: User, session: UserSession) -> frozenset[str]:
    """Resolve effective permissions per request (FR-002 AC-5)."""

    from app.modules.identity import rbac

    return rbac.effective_permissions(db, user, session)
