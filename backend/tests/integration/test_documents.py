"""S-3 tests: documents API upload/list/download/update/deactivate (FR-090; INV-29)."""

import hashlib
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.tenant_context import TenantScope
from app.modules.audit.models import AuditEvent
from app.modules.documents.models import Document

ALL_DOC_PERMS = frozenset(
    {
        "document.view",
        "document.create",
        "document.update",
        "document.admin",
        "document.export",
    }
)
SMALL_LIMIT = {
    "KERJAI_MAX_UPLOAD_BYTES": "1000",
    "KERJAI_ALLOWED_UPLOAD_MIMES": "text/plain,application/pdf",
}


def _scope(perms: frozenset[str] = ALL_DOC_PERMS, **overrides: uuid.UUID) -> TenantScope:
    return TenantScope(
        workspace_id=overrides.get("workspace_id", uuid.uuid4()),
        company_id=overrides.get("company_id", uuid.uuid4()),
        branch_id=None,
        user_id=uuid.uuid4(),
        permissions=perms,
        actor_email="docs@example.com",
    )


def _upload(
    client,
    *,
    name: str = "Doc A",
    content: bytes = b"hello document",
    filename: str = "a.txt",
    mime: str = "text/plain",
    key: str | None = "key-1",
    description: str | None = None,
    classification: str | None = None,
):
    headers = {"Idempotency-Key": key} if key is not None else {}
    data = {"name": name}
    if description is not None:
        data["description"] = description
    if classification is not None:
        data["classification"] = classification
    return client.post(
        "/api/v1/documents",
        files={"file": (filename, content, mime)},
        data=data,
        headers=headers,
    )


