"""Sensor device, historical reading and alert endpoint tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.workers.ingest import persist_reading

from tests.unit.conftest import (
    auth_headers,
    create_farm,
    create_plot,
    register_and_login,
    register_device,
)


def _payload(
    device: dict, farm_id: str, *, value: float, recorded_at: datetime
) -> dict:
    return {
        "schema_version": "1.0",
        "device_key": device["device_key"],
        "farm_id": farm_id,
        "plot_id": device["plot_id"],
        "metric": device["metric"],
        "value": value,
        "unit": device["unit"],
        "recorded_at": recorded_at.isoformat(),
        "quality": "good",
        "data_source": "simulated",
    }


def _seed(api, token: str, *, value: float = 31.0) -> dict:
    farm_id = create_farm(api, token)
    plot_id = create_plot(api, token, farm_id)
    device = register_device(api, token, plot_id)
    recorded_at = datetime.now(UTC)
    persist_reading(_payload(device, farm_id, value=value, recorded_at=recorded_at))
    return {"farm_id": farm_id, "plot_id": plot_id, "device": device,
            "recorded_at": recorded_at}


def test_device_registration_contract(api):
    token, _ = register_and_login(api, email="devices@example.org")
    farm_id = create_farm(api, token)
    plot_id = create_plot(api, token, farm_id)
    device = register_device(api, token, plot_id, metric="soil_moisture")

    assert device["unit"] == "percent_vwc"
    assert device["device_type"] == "simulator"
    assert device["data_source"] == "simulated"
    assert device["status"] == "active"
    assert device["device_key"].startswith("sim-")

    listed = api.get(
        f"/api/v1/plots/{plot_id}/sensors", headers=auth_headers(token)
    )
    assert listed.json()["items"][0]["id"] == device["id"]


def test_device_registration_rejects_unknown_metric_and_hardware(api):
    token, _ = register_and_login(api, email="reject@example.org")
    farm_id = create_farm(api, token)
    plot_id = create_plot(api, token, farm_id)

    unknown = api.post(
        f"/api/v1/plots/{plot_id}/sensors",
        json={"metric": "wind_speed"},
        headers=auth_headers(token),
    )
    assert unknown.status_code == 422
    assert "Supported metrics" in unknown.json()["detail"]

    hardware = api.post(
        f"/api/v1/plots/{plot_id}/sensors",
        json={"metric": "soil_moisture", "data_source": "hardware"},
        headers=auth_headers(token),
    )
    assert hardware.status_code == 422
    assert "hardware" in hardware.json()["detail"].lower()


def test_device_patch_and_delete(api):
    token, _ = register_and_login(api, email="patch@example.org")
    farm_id = create_farm(api, token)
    plot_id = create_plot(api, token, farm_id)
    device = register_device(api, token, plot_id)

    patched = api.patch(
        f"/api/v1/sensors/{device['id']}",
        json={"status": "inactive"},
        headers=auth_headers(token),
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "inactive"

    assert (
        api.delete(
            f"/api/v1/sensors/{device['id']}", headers=auth_headers(token)
        ).status_code
        == 204
    )


def test_historical_readings_return_labeled_simulated_lineage(api):
    token, _ = register_and_login(api, email="history@example.org")
    seeded = _seed(api, token)
    device = seeded["device"]

    readings = api.get(
        f"/api/v1/sensors/{device['id']}/readings",
        headers=auth_headers(token),
    )
    assert readings.status_code == 200
    page = readings.json()
    assert page["total"] == 1
    item = page["items"][0]
    assert item["data_source"] == "simulated"
    assert item["quality"] == "good"
    assert item["unit"] == "percent_vwc"
    assert item["metric"] == "soil_moisture"

    plot_readings = api.get(
        f"/api/v1/plots/{seeded['plot_id']}/readings?metric=soil_moisture",
        headers=auth_headers(token),
    )
    assert plot_readings.json()["total"] == 1

    other_metric = api.get(
        f"/api/v1/plots/{seeded['plot_id']}/readings?metric=co2",
        headers=auth_headers(token),
    )
    assert other_metric.json()["total"] == 0


def test_ingestion_is_idempotent_for_duplicate_timestamps(api):
    token, _ = register_and_login(api, email="dup@example.org")
    seeded = _seed(api, token)
    device = seeded["device"]
    farm_id = seeded["farm_id"]

    # A distinct timestamp produces a second row.
    stamp = datetime.now(UTC) + timedelta(seconds=1)
    persist_reading(
        _payload(device, farm_id, value=32.0, recorded_at=stamp)
    )
    page = api.get(
        f"/api/v1/sensors/{device['id']}/readings",
        headers=auth_headers(token),
    ).json()
    assert page["total"] == 2

    # Replaying the exact same timestamp is skipped, not duplicated.
    replay_payload = _payload(device, farm_id, value=32.5, recorded_at=stamp)
    assert persist_reading(replay_payload) == ("duplicate", device["device_key"])
    replayed = api.get(
        f"/api/v1/sensors/{device['id']}/readings",
        headers=auth_headers(token),
    ).json()
    assert replayed["total"] == 2


def test_alert_generation_dedupe_and_resolution(api):
    token, _ = register_and_login(api, email="alerts@example.org")
    farm_id = create_farm(api, token)
    plot_id = create_plot(api, token, farm_id)
    device = register_device(api, token, plot_id)

    persist_reading(
        _payload(device, farm_id, value=5.0, recorded_at=datetime.now(UTC))
    )
    farm_alerts = api.get(
        f"/api/v1/alerts/farms/{farm_id}", headers=auth_headers(token)
    )
    assert farm_alerts.status_code == 200
    alerts = farm_alerts.json()
    assert alerts["total"] == 1
    alert = alerts["items"][0]
    assert alert["alert_type"] == "threshold_low"
    assert alert["data_source"] == "simulated"
    assert "preliminary engineering threshold" in alert["message"]

    # A second breach is deduplicated while the alert stays open.
    persist_reading(
        _payload(
            device,
            farm_id,
            value=4.5,
            recorded_at=datetime.now(UTC) + timedelta(seconds=1),
        )
    )
    still_one = api.get(
        f"/api/v1/alerts/farms/{farm_id}", headers=auth_headers(token)
    ).json()
    assert still_one["total"] == 1

    resolved = api.post(
        f"/api/v1/alerts/{alert['id']}/resolve", headers=auth_headers(token)
    )
    assert resolved.status_code == 200
    assert resolved.json()["resolved_at"] is not None

    # After resolution the next breach opens a new alert.
    persist_reading(
        _payload(
            device,
            farm_id,
            value=3.0,
            recorded_at=datetime.now(UTC) + timedelta(seconds=2),
        )
    )
    reopened = api.get(
        f"/api/v1/alerts/farms/{farm_id}", headers=auth_headers(token)
    ).json()
    assert reopened["total"] == 2


def test_alert_feed_is_scoped_to_the_caller(api):
    token, _ = register_and_login(api, email="scope-a@example.org")
    other_token, _ = register_and_login(api, email="scope-b@example.org")
    _seed(api, token, value=5.0)  # raises an alert for the first user only

    mine = api.get("/api/v1/alerts", headers=auth_headers(token))
    theirs = api.get("/api/v1/alerts", headers=auth_headers(other_token))
    assert mine.json()["total"] >= 1
    assert theirs.json()["total"] == 0


def test_other_user_cannot_read_readings_devices_or_alerts(api):
    token, _ = register_and_login(api, email="iso-a@example.org")
    other_token, _ = register_and_login(api, email="iso-b@example.org")
    seeded = _seed(api, token)
    device = seeded["device"]

    assert (
        api.get(
            f"/api/v1/sensors/{device['id']}/readings",
            headers=auth_headers(other_token),
        ).status_code
        == 404
    )
    assert (
        api.get(
            f"/api/v1/sensors/{device['id']}", headers=auth_headers(other_token)
        ).status_code
        == 404
    )
    assert (
        api.get(
            f"/api/v1/alerts/farms/{seeded['farm_id']}",
            headers=auth_headers(other_token),
        ).status_code
        == 404
    )
    assert (
        api.get(
            f"/api/v1/alerts/plots/{seeded['plot_id']}",
            headers=auth_headers(other_token),
        ).status_code
        == 404
    )
