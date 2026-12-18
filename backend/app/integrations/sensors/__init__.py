"""Sensor provider abstraction and shared contract.

The simulated provider emits canonical readings; the future MQTT hardware provider
implements the same interface. See documentation/SENSOR_DATA_INTERFACE.md.
"""

from app.integrations.sensors.contract import (
    METRIC_UNITS,
    SCHEMA_VERSION,
    SensorReading,
    SensorProvider,
    validate_reading,
)
from app.integrations.sensors.sanity import (
    ALERT_THRESHOLDS,
    SANITY_RANGES,
    SIMULATION_PROFILES,
)
from app.integrations.sensors.simulated import SimulatedSensorProvider

__all__ = [
    "ALERT_THRESHOLDS",
    "METRIC_UNITS",
    "SANITY_RANGES",
    "SCHEMA_VERSION",
    "SIMULATION_PROFILES",
    "SensorProvider",
    "SensorReading",
    "SimulatedSensorProvider",
    "validate_reading",
]
