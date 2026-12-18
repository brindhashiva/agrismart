"""FastAPI dependencies: authenticated user resolution."""

from __future__ import annotations

import uuid

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenError, decode_token
from app.db.session import session_dependency
from app.models import User
from app.schemas.common import ApiHTTPError

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: Session = Depends(session_dependency),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApiHTTPError(401, "Authentication required", "Provide a bearer token.")
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except TokenError as exc:
        raise ApiHTTPError(401, "Invalid access token", str(exc)) from exc
    user = session.get(User, uuid.UUID(str(payload["sub"])))
    if user is None:
        raise ApiHTTPError(401, "Invalid access token", "User no longer exists.")
    request.state.user_id = str(user.id)
    return user
