"""Authorization framework helpers (INV-26; FR-002 AC-3).

Every endpoint must validate authorization server-side. UI hiding is not a
security control. Permission codes are `<resource>.<action>` with the action
set required by FR-002 AC-3.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends

from app.core.errors import AppError
from app.core.tenant_context import TenantScope

ACTIONS: tuple[str, ...] = (
    "view",
    "create",
    "update",
    "submit",
    "approve",
    "post",
    "export",
    "admin",
)


def has_permission(scope: TenantScope, code: str) -> bool:
    return code in scope.permissions


def ensure_permission(scope: TenantScope, code: str) -> None:
    """Deny by default; never leak record existence on denial (docs/05 §5)."""

    if not has_permission(scope, code):
        raise AppError("PERMISSION_DENIED", "Anda tidak memiliki izin untuk aksi ini.", 403)


def permission_guard(
    code: str, scope_dependency: Callable[..., Any]
) -> Callable[..., TenantScope]:
    """Build a FastAPI dependency that resolves the scope and enforces `code`."""

    def dependency(
        scope: Annotated[TenantScope, Depends(scope_dependency)],
    ) -> TenantScope:
        ensure_permission(scope, code)
        return scope

    return dependency
