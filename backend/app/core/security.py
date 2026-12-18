"""Password hashing (Argon2) and JWT access/refresh token handling.

Access tokens are short-lived and carry ``type=access``; refresh tokens are long-lived,
carry ``type=refresh`` plus a ``jti``, and are persisted only as SHA-256 hashes so a
database leak cannot resurrect usable tokens. Refresh flow rotates and revokes.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings

_hasher = PasswordHasher()


class TokenError(Exception):
    """Raised for invalid, expired or wrong-type tokens."""


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def password_is_strong(password: str) -> bool:
    """Preliminary strength policy: 8+ chars with at least one letter and digit."""
    return (
        len(password) >= 8
        and any(character.isalpha() for character in password)
        and any(character.isdigit() for character in password)
    )


def _encode(payload: dict[str, Any]) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {"iat": int(now.timestamp()), **payload}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def _decode(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError(f"invalid token: {exc.__class__.__name__}") from exc


def create_access_token(user_id: str) -> str:
    settings = get_settings()
    expires = datetime.now(UTC) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    return _encode(
        {
            "sub": user_id,
            "type": "access",
            "jti": uuid.uuid4().hex,
            "exp": int(expires.timestamp()),
        }
    )


def create_refresh_token(user_id: str) -> tuple[str, str, datetime]:
    """Return (token, sha256-hash, expires_at) for persisting the rotation state."""
    settings = get_settings()
    jti = uuid.uuid4().hex
    expires = datetime.now(UTC) + timedelta(
        days=settings.refresh_token_expire_days
    )
    token = _encode(
        {
            "sub": user_id,
            "type": "refresh",
            "jti": jti,
            "exp": int(expires.timestamp()),
        }
    )
    return token, sha256_hex(token), expires


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    """Decode a token and enforce its type; refresh tokens cannot act as access."""
    payload = _decode(token)
    if payload.get("type") != expected_type:
        raise TokenError(f"expected a {expected_type} token")
    return payload


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def user_id_from(payload: dict[str, Any]) -> str:
    return str(payload["sub"])
