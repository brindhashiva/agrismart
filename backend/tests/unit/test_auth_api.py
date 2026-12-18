"""Authentication endpoint tests: registration, login, refresh rotation, guards."""

from __future__ import annotations

import pytest

from tests.unit.conftest import auth_headers, register_and_login


def test_register_returns_token_pair_without_password(api):
    body = api.post(
        "/api/v1/auth/register",
        json={
            "email": "Farmer@Example.ORG ",
            "password": "orchard123",
            "full_name": "Lakshmi",
        },
    ).json()
    assert set(body) == {
        "access_token", "refresh_token", "token_type", "user"
    }
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "farmer@example.org"
    assert "password_hash" not in body["user"]
    assert body["user"]["role"] == "farmer"


def test_duplicate_email_is_rejected(api):
    register_and_login(api)
    response = api.post(
        "/api/v1/auth/register",
        json={"email": "farmer@example.org", "password": "orchard123"},
    )
    assert response.status_code == 409
    assert response.json()["status"] == 409


@pytest.mark.parametrize(
    "password", ["short1", "nodigitshere", "12345678", "no digits here"]
)
def test_weak_password_is_rejected(api, password):
    response = api.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.org", "password": password},
    )
    assert response.status_code == 422


def test_login_success_and_failure(api):
    register_and_login(api, email="known@example.org")
    ok = api.post(
        "/api/v1/auth/login",
        json={"email": "known@example.org", "password": "fieldnotes7"},
    )
    assert ok.status_code == 200
    bad = api.post(
        "/api/v1/auth/login",
        json={"email": "known@example.org", "password": "wrongpass1"},
    )
    assert bad.status_code == 401
    missing = api.post(
        "/api/v1/auth/login",
        json={"email": "ghost@example.org", "password": "whatever9"},
    )
    assert missing.status_code == 401


def test_me_requires_bearer_token(api):
    assert api.get("/api/v1/auth/me").status_code == 401
    token, user_id = register_and_login(api)
    response = api.get("/api/v1/auth/me", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.json()["id"] == user_id


def test_refresh_token_cannot_act_as_access_token(api):
    body = api.post(
        "/api/v1/auth/register",
        json={"email": "types@example.org", "password": "fieldnotes7"},
    ).json()
    assert (
        api.get("/api/v1/auth/me", headers=auth_headers(body["refresh_token"])).status_code
        == 401
    )


def test_refresh_rotation_revokes_old_token(api):
    body = api.post(
        "/api/v1/auth/register",
        json={"email": "rotate@example.org", "password": "fieldnotes7"},
    ).json()
    first_refresh = body["refresh_token"]

    rotated = api.post(
        "/api/v1/auth/refresh", json={"refresh_token": first_refresh}
    )
    assert rotated.status_code == 200
    rotated_body = rotated.json()
    assert rotated_body["access_token"] != body["access_token"]

    # The original refresh token must now be rejected (revoked).
    replay = api.post(
        "/api/v1/auth/refresh", json={"refresh_token": first_refresh}
    )
    assert replay.status_code == 401

    # The rotated pair remains usable and a second rotation succeeds.
    second = api.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated_body["refresh_token"]},
    )
    assert second.status_code == 200


def test_garbage_tokens_are_rejected(api):
    assert (
        api.get(
            "/api/v1/auth/me", headers=auth_headers("not-a-token")
        ).status_code
        == 401
    )


def test_profile_update_persists_validated_language_only(api):
    token, _ = register_and_login(api, email="profile@example.org")
    good = api.patch(
        "/api/v1/users/me",
        json={"full_name": "Renamed Farmer"},
        headers=auth_headers(token),
    )
    assert good.status_code == 200
    assert good.json()["full_name"] == "Renamed Farmer"

    unvalidated = api.patch(
        "/api/v1/users/me",
        json={"preferred_language": "ta"},
        headers=auth_headers(token),
    )
    assert unvalidated.status_code == 422
