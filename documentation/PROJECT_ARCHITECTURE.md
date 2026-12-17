# AgriSmart — Project Architecture

Phase 1 design document. This describes the target architecture; it is not a report of
implemented behavior. Implementation status per phase is tracked in
`DEVELOPMENT_ROADMAP.md`.

## 1. System overview

AgriSmart is a three-tier system plus a shared AI package:

```
                        ┌────────────────────────────────┐
                        │  Frontend (React + Vite + TS)   │
                        │  REST/HTTP      MQTT over WS    │
                        └───────────────┬────────────────┘
                                        │
        ┌───────────────────────────────┴───────────────────────────────┐
        │                Backend (FastAPI)                              │
        │  ┌────────────┐ ┌─────────────┐ ┌──────────────────────────┐  │
        │  │ API layer  │ │ Services    │ │ Workers (background)     │  │
        │  │ /api/v1/*  │ │ (business   │ │ ingestion, anomaly scan, │  │
        │  └────────────┘ │  logic)     │ │ risk jobs                │  │
        │                 └──────┬──────┘ └───────────┬──────────────┘  │
        │  ┌────────────┐ ┌──────┴──────┐ ┌───────────┴──────────────┐  │
        │  │ Integrations│ │ Repositories│ │ AI client layer           │  │
        │  │ MQTT,      │ │ (SQLAlchemy)│ │ calls ai/* packages       │  │
        │  │ weather,   │ └──────┬──────┘ └───────────┬──────────────┘  │
        │  │ sensor     │        │                   │                 │
        │  │ providers  │        │                   │                 │
        │  └────────────┘        │                   │                 │
        └────────────────────────┼───────────────────┼─────────────────┘
                                 │                   │
                        ┌────────┴───────┐   ┌───────┴────────────────┐
                        │ PostgreSQL     │   │ ai/ package             │
                        │ (+ Alembic     │   │ models, training, RAG, │
                        │  migrations)   │   │ FAISS index, SHAP/      │
                        └────────────────┘   │ Grad-CAM explainers     │
                                             └────────────────────────┘
```

Data flow, end to end:

1. A sensor provider (currently the simulator, later ESP32 hardware over MQTT) emits
   readings conforming to the sensor contract.
2. The MQTT ingestion worker validates each reading against a Pydantic schema, tags it
   with `data_source`, and persists it to PostgreSQL.
3. The anomaly worker evaluates recent readings and records anomaly events.
4. AI services (crop recommendation, disease detection, recommendations, RAG assistant)
   are invoked by backend services through a narrow AI client layer; every prediction
   returns a confidence score and, where applicable, an explanation payload.
5. The frontend renders dashboards (Chart.js), receives live readings over MQTT-over-
   WebSocket, and consumes the REST API.

## 2. Repository layout (complete)

