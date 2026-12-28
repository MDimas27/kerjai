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
