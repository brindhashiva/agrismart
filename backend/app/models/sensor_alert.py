"""Sensor alert records raised by threshold/scenario evaluation.

Alerts copy the ``data_source`` lineage of the reading that triggered them, so a
simulated-data alert is always identifiable as such in storage and in the API.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    SensorAlertSeverity,
    SensorAlertType,
    SensorDataSource,
    TimestampMixin,
    varchar_enum,
)


class SensorAlert(Base, TimestampMixin):
    __tablename__ = "sensor_alerts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    device_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sensor_devices.id", ondelete="CASCADE"), nullable=False
    )
    plot_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("plots.id", ondelete="CASCADE"), nullable=False
    )
    farm_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("farms.id", ondelete="CASCADE"), nullable=False
    )
    alert_type: Mapped[SensorAlertType] = mapped_column(
        varchar_enum(SensorAlertType, "sensor_alert_type"), nullable=False
    )
    severity: Mapped[SensorAlertSeverity] = mapped_column(
        varchar_enum(SensorAlertSeverity, "sensor_alert_severity"),
        nullable=False,
        default=SensorAlertSeverity.WARNING,
        server_default=SensorAlertSeverity.WARNING.value,
    )
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    data_source: Mapped[SensorDataSource] = mapped_column(
        varchar_enum(SensorDataSource, "sensor_data_source"), nullable=False
    )
    observed_value: Mapped[float | None] = mapped_column(
        Numeric(12, 4), nullable=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    device: Mapped["SensorDevice"] = relationship()  # noqa: F821
