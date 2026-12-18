"""Authentication domain service: registration, login, token issue and rotation."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    password_is_strong,
    sha256_hex,
    verify_password,
)
from app.models import RefreshToken, User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenPair, UserOut
from app.schemas.common import ApiHTTPError

# Constant-cost verification target so missing accounts take comparable time.
_DUMMY_HASH = hash_password("timing-equalizer-not-a-credential")


def _as_utc(value: datetime) -> datetime:
    """Normalize engine-returned timestamps (SQLite yields naive datetimes)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.value,
        preferred_language=user.preferred_language,
    )


def _issue_pair(session: Session, user: User) -> TokenPair:
    access = create_access_token(str(user.id))
    refresh, token_hash, expires_at = create_refresh_token(str(user.id))
    session.add(
        RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
    )
    session.commit()
    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        user=_user_out(user),
    )


def register(session: Session, payload: RegisterRequest) -> TokenPair:
    email = payload.email.strip().lower()
    existing = session.scalars(
        select(User).where(User.email == email)
    ).first()
    if existing is not None:
        raise ApiHTTPError(409, "Email already registered", "Choose another email.")
    if not password_is_strong(payload.password):
        raise ApiHTTPError(
            422,
            "Password does not meet the policy",
            "Use at least 8 characters including a letter and a digit.",
        )
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return _issue_pair(session, user)


def login(session: Session, payload: LoginRequest) -> TokenPair:
    email = payload.email.strip().lower()
    user = session.scalars(select(User).where(User.email == email)).first()
    reference_hash = user.password_hash if user else _DUMMY_HASH
    if not verify_password(reference_hash, payload.password) or user is None:
        raise ApiHTTPError(401, "Invalid credentials", "Email or password is incorrect.")
    return _issue_pair(session, user)


def rotate_refresh(session: Session, refresh_token: str) -> TokenPair:
    """Validate + revoke the presented refresh token, then issue a fresh pair."""
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except TokenError as exc:
        raise ApiHTTPError(401, "Invalid refresh token", str(exc)) from exc

    token_hash = sha256_hex(refresh_token)
    row = session.scalars(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).first()
    now = datetime.now(UTC)
    revoked = row is not None and row.revoked_at is not None
    expired = row is not None and _as_utc(row.expires_at) <= now
    if row is None or revoked or expired:
        # Replayed, revoked or expired: reject without revealing which.
        raise ApiHTTPError(
            401, "Invalid refresh token", "Refresh token is expired or revoked."
        )

    user = session.get(User, row.user_id)
    if user is None:
        raise ApiHTTPError(401, "Invalid refresh token", "User no longer exists.")

    row.revoked_at = now
    session.commit()
    return _issue_pair(session, user)
