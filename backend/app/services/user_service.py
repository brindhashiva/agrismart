"""Farmer profile management."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.languages import is_valid_preference
from app.models import User
from app.schemas.auth import UpdateUserRequest
from app.schemas.common import ApiHTTPError


def update_profile(session: Session, user: User, payload: UpdateUserRequest) -> User:
    if payload.preferred_language is not None and not is_valid_preference(
        payload.preferred_language
    ):
        raise ApiHTTPError(
            422,
            "Unsupported preferred language",
            "Only validated interface languages can be stored as a preference.",
        )
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language
    session.commit()
    session.refresh(user)
    return user
