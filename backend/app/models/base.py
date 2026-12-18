"""Model-side base imports and controlled enum vocabularies.

Enums are stored as VARCHAR + CHECK constraints (``native_enum=False``) so migrations
stay cheap and additive: adding a value is an ALTER, not a PostgreSQL type rewrite.
"""

from __future__ import annotations

from enum import StrEnum

from sqlalchemy import Enum

from app.db.base import Base, TimestampMixin  # re-exported for model modules


class UserRole(StrEnum):
    FARMER = "farmer"
    AGRONOMIST = "agronomist"
    ADMIN = "admin"


class SensorDeviceType(StrEnum):
    SIMULATOR = "simulator"
    ESP32_NODE = "esp32_node"


class SensorDataSource(StrEnum):
    """Lineage of a reading/device: simulated development data or real hardware."""

    SIMULATED = "simulated"
    HARDWARE = "hardware"


class SensorDeviceStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class Metric(StrEnum):
    SOIL_MOISTURE = "soil_moisture"
    SOIL_TEMPERATURE = "soil_temperature"
    AIR_TEMPERATURE = "air_temperature"
    AIR_HUMIDITY = "air_humidity"
    LIGHT = "light"
    RAINFALL = "rainfall"
    PH = "ph"
    NPK_N = "npk_n"
    NPK_P = "npk_p"
    NPK_K = "npk_k"
    CO2 = "co2"


class SensorDataQuality(StrEnum):
    GOOD = "good"
    SUSPECT = "suspect"
    INTERPOLATED = "interpolated"


class SensorAlertType(StrEnum):
    THRESHOLD_LOW = "threshold_low"
    THRESHOLD_HIGH = "threshold_high"
    STALE = "stale"
    SIMULATED_SCENARIO = "simulated_scenario"


class SensorAlertSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


def varchar_enum(enum_type: type[StrEnum], name: str):
    """Shared Enum column helper (VARCHAR-backed, length fits the longest value)."""
    max_len = max(len(value) for value in enum_type)
    return Enum(enum_type, name=name, native_enum=False, length=max(32, max_len))
