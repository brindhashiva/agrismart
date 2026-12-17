"""User accounts and roles."""

from __future__ import annotations

import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UserRole, varchar_enum


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    # Populated when authentication lands in Phase 3; nullable until then.
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        varchar_enum(UserRole, "user_role"),
        nullable=False,
        default=UserRole.FARMER,
        server_default=UserRole.FARMER.value,
    )
    preferred_language: Mapped[str] = mapped_column(
        String(16), nullable=False, default="en", server_default="en"
    )
    farms: Mapped[list["Farm"]] = relationship(  # noqa: F821
        back_populates="owner", cascade="all, delete-orphan"
    )
