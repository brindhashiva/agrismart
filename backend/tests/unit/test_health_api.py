"""API health tests (no database required)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import __version__
from app.api.v1.routes import health as health_routes
from app.main import app

client = TestClient(app)


def test_root_service_metadata() -> None:
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "agrismart-api"
    assert body["api"] == "/api/v1"


def test_api_v1_index_lists_shipped_modules() -> None:
    response = client.get("/api/v1")
    assert response.status_code == 200
    body = response.json()
    assert body["modules"] == [
        "health",
        "auth",
        "users",
        "farms",
        "plots",
        "sensors",
        "sensor-readings",
        "alerts",
    ]


def test_health_live_returns_service_status() -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "agrismart-api"
    assert body["version"] == __version__
    assert body["environment"] == "test"


def test_health_ready_reports_api_and_database(monkeypatch) -> None:
    monkeypatch.setattr(
        health_routes, "_check_database", lambda: None or _db_ok()
    )
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert {component["component"] for component in body["components"]} == {
        "api", "database"
    }


def test_health_db_returns_503_when_database_unreachable(monkeypatch) -> None:
    def _fail():
        raise RuntimeError("connection refused")

    monkeypatch.setattr(health_routes, "get_engine", lambda: _raising_engine(_fail))
    response = client.get("/api/v1/health/db")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "unavailable"
    assert body["components"][0]["component"] == "database"


def _db_ok():
    from app.schemas.common import ComponentStatus

    return ComponentStatus(component="database", status="ok")


class _raising_engine:
    def __init__(self, fail):
        self._fail = fail

    def connect(self):
        class _Conn:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def execute(self, *_a, **_k):
                self.fail()
                raise RuntimeError("connection refused")

        conn = _Conn()
        conn.fail = self._fail
        return conn


def _raising_engine(fail):
    return _raising_engine(fail)


def test_unknown_route_returns_problem_envelope() -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert set(body) >= {"type", "title", "status", "detail", "trace_id"}
    assert body["status"] == 404


def test_method_not_allowed_returns_problem_envelope() -> None:
    response = client.post("/api/v1/health/live")
    assert response.status_code == 405
    assert "trace_id" in response.json()
