"""Sensor alert evaluation and lifecycle.

Thresholds are configurable preliminary engineering guardrails for flagging anomalous
sensor behavior — they are explicitly not universal agricultural recommendations.
Defaults live with the sensor contract (integrations/sensors/sanity.py) and may be
overridden with SENSOR_ALERT_THRESHOLDS JSON.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.integrations.sensors.sanity import ALERT_THRESHOLDS
from app.models import (
    SensorAlert,
    SensorAlertSeverity,
    SensorAlertType,
    SensorDataSource,
    SensorDevice,
    SensorReading,
    User,
)
from app.schemas.common import ApiHTTPError

logger = logging.getLogger("agrismart.alerts")


def effective_thresholds() -> dict[str, dict[str, float]]:
    from app.core.config import get_settings

    merged = {metric: dict(limits) for metric, limits in ALERT_THRESHOLDS.items()}
    override = get_settings().sensor_alert_thresholds
    if override:
        try:
            parsed = json.loads(override)
            for metric, limits in parsed.items():
                if metric in merged and isinstance(limits, dict):
                    merged[metric].update(
                        {key: float(value) for key, value in limits.items()}
                    )
        except (ValueError, TypeError):
            logger.warning("Ignoring malformed SENSOR_ALERT_THRESHOLDS payload")
    return merged


def evaluate_reading(
    session: Session,
    device: SensorDevice,
    reading: SensorReading,
    *,
    scenario_active: bool = False,
) -> SensorAlert | None:
    """Raise (deduplicated) alerts for a freshly persisted reading."""
    alert: SensorAlert | None = None

    if scenario_active:
        alert = _open_or_none(
            session,
            device,
            reading,
            SensorAlertType.SIMULATED_SCENARIO,
            SensorAlertSeverity.INFO,
            "Simulated scenario signal active on this device (test signal, "
            "not a farm measurement).",
        )
    else:
        limits = effective_thresholds().get(device.metric.value)
        if limits:
            low, high = limits.get("low"), limits.get("high")
            value = float(reading.value)
            severity_low = SensorAlertSeverity(
                limits.get("low_severity", SensorAlertSeverity.WARNING.value)
            )
            severity_high = SensorAlertSeverity(
                limits.get("high_severity", SensorAlertSeverity.CRITICAL.value)
            )
            if low is not None and value < low:
                alert = _open_or_none(
                    session, device, reading, SensorAlertType.THRESHOLD_LOW,
                    severity_low,
                    f"{device.metric.value} at {value} {device.unit} is below the "
                    f"preliminary engineering threshold of {low} "
                    f"(data_source={reading.data_source.value}).",
                )
            elif high is not None and value > high:
                alert = _open_or_none(
                    session, device, reading, SensorAlertType.THRESHOLD_HIGH,
                    severity_high,
                    f"{device.metric.value} at {value} {device.unit} exceeds the "
                    f"preliminary engineering threshold of {high} "
                    f"(data_source={reading.data_source.value}).",
                )

    if alert is not None:
        session.add(alert)
        session.commit()
        session.refresh(alert)
    return alert


def _open_or_none(
    session: Session,
    device: SensorDevice,
    reading: SensorReading,
    alert_type: SensorAlertType,
    severity: SensorAlertSeverity,
    message: str,
) -> SensorAlert | None:
    active = session.scalars(
        select(SensorAlert).where(
            SensorAlert.device_id == device.id,
            SensorAlert.alert_type == alert_type,
            SensorAlert.resolved_at.is_(None),
        )
    ).first()
    if active is not None:
        return None  # Deduplicated while the breach persists.
    return SensorAlert(
        device_id=device.id,
        plot_id=reading.plot_id,
        farm_id=reading.farm_id,
        alert_type=alert_type,
        severity=severity,
        message=message,
        data_source=SensorDataSource(reading.data_source.value),
        observed_value=reading.value,
    )


def _owned_alert(
    session: Session, user: User, alert_id: uuid.UUID
) -> SensorAlert:
    alert = session.get(SensorAlert, alert_id)
    if alert is None or alert.farm_id not in _user_farm_ids(session, user):
        raise ApiHTTPError(404, "Alert not found", "No such alert for this account.")
    return alert


def _user_farm_ids(session: Session, user: User) -> set[uuid.UUID]:
    from app.services.farm_service import farm_ids_for

    return farm_ids_for(session, user)


def list_alerts(
    session: Session,
    user: User,
    *,
    farm_id: uuid.UUID | None = None,
    plot_id: uuid.UUID | None = None,
    resolved: bool | None = None,
    limit: int = 50,
) -> tuple[list[SensorAlert], int]:
    farm_ids = _user_farm_ids(session, user)
    filters = [SensorAlert.farm_id.in_(sorted(farm_ids))]
    if farm_id is not None:
        filters.append(SensorAlert.farm_id == farm_id)
    if plot_id is not None:
        filters.append(SensorAlert.plot_id == plot_id)
    if resolved is True:
        filters.append(SensorAlert.resolved_at.is_not(None))
    elif resolved is False:
        filters.append(SensorAlert.resolved_at.is_(None))

    total = session.scalar(
        select(func.count()).select_from(SensorAlert).where(*filters)
    )
    rows = session.scalars(
        select(SensorAlert)
        .where(*filters)
        .order_by(SensorAlert.created_at.desc())
        .limit(limit)
    ).all()
    return list(rows), int(total or 0)


def resolve_alert(session: Session, user: User, alert_id: uuid.UUID) -> SensorAlert:
    alert = _owned_alert(session, user, alert_id)
    alert.resolved_at = datetime.now(UTC)
    alert.resolved_by_user_id = user.id
    session.commit()
    session.refresh(alert)
    return alert
