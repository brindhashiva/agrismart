"""Farmer profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import session_dependency
from app.models import User
from app.schemas.auth import UpdateUserRequest, UpdateUserResponse
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UpdateUserResponse)
def me(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
) -> UpdateUserResponse:
    from app.services.auth_service import _user_out

    return _user_out(current_user)


@router.patch("/me", response_model=UpdateUserResponse)
def update_me(
    payload: UpdateUserRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(session_dependency),
) -> UpdateUserResponse:
    updated = user_service.update_profile(session, current_user, payload)
    from app.services.auth_service import _user_out

    return _user_out(updated)
