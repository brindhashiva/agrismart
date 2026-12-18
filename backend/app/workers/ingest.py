"""Simulated sensor ingestion worker.

Lifecycle-safe: started/cancelled by the FastAPI lifespan. Idempotent: duplicate
(device, recorded_at) readings are skipped (pre-check plus unique constraint).
Resilient: database or MQTT failures are logged and retried on later ticks; MQTT is
optional and the REST polling path always remains authoritative.
"""

from __future__ import annotations

import asyncio
import logging
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.db.session import dispose_engine, get_session_factory
from app.integrations.sensors import SensorReading, validate_reading
from app.integrations.sensors.simulated import SimulatedSensorProvider
from app.models import SensorDevice, SensorDataSource, SensorDeviceStatus
from app.services.alert_service import evaluate_reading

logger = logging.getLogger("agrismart.ingest")


def load_device_specs() -> list[dict[str, str]]:
    """Snapshot of active simulated devices (runs on a worker thread)."""
    factory = get_session_factory()
    session = factory()
    try:
        rows = session.scalars(
            select(SensorDevice).where(
                SensorDevice.data_source == SensorDataSource.SIMULATED,
                SensorDevice.status == SensorDeviceStatus.ACTIVE,
            )
        ).all()
        return [
            {
                "device_key": device.device_key,
                "metric": device.metric.value,
                "unit": device.unit,
                "farm_id": str(device.plot.farm_id),
                "plot_id": str(device.plot_id),
            }
            for device in rows
        ]
    finally:
        session.close()


async def _specs_loader() -> list[dict[str, str]]:
    return await asyncio.to_thread(load_device_specs)


def persist_reading(payload: dict) -> tuple[str, str] | None:
    """Validate + persist one reading and evaluate alerts; returns alert type or None.

    Returns ("duplicate", device_key) when the unique constraint pre-empts the insert.
    Runs on a worker thread against the configured engine.
    """
    reading = validate_reading(payload)
    factory = get_session_factory()
    session = factory()
    try:
        device = session.scalars(
            select(SensorDevice).where(
                SensorDevice.device_key == reading.device_key
            )
        ).first()
        if device is None:
            logger.debug(
                "Dropping reading for unregistered device",
                extra={"device_key": reading.device_key},
            )
            return None

        from app.models import SensorReading as ReadingModel

        duplicate = session.scalars(
            select(ReadingModel).where(
                ReadingModel.device_id == device.id,
                ReadingModel.recorded_at == reading.recorded_at,
            )
        ).first()
        if duplicate is not None:
            return ("duplicate", reading.device_key)

        row = ReadingModel(
            device_id=device.id,
            plot_id=device.plot_id,
            farm_id=device.plot.farm_id,
            value=Decimal(str(reading.value)),
            raw_value=Decimal(str(reading.raw_value if reading.raw_value is not None else reading.value)),
            unit=reading.unit,
            recorded_at=reading.recorded_at,
            data_source=SensorDataSource(reading.data_source),
            quality=reading.quality,
        )
        session.add(row)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            return ("duplicate", reading.device_key)

        scenario_active = (
            reading.quality == "suspect"
            and _scenario_flag(reading.device_key)
        )
        alert = evaluate_reading(
            session,
            device,
            row,
            scenario_active=scenario_active,
        )
        return (alert.alert_type.value if alert else None, reading.device_key)
    finally:
        session.close()


_SCENARIO_DEVICE_KEYS: set[str] = set()


def note_scenario_device(device_key: str, active: bool) -> None:
    """Track which devices currently have a provider scenario active (test signals)."""
    if active:
        _SCENARIO_DEVICE_KEYS.add(device_key)
    else:
        _SCENARIO_DEVICE_KEYS.discard(device_key)


def _scenario_flag(device_key: str) -> bool:
    return device_key in _SCENARIO_DEVICE_KEYS


class IngestionWorker:
    def __init__(self, provider: SimulatedSensorProvider, publisher=None) -> None:
        self._provider = provider
        self._publisher = publisher
        self._task: asyncio.Task | None = None
        self._stopped = asyncio.Event()

    async def start(self) -> None:
        await self._provider.start()
        self._stopped.clear()
        self._task = asyncio.create_task(self._run(), name="sensor-ingest")

    async def stop(self) -> None:
        self._stopped.set()
        await self._provider.stop()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
            self._task = None
        if self._publisher is not None:
            await self._publisher.close()

    async def _run(self) -> None:
        while not self._stopped.is_set():
            try:
                async for reading in self._provider.readings():
                    if self._stopped.is_set():
                        break
                    await self._process(reading)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning(
                    "Ingestion tick failed; retrying next interval",
                    extra={"error": exc.__class__.__name__},
                )
                await asyncio.sleep(get_settings().sensor_ingest_interval_seconds)

    async def _process(self, reading: SensorReading) -> None:
        payload = reading.model_dump(mode="json")
        scenario = self._provider.active_scenario(reading.device_key)
        note_scenario_device(reading.device_key, scenario is not None)
        try:
            await asyncio.to_thread(persist_reading, payload)
        except Exception as exc:
            logger.warning(
                "Reading persistence unavailable",
                extra={"device_key": reading.device_key, "error": exc.__class__.__name__},
            )
        if self._publisher is not None:
            await self._publisher.publish_reading(reading)


def build_worker() -> IngestionWorker | None:
    settings = get_settings()
    if "simulated" not in settings.sensor_providers:
        logger.info("Simulated provider disabled; ingestion worker not started")
        return None
    provider = SimulatedSensorProvider(
        _specs_loader,
        interval_seconds=settings.sensor_ingest_interval_seconds,
    )
    publisher = None
    if settings.mqtt_publish_enabled:
        from app.integrations.mqtt import MqttPublisher

        publisher = MqttPublisher()
    return IngestionWorker(provider, publisher)


async def shutdown_worker(worker: IngestionWorker | None) -> None:
    if worker is not None:
        await worker.stop()
    dispose_engine()
