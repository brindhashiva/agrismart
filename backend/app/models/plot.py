"""Plot entity: management unit within a farm with soil baseline measurements.

``current_crop_id`` from DATABASE_SCHEMA.md is intentionally deferred: the crops
reference table arrives with the crop-recommendation phase, and adding the FK then is a
single additive migration.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Plot(Base, TimestampMixin):
    __tablename__ = "plots"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    farm_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    area_hectares: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    soil_ph: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    soil_n: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    soil_p: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    soil_k: Mapped[Decimal | None] = mapped_column(Numeric(8, 3), nullable=True)
    soil_organic_carbon: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 3), nullable=True
    )

    farm: Mapped["Farm"] = relationship(back_populates="plots")  # noqa: F821
    sensor_devices: Mapped[list["SensorDevice"]] = relationship(  # noqa: F821
        back_populates="plot", cascade="all, delete-orphan"
    )
