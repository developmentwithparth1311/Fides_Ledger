import sqlite3

from fastapi.testclient import TestClient

from vyaparsetu.main import create_app


def test_health_endpoint_returns_ok_and_request_id() -> None:
    client = TestClient(create_app())
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "vyaparsetu-backend"
    assert payload["sqlite_version"] == sqlite3.sqlite_version
    assert payload["request_id"].startswith("req_")
    assert response.headers["X-Request-Id"] == payload["request_id"]


def test_v1_health_endpoint_propagates_request_id() -> None:
    client = TestClient(create_app())
    response = client.get("/api/v1/health", headers={"X-Request-Id": "req_custom_123"})

    assert response.status_code == 200
    assert response.json()["request_id"] == "req_custom_123"
    assert response.headers["X-Request-Id"] == "req_custom_123"
