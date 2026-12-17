"""Farm entity: owner, location and baseline soil attributes."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Farm(Base, TimestampMixin):
    __tablename__ = "farms"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    area_hectares: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    soil_type_baseline: Mapped[str | None] = mapped_column(String(80), nullable=True)
    address_region: Mapped[str | None] = mapped_column(String(160), nullable=True)

    plots: Mapped[list["Plot"]] = relationship(  # noqa: F821
        back_populates="farm", cascade="all, delete-orphan"
    )
    owner: Mapped["User"] = relationship(back_populates="farms")
