"""S-1 scaffold smoke tests: app factory, correlation ID, error envelope."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_meta_endpoint_and_correlation_id() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/v1/meta", headers={"X-Correlation-ID": "corr-test-1"})
    assert resp.status_code == 200
    assert resp.headers["X-Correlation-ID"] == "corr-test-1"
    assert resp.json()["app"]


def test_unknown_route_uses_error_envelope() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert "correlation_id" in body["error"]
