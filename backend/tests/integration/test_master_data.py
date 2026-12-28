"""S-7 tests: master data CRUD, uniqueness, deactivate, audit, UOM conversion (FR-004)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.master_data import models, service
from app.modules.workspace.models import Company, Workspace

ALL_MASTER = frozenset(
    {
        "master_data.view",
        "master_data.create",
        "master_data.update",
        "master_data.admin",
        "master_data.export",
    }
)


def _seed(db: Session) -> tuple[TenantScope, Workspace, Company]:
    ws = Workspace(name="WS Master")
    db.add(ws)
    db.flush()
    co = Company(
        workspace_id=ws.id,
        legal_name="PT Master",
        display_name="Master",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    db.add(co)
    db.commit()
    scope = TenantScope(
        workspace_id=ws.id,
        company_id=co.id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_MASTER,
        actor_email="admin@example.com",
    )
    return scope, ws, co


def test_uom_item_crud_uniqueness_and_audit(db_session: Session, make_client) -> None:
    scope, ws, co = _seed(db_session)
    client = make_client(scope)

    uom = client.post("/api/v1/master/uoms", json={"code": "pcs", "name": "Pieces"})
    assert uom.status_code == 201, uom.text
    assert uom.json()["code"] == "PCS"
    uom_id = uom.json()["id"]

    dup_uom = client.post("/api/v1/master/uoms", json={"code": "PCS", "name": "Dup"})
    assert dup_uom.status_code == 409
    assert dup_uom.json()["error"]["code"] == "DUPLICATE_CODE"

    item = client.post(
        "/api/v1/master/items",
        json={"code": "itm-001", "name": "Item Satu", "base_uom_id": uom_id},
    )
    assert item.status_code == 201, item.text
    item_body = item.json()
    assert item_body["code"] == "ITM-001"
    assert item_body["base_uom_id"] == uom_id
    assert "costing_method" not in item_body  # TODO-DECISION(OD-02)

    dup_item = client.post(
        "/api/v1/master/items",
        json={"code": "ITM-001", "name": "Dup", "base_uom_id": uom_id},
    )
    assert dup_item.status_code == 409

    bad_uom = client.post(
        "/api/v1/master/items",
        json={"code": "ITM-002", "name": "Bad", "base_uom_id": str(uuid.uuid4())},
    )
    assert bad_uom.status_code == 422

    upd = client.patch(
        f"/api/v1/master/items/{item_body['id']}", json={"name": "Item Satu Baru"}
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Item Satu Baru"

    deact = client.post(
        f"/api/v1/master/items/{item_body['id']}/deactivate",
        json={"reason": "tidak dipakai lagi"},
    )
    assert deact.status_code == 200
    assert deact.json()["status"] == "INACTIVE"
    assert client.delete(f"/api/v1/master/items/{item_body['id']}").status_code == 405

    events = db_session.execute(select(AuditEvent)).scalars().all()
    actions = {e.action for e in events}
    assert {"create", "update", "deactivate"} <= actions
    assert all(e.workspace_id == ws.id for e in events)
    upd_event = [e for e in events if e.action == "update"][0]
    assert upd_event.before is not None and upd_event.before["name"] == "Item Satu"
    assert upd_event.after is not None and upd_event.after["name"] == "Item Satu Baru"

    # list envelope + search
    listing = client.get("/api/v1/master/items?q=item")
    assert listing.status_code == 200
    assert listing.json()["meta"]["total"] == 1
    assert listing.json()["meta"]["filters_applied"] == {"q": "item"}


def test_master_list_permission_and_cross_tenant(
    db_session: Session, make_client
) -> None:
    scope, _, co = _seed(db_session)
    client = make_client(scope)
    uom = client.post("/api/v1/master/uoms", json={"code": "KG", "name": "Kilogram"})
    assert uom.status_code == 201
    uom_id = uom.json()["id"]

    viewer = TenantScope(
        workspace_id=scope.workspace_id,
        company_id=scope.company_id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=frozenset({"master_data.view"}),
    )
    viewer_client = make_client(viewer)
    assert viewer_client.get("/api/v1/master/uoms").status_code == 200
    denied = viewer_client.post("/api/v1/master/uoms", json={"code": "X", "name": "X"})
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "PERMISSION_DENIED"

    other_ws = Workspace(name="WS Other")
    db_session.add(other_ws)
    db_session.flush()
    other_co = Company(
        workspace_id=other_ws.id,
        legal_name="PT Other",
        display_name="Other",
        base_currency="IDR",
        timezone="Asia/Jakarta",
    )
    db_session.add(other_co)
    db_session.commit()
    other_scope = TenantScope(
        workspace_id=other_ws.id,
        company_id=other_co.id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_MASTER,
    )
    other_client = make_client(other_scope)
    assert other_client.get(f"/api/v1/master/uoms/{uom_id}").status_code == 404
    # same code is allowed in another company scope (composite uniqueness)
    created_other = other_client.post(
        "/api/v1/master/uoms", json={"code": "KG", "name": "Kilogram Lain"}
    )
    assert created_other.status_code == 201
    _ = co


def test_uom_conversion_validation(db_session: Session, make_client) -> None:
    scope, _, _ = _seed(db_session)
    client = make_client(scope)
    pcs = client.post("/api/v1/master/uoms", json={"code": "PCS", "name": "Pieces"}).json()
    box = client.post("/api/v1/master/uoms", json={"code": "BOX", "name": "Box"}).json()

    ok = client.post(
        "/api/v1/master/uom-conversions",
        json={"from_uom_id": pcs["id"], "to_uom_id": box["id"], "factor": "12"},
    )
    assert ok.status_code == 201, ok.text
    assert str(ok.json()["factor"]) in {"12.000000", "12"}

    dup = client.post(
        "/api/v1/master/uom-conversions",
        json={"from_uom_id": pcs["id"], "to_uom_id": box["id"], "factor": "12"},
    )
    assert dup.status_code == 409

    zero = client.post(
        "/api/v1/master/uom-conversions",
        json={"from_uom_id": box["id"], "to_uom_id": pcs["id"], "factor": "0"},
    )
    assert zero.status_code == 422

    same = client.post(
        "/api/v1/master/uom-conversions",
        json={"from_uom_id": pcs["id"], "to_uom_id": pcs["id"], "factor": "1"},
    )
    assert same.status_code == 422

    # deactivated UOM cannot be used for a new conversion definition
    client.post(f"/api/v1/master/uoms/{box['id']}/deactivate", json={"reason": "x"})
    item = client.post(
        "/api/v1/master/items",
        json={"code": "IK", "name": "Item KG", "base_uom_id": pcs["id"]},
    )
    assert item.status_code == 201
    inactive_conv = client.post(
        "/api/v1/master/uom-conversions",
        json={"from_uom_id": pcs["id"], "to_uom_id": box["id"], "factor": "2"},
    )
    assert inactive_conv.status_code == 422


def test_tax_code_and_other_entities_reference_only(
    db_session: Session, make_client
) -> None:
    scope, _, _ = _seed(db_session)
    client = make_client(scope)
    tax = client.post("/api/v1/master/tax-codes", json={"code": "PPN", "name": "PPN"})
    assert tax.status_code == 201
    assert "rate" not in tax.json()  # TODO-DECISION(OD-03)

    customer = client.post(
        "/api/v1/master/customers",
        json={"code": "C001", "name": "PT Pelanggan", "email": "c@example.com"},
    )
    assert customer.status_code == 201
    supplier = client.post("/api/v1/master/suppliers", json={"code": "S001", "name": "PT Suplier"})
    assert supplier.status_code == 201
    warehouse = client.post(
        "/api/v1/master/warehouses", json={"code": "WH1", "name": "Gudang 1"}
    )
    assert warehouse.status_code == 201
    currency = client.post(
        "/api/v1/master/currencies", json={"code": "IDR", "name": "Rupiah"}
    )
    assert currency.status_code == 201
    bad_currency = client.post(
        "/api/v1/master/currencies", json={"code": "RUPIAH", "name": "Bad"}
    )
    assert bad_currency.status_code == 422

    # usage count reflects references (FR-004 AC-2)
    uom = client.post("/api/v1/master/uoms", json={"code": "EA", "name": "Each"}).json()
    client.post(
        "/api/v1/master/items",
        json={"code": "IE", "name": "Item EA", "base_uom_id": uom["id"]},
    )
    assert service.count_usage(db_session, scope, "uoms", uuid.UUID(uom["id"])) == 1
    assert service.count_usage(db_session, scope, "customers", uuid.uuid4()) == 0
    assert models.TaxCode.__tablename__ == "tax_code"

def test_patch_null_required_fields_rejected(db_session: Session, make_client) -> None:
    scope, _, _ = _seed(db_session)
    client = make_client(scope)
    uom = client.post("/api/v1/master/uoms", json={"code": "U1", "name": "Unit"}).json()
    item = client.post(
        "/api/v1/master/items",
        json={"code": "I1", "name": "Item", "base_uom_id": uom["id"]},
    ).json()
    for payload in ({"name": None}, {"code": None}, {"base_uom_id": None}):
        resp = client.patch(f"/api/v1/master/items/{item['id']}", json=payload)
        assert resp.status_code == 422, payload
    ok = client.patch(f"/api/v1/master/items/{item['id']}", json={"description": None})
    assert ok.status_code == 200

def test_master_patch_cross_tenant_denied(db_session: Session, make_client) -> None:
    scope, _, _ = _seed(db_session)
    client = make_client(scope)
    uom = client.post("/api/v1/master/uoms", json={"code": "X1", "name": "X"}).json()
    other = TenantScope(
        workspace_id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=ALL_MASTER,
    )
    other_client = make_client(other)
    patch_resp = other_client.patch(
        f"/api/v1/master/uoms/{uom['id']}", json={"name": "Y"}
    )
    assert patch_resp.status_code == 404
    deact_resp = other_client.post(
        f"/api/v1/master/uoms/{uom['id']}/deactivate", json={"reason": "x"}
    )
    assert deact_resp.status_code == 404

def test_patch_currency_code_validation(db_session: Session, make_client) -> None:
    scope, _, _ = _seed(db_session)
    client = make_client(scope)
    created = client.post(
        "/api/v1/master/currencies", json={"code": "IDR", "name": "Rupiah"}
    )
    assert created.status_code == 201, created.text
    cid = created.json()["id"]
    for bad in ("US", "RUPIAH"):
        resp = client.patch(f"/api/v1/master/currencies/{cid}", json={"code": bad})
        assert resp.status_code == 422, bad
        assert resp.json()["error"]["code"] == "VALIDATION_FAILED"
    ok = client.patch(f"/api/v1/master/currencies/{cid}", json={"code": "usd"})
    assert ok.status_code == 200
    assert ok.json()["code"] == "USD"


def test_uom_conversion_permission_and_envelope(db_session: Session, make_client) -> None:
    scope, _, _ = _seed(db_session)
    client = make_client(scope)
    pcs = client.post("/api/v1/master/uoms", json={"code": "P1", "name": "Pieces"}).json()
    box = client.post("/api/v1/master/uoms", json={"code": "B1", "name": "Box"}).json()
    created = client.post(
        "/api/v1/master/uom-conversions",
        json={"from_uom_id": pcs["id"], "to_uom_id": box["id"], "factor": "12"},
    )
    assert created.status_code == 201
    listing = client.get("/api/v1/master/uom-conversions")
    assert listing.status_code == 200
    body = listing.json()
    assert body["meta"]["total"] == 1
    assert len(body["data"]) == 1
    viewer = TenantScope(
        workspace_id=scope.workspace_id,
        company_id=scope.company_id,
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=frozenset({"master_data.view"}),
    )
    denied = make_client(viewer).post(
        "/api/v1/master/uom-conversions",
        json={"from_uom_id": pcs["id"], "to_uom_id": box["id"], "factor": "2"},
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "PERMISSION_DENIED"
