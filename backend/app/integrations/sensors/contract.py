"""Canonical sensor reading contract and provider interface.

Implements the schema documented in documentation/SENSOR_DATA_INTERFACE.md. Every
reading carries a mandatory ``data_source`` lineage so simulated data can never be
confused with mentor-delivered hardware measurements, in transport, storage or API.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.0"

#: Controlled metric -> unit vocabulary (mirrors the metric enum in app/models/base.py).
METRIC_UNITS: dict[str, str] = {
    "soil_moisture": "percent_vwc",
    "soil_temperature": "celsius",
    "air_temperature": "celsius",
    "air_humidity": "percent",
    "light": "lux",
    "rainfall": "mm_per_hour",
    "ph": "ph",
    "npk_n": "mg_per_kg",
    "npk_p": "mg_per_kg",
    "npk_k": "mg_per_kg",
    "co2": "ppm",
}

DataSource = Literal["simulated", "hardware"]
Quality = Literal["good", "suspect", "interpolated"]


class SensorReading(BaseModel):
    """Canonical reading exchanged between providers and the ingestion worker."""

    model_config = ConfigDict(frozen=True)

    schema_version: str = Field(default=SCHEMA_VERSION, pattern=r"^\d+\.\d+$")
    device_key: str = Field(min_length=1, max_length=120)
    farm_id: uuid.UUID
    plot_id: uuid.UUID
    metric: str = Field(pattern="^[a-z0-9_]+$")
    value: float
    unit: str = Field(min_length=1, max_length=40)
    recorded_at: datetime
    quality: Quality = "good"
    data_source: DataSource
    raw_value: float | None = None
    calibration: dict[str, float | str | None] | None = None


def validate_reading(payload: dict[str, object]) -> SensorReading:
    """Validate an incoming payload against the canonical contract.

    Unknown metrics or missing lineage raise ``ValidationError``; callers must reject
    (log + drop) rather than coerce, per SENSOR_DATA_INTERFACE.md.
    """
    reading = SensorReading.model_validate(payload)
    expected_unit = METRIC_UNITS.get(reading.metric)
    if expected_unit is None:
        raise ValueError(f"unknown metric: {reading.metric}")
    if reading.unit != expected_unit:
        raise ValueError(
            f"unit mismatch for {reading.metric}: expected {expected_unit}, "
            f"got {reading.unit}"
        )
    recorded_at = reading.recorded_at
    if recorded_at.tzinfo is None or recorded_at.utcoffset() != timedelta(0):
        raise ValueError("recorded_at must include a UTC timezone (UTC ISO 8601)")
    # Normalize offset spellings (+00:00, Z, UTC) to the canonical UTC instant.
    reading = reading.model_copy(update={"recorded_at": recorded_at.astimezone(UTC)})
    return reading


class SensorProvider(ABC):
    """Interface every sensor source must implement.

    ``SimulatedSensorProvider`` (Phase 3) and ``MqttHardwareProvider`` (hardware phase)
    both produce canonical readings; ingestion code depends on this interface only.
    """

    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    async def readings(self) -> AsyncIterator[SensorReading]: ...

    @abstractmethod
    async def start(self) -> None: ...

    @abstractmethod
    async def stop(self) -> None: ...
