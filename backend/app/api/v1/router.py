"""Aggregates every v1 router module.

Adding a domain later means: create ``routes/<domain>.py`` with its own APIRouter,
import it here and include it in ``api_router``. Nothing else changes.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.routes import (
    alerts,
    auth,
    farms,
    health,
    plots,
    sensor_readings,
    sensors,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(farms.router)
api_router.include_router(plots.router)
api_router.include_router(sensors.router)
api_router.include_router(sensor_readings.router)
api_router.include_router(alerts.router)

#: Modules exposed under /api/v1 today. The list drives the API index endpoint and is
#: the single place where shipped (versus planned) modules are recorded.
AVAILABLE_MODULES = [
    "health",
    "auth",
    "users",
    "farms",
    "plots",
    "sensors",
    "sensor-readings",
    "alerts",
]
