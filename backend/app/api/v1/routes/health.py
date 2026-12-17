"""Health endpoints: liveness, readiness (with database check) and DB health.

Readiness checks a real ``SELECT 1`` against the configured PostgreSQL database; the
response distinguishes API and database components so deployment probes can target each.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app import __version__
from app.core.config import get_settings
from app.db.session import get_engine
from app.schemas.common import ComponentStatus
from app.schemas.health import HealthDatabase, HealthLive, HealthReady

logger = logging.getLogger("agrismart.api.health")
router = APIRouter(prefix="/health", tags=["health"])


def _check_database() -> ComponentStatus:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return ComponentStatus(component="database", status="ok")
    except Exception as exc:  # pragma: no cover - exercised in integration tests
        logger.warning("Database health check failed", extra={"error": str(exc)})
        return ComponentStatus(
            component="database", status="unavailable", detail=str(exc.__class__.__name__)
        )


@router.get("/live", response_model=HealthLive)
def live() -> HealthLive:
    settings = get_settings()
    return HealthLive(
        status="ok",
        service="agrismart-api",
        version=__version__,
        environment=settings.app_env,
    )


@router.get("/ready", response_model=HealthReady)
def ready(response: Response) -> HealthReady:
    components = [
        ComponentStatus(component="api", status="ok"),
        _check_database(),
    ]
    ready_status = (
        "ok"
        if all(component.status == "ok" for component in components)
        else "unavailable"
    )
    if ready_status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthReady(status=ready_status, components=components)


@router.get("/db", response_model=HealthDatabase)
def database_health(response: Response) -> HealthDatabase:
    db_status = _check_database()
    overall = "ok" if db_status.status == "ok" else "unavailable"
    if overall != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthDatabase(status=overall, components=[db_status])
