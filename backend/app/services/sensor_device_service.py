"""Sensor device registration and management.

Units are derived from the shared metric/unit contract; registering a ``hardware``
device is rejected until the hardware integration phase, so data-source lineage cannot
be mislabeled by API clients.
"""

from __future__ import annotations

import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.sensors import METRIC_UNITS
from app.models import (
    Metric,
    SensorDevice,
    SensorDeviceStatus,
    SensorDeviceType,
    SensorDataSource,
    User,
)
from app.schemas.common import ApiHTTPError
from app.schemas.sensors import SensorDeviceCreate, SensorDevicePatch
from app.services.farm_service import owned_plot


def _metric_or_422(metric: str) -> Metric:
    try:
        return Metric(metric)
    except ValueError:
        known = ", ".join(sorted(METRIC_UNITS))
        raise ApiHTTPError(
            422, "Unknown sensor metric", f"Supported metrics: {known}"
        ) from None


def owned_device(session: Session, user: User, device_id: uuid.UUID) -> SensorDevice:
    device = session.get(SensorDevice, device_id)
    if device is None:
        raise ApiHTTPError(404, "Sensor device not found", "Unknown device id.")
    owned_plot(session, user, device.plot_id)
    return device


def list_devices(session: Session, user: User, plot_id: uuid.UUID) -> list[SensorDevice]:
    from app.services.farm_service import owned_plot as owned

    plot = owned(session, user, plot_id)
    return list(
        session.scalars(
            select(SensorDevice)
            .where(SensorDevice.plot_id == plot.id)
            .order_by(SensorDevice.created_at.desc())
        ).all()
    )


def register_device(
    session: Session, user: User, plot_id: uuid.UUID, payload: SensorDeviceCreate
) -> SensorDevice:
    plot = owned_plot(session, user, plot_id)
    metric = _metric_or_422(payload.metric)
    if payload.data_source == "hardware":
        raise ApiHTTPError(
            422,
            "Hardware registration is unavailable",
            "Hardware devices can be registered once the mentor-delivered ESP32 "
            "integration phase begins; until then only simulated providers exist.",
        )

    device_key = payload.device_key or (
        f"sim-{plot.id.hex[:8]}-{metric.value}-{secrets.token_hex(3)}"
    )
    duplicate = session.scalars(
        select(SensorDevice).where(SensorDevice.device_key == device_key)
    ).first()
    if duplicate is not None:
        raise ApiHTTPError(
            409, "Device key already registered", "Provide a unique device_key."
        )

    device = SensorDevice(
        plot_id=plot.id,
        device_key=device_key,
        device_type=SensorDeviceType.SIMULATOR,
        metric=metric,
        unit=METRIC_UNITS[metric.value],
        data_source=SensorDataSource.SIMULATED,
        status=(
            SensorDeviceStatus(payload.status)
            if payload.status
            else SensorDeviceStatus.ACTIVE
        ),
        calibrated_at=payload.calibrated_at,
        calibration_offset=payload.calibration_offset,
        calibration_scale=payload.calibration_scale,
    )
    session.add(device)
    session.commit()
    session.refresh(device)
    return device


def patch_device(
    session: Session,
    user: User,
    device_id: uuid.UUID,
    payload: SensorDevicePatch,
) -> SensorDevice:
    device = owned_device(session, user, device_id)
    changes = payload.model_dump(exclude_unset=True)
    if "status" in changes:
        device.status = SensorDeviceStatus(changes.pop("status"))
    for field, value in changes.items():
        setattr(device, field, value)
    session.commit()
    session.refresh(device)
    return device


def delete_device(session: Session, user: User, device_id: uuid.UUID) -> None:
    device = owned_device(session, user, device_id)
    session.delete(device)
    session.commit()
