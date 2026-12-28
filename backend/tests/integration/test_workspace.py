"""S-4 tests: workspace/company/branch (FR-001; INV-25/26; TS-01)."""

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.workspace import service
from app.modules.workspace.models import Branch, Company, Workspace
from app.modules.workspace.schemas import BranchCreate, CompanyCreate

ALL_PERMS = frozenset(
    {
        "workspace.view",
        "workspace.update",
        "workspace.admin",
        "company.view",
        "company.create",
        "company.update",
        "company.admin",
        "branch.view",
        "branch.create",
        "branch.update",
    }
)


def _seed(db: Session) -> tuple[TenantScope, TenantScope, Workspace, Workspace, Company]:
    ws_a = Workspace(name="Workspace A")
    ws_b = Workspace(name="Workspace B")
    db.add_all([ws_a, ws_b])
    db.flush()
    co_a = Company(
        workspace_id=ws_a.id,
        legal_name="PT A",
        display_name="A",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    co_b = Company(
        workspace_id=ws_b.id,
        legal_name="PT B",
        display_name="B",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    db.add_all([co_a, co_b])
    db.commit()
    scope_a = TenantScope(
        workspace_id=ws_a.id,
        company_id=co_a.id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_PERMS,
        actor_email="admin-a@example.com",
    )
    scope_b = TenantScope(
        workspace_id=ws_b.id,
        company_id=co_b.id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_PERMS,
        actor_email="admin-b@example.com",
    )
    return scope_a, scope_b, ws_a, ws_b, co_a


def test_company_create_update_requires_scope_and_audits(
    db_session: Session, make_client
) -> None:
    scope_a, _, ws_a, _, co_a = _seed(db_session)
    client = make_client(scope_a)

    resp = client.post(
        "/api/v1/companies",
        json={
            "legal_name": "PT Example",
            "display_name": "Example",
            "base_currency": "IDR",
            "timezone": "Asia/Jakarta",
            "address": "Jl. Contoh",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["legal_name"] == "PT Example"
    assert body["base_currency"] == "IDR"
    assert body["status"] == "ACTIVE"
    assert body["workspace_id"] == str(ws_a.id)

    # F1: updates are scoped to the session's active company.
    scope_new = TenantScope(
        workspace_id=ws_a.id,
        company_id=uuid.UUID(body["id"]),
        branch_id=None,
        user_id=scope_a.user_id,
        permissions=ALL_PERMS,
        actor_email=scope_a.actor_email,
    )
    upd = make_client(scope_new).patch(
        f"/api/v1/companies/{body['id']}", json={"display_name": "Example Baru"}
    )
    assert upd.status_code == 200
    assert upd.json()["display_name"] == "Example Baru"

    events = db_session.execute(select(AuditEvent)).scalars().all()
    actions = [e.action for e in events]
    assert "create" in actions and "update" in actions
    assert all(e.workspace_id == ws_a.id for e in events)


def test_company_validation_currency_and_timezone(db_session: Session, make_client) -> None:
    scope_a, _, _, _, _ = _seed(db_session)
    client = make_client(scope_a)
    bad_currency = client.post(
        "/api/v1/companies",
        json={
            "legal_name": "X",
            "display_name": "X",
            "base_currency": "rupiah",
            "timezone": "Asia/Jakarta",
        },
    )
    assert bad_currency.status_code == 422
    bad_tz = client.post(
        "/api/v1/companies",
        json={
            "legal_name": "X",
            "display_name": "X",
            "base_currency": "IDR",
            "timezone": "Mars/Olympus",
        },
    )
    assert bad_tz.status_code == 422


def test_cross_tenant_company_denied(db_session: Session, make_client) -> None:
    scope_a, scope_b, _, _, co_a = _seed(db_session)
    client_a = make_client(scope_a)
    resp = client_a.get(f"/api/v1/companies/{co_a.id}")
    assert resp.status_code == 200
    # workspace B company must not be accessible from workspace A scope
    client_b = make_client(scope_b)
    resp_b = client_b.get(f"/api/v1/companies/{co_a.id}")
    assert resp_b.status_code == 404
    list_b = client_b.get("/api/v1/companies").json()
    assert all(item["workspace_id"] == str(scope_b.workspace_id) for item in list_b)


def test_permission_denied_for_missing_permission(db_session: Session, make_client) -> None:
    scope_a, _, _, _, _ = _seed(db_session)
    read_only = TenantScope(
        workspace_id=scope_a.workspace_id,
        company_id=scope_a.company_id,
        branch_id=None,
        user_id=scope_a.user_id,
        permissions=frozenset({"company.view"}),
    )
    client = make_client(read_only)
    resp = client.post(
        "/api/v1/companies",
        json={
            "legal_name": "X",
            "display_name": "X",
            "base_currency": "IDR",
            "timezone": "Asia/Jakarta",
        },
    )
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "PERMISSION_DENIED"
    assert resp.json()["error"]["details"] == []


def test_deactivate_is_not_delete_and_audited(db_session: Session, make_client) -> None:
    scope_a, _, ws_a, _, co_a = _seed(db_session)
    client = make_client(scope_a)
    resp = client.post(
        f"/api/v1/companies/{co_a.id}/deactivate", json={"reason": "tutup operasi"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "INACTIVE"
    still_there = db_session.get(Company, co_a.id)
    assert still_there is not None
    event = db_session.execute(
        select(AuditEvent).where(AuditEvent.action == "deactivate")
    ).scalar_one()
    assert event.reason == "tutup operasi"
    assert event.entity == "company"

    ws_resp = client.post(
        "/api/v1/workspace/deactivate", json={"reason": "nonaktif sementara"}
    )
    assert ws_resp.status_code == 200
    assert ws_resp.json()["status"] == "INACTIVE"
    assert db_session.get(Workspace, ws_a.id) is not None
    assert client.delete(f"/api/v1/companies/{co_a.id}").status_code == 405


def test_branch_requires_company_in_scope(db_session: Session, make_client) -> None:
    scope_a, _, _, _, co_a = _seed(db_session)
    client = make_client(scope_a)
    ok = client.post(
        "/api/v1/branches", json={"company_id": str(co_a.id), "name": "Gudang Utama"}
    )
    assert ok.status_code == 201
    branch_id = ok.json()["id"]
    assert db_session.get(Branch, uuid.UUID(branch_id)) is not None

    foreign_company = uuid.uuid4()
    bad = client.post(
        "/api/v1/branches", json={"company_id": str(foreign_company), "name": "X"}
    )
    assert bad.status_code == 403
    assert bad.json()["error"]["code"] == "TENANT_SCOPE_VIOLATION"


def test_service_layer_rejects_inactive_company_for_branch(db_session: Session) -> None:
    scope_a, _, _, _, co_a = _seed(db_session)
    service.deactivate_company(db_session, scope_a, co_a.id, "nonaktif")
    with pytest.raises(AppError) as exc:
        service.create_branch(
            db_session, scope_a, BranchCreate(company_id=co_a.id, name="Cabang")
        )
    assert exc.value.status_code == 422


def test_company_create_with_invalid_currency_schema() -> None:
    with pytest.raises(ValueError):
        CompanyCreate(
            legal_name="X",
            display_name="X",
            base_currency="XX",
            timezone="Asia/Jakarta",
        )

def test_company_workspace_null_patch_and_deactivate_row_kept(
    db_session: Session, make_client
) -> None:
    scope_a, _, ws_a, _, co_a = _seed(db_session)
    client = make_client(scope_a)
    bad = client.patch(f"/api/v1/companies/{co_a.id}", json={"display_name": None})
    assert bad.status_code == 422
    ok = client.patch(f"/api/v1/companies/{co_a.id}", json={"address": None})
    assert ok.status_code == 200
    deact = client.post(f"/api/v1/companies/{co_a.id}/deactivate", json={"reason": "x"})
    assert deact.json()["status"] == "INACTIVE"
    assert db_session.get(Company, co_a.id) is not None
    # R0 deactivation is terminal for sessions: activate endpoints were replaced
    # by operator reactivation (/auth/setup/reactivate, see test_auth_session).
    activate = client.post(f"/api/v1/companies/{co_a.id}/activate", json={"reason": "y"})
    assert activate.status_code in {404, 405}
    assert db_session.get(Workspace, ws_a.id) is not None


def test_company_scope_isolation_within_workspace(
    db_session: Session, make_client
) -> None:
    from app.modules.identity.models import MEMBERSHIP_ACTIVE, Membership, User

    scope_a, _, ws_a, _, co_a = _seed(db_session)
    co_b = Company(
        workspace_id=ws_a.id,
        legal_name="PT B",
        display_name="B",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    db_session.add(co_b)
    db_session.flush()
    user_b = User(email="b@example.com", display_name="User B", status="ACTIVE")
    db_session.add(user_b)
    db_session.flush()
    db_session.add(
        Membership(
            user_id=user_b.id,
            workspace_id=ws_a.id,
            company_id=co_b.id,
            status=MEMBERSHIP_ACTIVE,
        )
    )
    branch_b = Branch(workspace_id=ws_a.id, company_id=co_b.id, name="Branch B")
    db_session.add(branch_b)
    db_session.commit()

    manage_scope = TenantScope(
        workspace_id=scope_a.workspace_id,
        company_id=scope_a.company_id,
        branch_id=None,
        user_id=scope_a.user_id,
        permissions=scope_a.permissions
        | {"user.view", "user.create", "user.update", "role.admin", "role.view"},
        actor_email=scope_a.actor_email,
    )
    client = make_client(manage_scope)
    assert [c["id"] for c in client.get("/api/v1/companies").json()] == [str(co_a.id)]
    assert client.get(f"/api/v1/companies/{co_b.id}").status_code == 404
    assert (
        client.patch(f"/api/v1/companies/{co_b.id}", json={"display_name": "X"}).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/companies/{co_b.id}/deactivate", json={"reason": "x"}
        ).status_code
        == 404
    )
    # user from another company in same workspace is not manageable/visible
    users = client.get("/api/v1/identity/users").json()
    assert all(u["id"] != str(user_b.id) for u in users)
    assert (
        client.post(
            f"/api/v1/identity/users/{user_b.id}/lock", json={"reason": "x"}
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/identity/users/{user_b.id}/role-assignments",
            json={"role_code": "sales"},
        ).status_code
        == 404
    )
    # branch from another company in same workspace cannot be updated
    assert (
        client.patch(f"/api/v1/branches/{branch_b.id}", json={"name": "X"}).status_code
        == 404
    )


def test_branch_must_match_session_company_and_list_filtered(
    db_session: Session, make_client
) -> None:
    scope_a, _, ws_a, _, co_a = _seed(db_session)
    other_co = Company(
        workspace_id=ws_a.id,
        legal_name="PT A2",
        display_name="A2",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    db_session.add(other_co)
    db_session.commit()
    client = make_client(scope_a)
    bad = client.post("/api/v1/branches", json={"company_id": str(other_co.id), "name": "X"})
    assert bad.status_code == 403
    assert bad.json()["error"]["code"] == "TENANT_SCOPE_VIOLATION"
    ok = client.post("/api/v1/branches", json={"company_id": str(co_a.id), "name": "B1"})
    assert ok.status_code == 201
    listing = client.get("/api/v1/branches").json()
    assert [b["name"] for b in listing] == ["B1"]

def test_workspace_and_branch_permission_denied(db_session: Session, make_client) -> None:
    scope_a, _, _, _, co_a = _seed(db_session)
    no_perms = TenantScope(
        workspace_id=scope_a.workspace_id,
        company_id=scope_a.company_id,
        branch_id=None,
        user_id=scope_a.user_id,
        permissions=frozenset(),
    )
    client = make_client(no_perms)
    assert client.get("/api/v1/workspace").status_code == 403
    assert client.patch("/api/v1/workspace", json={"name": "X"}).status_code == 403
    denied_branch = client.post(
        "/api/v1/branches", json={"company_id": str(co_a.id), "name": "X"}
    )
    assert denied_branch.status_code == 403
