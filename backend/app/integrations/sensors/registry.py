"""Sensor provider registry driven by the SENSOR_PROVIDERS setting.

Adding the future hardware provider means implementing ``MqttHardwareProvider`` and
registering it here; ingestion depends only on the registry's provider interface.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from app.integrations.sensors.contract import SensorProvider
from app.integrations.sensors.simulated import SimulatedSensorProvider

DeviceSpec = dict[str, str]
SpecLoader = Callable[[], Awaitable[list[DeviceSpec]]]

logger = logging.getLogger("agrismart.sensors.registry")


def build_providers(
    setting: str,
    specs_loader: SpecLoader,
    *,
    interval_seconds: float,
) -> list[SensorProvider]:
    providers: list[SensorProvider] = []
    for name in [part.strip() for part in setting.split(",") if part.strip()]:
        if name == "simulated":
            providers.append(
                SimulatedSensorProvider(
                    specs_loader, interval_seconds=interval_seconds
                )
            )
        elif name == "hardware":
            logger.warning(
                "hardware provider requested but not implemented yet; "
                "it activates in the hardware integration phase"
            )
        else:
            logger.warning("unknown sensor provider requested: %s", name)
    return providers
