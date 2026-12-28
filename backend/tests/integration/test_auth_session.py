"""S-5 integration tests: auth/session/security (FR-003; INV-25/28)."""

import uuid
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.models_base import utcnow
from app.core.tenant_context import TenantScope
from app.modules.audit.models import SecurityEvent
from app.modules.identity.models import User, UserSession
from app.modules.workspace.models import Company, Workspace

BOOT = {
    "KERJAI_BOOTSTRAP_TOKEN": "boot-token",
    "KERJAI_BOOTSTRAP_ADMIN_PASSWORD": "BootstrapPassw0rd!",
    "KERJAI_SESSION_TTL_MINUTES": "60",
    "KERJAI_SESSION_IDLE_TIMEOUT_MINUTES": "30",
    "KERJAI_LOGIN_RATE_LIMIT_MAX_ATTEMPTS": "3",
    "KERJAI_LOGIN_RATE_LIMIT_WINDOW_SECONDS": "900",
    "KERJAI_PASSWORD_MIN_LENGTH": "12",
    "KERJAI_CSRF_ENABLED": "true",
    "KERJAI_INVITE_TTL_HOURS": "24",
}

BOOTSTRAP_BODY = {
    "email": "admin@example.com",
    "display_name": "Admin",
    "workspace_name": "Workspace Demo",
    "company": {
        "legal_name": "PT Demo",
        "display_name": "Demo",
        "base_currency": "IDR",
        "timezone": "Asia/Jakarta",
    },
}


def _bootstrap(client: TestClient, token: str = "boot-token") -> None:
    resp = client.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": token},
    )
    assert resp.status_code == 201, resp.text


def test_bootstrap_requires_token_and_password(
    auth_client: TestClient, override_settings
) -> None:
    override_settings(**BOOT)
    no_token = auth_client.post("/api/v1/auth/setup/bootstrap", json=BOOTSTRAP_BODY)
    assert no_token.status_code == 403
    wrong = auth_client.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "wrong"},
    )
    assert wrong.status_code == 403


def test_bootstrap_without_password_configured_is_refused(
    auth_client: TestClient, override_settings
) -> None:
    env = dict(BOOT)
    env["KERJAI_BOOTSTRAP_ADMIN_PASSWORD"] = ""
    override_settings(**env)
    resp = auth_client.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "BOOTSTRAP_NOT_CONFIGURED"


def test_bootstrap_once_and_no_shared_default_credential(
    auth_client: TestClient, override_settings, db_session: Session
) -> None:
    override_settings(**BOOT)
    _bootstrap(auth_client)
    second = auth_client.post(
        "/api/v1/auth/setup/bootstrap",
        json=BOOTSTRAP_BODY,
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    assert second.status_code == 409
    users = db_session.execute(select(User)).scalars().all()
    assert len(users) == 1
    assert users[0].password_hash is not None
    assert users[0].password_hash.startswith("$argon2id$")
    # default credentials must not work
    bad = auth_client.post(
        "/api/v1/auth/login", json={"email": "admin@example.com", "password": "admin"}
    )
    assert bad.status_code == 401


def test_login_me_logout_csrf_and_security_events(
    auth_client: TestClient, override_settings, db_session: Session
) -> None:
    override_settings(**BOOT)
    _bootstrap(auth_client)
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "ADMIN@example.com", "password": "BootstrapPassw0rd!"},
    )
    assert login.status_code == 200, login.text
    csrf = login.json()["csrf_token"]
    assert login.json()["memberships"][0]["workspace_name"] == "Workspace Demo"

    me = auth_client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "admin@example.com"

    # state-changing request without CSRF header is rejected (ARD §10.3)
    no_csrf = auth_client.post("/api/v1/auth/logout")
    assert no_csrf.status_code == 403
    assert no_csrf.json()["error"]["code"] == "CSRF_INVALID"

    logout = auth_client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert logout.status_code == 200
    assert auth_client.get("/api/v1/auth/me").status_code == 401

    events = db_session.execute(select(SecurityEvent)).scalars().all()
    types = {e.event_type for e in events}
    assert "LOGIN_SUCCESS" in types and "LOGOUT" in types


