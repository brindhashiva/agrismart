"""Authentication and user schemas."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.languages import VALIDATED_LANGUAGE_CODES


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=160)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str | None
    role: str
    preferred_language: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class UpdateUserRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=160)
    preferred_language: str | None = Field(
        default=None,
        description="Only validated interface languages are accepted.",
    )

    def targets(self) -> bool:
        return self.full_name is not None or self.preferred_language is not None


class UpdateUserResponse(UserOut):
    pass


__all__ = [
    "REGISTERABLE_LANGUAGE_CODES",
    "RefreshRequest",
    "LoginRequest",
    "RegisterRequest",
    "TokenPair",
    "UpdateUserRequest",
    "UpdateUserResponse",
    "UserOut",
]

REGISTERABLE_LANGUAGE_CODES = sorted(VALIDATED_LANGUAGE_CODES)
