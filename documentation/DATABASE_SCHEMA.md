# AgriSmart — Database Schema Design

Phase 1 entity/relationship reference for PostgreSQL. Column lists below are design-level
(not final migrations); the authoritative schema will be the Alembic migrations created
from this document. Conventions: UUID primary keys, `created_at`/`updated_at` timestamps
on every table, snake_case names, foreign keys with explicit ON DELETE behavior.

## Entity reference

### users
- `id` UUID PK; `email` unique, citext; `password_hash`; `full_name`; `role`
  (`farmer` | `agronomist` | `admin`); `preferred_language` (BCP-47 code); timestamps.
- Relationships: one-to-many with `farms`, `assistant_conversations`.

### farms
- `id` UUID PK; `owner_user_id` FK → users (ON DELETE CASCADE); `name`; `latitude`,
  `longitude`; `area_hectares`; `soil_type_baseline`; `address_region`; timestamps.
- Relationships: one-to-many with `plots`, `weather_snapshots`, `advisories`,
  `simulation_runs`, `assistant_conversations` (optional farm context).

### plots
- `id` UUID PK; `farm_id` FK → farms (CASCADE); `name`; `area_hectares`; `soil_ph`,
  `soil_n`, `soil_p`, `soil_k`, `soil_organic_carbon` (nullable baseline measurements);
  `current_crop_id` FK → crops (SET NULL); timestamps.
- Relationships: one-to-many with `sensor_devices`, `crop_recommendations`,
  `disease_detections`, `disease_risks`, `irrigation_plans`, `fertilizer_plans`,
  `rotation_plans`.

### sensor_devices
- `id` UUID PK; `plot_id` FK → plots (CASCADE); `device_key` unique (stable identifier
  reported by provider/hardware); `device_type` (`esp32_node` | `simulator`); `metric`
  (`soil_moisture`, `soil_temperature`, `air_temperature`, `air_humidity`, `light`,
  `rainfall`, `ph`, `npk_n`, `npk_p`, `npk_k`, `co2`); `unit`; `data_source`
  (`simulated` | `hardware`); `status` (`active` | `inactive` | `error`);
  `calibrated_at`, `calibration_offset`, `calibration_scale`; timestamps.
- Relationships: one-to-many with `sensor_readings`, `sensor_anomalies`.

### sensor_readings
- `id` UUID PK; `device_id` FK → sensor_devices (CASCADE); `plot_id`/`farm_id`
  denormalized for query efficiency; `value` numeric; `unit`; `recorded_at` timestamptz;
  `data_source` (`simulated` | `hardware`) — mandatory, copied from the provider so
  lineage survives device re-registration; `raw_value`, `quality` (`good` | `suspect`
  | `interpolated`); `ingested_at`.
- Indexes: (`device_id`, `recorded_at` DESC) for time-series queries; partial index on
  `data_source` for lineage audits.
- Partitioning option (later phase): range-partition by `recorded_at` month if volume
  requires it.

### sensor_anomalies
- `id` UUID PK; `device_id` FK; `detected_at`; `method` (e.g., `zscore`, `isolation_forest`);
  `severity` (`info` | `warning` | `critical`); `score` numeric; `reading_ids` JSONB;
  `acknowledged_by_user_id` FK → users (SET NULL); `acknowledged_at`; timestamps.

### weather_snapshots
- `id` UUID PK; `farm_id` FK → farms (CASCADE); `observed_at`; `source` (provider name);
  `temperature_c`, `humidity_pct`, `rainfall_mm`, `wind_speed_kph`, `forecast JSONB`
  (structured forecast payload); timestamps.

### crops
- `id` UUID PK (or stable catalog code); `name`; `scientific_name`; `crop_family`;
  `growing_season`; `water_requirement_mm`; `ideal_ph_min/max`, `ideal_temp_min/max`;
  `typical_yield_t_per_ha` (reference data with source attribution); timestamps.

### crop_recommendations
- `id` UUID PK; `plot_id` FK → plots (CASCADE); `requested_at`; `input_snapshot` JSONB
  (soil/weather features used); `results JSONB` (ranked crops with per-crop confidence);
  `model_name`, `model_version`; `explanation` JSONB (SHAP payload path/data);
  timestamps.

### disease_detections
- `id` UUID PK; `plot_id` FK (CASCADE); `crop_id` FK → crops (SET NULL); `image_path`
  (object storage key); `predicted_class`; `confidence` numeric; `model_name`,
  `model_version`; `gradcam_path`; `created_at`.

### disease_risks
- `id` UUID PK; `plot_id` FK; `crop_id` FK; `disease_name`; `risk_score` numeric;
  `horizon_hours`; `model_name`, `model_version`; `explanation` JSONB; `created_at`.

### irrigation_plans / fertilizer_plans
- Shared shape: `id` UUID PK; `plot_id` FK; `crop_id` FK nullable; `recommended_at`;
  `recommendation JSONB` (amount, schedule, product/NPK breakdown); `rationale` text +
  `context_snapshot` JSONB (sensor/weather inputs); `confidence`; `model_name`,
  `model_version`; timestamps.

### rotation_plans
- `id` UUID PK; `farm_id` FK; `plot_id` FK nullable; `seasons JSONB` (ordered crop codes
  with windows); `constraints_applied` JSONB; `rationale` text; timestamps.

### advisories
- `id` UUID PK; `farm_id` FK; `issued_at`; `type` (`weather_alert` | `spray_window` |
  `irrigation_hint`); `severity`; `message` (rendered per requested language);
  `context_snapshot` JSONB; timestamps.

### assistant_conversations / assistant_messages
- `conversations`: `id` UUID PK; `user_id` FK; `farm_id` FK nullable; `language`;
  `started_at`; timestamps.
- `messages`: `id` UUID PK; `conversation_id` FK (CASCADE); `role` (`user` | `assistant`);
  `content` text; `detected_language`; `citations JSONB` (RAG source references);
  `created_at`.

### rag_documents
- `id` UUID PK; `source_name`; `source_url`; `license`; `language`; `chunk_text`;
  `chunk_index`; `faiss_vector_id BIGINT`; `embedding_model`; `ingested_at`.
- Vectors themselves live in the FAISS index artifact; this table stores metadata and
  provenance for retrieval-time citation.

### simulation_runs
- `id` UUID PK; `farm_id` FK; `scenario JSONB` (what-if inputs); `results JSONB`;
  `twin_state_snapshot JSONB`; `model_versions JSONB`; `status`; timestamps.

### language_capabilities
- `language_code` PK; `display_name`; `translation_status` (`validated` | `in_progress`
  | `planned`); `stt_status`; `tts_status`; `rag_status`; `validated_at`; `notes`.
- Drives the `/languages` endpoint and the frontend language switcher: a language is
  selectable for a capability only when its status is `validated`.

## Relationship diagram (textual)

```
users 1──N farms 1──N plots 1──N sensor_devices 1──N sensor_readings
                                   │                └──N sensor_anomalies
                                   └(crops)──N crop_recommendations / disease_detections
                                              / disease_risks / irrigation_plans
                                              / fertilizer_plans / rotation_plans
farms 1──N weather_snapshots / advisories / simulation_runs
users 1──N assistant_conversations 1──N assistant_messages
plots N──1 crops (current crop); rag_documents standalone with farm-independent provenance
```

## Migration policy

- All schema changes are Alembic revisions; no manual DDL on shared environments.
- Every phase adds its migrations in the same change set as the models using them.
- Reference tables (`crops`, `language_capabilities`) are seeded by idempotent data
  migrations with sources documented.
