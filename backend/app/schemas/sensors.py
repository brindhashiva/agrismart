"""Sensor device, reading and alert schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

METRIC_CHOICES = [
    "soil_moisture", "soil_temperature", "air_temperature", "air_humidity",
    "light", "rainfall", "ph", "npk_n", "npk_p", "npk_k", "co2",
]


class SensorDeviceCreate(BaseModel):
    metric: str = Field(pattern="^[a-z0-9_]+$")
    device_key: str | None = Field(default=None, min_length=1, max_length=120)
    status: str | None = Field(default=None, pattern="^(active|inactive|error)$")
    calibrated_at: datetime | None = None
    calibration_offset: float = Field(default=0.0)
    calibration_scale: float = Field(default=1.0)

    # Registering hardware devices is rejected until the hardware integration phase.
    data_source: str | None = Field(default=None, pattern="^(simulated|hardware)$")


class SensorDevicePatch(BaseModel):
    status: str | None = Field(default=None, pattern="^(active|inactive|error)$")
    calibrated_at: datetime | None = None
    calibration_offset: float | None = Field(default=None)
    calibration_scale: float | None = Field(default=None)


class SensorDeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plot_id: uuid.UUID
    device_key: str
    device_type: str
    metric: str
    unit: str
    data_source: str
    status: str
    calibrated_at: datetime | None
    calibration_offset: float
    calibration_scale: float
    created_at: datetime


class SensorReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    device_id: uuid.UUID
    plot_id: uuid.UUID
    farm_id: uuid.UUID
    metric: str | None = None
    value: float
    unit: str
    recorded_at: datetime
    data_source: str
    quality: str


class ReadingPage(BaseModel):
    items: list[SensorReadingOut]
    total: int


class SensorAlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    device_id: uuid.UUID
    plot_id: uuid.UUID
    farm_id: uuid.UUID
    alert_type: str
    severity: str
    message: str
    data_source: str
    observed_value: float | None
    resolved_at: datetime | None
    created_at: datetime


class AlertPage(BaseModel):
    items: list[SensorAlertOut]
    total: int
