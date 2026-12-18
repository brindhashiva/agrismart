"""Sensor device management endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import session_dependency
from app.models import User
from app.schemas.sensors import (
    SensorDeviceCreate,
    SensorDeviceOut,
    SensorDevicePatch,
)
from app.services import sensor_device_service

router = APIRouter(tags=["sensors"])


@router.get(
    "/plots/{plot_id}/sensors",
    response_model=dict,
)
def list_devices(
    plot_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    devices = sensor_device_service.list_devices(session, current_user, plot_id)
    return {"items": [SensorDeviceOut.model_validate(d) for d in devices]}


@router.post(
    "/plots/{plot_id}/sensors",
    response_model=SensorDeviceOut,
    status_code=status.HTTP_201_CREATED,
)
def register_device(
    plot_id: uuid.UUID,
    payload: SensorDeviceCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return SensorDeviceOut.model_validate(
        sensor_device_service.register_device(
            session, current_user, plot_id, payload
        )
    )


@router.get("/sensors/{device_id}", response_model=SensorDeviceOut)
def get_device(
    device_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return SensorDeviceOut.model_validate(
        sensor_device_service.owned_device(session, current_user, device_id)
    )


@router.patch("/sensors/{device_id}", response_model=SensorDeviceOut)
def patch_device(
    device_id: uuid.UUID,
    payload: SensorDevicePatch,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return SensorDeviceOut.model_validate(
        sensor_device_service.patch_device(session, current_user, device_id, payload)
    )


@router.delete("/sensors/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device(
    device_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    sensor_device_service.delete_device(session, current_user, device_id)
