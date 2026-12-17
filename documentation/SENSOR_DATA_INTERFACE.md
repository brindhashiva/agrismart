# AgriSmart — Sensor Data Interface

This document defines the contract between sensor data sources and the platform. It is
written so that the mentor-delivered ESP32 hardware can be integrated later by adding one
provider implementation, without changes to ingestion, storage, API or UI code.

## Provider abstraction

`backend/app/integrations/sensors/` will expose:

```
SensorProvider (interface)
    start() / stop()
    readings() -> AsyncIterator[SensorReading]      # canonical reading objects
SimulatedSensorProvider(SensorProvider)             # active until hardware arrives
MqttHardwareProvider(SensorProvider)                # added when hardware is delivered
```

Rules:

- The ingestion worker consumes `SensorReading` objects from the interface only; it never
  imports provider-specific code.
- Each provider tags every reading with `data_source`: `"simulated"` or `"hardware"`.
  The field is mandatory in the schema, persisted on every row, returned by the API, and
  rendered in the UI. Simulated and real data remain distinguishable everywhere.
- Devices are registered with a stable `device_key`; readings reference the device, and
  the reading itself also carries `data_source` so lineage survives device re-registration
  or a device switching providers.

## Canonical reading schema

```json
{
  "schema_version": "1.0",
  "device_key": "sim-plot3-moist-01",
  "farm_id": "uuid",
  "plot_id": "uuid",
  "metric": "soil_moisture",
  "value": 27.4,
  "unit": "percent_vwc",
  "recorded_at": "2026-12-17T08:41:02Z",
  "quality": "good",
  "data_source": "simulated",
  "raw_value": 27.4,
  "calibration": {
    "calibrated_at": null,
    "applied_offset": 0.0,
    "applied_scale": 1.0
  }
}
```

Field rules:

- `metric` and `unit` come from the controlled vocabularies below; unknown metrics are
  rejected at ingestion (validation error, logged, never silently coerced).
- `recorded_at` is UTC ISO 8601; the ingestion worker stamps `ingested_at` separately.
- `raw_value` + calibration block record the transformation applied, so the mentor's
  calibration data (offsets/scales, calibration timestamps) can be attached without
  schema changes.
- `quality` may be `good`, `suspect` (failed sanity range or provider-reported doubt), or
  `interpolated` (gap-filling, flagged so downstream models can exclude it).

## Metric vocabulary

| Metric | Unit |
| --- | --- |
| `soil_moisture` | `percent_vwc` |
| `soil_temperature` | `celsius` |
| `air_temperature` | `celsius` |
| `air_humidity` | `percent` |
| `light` | `lux` |
| `rainfall` | `mm_per_hour` |
| `ph` | `ph` |
| `npk_n`, `npk_p`, `npk_k` | `mg_per_kg` |
| `co2` | `ppm` |

Sanity ranges per metric (for `quality` flagging, not silent correction) will be
finalized during Phase 3 implementation and kept in a single shared constants module.

## MQTT topic contract (reserved now, used when hardware arrives)

```
agrismart/{farm_id}/{plot_id}/{device_key}/readings    # JSON payload = canonical schema
agrismart/{farm_id}/{plot_id}/{device_key}/status       # online/offline/error + battery/firmware if available
```

- Payloads are JSON matching the canonical schema; schema_version gates breaking changes.
- QoS 1 for readings; the ingestion worker is idempotent on `(device_key, recorded_at)`
  so broker redelivery cannot duplicate rows.
- The simulator bypasses the broker until Phase 2 stands one up locally; from Phase 2 it
  publishes to the same topics via the local broker, making the transport path identical
  for both providers before real hardware exists.

## Simulator behavior (current source)

- Deterministic-but-varied time series per metric (seasonal + diurnal components plus
  bounded noise) so dashboards, anomaly detection and models have realistic shapes.
- Scenario hooks: inject drought/spike/outlier sequences to exercise anomaly detection
  and irrigation recommendation, clearly labeled as simulated test signals.
- No attempt to mimic a specific hardware model's accuracy; simulator output is
  simulation, never presented as measurement.

## Hardware handover checklist (for the integration phase)

1. Mentor provides device inventory: `device_key`s, metrics, units, calibration values.
2. Devices pre-registered via `POST /plots/{id}/sensors` (or seed script) with
   `data_source = hardware`.
3. ESP32 publishes to the reserved topics with the canonical JSON payload.
4. Backend flips the active provider set to include `MqttHardwareProvider`; no other
   component changes.
