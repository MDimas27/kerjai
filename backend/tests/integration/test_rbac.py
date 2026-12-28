"""S-6 tests: RBAC matrix, role seed, role assignment audit, delegated admin (FR-002)."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.audit.models import AuditEvent
from app.modules.identity.models import (
    MEMBERSHIP_ACTIVE,
    USER_ACTIVE,
    Membership,
    User,
)
from app.modules.workspace.models import Company, Workspace

BOOT = {
    "KERJAI_BOOTSTRAP_TOKEN": "boot-token",
    "KERJAI_BOOTSTRAP_ADMIN_PASSWORD": "BootstrapPassw0rd!",
    "KERJAI_SESSION_TTL_MINUTES": "60",
    "KERJAI_SESSION_IDLE_TIMEOUT_MINUTES": "30",
    "KERJAI_LOGIN_RATE_LIMIT_MAX_ATTEMPTS": "5",
    "KERJAI_LOGIN_RATE_LIMIT_WINDOW_SECONDS": "900",
    "KERJAI_PASSWORD_MIN_LENGTH": "12",
    "KERJAI_CSRF_ENABLED": "true",
    "KERJAI_INVITE_TTL_HOURS": "24",
}

BOOTSTRAP_BODY = {
    "email": "owner@example.com",
    "display_name": "Owner",
    "workspace_name": "Workspace RBAC",
    "company": {
        "legal_name": "PT RBAC",
        "display_name": "RBAC",
        "base_currency": "IDR",
        "timezone": "Asia/Jakarta",
    },
}


def _login(client: TestClient, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return str(resp.json()["csrf_token"])


def _invite_and_accept(
    owner: TestClient,
    owner_csrf: str,
    staff_client: TestClient,
    email: str = "staff@example.com",
    password: str = "StaffPassw0rd!!",
) -> str:
    invite = owner.post(
        "/api/v1/identity/users",
        json={"email": email, "display_name": "Staff"},
        headers={"X-CSRF-Token": owner_csrf},
    )
    assert invite.status_code == 201, invite.text
    token = invite.json()["invite_token"]
    user_id = invite.json()["user"]["id"]
    accept = staff_client.post(
        "/api/v1/auth/accept-invite", json={"token": token, "password": password}
    )
    assert accept.status_code == 200, accept.text
    return str(user_id)


def test_roles_seeded_and_owner_permissions_resolved(
    override_settings, client_factory, db_session: Session
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    assert owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    ).status_code == 201
    _login(owner, "owner@example.com", "BootstrapPassw0rd!")

    me = owner.get("/api/v1/auth/me")
    assert me.status_code == 200
    perms = set(me.json()["permissions"])
    assert {"company.view", "company.create", "user.create", "role.admin", "audit.view"} <= perms

    roles = owner.get("/api/v1/identity/roles")
    assert roles.status_code == 200
    codes = {r["code"] for r in roles.json()}
    assert codes == {
        "owner",
        "finance",
        "sales",
        "purchasing",
        "warehouse",
        "operations",
        "auditor",
        "admin",
    }
    assert "role.view" in perms


def test_role_change_takes_effect_next_request_and_denies_without_permission(
    override_settings, client_factory, db_session: Session
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    owner_csrf = _login(owner, "owner@example.com", "BootstrapPassw0rd!")
    staff = client_factory()
    staff_id = _invite_and_accept(owner, owner_csrf, staff)

    staff_csrf = _login(staff, "staff@example.com", "StaffPassw0rd!!")
    assert staff.get("/api/v1/auth/me").json()["permissions"] == []
    denied = staff.get("/api/v1/companies")
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "PERMISSION_DENIED"
    assert staff.get("/api/v1/identity/roles").status_code == 403

    assign = owner.post(
        f"/api/v1/identity/users/{staff_id}/role-assignments",
        json={"role_code": "auditor"},
        headers={"X-CSRF-Token": owner_csrf},
    )
    assert assign.status_code == 201, assign.text
    # FR-002 AC-5: effective on the next request without re-login
    me = staff.get("/api/v1/auth/me")
    assert "audit.export" in me.json()["permissions"]
    assert "audit.view" in me.json()["permissions"]
    assert staff.get("/api/v1/companies").status_code == 403

    assign_sales = owner.post(
        f"/api/v1/identity/users/{staff_id}/role-assignments",
        json={"role_code": "sales"},
        headers={"X-CSRF-Token": owner_csrf},
    )
    assert assign_sales.status_code == 201
    assert "master_data.create" in staff.get("/api/v1/auth/me").json()["permissions"]

    events = db_session.execute(
        select(AuditEvent).where(AuditEvent.action == "assign_role")
    ).scalars().all()
    assert len(events) >= 2
    assert events[0].after is not None and events[0].after["role_code"] in {"auditor", "sales"}
    _ = staff_csrf


def test_delegated_admin_cannot_grant_beyond_own_privileges(
    override_settings, client_factory, db_session: Session
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    owner_csrf = _login(owner, "owner@example.com", "BootstrapPassw0rd!")

    admin_client = client_factory()
    admin_id = _invite_and_accept(
        owner, owner_csrf, admin_client, email="admin@example.com", password="AdminPassw0rd!!"
    )
    staff_id = _invite_and_accept(
        owner,
        owner_csrf,
        client_factory(),
        email="staff2@example.com",
        password="StaffPassw0rd!!",
    )
    assert owner.post(
        f"/api/v1/identity/users/{admin_id}/role-assignments",
        json={"role_code": "admin"},
        headers={"X-CSRF-Token": owner_csrf},
    ).status_code == 201
    admin_client_csrf = _login(admin_client, "admin@example.com", "AdminPassw0rd!!")

    # admin (no post/approve perms) cannot grant owner
    escalate = admin_client.post(
        f"/api/v1/identity/users/{staff_id}/role-assignments",
        json={"role_code": "owner"},
        headers={"X-CSRF-Token": admin_client_csrf},
    )
    assert escalate.status_code == 403
    assert escalate.json()["error"]["code"] == "PERMISSION_DENIED"

    # admin can grant a role within its own privileges
    ok = admin_client.post(
        f"/api/v1/identity/users/{staff_id}/role-assignments",
        json={"role_code": "warehouse"},
        headers={"X-CSRF-Token": admin_client_csrf},
    )
    assert ok.status_code == 201


def test_cross_tenant_role_assignment_denied(
    override_settings, client_factory, db_session: Session
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    owner_csrf = _login(owner, "owner@example.com", "BootstrapPassw0rd!")
    other_ws = Workspace(name="Workspace Lain")
    db_session.add(other_ws)
    db_session.flush()
    other_co = Company(
        workspace_id=other_ws.id,
        legal_name="PT Lain",
        display_name="Lain",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    db_session.add(other_co)
    other_user = User(email="other@example.com", display_name="Other", status=USER_ACTIVE)
    db_session.add(other_user)
    db_session.flush()
    db_session.add(
        Membership(
            user_id=other_user.id,
            workspace_id=other_ws.id,
            company_id=other_co.id,
            status=MEMBERSHIP_ACTIVE,
        )
    )
    db_session.commit()
    resp = owner.post(
        f"/api/v1/identity/users/{other_user.id}/role-assignments",
        json={"role_code": "sales"},
        headers={"X-CSRF-Token": owner_csrf},
    )
    assert resp.status_code == 404
    from app.modules.identity.models import RoleAssignment

    assert (
        db_session.execute(
            select(RoleAssignment).where(RoleAssignment.user_id == other_user.id)
        )
        .scalars()
        .all()
        == []
    )

def test_assign_role_records_reason(override_settings, client_factory, db_session: Session) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    csrf = _login(owner, "owner@example.com", "BootstrapPassw0rd!")
    staff = client_factory()
    staff_id = _invite_and_accept(owner, csrf, staff)
    resp = owner.post(
        f"/api/v1/identity/users/{staff_id}/role-assignments",
        json={"role_code": "sales", "reason": "penugasan sales"},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 201
    event = db_session.execute(
        select(AuditEvent).where(AuditEvent.action == "assign_role")
    ).scalars().first()
    assert event is not None and event.reason == "penugasan sales"

def test_invite_with_role_codes_is_atomic_on_delegated_guard_failure(
    override_settings, client_factory, db_session: Session
) -> None:
    from app.modules.identity.models import InviteToken, Membership, User

    override_settings(**BOOT)
    owner = client_factory()
    owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    owner_csrf = _login(owner, "owner@example.com", "BootstrapPassw0rd!")
    admin_client = client_factory()
    inv = owner.post(
        "/api/v1/identity/users",
        json={"email": "admin@example.com", "display_name": "Admin", "role_codes": ["admin"]},
        headers={"X-CSRF-Token": owner_csrf},
    )
    assert inv.status_code == 201, inv.text
    admin_client.post(
        "/api/v1/auth/accept-invite",
        json={"token": inv.json()["invite_token"], "password": "AdminPassw0rd!!"},
    )
    admin_csrf = _login(admin_client, "admin@example.com", "AdminPassw0rd!!")

    def counts() -> tuple[int, int, int, int]:
        return (
            len(db_session.query(User).all()),
            len(db_session.query(Membership).all()),
            len(db_session.query(InviteToken).all()),
            len(db_session.query(AuditEvent).all()),
        )

    before = counts()
    denied = admin_client.post(
        "/api/v1/identity/users",
        json={
            "email": "new@example.com",
            "display_name": "New",
            "role_codes": ["owner"],
        },
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "PERMISSION_DENIED"
    assert counts() == before


def test_user_status_permission_denied(
    override_settings, client_factory, db_session: Session, make_client
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    owner_csrf = _login(owner, "owner@example.com", "BootstrapPassw0rd!")
    staff = client_factory()
    staff_id = _invite_and_accept(owner, owner_csrf, staff)
    from app.core.tenant_context import TenantScope

    ws = db_session.execute(select(Workspace)).scalar_one()
    co = db_session.execute(select(Company)).scalar_one()
    user = db_session.execute(select(User).where(User.email == "owner@example.com")).scalar_one()
    read_only = TenantScope(
        workspace_id=ws.id,
        company_id=co.id,
        branch_id=None,
        user_id=user.id,
        permissions=frozenset({"user.view"}),
    )
    client = make_client(read_only)
    denied = client.post(
        f"/api/v1/identity/users/{staff_id}/lock", json={"reason": "x"}
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "PERMISSION_DENIED"

def test_inactive_membership_denies_session(
    override_settings, client_factory, db_session: Session
) -> None:
    from app.modules.identity.models import Membership

    override_settings(**BOOT)
    owner = client_factory()
    owner.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    owner_csrf = _login(owner, "owner@example.com", "BootstrapPassw0rd!")
    staff = client_factory()
    staff_id = _invite_and_accept(owner, owner_csrf, staff)
    staff_login = staff.post(
        "/api/v1/auth/login",
        json={"email": "staff@example.com", "password": "StaffPassw0rd!!"},
    )
    assert staff_login.status_code == 200
    assert staff.get("/api/v1/auth/me").status_code == 200
    membership = db_session.execute(
        select(Membership).where(Membership.user_id == uuid.UUID(staff_id))
    ).scalar_one()
    membership.status = "INACTIVE"
    db_session.commit()
    assert staff.get("/api/v1/auth/me").status_code == 401
