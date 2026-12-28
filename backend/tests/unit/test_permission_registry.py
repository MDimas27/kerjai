"""S-1 tests: document permission resource and Q9 skeleton role seed."""

from app.modules.identity.permission_registry import RESOURCES, STANDARD_ROLES, all_permissions


def test_document_resource_registered() -> None:
    assert "document" in RESOURCES
    perms = set(all_permissions())
    for action in ("view", "create", "update", "export", "admin"):
        assert f"document.{action}" in perms


def test_document_permissions_are_role_seed_skeleton() -> None:
    # TODO-DECISION(Q9): skeleton only - not final permission matrix.
    owner = STANDARD_ROLES["owner"].permissions
    assert "document.view" in owner and "document.admin" in owner
    assert "document.create" in STANDARD_ROLES["sales"].permissions
    assert "document.export" in STANDARD_ROLES["auditor"].permissions
    assert "document.view" in STANDARD_ROLES["operations"].permissions
    assert "document.create" not in STANDARD_ROLES["warehouse"].permissions


def test_system_permissions_skeleton_q9() -> None:
    assert "system" in RESOURCES
    perms = set(all_permissions())
    assert {"system.view", "system.export"} <= perms
    # TODO-DECISION(Q9): skeleton Owner/Admin only until PO decides IT Admin role.
    assert {"system.view", "system.export"} <= STANDARD_ROLES["owner"].permissions
    assert {"system.view", "system.export"} <= STANDARD_ROLES["admin"].permissions
    assert "system.view" not in STANDARD_ROLES["operations"].permissions
    assert "system.export" not in STANDARD_ROLES["auditor"].permissions


def test_backup_permissions_skeleton_q9() -> None:
    assert "backup" in RESOURCES
    perms = set(all_permissions())
    assert {"backup.view", "backup.run"} <= perms
    # TODO-DECISION(Q9): skeleton Owner/Admin only until PO decides IT Admin role.
    assert {"backup.view", "backup.run"} <= STANDARD_ROLES["owner"].permissions
    assert {"backup.view", "backup.run"} <= STANDARD_ROLES["admin"].permissions
    assert "backup.run" not in STANDARD_ROLES["operations"].permissions
    assert "backup.view" not in STANDARD_ROLES["auditor"].permissions
