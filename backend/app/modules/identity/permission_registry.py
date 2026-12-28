"""Permission registry and standard role seed (FR-002 AC-2/AC-3).

TODO-DECISION(Q9): final role taxonomy and permission matrix require PO
decision (FR-002 AC-2 names 8 roles; PRD §2 / Sitemap §3 separate Company Admin
and IT Admin). Seed below follows the 8 documented FR-002 AC-2 roles only as a
skeleton; do not treat the matrix as final policy.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import ACTIONS
from app.modules.identity.models import Role, RolePermission

RESOURCES: tuple[str, ...] = (
    "workspace",
    "company",
    "branch",
    "user",
    "role",
    "master_data",
    "audit",
    "document",
    "system",
    "backup",
)


# Resource-specific actions beyond the FR-002 AC-3 baseline eight.
EXTRA_RESOURCE_ACTIONS: dict[str, tuple[str, ...]] = {
    "backup": ("run",),
}


def all_permissions() -> list[str]:
    perms = [f"{resource}.{action}" for resource in RESOURCES for action in ACTIONS]
    for resource, extra_actions in EXTRA_RESOURCE_ACTIONS.items():
        perms.extend(f"{resource}.{action}" for action in extra_actions)
    return perms


def _perms(*pairs: tuple[str, tuple[str, ...]]) -> set[str]:
    out: set[str] = set()
    for resource, actions in pairs:
        for action in actions:
            out.add(f"{resource}.{action}")
    return out


@dataclass(frozen=True)
class RoleSeed:
    name: str
    permissions: set[str]
    require_mfa: bool = False


# TODO-DECISION(OD-22): require_mfa is a policy seam only for sensitive roles;
# no MFA factor mechanism is implemented until PO decides.
STANDARD_ROLES: dict[str, RoleSeed] = {
    "owner": RoleSeed("Owner", set(all_permissions()), require_mfa=True),
    "admin": RoleSeed(
        "Admin",
        _perms(
            ("workspace", ("view", "create", "update", "admin", "export")),
            ("company", ("view", "create", "update", "admin", "export")),
            ("branch", ("view", "create", "update", "admin")),
            ("user", ("view", "create", "update", "admin")),
            ("role", ("view", "create", "update", "admin")),
            ("master_data", ("view", "create", "update", "admin", "export")),
            ("audit", ("view",)),
            ("document", ("view", "create", "update", "admin", "export")),
            # TODO-DECISION(Q9): IT Admin role separation pending PO; skeleton Owner/Admin.
            ("system", ("view", "export")),
            ("backup", ("view", "run")),
        ),
        require_mfa=True,
    ),
    "finance": RoleSeed(
        "Finance", {"master_data.view", "audit.view", "document.view", "document.create"}
    ),
    "sales": RoleSeed(
        "Sales",
        {
            "master_data.view",
            "master_data.create",
            "master_data.update",
            "document.view",
            "document.create",
        },
    ),
    "purchasing": RoleSeed(
        "Purchasing",
        {
            "master_data.view",
            "master_data.create",
            "master_data.update",
            "document.view",
            "document.create",
        },
    ),
    "warehouse": RoleSeed(
        "Warehouse", {"master_data.view", "master_data.update", "document.view"}
    ),
    "operations": RoleSeed(
        "Operations", {"master_data.view", "audit.view", "document.view"}
    ),
    "auditor": RoleSeed(
        "Auditor",
        {"master_data.view", "audit.view", "audit.export", "document.view", "document.export"},
    ),
}


def seed_roles(db: Session) -> dict[str, Role]:
    """Idempotently seed the 8 standard roles and their permissions."""

    existing = {role.code: role for role in db.execute(select(Role)).scalars().all()}
    for code, spec in STANDARD_ROLES.items():
        role = existing.get(code)
        if role is None:
            role = Role(
                code=code, name=spec.name, is_system=True, require_mfa=spec.require_mfa
            )
            db.add(role)
            db.flush()
            existing[code] = role
        elif role.require_mfa != spec.require_mfa:
            role.require_mfa = spec.require_mfa
        current = set(
            db.execute(
                select(RolePermission.permission_code).where(
                    RolePermission.role_id == role.id
                )
            )
            .scalars()
            .all()
        )
        for permission in sorted(spec.permissions):
            if permission not in current:
                db.add(RolePermission(role_id=role.id, permission_code=permission))
    db.flush()
    return existing
