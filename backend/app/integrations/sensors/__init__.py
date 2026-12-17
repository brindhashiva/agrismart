"""Sensor provider abstraction.

Phase 2 ships the interface and the canonical reading contract only. The simulated
provider's emission loop, MQTT transport and hardware provider arrive in Phase 3 and
the hardware-integration phase respectively (see documentation/SENSOR_DATA_INTERFACE.md).
"""

from app.integrations.sensors.contract import (
    METRIC_UNITS,
    SensorReading,
    SensorProvider,
    validate_reading,
)

__all__ = ["METRIC_UNITS", "SensorReading", "SensorProvider", "validate_reading"]
