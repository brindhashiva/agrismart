"""Plot CRUD endpoints nested under farms, plus direct plot access by id."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import session_dependency
from app.models import User
from app.schemas.farms import PlotCreate, PlotOut, PlotPatch
from app.services import farm_service, plot_service

router = APIRouter(tags=["plots"])


@router.get(
    "/farms/{farm_id}/plots",
    response_model=dict,
)
def list_plots(
    farm_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    rows, total = plot_service.list_plots(
        session, current_user, farm_id, limit=limit, offset=offset
    )
    return {"items": [PlotOut.model_validate(row) for row in rows], "total": total}


@router.post(
    "/farms/{farm_id}/plots",
    response_model=PlotOut,
    status_code=status.HTTP_201_CREATED,
)
def create_plot(
    farm_id: uuid.UUID,
    payload: PlotCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return PlotOut.model_validate(
        plot_service.create_plot(session, current_user, farm_id, payload)
    )


@router.get("/plots/{plot_id}", response_model=PlotOut)
def get_plot(
    plot_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return PlotOut.model_validate(
        farm_service.owned_plot(session, current_user, plot_id)
    )


@router.patch("/plots/{plot_id}", response_model=PlotOut)
def patch_plot(
    plot_id: uuid.UUID,
    payload: PlotPatch,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return PlotOut.model_validate(
        plot_service.patch_plot(session, current_user, plot_id, payload)
    )


@router.delete("/plots/{plot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plot(
    plot_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    plot_service.delete_plot(session, current_user, plot_id)
