"""Unit-test fixtures: app-scoped SQLite engine + authenticated API clients."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.db import session as db_session
from app.db.base import Base
import app.models  # noqa: F401 (register models)
from app.main import app


@pytest.fixture()
def api(tmp_path):
    """TestClient bound to a fresh SQLite database (real session/persistence path)."""
    engine = create_engine(f"sqlite:///{tmp_path / 'phase3.db'}", future=True)
    Base.metadata.create_all(engine)
    db_session.configure_engine(str(engine.url))
    try:
        with TestClient(app) as client:
            yield client
    finally:
        db_session.dispose_engine()
        engine.dispose()


def register_and_login(
    client: TestClient, *, email: str = "farmer@example.org"
) -> tuple[str, str]:
    """Return (access_token, user_id) for a freshly registered account."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "fieldnotes7",
            "full_name": "Field Tester",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return body["access_token"], body["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_farm(
    client: TestClient, token: str, *, name: str = "Riverside Farm"
) -> str:
    response = client.post(
        "/api/v1/farms",
        json={"name": name, "area_hectares": 12.5},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def create_plot(client: TestClient, token: str, farm_id: str) -> str:
    response = client.post(
        f"/api/v1/farms/{farm_id}/plots",
        json={"name": "North plot", "area_hectares": 3.2, "soil_ph": 6.4},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def register_device(
    client: TestClient, token: str, plot_id: str, *, metric: str = "soil_moisture"
) -> dict:
    response = client.post(
        f"/api/v1/plots/{plot_id}/sensors",
        json={"metric": metric},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


__all__ = [
    "auth_headers",
    "create_farm",
    "create_plot",
    "register_and_login",
    "register_device",
    "uuid",
]
