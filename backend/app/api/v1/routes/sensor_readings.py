"""Historical sensor reading endpoints (polling fallback for live updates)."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import session_dependency
from app.models import User
from app.schemas.sensors import ReadingPage
from app.services import reading_service

router = APIRouter(tags=["sensor-readings"])


def _parse_moment(value: str | None) -> datetime | None:
    if value is None:
        return None
    from datetime import timezone

    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


@router.get("/sensors/{device_id}/readings", response_model=ReadingPage)
def device_readings(
    device_id: uuid.UUID,
    from_at: str | None = Query(default=None, alias="from"),
    to_at: str | None = Query(default=None, alias="to"),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    items, total = reading_service.device_readings(
        session,
        current_user,
        device_id,
        from_at=_parse_moment(from_at),
        to_at=_parse_moment(to_at),
        limit=limit,
    )
    return ReadingPage(items=items, total=total)


@router.get("/plots/{plot_id}/readings", response_model=ReadingPage)
def plot_readings(
    plot_id: uuid.UUID,
    metric: str | None = Query(default=None),
    from_at: str | None = Query(default=None, alias="from"),
    to_at: str | None = Query(default=None, alias="to"),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    items, total = reading_service.plot_readings(
        session,
        current_user,
        plot_id,
        metric=metric,
        from_at=_parse_moment(from_at),
        to_at=_parse_moment(to_at),
        limit=limit,
    )
    return ReadingPage(items=items, total=total)
