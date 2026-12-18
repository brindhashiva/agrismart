"""Plot domain service (ownership inherited from the parent farm check)."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Plot, User
from app.schemas.common import ApiHTTPError
from app.schemas.farms import PlotCreate, PlotPatch
from app.services.farm_service import owned_farm


def list_plots(
    session: Session, user: User, farm_id: uuid.UUID, *, limit: int = 50, offset: int = 0
) -> tuple[list[Plot], int]:
    farm = owned_farm(session, user, farm_id)
    scope = Plot.farm_id == farm.id
    total = session.scalar(select(func.count()).select_from(Plot).where(scope))
    rows = session.scalars(
        select(Plot).where(scope).order_by(Plot.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return list(rows), int(total or 0)


def create_plot(
    session: Session, user: User, farm_id: uuid.UUID, payload: PlotCreate
) -> Plot:
    farm = owned_farm(session, user, farm_id)
    plot = Plot(farm_id=farm.id, **payload.model_dump())
    session.add(plot)
    session.commit()
    session.refresh(plot)
    return plot


def patch_plot(
    session: Session, user: User, plot_id: uuid.UUID, payload: PlotPatch
) -> Plot:
    from app.services.farm_service import owned_plot

    plot = owned_plot(session, user, plot_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(plot, field, value)
    session.commit()
    session.refresh(plot)
    return plot


def delete_plot(session: Session, user: User, plot_id: uuid.UUID) -> None:
    from app.services.farm_service import owned_plot

    plot = owned_plot(session, user, plot_id)
    session.delete(plot)
    session.commit()


def owned_plot_or_404(session: Session, user: User, plot_id: uuid.UUID) -> Plot:
    from app.services.farm_service import owned_plot

    return owned_plot(session, user, plot_id)


__all__ = [
    "create_plot",
    "delete_plot",
    "list_plots",
    "owned_plot_or_404",
    "patch_plot",
]
