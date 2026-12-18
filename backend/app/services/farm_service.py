"""Farm domain service with strict ownership scoping.

Every accessor takes the requesting user and filters by ownership; resources owned by
another user surface as 404 (resource model identical to "does not exist") to avoid
account enumeration. Admin/agronomist overrides arrive with their features later.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Farm, Plot, User
from app.schemas.common import ApiHTTPError
from app.schemas.farms import FarmCreate, FarmPatch


def list_farms(
    session: Session, user: User, *, limit: int = 50, offset: int = 0
) -> tuple[list[Farm], int]:
    ownership = Farm.owner_user_id == user.id
    total = session.scalar(
        select(func.count()).select_from(Farm).where(ownership)
    )
    rows = session.scalars(
        select(Farm)
        .where(ownership)
        .order_by(Farm.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), int(total or 0)


def owned_farm(session: Session, user: User, farm_id: uuid.UUID) -> Farm:
    farm = session.get(Farm, farm_id)
    if farm is None or farm.owner_user_id != user.id:
        raise ApiHTTPError(404, "Farm not found", "No such farm for this account.")
    return farm


def create_farm(session: Session, user: User, payload: FarmCreate) -> Farm:
    farm = Farm(owner_user_id=user.id, **payload.model_dump())
    session.add(farm)
    session.commit()
    session.refresh(farm)
    return farm


def patch_farm(
    session: Session, user: User, farm_id: uuid.UUID, payload: FarmPatch
) -> Farm:
    farm = owned_farm(session, user, farm_id)
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(farm, field, value)
    session.commit()
    session.refresh(farm)
    return farm


def delete_farm(session: Session, user: User, farm_id: uuid.UUID) -> None:
    farm = owned_farm(session, user, farm_id)
    session.delete(farm)
    session.commit()


def farm_ids_for(session: Session, user: User) -> set[uuid.UUID]:
    return set(
        session.scalars(
            select(Farm.id).where(Farm.owner_user_id == user.id)
        ).all()
    )


def owned_plot(session: Session, user: User, plot_id: uuid.UUID) -> Plot:
    plot = session.get(Plot, plot_id)
    if plot is None:
        raise ApiHTTPError(404, "Plot not found", "No such plot for this account.")
    farm = session.get(Farm, plot.farm_id)
    if farm is None or farm.owner_user_id != user.id:
        raise ApiHTTPError(404, "Plot not found", "No such plot for this account.")
    return plot