def test_invalid_credentials_generic_error_and_rate_limit(
    auth_client: TestClient, override_settings, db_session: Session
) -> None:
    override_settings(**BOOT)
    _bootstrap(auth_client)
    for _ in range(3):
        resp = auth_client.post(
            "/api/v1/auth/login",
            json={"email": "admin@example.com", "password": "WrongPassword123!"},
        )
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "INVALID_CREDENTIALS"
    blocked = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    failed = db_session.execute(
        select(SecurityEvent).where(SecurityEvent.event_type == "LOGIN_FAILED")
    ).scalars().all()
    assert len(failed) == 3
    assert "password" not in (failed[0].details or {})


def test_session_expiry_revocation_and_refresh(
    auth_client: TestClient, override_settings, db_session: Session
) -> None:
    override_settings(**BOOT)
    _bootstrap(auth_client)
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    csrf = login.json()["csrf_token"]
    session_row = db_session.execute(select(UserSession)).scalars().first()
    assert session_row is not None
    # refresh rotates token/session
    refreshed = auth_client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert refreshed.status_code == 200
    new_csrf = refreshed.json()["csrf_token"]
    assert new_csrf != csrf
    old = db_session.get(UserSession, session_row.id)
    assert old is not None and old.revoked_reason == "rotated"
    assert auth_client.get("/api/v1/auth/me").status_code == 200

    # expire session -> 401 on next request
    active = db_session.execute(
        select(UserSession).where(UserSession.revoked_at.is_(None))
    ).scalars().first()
    assert active is not None
    active.expires_at = utcnow() - timedelta(minutes=1)
    db_session.commit()
    assert auth_client.get("/api/v1/auth/me").status_code == 401


def test_idle_timeout_revokes_session(
    auth_client: TestClient, override_settings, db_session: Session
) -> None:
    override_settings(**BOOT)
    _bootstrap(auth_client)
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    assert login.status_code == 200
    row = db_session.execute(select(UserSession)).scalars().first()
    assert row is not None
    row.last_seen_at = utcnow() - timedelta(minutes=31)
    db_session.commit()
    assert auth_client.get("/api/v1/auth/me").status_code == 401
    db_session.refresh(row)
    assert row.revoked_reason == "idle_timeout"


def test_invite_accept_and_status_commands(
    auth_client: TestClient, override_settings, db_session: Session, make_client
) -> None:
    override_settings(**BOOT)
    _bootstrap(auth_client)
    admin = db_session.execute(select(User)).scalar_one()
    ws = db_session.execute(select(Workspace)).scalar_one()
    co = db_session.execute(select(Company)).scalar_one()
    scope = TenantScope(
        workspace_id=ws.id,
        company_id=co.id,
        branch_id=None,
        user_id=admin.id,
        permissions=frozenset({"user.view", "user.create", "user.update"}),
        actor_email=admin.email,
    )
    admin_client = make_client(scope)
    invite = admin_client.post(
        "/api/v1/identity/users",
        json={"email": "staff@example.com", "display_name": "Staff"},
    )
    assert invite.status_code == 201, invite.text
    token = invite.json()["invite_token"]
    user_id = invite.json()["user"]["id"]

    # invited user cannot login before accepting
    pre = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "staff@example.com", "password": "StaffPassw0rd!!"},
    )
    assert pre.status_code == 401

    accept = auth_client.post(
        "/api/v1/auth/accept-invite",
        json={"token": token, "password": "StaffPassw0rd!!"},
    )
    assert accept.status_code == 200, accept.text
    assert accept.json()["status"] == "ACTIVE"

    # reuse of invite token rejected
    reuse = auth_client.post(
        "/api/v1/auth/accept-invite",
        json={"token": token, "password": "StaffPassw0rd!!"},
    )
    assert reuse.status_code == 400

    lock = admin_client.post(
        f"/api/v1/identity/users/{user_id}/lock", json={"reason": "curiga"}
    )
    assert lock.status_code == 200 and lock.json()["status"] == "LOCKED"
    locked_login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "staff@example.com", "password": "StaffPassw0rd!!"},
    )
    assert locked_login.status_code == 401

    activate = admin_client.post(
        f"/api/v1/identity/users/{user_id}/activate", json={"reason": "ok"}
    )
    assert activate.status_code == 200 and activate.json()["status"] == "ACTIVE"
    deactivate = admin_client.post(
        f"/api/v1/identity/users/{user_id}/deactivate", json={"reason": "cuti"}
    )
    assert deactivate.status_code == 200 and deactivate.json()["status"] == "INACTIVE"


