"""Farm and plot schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FarmCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    area_hectares: float | None = Field(default=None, gt=0)
    soil_type_baseline: str | None = Field(default=None, max_length=80)
    address_region: str | None = Field(default=None, max_length=160)


class FarmPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    area_hectares: float | None = Field(default=None, gt=0)
    soil_type_baseline: str | None = Field(default=None, max_length=80)
    address_region: str | None = Field(default=None, max_length=160)


class FarmOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    latitude: float | None
    longitude: float | None
    area_hectares: float | None
    soil_type_baseline: str | None
    address_region: str | None
    created_at: datetime


class PlotCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    area_hectares: float | None = Field(default=None, gt=0)
    soil_ph: float | None = Field(default=None, ge=0, le=14)
    soil_n: float | None = Field(default=None, ge=0)
    soil_p: float | None = Field(default=None, ge=0)
    soil_k: float | None = Field(default=None, ge=0)
    soil_organic_carbon: float | None = Field(default=None, ge=0)


class PlotPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    area_hectares: float | None = Field(default=None, gt=0)
    soil_ph: float | None = Field(default=None, ge=0, le=14)
    soil_n: float | None = Field(default=None, ge=0)
    soil_p: float | None = Field(default=None, ge=0)
    soil_k: float | None = Field(default=None, ge=0)
    soil_organic_carbon: float | None = Field(default=None, ge=0)


class PlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    farm_id: uuid.UUID
    name: str
    area_hectares: float | None
    soil_ph: float | None
    soil_n: float | None
    soil_p: float | None
    soil_k: float | None
    soil_organic_carbon: float | None
    created_at: datetime
