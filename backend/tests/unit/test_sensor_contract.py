"""Canonical sensor contract validation tests (interface level, no transport)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.integrations.sensors import validate_reading


def _payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": "1.0",
        "device_key": "sim-plot1-moist-01",
        "farm_id": str(uuid.uuid4()),
        "plot_id": str(uuid.uuid4()),
        "metric": "soil_moisture",
        "value": 27.4,
        "unit": "percent_vwc",
        "recorded_at": datetime.now(UTC).isoformat(),
        "quality": "good",
        "data_source": "simulated",
    }
    payload.update(overrides)
    return payload


def test_valid_simulated_reading_passes() -> None:
    reading = validate_reading(_payload())
    assert reading.data_source == "simulated"
    assert reading.unit == "percent_vwc"


def test_missing_data_source_is_rejected() -> None:
    payload = _payload()
    del payload["data_source"]
    with pytest.raises(ValidationError):
        validate_reading(payload)


def test_unknown_metric_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown metric"):
        validate_reading(_payload(metric="wind_speed", unit="kph"))


def test_unit_mismatch_is_rejected() -> None:
    with pytest.raises(ValueError, match="unit mismatch"):
        validate_reading(_payload(unit="celsius"))


def test_naive_timestamp_is_rejected() -> None:
    naive = datetime.now(UTC).replace(tzinfo=None).isoformat()
    with pytest.raises(ValueError, match="timezone"):
        validate_reading(_payload(recorded_at=naive))


def test_default_quality_and_schema_version() -> None:
    reading = validate_reading(_payload())
    assert reading.quality == "good"
    assert reading.schema_version == "1.0"


def test_hardware_lineage_is_accepted() -> None:
    # The contract accepts both provider lineages; it must never guess one.
    reading = validate_reading(_payload(data_source="hardware"))
    assert reading.data_source == "hardware"


def test_invalid_lineage_is_rejected() -> None:
    with pytest.raises(ValidationError):
        validate_reading(_payload(data_source="guessed"))
