"""S-8 tests: CSV import preview/validation/duplicates/idempotent commit (FR-004 AC-4/5)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.master_data import models
from app.modules.workspace.models import Company, Workspace

ALL_MASTER = frozenset(
    {
        "master_data.view",
        "master_data.create",
        "master_data.update",
        "master_data.admin",
    }
)


def _seed(db: Session) -> TenantScope:
    ws = Workspace(name="WS Import")
    db.add(ws)
    db.flush()
    co = Company(
        workspace_id=ws.id,
        legal_name="PT Import",
        display_name="Import",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    db.add(co)
    db.commit()
    return TenantScope(
        workspace_id=ws.id,
        company_id=co.id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_MASTER,
        actor_email="admin@example.com",
    )


def _csv(rows: list[str]) -> bytes:
    return ("\n".join(rows) + "\n").encode("utf-8")


def test_preview_and_idempotent_commit_customers(db_session: Session, make_client) -> None:
    scope = _seed(db_session)
    client = make_client(scope)
    content = _csv(
        [
            "code,name,email",
            "C001,Pelanggan Satu,s1@example.com",
            "C002,Pelanggan Dua,",
        ]
    )
    preview = client.post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("customers.csv", content, "text/csv")},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["total_rows"] == 2
    assert body["valid_rows"] == 2
    assert body["error_rows"] == 0
    assert body["duplicate_candidates"] == []

    preview_id = body["preview_id"]
    commit = client.post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": preview_id},
        headers={"Idempotency-Key": "key-1"},
    )
    assert commit.status_code == 200, commit.text
    assert commit.json()["created"] == 2
    assert commit.json()["replayed"] is False

    # duplicate submit with same key does not duplicate rows (INV-06)
    replay = client.post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": preview_id},
        headers={"Idempotency-Key": "key-1"},
    )
    assert replay.status_code == 200
    assert replay.json()["replayed"] is True
    assert replay.json()["ids"] == commit.json()["ids"]

    count = db_session.execute(
        select(func.count(models.Customer.id)).where(
            models.Customer.workspace_id == scope.workspace_id
        )
    ).scalar_one()
    assert count == 2

    # different key on already committed preview -> conflict
    conflict = client.post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": preview_id},
        headers={"Idempotency-Key": "key-2"},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_preview_flags_errors_and_duplicate_candidates(db_session: Session, make_client) -> None:
    scope = _seed(db_session)
    client = make_client(scope)
    # seed existing customer + uom for item import
    assert client.post(
        "/api/v1/master/customers", json={"code": "C001", "name": "Existing"}
    ).status_code == 201
    assert client.post(
        "/api/v1/master/uoms", json={"code": "PCS", "name": "Pieces"}
    ).status_code == 201

    dup_preview = client.post(
        "/api/v1/master/customers/import/preview",
        files={
            "file": (
                "customers.csv",
                _csv(
                    [
                        "code,name",
                        "C001,Duplicate Existing",
                        "C002,Valid Row",
                        "C002,Duplicate In File",
                        ",Missing Code",
                    ]
                ),
                "text/csv",
            )
        },
    )
    assert dup_preview.status_code == 200, dup_preview.text
    body = dup_preview.json()
    assert body["error_rows"] == 3
    assert body["valid_rows"] == 1
    issues = {e["issue"] for e in body["errors"]}
    assert "duplicate_code_existing" in issues
    assert "duplicate_code_in_file" in issues
    assert "required" in issues
    dup_issues = {d["issue"] for d in body["duplicate_candidates"]}
    assert {"duplicate_code_existing", "duplicate_code_in_file"} <= dup_issues

    blocked = client.post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": body["preview_id"]},
        headers={"Idempotency-Key": "blocked-1"},
    )
    assert blocked.status_code == 422
    assert blocked.json()["error"]["code"] == "VALIDATION_FAILED"
    count = db_session.execute(select(func.count(models.Customer.id))).scalar_one()
    assert count == 1  # only the pre-existing one

    # items: base_uom_code must resolve to an active UOM
    item_preview = client.post(
        "/api/v1/master/items/import/preview",
        files={
            "file": (
                "items.csv",
                _csv(
                    [
                        "code,name,base_uom_code",
                        "I001,Item Valid,PCS",
                        "I002,Item Invalid,NOPE",
                    ]
                ),
                "text/csv",
            )
        },
    )
    assert item_preview.status_code == 200, item_preview.text
    item_body = item_preview.json()
    assert item_body["valid_rows"] == 1
    assert item_body["error_rows"] == 1
    assert item_body["errors"][0]["field"] == "base_uom_code"


def test_import_validation_missing_columns_key_and_file_type(
    db_session: Session, make_client
) -> None:
    client = make_client(_seed(db_session))
    missing_col = client.post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("c.csv", _csv(["code", "C001"]), "text/csv")},
    )
    assert missing_col.status_code == 422

    bad_type = client.post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("c.exe", _csv(["code,name", "C1,X"]), "application/octet-stream")},
    )
    assert bad_type.status_code == 422

    preview = client.post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("c.csv", _csv(["code,name", "C1,X"]), "text/csv")},
    )
    assert preview.status_code == 200
    no_key = client.post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": preview.json()["preview_id"]},
    )
    assert no_key.status_code == 422

    # unknown resource -> 404
    unknown = client.post(
        "/api/v1/master/unknown/import/preview",
        files={"file": ("c.csv", _csv(["code,name", "C1,X"]), "text/csv")},
    )
    assert unknown.status_code == 404


def test_import_idempotency_key_conflict_across_batches(
    db_session: Session, make_client
) -> None:
    client = make_client(_seed(db_session))
    p1 = client.post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("a.csv", _csv(["code,name", "A1,One"]), "text/csv")},
    ).json()["preview_id"]
    p2 = client.post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("b.csv", _csv(["code,name", "B1,Two"]), "text/csv")},
    ).json()["preview_id"]
    assert client.post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": p1},
        headers={"Idempotency-Key": "same-key"},
    ).status_code == 200
    conflict = client.post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": p2},
        headers={"Idempotency-Key": "same-key"},
    )
    assert conflict.status_code == 409

    events = db_session.execute(
        select(AuditEvent).where(AuditEvent.entity == "master_import")
    ).scalars().all()
    actions = {e.action for e in events}
    assert {"import_preview", "import_commit"} <= actions

def test_import_permission_denied_and_cross_tenant(
    db_session: Session, make_client
) -> None:
    scope = _seed(db_session)
    client = make_client(scope)
    viewer = TenantScope(
        workspace_id=scope.workspace_id,
        company_id=scope.company_id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=frozenset({"master_data.view"}),
    )
    content = _csv(["code,name", "C9,Viewer"])
    preview_denied = make_client(viewer).post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("c.csv", content, "text/csv")},
    )
    assert preview_denied.status_code == 403
    preview = client.post(
        "/api/v1/master/customers/import/preview",
        files={"file": ("c.csv", content, "text/csv")},
    )
    assert preview.status_code == 200
    pid = preview.json()["preview_id"]
    commit_denied = make_client(viewer).post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": pid},
        headers={"Idempotency-Key": "perm-key"},
    )
    assert commit_denied.status_code == 403
    other = TenantScope(
        workspace_id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_MASTER,
    )
    cross_tenant = make_client(other).post(
        "/api/v1/master/customers/import/commit",
        json={"preview_id": pid},
        headers={"Idempotency-Key": "cross-key"},
    )
    assert cross_tenant.status_code == 404
