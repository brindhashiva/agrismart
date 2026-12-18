"""Sensor alert endpoints (farm/plot scoped plus an account-wide feed)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import session_dependency
from app.models import User
from app.schemas.sensors import AlertPage, SensorAlertOut
from app.services import alert_service, farm_service

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=AlertPage)
def my_alerts(
    farm_id: uuid.UUID | None = Query(default=None),
    plot_id: uuid.UUID | None = Query(default=None),
    resolved: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    rows, total = alert_service.list_alerts(
        session,
        current_user,
        farm_id=farm_id,
        plot_id=plot_id,
        resolved=resolved,
        limit=limit,
    )
    return AlertPage(items=[SensorAlertOut.model_validate(row) for row in rows], total=total)


@router.get("/farms/{farm_id}", response_model=AlertPage)
def farm_alerts(
    farm_id: uuid.UUID,
    resolved: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    farm_service.owned_farm(session, current_user, farm_id)  # strict scope check
    rows, total = alert_service.list_alerts(
        session, current_user, farm_id=farm_id, resolved=resolved, limit=limit
    )
    return AlertPage(items=[SensorAlertOut.model_validate(row) for row in rows], total=total)


@router.get("/plots/{plot_id}", response_model=AlertPage)
def plot_alerts(
    plot_id: uuid.UUID,
    resolved: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    farm_service.owned_plot(session, current_user, plot_id)
    rows, total = alert_service.list_alerts(
        session, current_user, plot_id=plot_id, resolved=resolved, limit=limit
    )
    return AlertPage(items=[SensorAlertOut.model_validate(row) for row in rows], total=total)


@router.post("/{alert_id}/resolve", response_model=SensorAlertOut)
def resolve_alert(
    alert_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return SensorAlertOut.model_validate(
        alert_service.resolve_alert(session, current_user, alert_id)
    )
