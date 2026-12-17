"""Registered sensor device with provider lineage and calibration metadata."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    Metric,
    SensorDataSource,
    SensorDeviceStatus,
    SensorDeviceType,
    TimestampMixin,
    varchar_enum,
)


class SensorDevice(Base, TimestampMixin):
    __tablename__ = "sensor_devices"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    plot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Stable identifier emitted by the provider (simulator now, ESP32 node later).
    device_key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    device_type: Mapped[SensorDeviceType] = mapped_column(
        varchar_enum(SensorDeviceType, "sensor_device_type"),
        nullable=False,
        default=SensorDeviceType.SIMULATOR,
        server_default=SensorDeviceType.SIMULATOR.value,
    )
    metric: Mapped[Metric] = mapped_column(
        varchar_enum(Metric, "sensor_metric"), nullable=False
    )
    unit: Mapped[str] = mapped_column(String(40), nullable=False)
    data_source: Mapped[SensorDataSource] = mapped_column(
        varchar_enum(SensorDataSource, "sensor_data_source"),
        nullable=False,
        default=SensorDataSource.SIMULATED,
        server_default=SensorDataSource.SIMULATED.value,
        index=True,
    )
    status: Mapped[SensorDeviceStatus] = mapped_column(
        varchar_enum(SensorDeviceStatus, "sensor_device_status"),
        nullable=False,
        default=SensorDeviceStatus.ACTIVE,
        server_default=SensorDeviceStatus.ACTIVE.value,
    )
    # Calibration fields ready for mentor-provided hardware calibration data.
    calibrated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    calibration_offset: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), nullable=False, default=0, server_default="0"
    )
    calibration_scale: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), nullable=False, default=1, server_default="1"
    )

    plot: Mapped["Plot"] = relationship(back_populates="sensor_devices")  # noqa: F821
    readings: Mapped[list["SensorReading"]] = relationship(  # noqa: F821
        back_populates="device", cascade="all, delete-orphan"
    )
