"""Optional MQTT publishing for the ingestion worker.

Publishing is best-effort and never blocks ingestion: connection failures disable the
publisher for a backoff window and readings continue to persist and be served by the
REST polling path. Uses amqtt (asyncio, pure Python) against the reserved topic scheme
agrismart/{farm_id}/{plot_id}/{device_key}/readings.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging

from app.core.config import get_settings
from app.integrations.sensors.contract import SensorReading

logger = logging.getLogger("agrismart.mqtt")


class MqttPublisher:
    def __init__(self) -> None:
        settings = get_settings()
        self._enabled = settings.mqtt_publish_enabled
        self._host = settings.mqtt_host
        self._port = settings.mqtt_port
        self._prefix = settings.mqtt_topic_prefix
        self._client = None
        self._unavailable_until = 0.0
        self._lock = asyncio.Lock()

    def topic_for(self, reading: SensorReading) -> str:
        return (
            f"{self._prefix}/{reading.farm_id}/{reading.plot_id}/"
            f"{reading.device_key}/readings"
        )

    async def publish_reading(self, reading: SensorReading) -> bool:
        if not self._enabled:
            return False
        loop = asyncio.get_running_loop()
        if loop.time() < self._unavailable_until:
            return False
        try:
            async with self._lock:
                client = await self._ensure_client()
                payload = json.dumps(
                    {
                        "schema_version": reading.schema_version,
                        "device_key": reading.device_key,
                        "farm_id": str(reading.farm_id),
                        "plot_id": str(reading.plot_id),
                        "metric": reading.metric,
                        "value": reading.value,
                        "unit": reading.unit,
                        "recorded_at": reading.recorded_at.isoformat(),
                        "quality": reading.quality,
                        "data_source": reading.data_source,
                    }
                ).encode()
                await asyncio.wait_for(
                    client.publish(
                        self.topic_for(reading), payload, qos=1
                    ),
                    timeout=3.0,
                )
                return True
        except Exception as exc:
            logger.warning(
                "MQTT publish unavailable; continuing with API polling fallback",
                extra={"error": exc.__class__.__name__},
            )
            await self.close()
            loop = asyncio.get_running_loop()
            self._unavailable_until = loop.time() + 30.0
            return False

    async def _ensure_client(self):
        if self._client is None:
            from amqtt.client import MQTTClient

            client = MQTTClient(client_id="agrismart-ingest")
            await asyncio.wait_for(
                client.connect(f"mqtt://{self._host}:{self._port}"),
                timeout=3.0,
            )
            self._client = client
        return self._client

    async def close(self) -> None:
        client, self._client = self._client, None
        if client is not None:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(client.disconnect(), timeout=2.0)
