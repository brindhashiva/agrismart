"""Farm CRUD endpoints (ownership enforced in the service layer)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import session_dependency
from app.models import User
from app.schemas.farms import FarmCreate, FarmOut, FarmPatch
from app.services import farm_service

router = APIRouter(prefix="/farms", tags=["farms"])


@router.get("", response_model=dict)
def list_farms(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    rows, total = farm_service.list_farms(
        session, current_user, limit=limit, offset=offset
    )
    return {"items": [FarmOut.model_validate(row) for row in rows], "total": total}


@router.post("", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return FarmOut.model_validate(
        farm_service.create_farm(session, current_user, payload)
    )


@router.get("/{farm_id}", response_model=FarmOut)
def get_farm(
    farm_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return FarmOut.model_validate(
        farm_service.owned_farm(session, current_user, farm_id)
    )


@router.patch("/{farm_id}", response_model=FarmOut)
def patch_farm(
    farm_id: uuid.UUID,
    payload: FarmPatch,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    return FarmOut.model_validate(
        farm_service.patch_farm(session, current_user, farm_id, payload)
    )


@router.delete("/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_farm(
    farm_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
):
    farm_service.delete_farm(session, current_user, farm_id)
