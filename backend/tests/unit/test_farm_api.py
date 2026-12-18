"""Farm/plot CRUD and strict ownership isolation tests."""

from __future__ import annotations

from tests.unit.conftest import (
    auth_headers,
    create_farm,
    create_plot,
    register_and_login,
)


def test_farm_crud_lifecycle(api):
    token, _ = register_and_login(api, email="owner@example.org")
    farm_id = create_farm(api, token)

    listed = api.get("/api/v1/farms", headers=auth_headers(token))
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == farm_id

    patched = api.patch(
        f"/api/v1/farms/{farm_id}",
        json={"name": "Riverside Extended", "area_hectares": 15},
        headers=auth_headers(token),
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Riverside Extended"

    detail = api.get(f"/api/v1/farms/{farm_id}", headers=auth_headers(token))
    assert detail.json()["area_hectares"] == 15.0

    assert (
        api.delete(
            f"/api/v1/farms/{farm_id}", headers=auth_headers(token)
        ).status_code
        == 204
    )
    assert (
        api.get(f"/api/v1/farms/{farm_id}", headers=auth_headers(token)).status_code
        == 404
    )


def test_farm_validation_rejects_bad_coordinates(api):
    token, _ = register_and_login(api, email="coords@example.org")
    response = api.post(
        "/api/v1/farms",
        json={"name": "Nowhere", "latitude": 120},
        headers=auth_headers(token),
    )
    assert response.status_code == 422
    assert response.json()["status"] == 422


def test_plot_crud_and_nested_listing(api):
    token, _ = register_and_login(api, email="plots@example.org")
    farm_id = create_farm(api, token)
    plot_id = create_plot(api, token, farm_id)

    listed = api.get(
        f"/api/v1/farms/{farm_id}/plots", headers=auth_headers(token)
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    patched = api.patch(
        f"/api/v1/plots/{plot_id}",
        json={"soil_ph": 6.9},
        headers=auth_headers(token),
    )
    assert patched.status_code == 200
    assert patched.json()["soil_ph"] == 6.9

    assert (
        api.delete(
            f"/api/v1/plots/{plot_id}", headers=auth_headers(token)
        ).status_code
        == 204
    )


def test_ownership_isolation_between_users(api):
    token_a, _ = register_and_login(api, email="a@example.org")
    token_b, _ = register_and_login(api, email="b@example.org")

    farm_a = create_farm(api, token_a, name="A farm")
    plot_a = create_plot(api, token_a, farm_a)

    # B sees none of A's farms or plots, and direct access returns 404.
    assert api.get("/api/v1/farms", headers=auth_headers(token_b)).json()["total"] == 0
    assert (
        api.get(f"/api/v1/farms/{farm_a}", headers=auth_headers(token_b)).status_code
        == 404
    )
    assert (
        api.patch(
            f"/api/v1/farms/{farm_a}",
            json={"name": "Stolen"},
            headers=auth_headers(token_b),
        ).status_code
        == 404
    )
    assert (
        api.delete(
            f"/api/v1/farms/{farm_a}", headers=auth_headers(token_b)
        ).status_code
        == 404
    )
    assert (
        api.get(f"/api/v1/plots/{plot_a}", headers=auth_headers(token_b)).status_code
        == 404
    )
    assert (
        api.post(
            f"/api/v1/farms/{farm_a}/plots",
            json={"name": "Intrusion"},
            headers=auth_headers(token_b),
        ).status_code
        == 404
    )


def test_unauthenticated_access_is_rejected_everywhere(api):
    register_and_login(api, email="locked@example.org")
    farm_id = create_farm(
        api, register_and_login(api, email="locked2@example.org")[0]
    )
    assert api.get("/api/v1/farms").status_code == 401
    assert api.get(f"/api/v1/farms/{farm_id}").status_code == 401
    assert api.get("/api/v1/alerts").status_code == 401
