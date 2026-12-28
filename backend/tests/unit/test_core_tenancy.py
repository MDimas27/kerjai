"""S-2 unit tests: tenant scope + permission framework (INV-25, INV-26)."""

import uuid

import pytest

from app.core.errors import AppError
from app.core.permissions import ensure_permission, has_permission
from app.core.tenant_context import (
    AuthenticatedPrincipal,
    TenantScope,
    ensure_scope_matches,
    resolve_scope,
)


def _scope(**perms: object) -> TenantScope:
    ws, co, user = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    return TenantScope(
        workspace_id=ws,
        company_id=co,
        branch_id=None,
        user_id=user,
        permissions=frozenset({"master_data.view", "master_data.create"}),
    )


def test_resolve_scope_uses_principal_only() -> None:
    ws, co, user = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    scope = resolve_scope(
        AuthenticatedPrincipal(user_id=user, workspace_id=ws, company_id=co)
    )
    assert scope.workspace_id == ws
    assert scope.company_id == co


def test_payload_scope_mismatch_is_rejected() -> None:
    scope = _scope()
    ensure_scope_matches(scope, requested_workspace_id=scope.workspace_id)
    with pytest.raises(AppError) as exc:
        ensure_scope_matches(scope, requested_workspace_id=uuid.uuid4())
    assert exc.value.code == "TENANT_SCOPE_VIOLATION"
    assert exc.value.status_code == 403
    with pytest.raises(AppError):
        ensure_scope_matches(scope, requested_company_id=uuid.uuid4())


def test_permission_denied_by_default() -> None:
    scope = _scope()
    assert has_permission(scope, "master_data.view") is True
    ensure_permission(scope, "master_data.view")
    with pytest.raises(AppError) as exc:
        ensure_permission(scope, "audit.view")
    assert exc.value.code == "PERMISSION_DENIED"
    assert exc.value.status_code == 403
