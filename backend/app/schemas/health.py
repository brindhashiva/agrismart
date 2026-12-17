"""Health endpoint response schemas."""

from __future__ import annotations

from pydantic import BaseModel

from app.schemas.common import ComponentStatus


class HealthLive(BaseModel):
    status: str = "ok"
    service: str
    version: str
    environment: str


class HealthReady(BaseModel):
    status: str
    components: list[ComponentStatus]


class HealthDatabase(HealthReady):
    """Database-focused health response; kept separate for a clear API contract."""