def test_workspace_selection_rejects_non_member(
    auth_client: TestClient, override_settings, db_session: Session
) -> None:
    override_settings(**BOOT)
    _bootstrap(auth_client)
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    csrf = login.json()["csrf_token"]
    ws = db_session.execute(select(Workspace)).scalar_one()
    co = db_session.execute(select(Company)).scalar_one()
    ok = auth_client.post(
        "/api/v1/auth/workspace-selection",
        json={"workspace_id": str(ws.id), "company_id": str(co.id)},
        headers={"X-CSRF-Token": csrf},
    )
    assert ok.status_code == 200
    bad = auth_client.post(
        "/api/v1/auth/workspace-selection",
        json={"workspace_id": str(uuid.uuid4())},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad.status_code == 403


def test_unauthenticated_requests_get_401(auth_client: TestClient) -> None:
    assert auth_client.get("/api/v1/auth/me").status_code == 401
    assert auth_client.get("/api/v1/identity/users").status_code == 401

def test_inactive_company_denies_login_and_revokes_session(
    override_settings, client_factory, db_session: Session
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    _bootstrap(owner)
    login = owner.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    csrf = login.json()["csrf_token"]
    co = db_session.execute(select(Company)).scalar_one()
    resp = owner.post(
        f"/api/v1/companies/{co.id}/deactivate",
        json={"reason": "tutup"},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 200, resp.text
    assert owner.get("/api/v1/auth/me").status_code == 401
    sessions = db_session.execute(select(UserSession)).scalars().all()
    assert sessions and all(s.revoked_at is not None for s in sessions)
    relogin = client_factory().post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    assert relogin.status_code == 403
    assert relogin.json()["error"]["code"] == "TENANT_INACTIVE"

    # F2: operator reactivation via bootstrap token (no user session exists
    # because deactivation revoked sessions and blocks login).
    operator = client_factory()
    ws = db_session.execute(select(Workspace)).scalar_one()
    forbidden = operator.post(
        "/api/v1/auth/setup/reactivate",
        json={"workspace_id": str(ws.id), "company_id": str(co.id), "reason": "aktif lagi"},
        headers={"X-Bootstrap-Token": "wrong"},
    )
    assert forbidden.status_code == 403
    reactivated = operator.post(
        "/api/v1/auth/setup/reactivate",
        json={"workspace_id": str(ws.id), "company_id": str(co.id), "reason": "aktif lagi"},
        headers={"X-Bootstrap-Token": "boot-token"},
    )
    assert reactivated.status_code == 200, reactivated.text
    assert reactivated.json() == {"workspace_status": "ACTIVE", "company_status": "ACTIVE"}
    relogin2 = client_factory().post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    assert relogin2.status_code == 200


def test_invalid_user_state_transitions(
    override_settings, client_factory, db_session: Session, make_client
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    _bootstrap(owner)
    admin = db_session.execute(select(User)).scalar_one()
    ws = db_session.execute(select(Workspace)).scalar_one()
    co = db_session.execute(select(Company)).scalar_one()
    from app.core.tenant_context import TenantScope

    scope = TenantScope(
        workspace_id=ws.id,
        company_id=co.id,
        branch_id=None,
        user_id=admin.id,
        permissions=frozenset({"user.view", "user.create", "user.update"}),
        actor_email=admin.email,
    )
    admin_client = make_client(scope)
    invite = admin_client.post(
        "/api/v1/identity/users",
        json={"email": "pending@example.com", "display_name": "Pending"},
    )
    assert invite.status_code == 201
    uid = invite.json()["user"]["id"]
    act = admin_client.post(f"/api/v1/identity/users/{uid}/activate", json={"reason": "x"})
    assert act.status_code == 409
    assert act.json()["error"]["code"] == "STATE_TRANSITION_INVALID"
    deact = admin_client.post(f"/api/v1/identity/users/{uid}/deactivate", json={"reason": "x"})
    assert deact.status_code == 409


def test_invite_role_codes_neutral_duplicate_and_mfa_seam(
    override_settings, client_factory, db_session: Session
) -> None:
    override_settings(**BOOT)
    owner = client_factory()
    _bootstrap(owner)
    login = owner.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    )
    csrf = login.json()["csrf_token"]
    inv = owner.post(
        "/api/v1/identity/users",
        headers={"X-CSRF-Token": csrf},
        json={
            "email": "staff3@example.com",
            "display_name": "Staff3",
            "role_codes": ["auditor"],
        },
    )
    assert inv.status_code == 201, inv.text
    assert inv.json()["user"]["status"] == "INVITED"
    assert inv.json()["roles"] == ["auditor"]
    token = inv.json()["invite_token"]

    dup = owner.post(
        "/api/v1/identity/users",
        headers={"X-CSRF-Token": csrf},
        json={"email": "staff3@example.com", "display_name": "Other"},
    )
    assert dup.status_code == 201
    assert dup.json()["user"] is None

    staff = client_factory()
    accept = staff.post(
        "/api/v1/auth/accept-invite",
        json={"token": token, "password": "StaffPassw0rd!!"},
    )
    assert accept.status_code == 200
    login_staff = staff.post(
        "/api/v1/auth/login",
        json={"email": "staff3@example.com", "password": "StaffPassw0rd!!"},
    )
    assert login_staff.status_code == 200
    me_staff = staff.get("/api/v1/auth/me").json()
    assert "audit.export" in me_staff["permissions"]
    assert me_staff["mfa_required"] is False
    assert me_staff["mfa_enforced"] is False

    me_owner = owner.get("/api/v1/auth/me").json()
    assert me_owner["mfa_required"] is True
    assert me_owner["mfa_enforced"] is False
    from app.modules.audit.models import SecurityEvent

    events = db_session.execute(select(SecurityEvent)).scalars().all()
    assert any(e.event_type == "MFA_BYPASS" for e in events)
    roles = owner.get("/api/v1/identity/roles").json()
    assert {r["code"]: r["require_mfa"] for r in roles}["owner"] is True


def test_long_correlation_id_header_does_not_500(auth_client: TestClient) -> None:
    resp = auth_client.get("/api/v1/meta", headers={"X-Correlation-ID": "a" * 200})
    assert resp.status_code == 200
    assert len(resp.headers["X-Correlation-ID"]) == 36

def test_accept_invite_events_are_workspace_scoped(
    override_settings, client_factory, db_session: Session
) -> None:
    from app.modules.audit.models import AuditEvent, SecurityEvent

    override_settings(**BOOT)
    owner = client_factory()
    _bootstrap(owner)
    csrf = owner.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "BootstrapPassw0rd!"},
    ).json()["csrf_token"]
    inv = owner.post(
        "/api/v1/identity/users",
        json={"email": "scoped@example.com", "display_name": "Scoped"},
        headers={"X-CSRF-Token": csrf},
    )
    assert inv.status_code == 201
    accept = client_factory().post(
        "/api/v1/auth/accept-invite",
        json={"token": inv.json()["invite_token"], "password": "ScopedPassw0rd!"},
    )
    assert accept.status_code == 200
    ws = db_session.execute(select(Workspace)).scalar_one()
    audit_event = db_session.execute(
        select(AuditEvent).where(AuditEvent.action == "accept_invite")
    ).scalar_one()
    assert audit_event.workspace_id == ws.id
    security_event = db_session.execute(
        select(SecurityEvent).where(SecurityEvent.event_type == "INVITE_ACCEPTED")
    ).scalar_one()
    assert security_event.workspace_id == ws.id
    listed = owner.get("/api/v1/audit/events?action=accept_invite")
    assert listed.status_code == 200
    assert listed.json()["meta"]["total"] == 1
    security_listed = owner.get(
        "/api/v1/audit/security-events?event_type=INVITE_ACCEPTED"
    )
    assert security_listed.status_code == 200
    assert security_listed.json()["meta"]["total"] == 1
