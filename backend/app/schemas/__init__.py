"""Pydantic request/response schemas."""

from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UpdateUserRequest,
    UserOut,
)
from app.schemas.common import ApiHTTPError, FieldError, ProblemDetail
from app.schemas.farms import FarmCreate, FarmOut, FarmPatch, PlotCreate, PlotOut, PlotPatch
from app.schemas.health import HealthDatabase, HealthLive, HealthReady
from app.schemas.sensors import (
    AlertPage,
    ReadingPage,
    SensorAlertOut,
    SensorDeviceCreate,
    SensorDeviceOut,
    SensorDevicePatch,
    SensorReadingOut,
)

__all__ = [
    "AlertPage",
    "ApiHTTPError",
    "FarmCreate",
    "FarmOut",
    "FarmPatch",
    "FieldError",
    "HealthDatabase",
    "HealthLive",
    "HealthReady",
    "LoginRequest",
    "PlotCreate",
    "PlotOut",
    "PlotPatch",
    "ProblemDetail",
    "ReadingPage",
    "RefreshRequest",
    "RegisterRequest",
    "SensorAlertOut",
    "SensorDeviceCreate",
    "SensorDeviceOut",
    "SensorDevicePatch",
    "SensorReadingOut",
    "TokenPair",
    "UpdateUserRequest",
    "UserOut",
]