def test_upload_list_download_view_versions_and_audit(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    scope = _scope()
    client = make_client(scope)
    content = b"hello document storage"
    resp = _upload(client, content=content)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["name"] == "Doc A"
    assert body["version"] == 1
    assert body["status"] == "ACTIVE"
    assert body["malware_scan_status"] == "NOT_SCANNED"
    assert body["checksum_sha256"] == hashlib.sha256(content).hexdigest()
    assert body["size_bytes"] == len(content)
    assert "storage_key" not in body
    doc_id = body["id"]

    listing = client.get("/api/v1/documents")
    assert listing.status_code == 200
    assert listing.json()["meta"]["total"] == 1
    assert listing.json()["data"][0]["id"] == doc_id

    detail = client.get(f"/api/v1/documents/{doc_id}")
    assert detail.status_code == 200

    versions = client.get(f"/api/v1/documents/{doc_id}/versions")
    assert versions.status_code == 200
    assert len(versions.json()) == 1
    assert versions.json()[0]["version"] == 1

    download = client.get(f"/api/v1/documents/{doc_id}/download")
    assert download.status_code == 200
    assert download.content == content
    assert download.headers["X-Checksum-SHA256"] == body["checksum_sha256"]
    assert "attachment" in download.headers["content-disposition"]

    events = db_session.execute(
        select(AuditEvent).where(AuditEvent.entity == "document")
    ).scalars().all()
    actions = {e.action for e in events}
    assert {"upload", "view", "download"} <= actions
    assert all(e.workspace_id == scope.workspace_id for e in events)
    # stored file lives under the configured storage root
    assert any(tmp_path.iterdir())


def test_upload_idempotency(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    first = _upload(client, key="idem-1")
    assert first.status_code == 201
    replay = _upload(client, key="idem-1")
    assert replay.status_code == 200
    assert replay.json()["id"] == first.json()["id"]
    count = db_session.execute(select(Document)).scalars().all()
    assert len(count) == 1

    conflict = _upload(client, content=b"different payload", key="idem-1")
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    missing = _upload(client, key=None)
    assert missing.status_code == 422

    second = _upload(client, key="idem-2", name="Doc B")
    assert second.status_code == 201
    assert len(db_session.execute(select(Document)).scalars().all()) == 2


def test_upload_validation_inv29(make_client, override_settings, tmp_path: Path) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    bad_mime = _upload(client, mime="text/html", key="m1")
    assert bad_mime.status_code == 422
    assert bad_mime.json()["error"]["code"] == "VALIDATION_FAILED"
    too_big = _upload(client, content=b"x" * 1001, key="m2")
    assert too_big.status_code == 422
    empty = _upload(client, content=b"", key="m3")
    assert empty.status_code == 422
    assert not any(p for p in tmp_path.iterdir() if p.is_file())


def test_permissions_and_cross_tenant(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    owner_scope = _scope()
    owner = make_client(owner_scope)
    doc_id = _upload(owner, key="perm-1").json()["id"]

    viewer = make_client(
        _scope(
            frozenset({"document.view"}),
            workspace_id=owner_scope.workspace_id,
            company_id=owner_scope.company_id,
        )
    )
    assert viewer.get("/api/v1/documents").status_code == 200
    assert viewer.get(f"/api/v1/documents/{doc_id}").status_code == 200
    assert _upload(viewer, key="perm-2").status_code == 403
    assert viewer.get(f"/api/v1/documents/{doc_id}/download").status_code == 403
    assert viewer.patch(f"/api/v1/documents/{doc_id}", json={"name": "X"}).status_code == 403
    assert viewer.post(
        f"/api/v1/documents/{doc_id}/deactivate", json={"reason": "x"}
    ).status_code == 403

    other_ws = make_client(_scope())
    assert other_ws.get("/api/v1/documents").json()["meta"]["total"] == 0
    assert other_ws.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert other_ws.get(f"/api/v1/documents/{doc_id}/download").status_code == 404
    assert other_ws.get(f"/api/v1/documents/{doc_id}/versions").status_code == 404
    assert other_ws.patch(f"/api/v1/documents/{doc_id}", json={"name": "X"}).status_code == 404

    same_ws_other_company = make_client(
        _scope(workspace_id=owner_scope.workspace_id, company_id=uuid.uuid4())
    )
    assert same_ws_other_company.get(f"/api/v1/documents/{doc_id}").status_code == 404


def test_update_metadata_and_deactivate(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    scope = _scope()
    client = make_client(scope)
    doc_id = _upload(client, key="upd-1", classification="INTERNAL").json()["id"]

    upd = client.patch(
        f"/api/v1/documents/{doc_id}",
        json={"name": "Nama Baru", "classification": "RESTRICTED"},
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["name"] == "Nama Baru"
    assert upd.json()["classification"] == "RESTRICTED"
    assert client.patch(f"/api/v1/documents/{doc_id}", json={"name": None}).status_code == 422

    deact = client.post(
        f"/api/v1/documents/{doc_id}/deactivate", json={"reason": "tidak berlaku"}
    )
    assert deact.status_code == 200
    assert deact.json()["status"] == "INACTIVE"
    assert client.get(f"/api/v1/documents/{doc_id}/download").status_code == 404
    assert client.get(f"/api/v1/documents/{doc_id}").json()["status"] == "INACTIVE"
    # no DELETE route (FR-090 AC-5; TODO-DECISION(OD-20))
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 405
    events = db_session.execute(
        select(AuditEvent).where(AuditEvent.entity == "document")
    ).scalars().all()
    assert {"upload", "update", "deactivate"} <= {e.action for e in events}
    deact_event = [e for e in events if e.action == "deactivate"][0]
    assert deact_event.reason == "tidak berlaku"

def test_upload_idempotency_covers_metadata_fields(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    first = _upload(client, key="meta-1", description="desc A", classification="INTERNAL")
    assert first.status_code == 201
    replay_same = _upload(
        client, key="meta-1", description="desc A", classification="INTERNAL"
    )
    assert replay_same.status_code == 200
    assert replay_same.json()["id"] == first.json()["id"]
    diff_desc = _upload(client, key="meta-1", description="desc B", classification="INTERNAL")
    assert diff_desc.status_code == 409
    assert diff_desc.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    diff_class = _upload(client, key="meta-1", description="desc A", classification="PUBLIC")
    assert diff_class.status_code == 409


def test_upload_rejects_magic_byte_mismatch(
    make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    resp = _upload(
        client, filename="fake.pdf", mime="application/pdf", content=b"not a pdf", key="magic-1"
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_FAILED"
    assert not any(p for p in tmp_path.iterdir() if p.is_file())
    ok = _upload(
        client, filename="real.pdf", mime="application/pdf", content=b"%PDF-1.4 data", key="magic-2"
    )
    assert ok.status_code == 201


def test_malware_scan_flag_fails_closed(
    make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(
        KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path),
        KERJAI_MAX_UPLOAD_BYTES="1000",
        KERJAI_ALLOWED_UPLOAD_MIMES="text/plain",
        KERJAI_MALWARE_SCAN_ENABLED="true",
    )
    resp = _upload(make_client(_scope()), key="mw-1")
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "MALWARE_SCAN_UNAVAILABLE"
    assert not any(p for p in tmp_path.iterdir() if p.is_file())


def test_invalid_state_transitions_on_inactive_document(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    doc_id = _upload(client, key="state-1").json()["id"]
    assert client.post(
        f"/api/v1/documents/{doc_id}/deactivate", json={"reason": "nonaktif"}
    ).status_code == 200
    patch_resp = client.patch(f"/api/v1/documents/{doc_id}", json={"name": "X"})
    assert patch_resp.status_code == 409
    assert patch_resp.json()["error"]["code"] == "STATE_TRANSITION_INVALID"
    again = client.post(
        f"/api/v1/documents/{doc_id}/deactivate", json={"reason": "lagi"}
    )
    assert again.status_code == 409


def test_file_cleaned_when_db_write_fails(
    db_session: Session, override_settings, tmp_path: Path, monkeypatch
) -> None:
    import pytest

    from app.modules.documents import service
    from app.modules.documents.repository import DocumentsRepository

    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)

    def boom(self, document):  # noqa: ANN001, ANN202
        raise RuntimeError("db failure")

    monkeypatch.setattr(DocumentsRepository, "add", boom)
    with pytest.raises(RuntimeError):
        service.upload_document(
            db_session,
            _scope(),
            name="Doc",
            description=None,
            classification=None,
            filename="a.txt",
            content_type="text/plain",
            data=b"hello",
            idempotency_key="fail-1",
        )
    assert not any(p for p in tmp_path.iterdir() if p.is_file())


def test_idempotency_race_replays_and_cleans_orphan(
    db_session: Session, make_client, override_settings, tmp_path: Path, monkeypatch
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    first = _upload(client, key="race-1")
    assert first.status_code == 201

    from app.modules.documents.repository import DocumentsRepository

    original = DocumentsRepository.find_by_idempotency_key
    calls = {"n": 0}

    def raced(self, workspace_id, company_id, key):  # noqa: ANN001, ANN202
        calls["n"] += 1
        if calls["n"] == 1:
            return None
        return original(self, workspace_id, company_id, key)

    monkeypatch.setattr(DocumentsRepository, "find_by_idempotency_key", raced)
    replay = _upload(client, key="race-1")
    assert replay.status_code == 200
    assert replay.json()["id"] == first.json()["id"]
    files = [p for p in tmp_path.iterdir() if p.is_file()]
    assert len(files) == 1

def test_permission_denied_view_endpoints_and_cross_tenant_all_routes(
    db_session: Session, make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    owner_scope = _scope()
    owner = make_client(owner_scope)
    doc_id = _upload(owner, key="r201-1").json()["id"]

    no_perms = make_client(
        _scope(
            frozenset(),
            workspace_id=owner_scope.workspace_id,
            company_id=owner_scope.company_id,
        )
    )
    assert no_perms.get("/api/v1/documents").status_code == 403
    assert no_perms.get(f"/api/v1/documents/{doc_id}").status_code == 403
    assert no_perms.get(f"/api/v1/documents/{doc_id}/versions").status_code == 403

    other_ws = make_client(_scope())
    assert other_ws.get(f"/api/v1/documents/{doc_id}/download").status_code == 404
    assert other_ws.patch(f"/api/v1/documents/{doc_id}", json={"name": "X"}).status_code == 404
    assert other_ws.post(
        f"/api/v1/documents/{doc_id}/deactivate", json={"reason": "x"}
    ).status_code == 404

    other_company = make_client(
        _scope(workspace_id=owner_scope.workspace_id, company_id=uuid.uuid4())
    )
    assert other_company.get(f"/api/v1/documents/{doc_id}/versions").status_code == 404
    assert other_company.get(f"/api/v1/documents/{doc_id}/download").status_code == 404
    assert other_company.patch(
        f"/api/v1/documents/{doc_id}", json={"name": "X"}
    ).status_code == 404
    assert other_company.post(
        f"/api/v1/documents/{doc_id}/deactivate", json={"reason": "x"}
    ).status_code == 404


def test_whitespace_and_length_validation(
    make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    doc_id = _upload(client, key="r202-1").json()["id"]
    blank_patch = client.patch(f"/api/v1/documents/{doc_id}", json={"name": "   "})
    assert blank_patch.status_code == 422
    blank_reason = client.post(
        f"/api/v1/documents/{doc_id}/deactivate", json={"reason": "   "}
    )
    assert blank_reason.status_code == 422

    long_name = _upload(client, key="r203-1", name="x" * 256)
    assert long_name.status_code == 422
    long_key = _upload(client, key="k" * 129)
    assert long_key.status_code == 422
    long_class = _upload(client, key="r203-2", classification="c" * 101)
    assert long_class.status_code == 422


def test_body_limit_middleware_rejects_oversized_declared_content_length(
    make_client, override_settings, tmp_path: Path
) -> None:
    override_settings(KERJAI_DOCUMENT_STORAGE_ROOT=str(tmp_path), **SMALL_LIMIT)
    client = make_client(_scope())
    resp = client.post(
        "/api/v1/documents",
        content=b"x",
        headers={
            "Content-Length": "5000000",
            "Idempotency-Key": "big-1",
            "Content-Type": "text/plain",
        },
    )
    assert resp.status_code == 413
    assert resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
