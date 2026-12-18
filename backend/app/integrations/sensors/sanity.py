"""Sensor sanity ranges, simulation profiles and preliminary alert thresholds.

Three separate concepts, deliberately kept distinct:

- ``SANITY_RANGES`` flag physically implausible values (reading ``quality=suspect``);
  they never silently correct data.
- ``SIMULATION_PROFILES`` drive the deterministic simulated provider only. Simulated
  series stay inside sanity ranges by construction, except when a scenario override is
  injected deliberately for testing.
- ``ALERT_THRESHOLDS`` are configurable preliminary engineering guardrails used to flag
  anomalies. They are NOT universal agricultural recommendations: crops, soils and
  growth stages differ, and agronomy-specific guidance arrives with later phases.
  Override via the SENSOR_ALERT_THRESHOLDS environment variable (JSON).
"""

from __future__ import annotations

SANITY_RANGES: dict[str, tuple[float, float]] = {
    "soil_moisture": (0.0, 100.0),
    "soil_temperature": (-20.0, 70.0),
    "air_temperature": (-40.0, 60.0),
    "air_humidity": (0.0, 100.0),
    "light": (0.0, 200_000.0),
    "rainfall": (0.0, 300.0),
    "ph": (0.0, 14.0),
    "npk_n": (0.0, 2_000.0),
    "npk_p": (0.0, 2_000.0),
    "npk_k": (0.0, 2_000.0),
    "co2": (200.0, 10_000.0),
}

# Deterministic simulated series: base value, diurnal amplitude, noise magnitude.
SIMULATION_PROFILES: dict[str, tuple[float, float, float]] = {
    "soil_moisture": (32.0, 6.0, 1.2),
    "soil_temperature": (22.0, 5.0, 0.8),
    "air_temperature": (27.0, 7.0, 1.0),
    "air_humidity": (62.0, 12.0, 2.5),
    "light": (18_000.0, 16_000.0, 800.0),
    "rainfall": (0.4, 0.3, 0.4),
    "ph": (6.5, 0.3, 0.1),
    "npk_n": (45.0, 6.0, 2.0),
    "npk_p": (30.0, 4.0, 1.5),
    "npk_k": (55.0, 6.0, 2.0),
    "co2": (420.0, 60.0, 15.0),
}

# Preliminary engineering thresholds (override via SENSOR_ALERT_THRESHOLDS JSON).
ALERT_THRESHOLDS: dict[str, dict[str, float]] = {
    "soil_moisture": {"low": 15.0, "high": 55.0},
    "soil_temperature": {"low": 0.0, "high": 45.0},
    "air_temperature": {"low": 2.0, "high": 42.0},
    "air_humidity": {"low": 20.0, "high": 95.0},
    "light": {"high": 150_000.0},
    "rainfall": {"high": 60.0},
    "ph": {"low": 5.0, "high": 8.5},
    "npk_n": {"low": 5.0, "high": 300.0},
    "npk_p": {"low": 4.0, "high": 250.0},
    "npk_k": {"low": 5.0, "high": 350.0},
    "co2": {"low": 350.0, "high": 2_000.0},
}
