"""Authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import session_dependency
from app.models import User
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UserOut,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED
)
def register(
    payload: RegisterRequest, session: Session = Depends(session_dependency)
) -> TokenPair:
    return auth_service.register(session, payload)


@router.post("/login", response_model=TokenPair)
def login(
    payload: LoginRequest, session: Session = Depends(session_dependency)
) -> TokenPair:
    return auth_service.login(session, payload)


@router.post("/refresh", response_model=TokenPair)
def refresh(
    payload: RefreshRequest, session: Session = Depends(session_dependency)
) -> TokenPair:
    return auth_service.rotate_refresh(session, payload.refresh_token)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    from app.services.auth_service import _user_out  # shared serializer

    return _user_out(current_user)
