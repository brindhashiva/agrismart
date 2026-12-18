"""Deterministic simulated sensor provider.

Implements the shared ``SensorProvider`` interface; readings are canonical contract
objects with ``data_source="simulated"``. Series are deterministic given
(device_key, timestamp bucket), so tests and demos reproduce identically. Scenario
injection deliberately pushes values out of range to exercise alerting paths; those
readings remain labeled simulated and raise ``simulated_scenario`` alerts.
"""

from __future__ import annotations

import asyncio
import math
import random
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime

from app.integrations.sensors.contract import SensorReading
from app.integrations.sensors.sanity import (
    SANITY_RANGES,
    SIMULATION_PROFILES,
)

DeviceSpec = dict[str, str]

SpecLoader = Callable[[], Awaitable[list[DeviceSpec]]]

SCENARIOS = ("drought", "spike", "freeze")
_SCENARIO_TICKS = 6


class SimulatedSensorProvider:
    """Yields one reading per active simulated device per interval."""

    def __init__(
        self,
        specs_loader: SpecLoader,
        *,
        interval_seconds: float = 5.0,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._specs_loader = specs_loader
        self._interval = interval_seconds
        self._clock = clock
        self._running = False
        self._scenarios: dict[str, tuple[str, int]] = {}

    def name(self) -> str:
        return "simulated"

    async def start(self) -> None:
        self._running = True

    async def stop(self) -> None:
        self._running = False

    def inject_scenario(self, device_key: str, scenario: str) -> None:
        """Activate a labeled test scenario for the next few ticks."""
        if scenario not in SCENARIOS:
            raise ValueError(f"unknown scenario: {scenario}")
        self._scenarios[device_key] = (scenario, _SCENARIO_TICKS)

    def active_scenario(self, device_key: str) -> str | None:
        entry = self._scenarios.get(device_key)
        return entry[0] if entry and entry[1] > 0 else None

    async def readings(self) -> AsyncIterator[SensorReading]:
        self._running = True
        while self._running:
            try:
                specs = await self._specs_loader()
            except Exception:
                specs = []
            for spec in specs:
                reading = self.build_reading(spec, self._clock())
                if reading is not None:
                    yield reading
                    await asyncio.sleep(0)  # Keep the loop cooperative.
            await asyncio.sleep(self._interval)

    def build_reading(
        self, spec: DeviceSpec, recorded_at: datetime
    ) -> SensorReading | None:
        metric = spec.get("metric", "")
        profile = SIMULATION_PROFILES.get(metric)
        sanity = SANITY_RANGES.get(metric)
        if profile is None or sanity is None:
            return None

        bucket = int(recorded_at.timestamp() // max(self._interval, 0.001))
        rng = random.Random(f"{spec.get('device_key', '')}:{metric}:{bucket}")
        base, amplitude, noise = profile
        hour = recorded_at.hour + recorded_at.minute / 60.0
        diurnal = amplitude * math.sin(2 * math.pi * (hour - 6) / 24.0)
        value = base + diurnal + noise * rng.uniform(-1, 1)

        scenario = self._consume_scenario(spec.get("device_key", ""), metric)
        if scenario == "drought":
            value = sanity[0] + 2.0  # Below low thresholds deliberately.
        elif scenario == "spike":
            value = sanity[1] * 0.95
        elif scenario == "freeze":
            value = sanity[0]

        quality = "good"
        if not (sanity[0] <= value <= sanity[1]):
            quality = "suspect"
            value = min(max(value, sanity[0]), sanity[1])

        return SensorReading(
            device_key=spec["device_key"],
            farm_id=spec["farm_id"],  # type: ignore[arg-type]
            plot_id=spec["plot_id"],  # type: ignore[arg-type]
            metric=metric,
            value=round(float(value), 4),
            unit=spec.get("unit", ""),
            recorded_at=recorded_at,
            quality=quality,  # type: ignore[arg-type]
            data_source="simulated",
            raw_value=round(float(value), 4),
        )

    def _consume_scenario(self, device_key: str, _metric: str) -> str | None:
        entry = self._scenarios.get(device_key)
        if entry is None:
            return None
        scenario, remaining = entry
        remaining -= 1
        if remaining <= 0:
            self._scenarios.pop(device_key, None)
        else:
            self._scenarios[device_key] = (scenario, remaining)
        return scenario
