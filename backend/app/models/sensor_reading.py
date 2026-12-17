"""Sensor reading time series.

``data_source`` is mandatory and copied from the emitting provider so simulated and
hardware lineage survives device re-registration (see SENSOR_DATA_INTERFACE.md).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    SensorDataQuality,
    SensorDataSource,
    varchar_enum,
)


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    # Readings are append-only; no updated_at column by design.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    device_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sensor_devices.id", ondelete="CASCADE"), nullable=False
    )
    # Denormalized plot/farm linkage for efficient time-series queries.
    plot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"), nullable=False
    )
    farm_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("farms.id", ondelete="CASCADE"), nullable=False
    )
    value: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    raw_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    unit: Mapped[str] = mapped_column(String(40), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    data_source: Mapped[SensorDataSource] = mapped_column(
        varchar_enum(SensorDataSource, "sensor_data_source"),
        nullable=False,
        index=True,
    )
    quality: Mapped[SensorDataQuality] = mapped_column(
        varchar_enum(SensorDataQuality, "sensor_data_quality"),
        nullable=False,
        default=SensorDataQuality.GOOD,
        server_default=SensorDataQuality.GOOD.value,
    )

    device: Mapped["SensorDevice"] = relationship(back_populates="readings")  # noqa: F821
    plot: Mapped["Plot"] = relationship()  # noqa: F821
    farm: Mapped["Farm"] = relationship()  # noqa: F821

    __table_args__ = (
        # Idempotent ingestion guard shared with the Alembic migration.
        UniqueConstraint(
            "device_id", "recorded_at", name="uq_sensor_readings_device_recorded"
        ),
        Index(
            "ix_sensor_readings_device_recorded",
            "device_id",
            "recorded_at",
        ),
    )
