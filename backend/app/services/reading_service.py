"""Historical sensor reading queries with ownership scoping and lineage passthrough."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Metric, SensorDevice, SensorReading, User
from app.schemas.sensors import SensorReadingOut
from app.services.farm_service import owned_plot
from app.services.sensor_device_service import owned_device


def _window_filters(column, from_at: datetime | None, to_at: datetime | None):
    filters = []
    if from_at is not None:
        filters.append(column >= from_at)
    if to_at is not None:
        filters.append(column <= to_at)
    return filters


def device_readings(
    session: Session,
    user: User,
    device_id: uuid.UUID,
    *,
    from_at: datetime | None,
    to_at: datetime | None,
    limit: int,
) -> tuple[list[SensorReadingOut], int]:
    device = owned_device(session, user, device_id)
    scope = SensorReading.device_id == device.id
    filters = [scope, *_window_filters(SensorReading.recorded_at, from_at, to_at)]
    total = session.scalar(
        select(func.count()).select_from(SensorReading).where(*filters)
    )
    rows = session.scalars(
        select(SensorReading)
        .where(*filters)
        .order_by(SensorReading.recorded_at.desc())
        .limit(limit)
    ).all()
    items = [_to_out(device, row) for row in rows]
    return items, int(total or 0)


def plot_readings(
    session: Session,
    user: User,
    plot_id: uuid.UUID,
    *,
    metric: str | None,
    from_at: datetime | None,
    to_at: datetime | None,
    limit: int,
) -> tuple[list[SensorReadingOut], int]:
    plot = owned_plot(session, user, plot_id)
    query = (
        select(SensorReading, SensorDevice)
        .join(SensorDevice, SensorReading.device_id == SensorDevice.id)
        .where(SensorReading.plot_id == plot.id)
    )
    filters = _window_filters(SensorReading.recorded_at, from_at, to_at)
    if metric is not None:
        try:
            filters.append(SensorDevice.metric == Metric(metric))
        except ValueError:
            return [], 0
    if filters:
        query = query.where(*filters)

    total = session.scalar(
        select(func.count())
        .select_from(SensorReading)
        .join(SensorDevice, SensorReading.device_id == SensorDevice.id)
        .where(SensorReading.plot_id == plot.id, *filters)
    )
    rows = session.execute(
        query.order_by(SensorReading.recorded_at.desc()).limit(limit)
    ).all()
    items = [_to_out(device, reading) for reading, device in rows]
    return items, int(total or 0)


def _to_out(device: SensorDevice, reading: SensorReading) -> SensorReadingOut:
    return SensorReadingOut(
        id=reading.id,
        device_id=reading.device_id,
        plot_id=reading.plot_id,
        farm_id=reading.farm_id,
        metric=device.metric.value,
        value=float(reading.value),
        unit=reading.unit,
        recorded_at=reading.recorded_at,
        data_source=reading.data_source.value,
        quality=reading.quality.value,
    )
