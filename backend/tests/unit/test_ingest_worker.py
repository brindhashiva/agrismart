"""Simulated provider and ingestion-worker behavior tests."""

from __future__ import annotations

import asyncio
import random
from datetime import UTC, datetime, timedelta

import pytest

from app.integrations.sensors import SimulatedSensorProvider, validate_reading
from app.integrations.sensors.sanity import (
    ALERT_THRESHOLDS,
    SANITY_RANGES,
    SIMULATION_PROFILES,
)
from app.services.alert_service import effective_thresholds
from app.workers import ingest


SPEC = {
    "device_key": "sim-plot1-moist-01",
    "metric": "soil_moisture",
    "unit": "percent_vwc",
    "farm_id": "00000000-0000-0000-0000-000000000001",
    "plot_id": "00000000-0000-0000-0000-000000000002",
}


def _provider(clock_time: datetime) -> SimulatedSensorProvider:
    return SimulatedSensorProvider(
        lambda: asyncio.sleep(0, result=[]),
        interval_seconds=5.0,
        clock=lambda: clock_time,
    )


def test_provider_emits_contract_valid_simulated_readings():
    moment = datetime(2026, 12, 17, 14, 0, 0, tzinfo=UTC)
    provider = _provider(moment)
    reading = provider.build_reading(SPEC, moment)
    assert reading is not None
    validated = validate_reading(
        reading.model_dump(mode="json")
    )
    assert validated.data_source == "simulated"
    assert validated.metric == "soil_moisture"


def test_provider_is_deterministic_per_bucket():
    moment = datetime(2026, 12, 17, 14, 0, 0, tzinfo=UTC)
    first = _provider(moment).build_reading(SPEC, moment)
    second = SimulatedSensorProvider(
        lambda: asyncio.sleep(0, result=[]),
        interval_seconds=5.0,
        clock=lambda: moment,
    ).build_reading(SPEC, moment)
    assert first is not None and second is not None
    assert first.value == second.value

    later = moment + timedelta(minutes=1)
    third = _provider(later).build_reading(SPEC, later)
    assert third is not None
    # Same diurnal phase, different noise draw in another bucket.
    assert third.value != first.value or third.recorded_at != first.recorded_at


def test_provider_values_stay_inside_sanity_ranges():
    moment = datetime(2026, 12, 17, 6, 0, 0, tzinfo=UTC)
    provider = _provider(moment)
    for metric, profile in SIMULATION_PROFILES.items():
        low, high = SANITY_RANGES[metric]
        spec = {**SPEC, "metric": metric, "unit": "percent_vwc"}
        reading = provider.build_reading(spec, moment)
        assert reading is not None
        assert low <= reading.value <= high, (metric, reading.value)


def test_scenario_injection_flags_test_signals():
    moment = datetime(2026, 12, 17, 9, 0, 0, tzinfo=UTC)
    provider = _provider(moment)
    provider.inject_scenario(SPEC["device_key"], "drought")
    assert provider.active_scenario(SPEC["device_key"]) == "drought"
    reading = provider.build_reading(SPEC, moment)
    assert reading is not None
    low, high = SANITY_RANGES["soil_moisture"]
    assert reading.value <= low + 3.0
    # Scenario ticks are bounded: eventually inactive.
    for _ in range(8):
        provider.build_reading(SPEC, moment)
    assert provider.active_scenario(SPEC["device_key"]) is None


def test_unknown_scenario_rejected():
    provider = _provider(datetime.now(UTC))
    with pytest.raises(ValueError):
        provider.inject_scenario(SPEC["device_key"], "monsoon")


def test_threshold_overrides_merge_and_ignore_garbage(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("SENSOR_ALERT_THRESHOLDS", '{"soil_moisture": {"low": 18}}')
    get_settings.cache_clear()
    merged = effective_thresholds()
    assert merged["soil_moisture"]["low"] == 18
    assert merged["soil_moisture"]["high"] == ALERT_THRESHOLDS["soil_moisture"]["high"]

    monkeypatch.setenv("SENSOR_ALERT_THRESHOLDS", "not-json{")
    get_settings.cache_clear()
    assert effective_thresholds()["soil_moisture"]["low"] == 15.0
    get_settings.cache_clear()


def test_worker_tick_survives_database_unavailability(monkeypatch):
    """A failing database must not crash the worker loop."""

    def _boom():
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(ingest, "get_session_factory", _boom)

    async def scenario() -> None:
        provider = SimulatedSensorProvider(
            lambda: asyncio.sleep(0, result=[SPEC]),
            interval_seconds=5.0,
            clock=lambda: datetime(2026, 12, 17, 9, 0, 0, tzinfo=UTC),
        )
        worker = ingest.IngestionWorker(provider, publisher=None)
        await provider.start()
        reading = provider.build_reading(SPEC, datetime.now(UTC))
        await worker._process(reading)  # Must swallow the persistence failure.
        await worker.stop()

    asyncio.run(scenario())


def test_persist_reading_drops_unknown_device_gracefully(tmp_path):
    from sqlalchemy import create_engine

    from app.db.base import Base
    from app.db import session as db_session

    engine = create_engine(f"sqlite:///{tmp_path / 'drop.db'}")
    Base.metadata.create_all(engine)
    db_session.configure_engine(str(engine.url))
    try:
        payload = {
            **SPEC,
            "farm_id": SPEC["farm_id"],
            "plot_id": SPEC["plot_id"],
            "value": 30.0,
            "unit": "percent_vwc",
            "recorded_at": datetime.now(UTC).isoformat(),
            "quality": "good",
            "data_source": "simulated",
        }
        assert ingest.persist_reading(payload) is None
    finally:
        db_session.dispose_engine()
        engine.dispose()


def test_random_module_not_perturbed_by_provider():
    state = random.getstate()
    _provider(datetime.now(UTC)).build_reading(
        SPEC, datetime(2026, 12, 17, 12, 0, 0, tzinfo=UTC)
    )
    assert random.getstate() == state
