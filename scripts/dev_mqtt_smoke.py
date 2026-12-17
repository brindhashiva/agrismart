#!/usr/bin/env python3
"""Local MQTT broker smoke check (development utility).

Purpose: verify sensor-style MQTT publish/subscribe round-trips without Docker
permissions on developer machines where the compose broker cannot run. The canonical
local broker remains docker-compose.yml (Mosquitto); run this script only as a
fallback:

    backend/.venv/bin/python scripts/dev_mqtt_smoke.py [port]

It starts a temporary broker on a free local port, subscribes to a reserved
agrismart topic shape, publishes one simulated-reading payload, and asserts the
subscriber receives it intact.
"""

from __future__ import annotations

import asyncio
import json
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18830
TOPIC = f"agrismart/smoke/plot-1/device-1/readings"


def _payload_bytes(message) -> bytes:
    for attr in ("payload", "data"):
        value = getattr(message, attr, None)
        if isinstance(value, bytes):
            return value
    packet = getattr(message, "publish_packet", None)
    data = getattr(getattr(packet, "payload", None), "data", None)
    if isinstance(data, bytes):
        return data
    raise RuntimeError("could not extract payload from delivered message")


async def main() -> None:
    from amqtt.broker import Broker
    from amqtt.client import MQTTClient
    from amqtt.mqtt.constants import QOS_1

    config = {
        "listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{PORT}"}},
        "auth": {"allow-anonymous": True},
        "topic-check": {"enabled": False},
    }
    broker = Broker(config)
    await broker.start()
    subscriber = MQTTClient(client_id="smoke-subscriber")
    publisher = MQTTClient(client_id="smoke-publisher")
    try:
        await subscriber.connect(f"mqtt://127.0.0.1:{PORT}")
        await subscriber.subscribe([(TOPIC, QOS_1)])

        await publisher.connect(f"mqtt://127.0.0.1:{PORT}")
        reading = {
            "schema_version": "1.0",
            "device_key": "sim-plot1-moist-01",
            "metric": "soil_moisture",
            "value": 27.4,
            "unit": "percent_vwc",
            "data_source": "simulated",
        }
        await publisher.publish(
            TOPIC, json.dumps(reading).encode(), qos=QOS_1
        )

        message = await asyncio.wait_for(subscriber.deliver_message(), timeout=5)
        received = json.loads(_payload_bytes(message).decode())
        assert received["data_source"] == "simulated", received
        assert received["value"] == 27.4, received
        print(f"MQTT_BROKER_OK topic={TOPIC} payload={received}")
    finally:
        for client in (publisher, subscriber):
            try:
                await client.disconnect()
            except Exception:
                pass
        await broker.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