```
agrismart/
├── README.md
├── .env.example                  # names of all configuration variables (no secrets)
├── .gitignore
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       │   ├── common/           # buttons, tables, modals, error boundaries
│       │   ├── layout/           # app shell, navigation, responsive containers
│       │   ├── charts/           # Chart.js wrappers (time series, gauges, maps)
│       │   ├── iot/              # live sensor cards, device status, anomaly feed
│       │   ├── crop/             # crop recommendation views + explanation panels
│       │   ├── disease/          # image upload, CNN result, Grad-CAM overlay
│       │   ├── assistant/        # chat UI, voice controls, language switcher
│       │   ├── recommendation/    # fertilizer/irrigation/rotation/ advisory views
│       │   ├── simulation/       # what-if scenario builder and results
│       │   └── twin/              # farm digital twin visualization
│       ├── pages/                # route-level pages
│       ├── services/             # REST client, MQTT-over-WebSocket client
│       ├── hooks/                # data fetching and subscription hooks
│       ├── contexts/             # auth, language, farm-selection contexts
│       ├── i18n/                 # i18n setup + locales/ (one file per language)
│       ├── utils/                # formatting, unit conversion, validation helpers
│       ├── types/                # shared TypeScript types mirroring API schemas
│       └── styles/               # global styles and theme tokens
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI application factory (future)
│   │   ├── api/v1/routes/        # one router module per API domain (see API_SPEC)
│   │   ├── core/                 # settings (env-driven), security, logging, errors
│   │   ├── db/                   # engine/session setup, base classes
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # business logic per domain
│   │   ├── integrations/
│   │   │   ├── sensors/          # SensorGateway interface, simulator, MQTT provider
│   │   │   └── weather/         # weather provider abstraction + chosen provider
│   │   └── workers/              # ingestion, anomaly scan, risk prediction jobs
│   ├── alembic/                  # migration environment and versions/
│   └── tests/                    # unit/ integration/ e2e/
├── ai/
│   ├── crop_recommendation/      # features, training, inference wrapper
│   ├── disease_detection/        # dataset prep, CNN training, Grad-CAM
│   ├── anomaly_detection/        # statistical/ML sensor anomaly models
│   ├── risk_prediction/         # disease risk models from weather+field data
│   ├── fertilizer/               # fertilizer recommendation models/rules
│   ├── irrigation/               # irrigation recommendation models/rules
│   ├── rotation/                 # crop rotation planning logic
│   ├── rag/                      # corpus prep, multilingual embeddings, FAISS index
│   ├── explainability/           # SHAP and Grad-CAM helpers shared across models
│   ├── common/                   # shared data classes, model registries, metrics
│   ├── training/                 # cross-model experiment scripts and configs
│   └── tests/
├── datasets/
│   ├── raw/                      # as-downloaded datasets (gitignored)
│   ├── processed/                # cleaned feature datasets (gitignored)
│   └── reference/                # small, licensable reference files (committed)
├── documentation/                # this folder
├── scripts/                      # dataset download, dev environment helpers
├── tests/contract/               # API contract tests shared by frontend and backend
└── .github/workflows/            # CI (added in Phase 2)
```

Rules:

- The `ai/` package owns model training and inference. The backend never imports training
  code; it calls versioned inference entry points through the AI client layer. This keeps
  heavyweight training dependencies out of the API runtime.
- `datasets/raw` and `datasets/processed` are gitignored. Dataset provenance is recorded
  in `datasets/reference/` manifests (source URL, license, preprocessing steps), and
  `scripts/` provides reproducible download/preparation commands. No fabricated data.
- Frontend `types/` mirror backend Pydantic schemas; `tests/contract/` keeps them honest.

## 3. Database entities and relationships

PostgreSQL, accessed via SQLAlchemy; schema evolution via Alembic. Full column-level
detail is in `DATABASE_SCHEMA.md`; entity and relationship design:

| Entity | Purpose | Key relationships |
| --- | --- | --- |
| `users` | Accounts and roles (farmer, agronomist, admin) | 1..N `farms` (via ownership), 1..N `assistant_conversations` |
| `farms` | A farm: location, area, soil baseline | belongs to `users`; 1..N `plots`, 1..N `weather_snapshots`, 1..N `simulations` |
| `plots` | Management unit within a farm: crop, soil profile | belongs to `farm`; 1..N `sensor_devices`, recommendations and detections attach to it |
| `sensor_devices` | Registered device/sensor instance | belongs to `plot`; 1..N `sensor_readings`; `data_source` + calibration metadata live here |
| `sensor_readings` | Time-series readings | belongs to `sensor_device`; carries its own `data_source` (`simulated`/`hardware`) so lineage survives device re-registration |
| `sensor_anomalies` | Detected anomalies with severity and method | belongs to `sensor_device`, references readings |
| `weather_snapshots` | Weather per farm at a point in time | belongs to `farm`; feeds risk prediction and advisories |
| `crops` | Crop catalog (reference data) | referenced by plots, recommendations, rotation plans |
| `crop_recommendations` | Top-N crop suggestions with confidence + features | belongs to `plot`, references `crops` (ranked list stored as items or JSONB) |
| `disease_detections` | Image upload, CNN prediction, confidence, Grad-CAM artifact path | belongs to `plot`/`crop` |
| `disease_risks` | Predicted disease risk scores with horizon | belongs to `plot`, references crop disease catalog |
| `irrigation_plans` | Recommended irrigation amount/schedule + rationale | belongs to `plot` |
| `fertilizer_plans` | Recommended fertilizer applications + rationale | belongs to `plot` |
| `rotation_plans` | Multi-season rotation sequence with constraints honored | belongs to `farm`/`plot` |
| `advisories` | Weather-aware advisory messages per farm | belongs to `farm` |
| `assistant_conversations` / `assistant_messages` | Assistant chat history incl. detected language | conversation belongs to `user`/`farm` |
| `rag_documents` | Metadata for ingested knowledge chunks; vectors live in FAISS | referenced by assistant retrieval |
| `simulation_runs` | What-if scenario inputs and results | belongs to `farm`; links twin state snapshots |
| `language_capabilities` | Per-language validation status (translation, STT, TTS, RAG) | supports exposing only validated languages |

