"""Tenant context resolution (INV-25; ARD §6.3).

Tenant scope MUST come from the authenticated session, never from the request
body. `ensure_scope_matches` rejects payload-supplied workspace/company ids
(cross-tenant default deny).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from app.core.errors import AppError


@dataclass(frozen=True)
class TenantScope:
    workspace_id: UUID
    company_id: UUID | None
    branch_id: UUID | None
    user_id: UUID
    permissions: frozenset[str] = field(default_factory=frozenset)
    actor_email: str | None = None

    @property
    def actor_label(self) -> str:
        return self.actor_email or str(self.user_id)


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Raw principal resolved from the server-side session store."""

    user_id: UUID
    workspace_id: UUID
    company_id: UUID | None = None
    branch_id: UUID | None = None
    session_id: UUID | None = None


def resolve_scope(principal: AuthenticatedPrincipal) -> TenantScope:
    if principal.workspace_id is None:
        raise AppError("TENANT_SCOPE_VIOLATION", "Scope workspace tidak valid.", 403)
    return TenantScope(
        workspace_id=principal.workspace_id,
        company_id=principal.company_id,
        branch_id=principal.branch_id,
        user_id=principal.user_id,
        permissions=frozenset(),
    )


def ensure_scope_matches(
    scope: TenantScope,
    *,
    requested_workspace_id: UUID | None = None,
    requested_company_id: UUID | None = None,
    requested_branch_id: UUID | None = None,
) -> None:
    """Reject payload-supplied tenant identifiers that do not match the session (INV-25)."""

    if requested_workspace_id is not None and requested_workspace_id != scope.workspace_id:
        raise AppError(
            "TENANT_SCOPE_VIOLATION", "Scope tidak sesuai dengan sesi.", 403
        )
    if requested_company_id is not None and requested_company_id != scope.company_id:
        raise AppError(
            "TENANT_SCOPE_VIOLATION", "Scope tidak sesuai dengan sesi.", 403
        )
    if requested_branch_id is not None and requested_branch_id != scope.branch_id:
        raise AppError(
            "TENANT_SCOPE_VIOLATION", "Scope tidak sesuai dengan sesi.", 403
        )