Common conventions: UUID primary keys, `created_at`/`updated_at` timestamps, soft
references to AI model versions (`model_name`, `model_version`) on every prediction
row so results stay auditable and reproducible.

## 4. API module structure

Versioned under `/api/v1`. Routers map one-to-one to domains; details in `API_SPEC.md`.

| Router prefix | Responsibility |
| --- | --- |
| `/auth` | Registration, login, token refresh, current user |
| `/users` | Profile and preferences (incl. preferred language) |
| `/farms`, `/plots` | Farm and plot CRUD, crop assignment |
| `/sensors` | Device registration, device status, reading queries (time-range aggregations) |
| `/anomalies` | Anomaly events and acknowledgement |
| `/crops` | Crop catalog lookup |
| `/recommendations/crop` | Request and list crop recommendations (with explanations) |
| `/disease` | Image upload, detection results, Grad-CAM artifacts |
| `/disease-risks` | Risk predictions per plot |
| `/recommendations/irrigation` | Irrigation plans and rationale |
| `/recommendations/fertilizer` | Fertilizer plans and rationale |
| `/recommendations/rotation` | Rotation plans |
| `/weather` | Current weather and forecast per farm |
| `/advisories` | Weather-aware advisories |
| `/assistant` | Conversations, messages, RAG-backed answers, voice endpoints |
| `/simulations` | What-if scenario creation and results |
| `/twin` | Digital twin state snapshots per farm |
| `/languages` | Validated language list and per-capability status |
| `/health` | Liveness/readiness (DB, MQTT, AI model availability) |

Every AI-bearing endpoint returns `{ prediction, confidence, explanation?, model_version,
data_source? }`-shaped payloads so the frontend can render confidence-aware UI uniformly.

## 5. Sensor data interface (future hardware integration)

Contract summary (full version in `SENSOR_DATA_INTERFACE.md`):

- Provider abstraction: `SensorProvider` interface with two implementations —
  `SimulatedSensorProvider` (active now) and `MqttHardwareProvider` (added when the
  mentor delivers ESP32 hardware). The backend ingests through the interface only.
- Reading schema: device identity, plot/farm linkage, timestamp (UTC, ISO 8601),
  metric name and value with unit, quality flag, and mandatory `data_source` field.
- MQTT topics reserved for hardware: `agrismart/{farm_id}/{plot_id}/{device_id}/readings`
  and `.../status`. The simulator writes through the same schema (in-process queue until
  MQTT lands in Phase 2), so the ingest path is identical for both sources.
- Calibration fields (`calibrated_at`, `raw_value`, `applied_offset`) exist from day one;
  the mentor's calibration data can be attached to devices without schema changes.

## 6. Cross-cutting design decisions

- **Configuration**: all secrets and tunables come from environment variables
  (`.env.example` documents the names). No secrets in code or VCS.
- **Error handling**: backend uses RFC 7807-style problem responses; frontend renders a
  shared error boundary plus per-request messages.
- **Validation**: Pydantic at every API boundary; MQTT payloads validated against the same
  schema before persistence.
- **Security**: JWT auth, role checks per router, per-farm data scoping (users only see
  their farms), upload restrictions for disease images.
- **Explainability**: SHAP for tabular models (crop/fertilizer/irrigation/risk), Grad-CAM
  for the disease CNN; explanation payloads stored alongside predictions.
- **No fabricated results**: metrics tables are filled only from real experiment runs;
  model artifacts must record training data lineage from `datasets/reference` manifests.

## 7. Language architecture

One `i18n/locales/<code>.json` per language, a shared key namespace, and a runtime
language switcher. Backend exposes only languages whose `language_capabilities` row shows
validated translation, speech (STT/TTS) and RAG retrieval support, validated per
language rather than assumed for the whole set. See `LANGUAGE_SUPPORT.md`.
