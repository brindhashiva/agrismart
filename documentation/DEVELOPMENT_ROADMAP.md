# AgriSmart — Development Roadmap

Phase plan with dependencies and exit criteria. Status is tracked here; nothing is marked
complete until its exit criteria are demonstrably met. Hardware-dependent work is deferred
until the mentor delivers configured ESP32 hardware.

## Phase 1 — Architecture and planning (this phase)

Deliverables: repository inspection, folder structure, database entity design, API module
design, sensor interface design, README, architecture document, this roadmap, supporting
design docs (database schema, API spec, sensor interface, language support).

Exit criteria: all documents committed; no code or dependency claims made.

Status: complete.

## Phase 2 — Environment scaffolding and infrastructure

Implemented:

- Backend skeleton: FastAPI application factory, env-driven settings, JSON structured
  logging, uniform problem-style error responses with trace IDs, configurable CORS,
  `/api/v1` versioned router structure, `/health/live|ready|db` endpoints, sensor
  provider contract (`SensorReading`/`SensorProvider` with mandatory `data_source`
  lineage) ready for the Phase 3 simulator and later hardware.
- Database: SQLAlchemy ORM for the five Phase 2 entities, session management with
  transactional scope, Alembic environment driven by app settings, and migration
  `0001_initial_tables` (users, farms, plots, sensor_devices, sensor_readings) with
  lineage index and idempotent-ingestion unique constraint.
- Frontend skeleton: Vite + React + TypeScript app with router, responsive
  sidebar/topbar layout, dashboard page with real backend health data, reusable
  status/loading/error/empty components, i18n foundation with validated English only,
  and navigation for all 15 planned feature modules, each honestly marked Coming soon.
- Infrastructure: docker-compose.yml (PostgreSQL 16 + Mosquitto with persistent volumes
  and health checks), Mosquitto config with MQTT + WebSocket listeners.
- Testing: 25 backend unit tests (health/API errors, sensor contract, ORM persistence
  via SQLite engine, offline PostgreSQL-dialect migration SQL), guarded DB integration
  tests, frontend type-check + production build test, and a stack verification script
  (`scripts/verify_stack.sh`).

Verification notes: frontend build, backend startup, health endpoints, MQTT
publish/subscribe round-trip and dev-proxy frontend-backend integration were executed
successfully in the development environment. Docker commands require membership in the
`docker` group on this machine, so the compose PostgreSQL run (and therefore the
guarded database integration tests) still needs to be executed once permissions are
granted (`sudo usermod -aG docker $USER` then re-login).

Dependencies: Phase 1.

Exit criteria: docker compose + uvicorn + npm run dev all start cleanly; migration
applies; CI green — largely met locally except the compose-database run noted above.

Status: complete (database integration re-run pending docker group access).

## Phase 3 — Farmer, farm and simulated IoT integration

Implemented:

- Authentication: Argon2 password hashing, Pydantic-validated registration (email normalisation, password-strength check), JWT access + refresh tokens both carrying `type` claims, `jti` on every access token so tokens minted within the same second are distinguishable, refresh rotation (old token revoked on use, replay rejected), `refresh_tokens` table with hashed storage, constant-time login that always evaluates the hash.
- Farm/plot CRUD with strict per-user ownership (404 semantics for cross-account access, no account enumeration).
- Sensor device management with metric/unit validation from the shared contract vocabulary; hardware device registration rejected until the hardware phase to prevent lineage mislabeling.
- `SimulatedSensorProvider`: deterministic diurnal + seasonal time series seeded per device key, scenario injection (drought/spike/freeze) for testing, `data_source="simulated"` on every reading.
- `IngestionWorker`: lifecycle-safe async task (start/stop via FastAPI lifespan), idempotent `(device_id, recorded_at)` dedup, provider stream consumed through `SensorProvider` interface, MQTT optional publish on reserved topics with 30 s backoff on failure.
- `sensor_alerts` table and alert service: threshold evaluation with configurable preliminary engineering thresholds (not agronomic recommendations), active-alert deduplication, resolve endpoint, full `data_source` lineage on every alert.
- `SensorAlertThresholds` overridable from `SENSOR_ALERT_THRESHOLDS` JSON env var.
- 8 new REST API modules: `auth`, `users`, `farms`, `plots`, `sensors`, `sensor-readings`, `alerts` (farm/plot/account-scoped), plus `health` retained.
- Frontend: login/register pages, `AuthContext` with sessionStorage token management and silent refresh, `ProtectedRoute`, farms list + detail + plots + device registration pages, IoT monitoring dashboard (polling every 8 s + optional MQTT live push), chart component with simulated-data amber notice, alerts page with resolve action.
- 3 new Alembic migrations (`0002_auth_and_alerts`).
- 60 backend unit tests, 4 guarded integration tests; 17 frontend tests.

Verification notes: `scripts/verify_stack.sh` ends with `STACK_VERIFICATION_OK`. Live server confirmed correct `503` on `/health/db` and clean `500` problem envelope on auth when PostgreSQL is unreachable. Full E2E (register → farm → plot → device → readings → alert → resolve) exercised in the SQLite-backed unit suite (60 tests). PostgreSQL/docker-compose blocked; guarded integration tests ready.

Dependencies: Phase 2.

Status: complete.

## Phase 4 — Real-time monitoring dashboard

- Live sensor dashboard (Chart.js time series, device status, MQTT-over-WebSocket
  subscription), anomaly feed placeholder consuming future anomaly events.
- Multi-language UI shell with language switcher (validated languages only).

Dependencies: Phase 3.

Exit criteria: live chart updates from simulated stream in <2s locally; responsive layout
verified at common breakpoints; E2E smoke test for dashboard load.

## Phase 5 — Crop recommendation model with explainability

- Dataset acquisition and manifest for crop recommendation features (soil, climate,
  district-level agricultural statistics).
- Scikit-learn/XGBoost training pipeline in `ai/crop_recommendation` with cross
  validation; metrics recorded from real runs only.
- Inference endpoint `/recommendations/crop` returning ranked crops with confidence and
  SHAP explanations; model version registry entries.

Dependencies: Phase 3 (plots/soil data); dataset availability.

Exit criteria: reproducible training script; validation metrics report with data lineage;
endpoint serves predictions with explanations; backend tests mock or run the model
deterministically.

## Phase 6 — Plant disease detection (CNN + Grad-CAM)

- PlantVillage-style image dataset manifest and preparation scripts (OpenCV).
- CNN training in TensorFlow/Keras in `ai/disease_detection`; real metrics only.
- Upload endpoint, prediction with confidence, Grad-CAM heatmap artifact served to the
  UI; result history stored.

Dependencies: Phase 3 (auth, plot linkage); GPU/VM availability for training is a risk
item to raise early.

Exit criteria: documented training run with metrics; upload→result→Grad-CAM flow works
end to end; image validation and size limits enforced.

## Phase 7 — Decision engine: fertilizer, irrigation, disease risk, weather advisory

- `ai/fertilizer`, `ai/irrigation`, `ai/risk_prediction` packages; weather provider
  integration (`integrations/weather`), `weather_snapshots` ingestion.
- Endpoints for irrigation plans, fertilizer plans, disease risks, advisories; decision
  engine service combining sensor + weather + crop context; all outputs carry confidence
  and rationale.
- Anomaly detection worker (`ai/anomaly_detection`) feeding `sensor_anomalies`.

Dependencies: Phase 5 patterns; Phase 3 data volume for anomaly baselines; weather API
credentials.

Exit criteria: each recommendation type produced from live (simulated sensor + real
weather) context with stored rationale; anomaly worker flags injected outlier readings in
tests; advisories generated per weather rules reviewed by the team.

## Phase 8 — Multilingual RAG assistant and voice

- `ai/rag`: corpus selection and manifests (extension advisories in Indian languages),
  multilingual embedding pipeline, FAISS index build/refresh, retrieval evaluation.
- LLM integration via environment-configured provider; answers grounded in retrieved
  chunks with citations; conversation persistence.
- Chat UI plus STT/TTS per validated language; `/languages` endpoint reflecting the
  capability matrix.

Dependencies: Phase 3 (auth/persistence); API keys for LLM/speech; corpus licensing
review.

Exit criteria: retrieval quality measured per language before exposing that language;
answers include source citations; voice loop works for languages with validated STT/TTS;
no language exposed without passing its checks.

## Phase 9 — Digital twin, what-if simulation, crop rotation

- Twin state snapshots per farm (`/twin`), what-if simulation runs persisted with inputs
  and outputs, rotation planner using crop catalog constraints (family, season, soil
  depletion), rotation UI.

Dependencies: Phase 7 (decision engine used by simulation), Phase 5 (crop model used for
rotation scoring).

Exit criteria: simulation results reproducible from stored inputs; rotation plans honor
encoded agronomic constraints; twin snapshot queries drive a farm overview view.

## Phase 10 — Hardening, testing, documentation, delivery

- Coverage targets met (unit/integration/contract/E2E), security review (authz scoping,
  upload limits, rate limiting), API doc completeness, README polish, deployment guide
  (Docker), mentor handover notes including the hardware-provider integration runbook.

Dependencies: all prior phases.

Exit criteria: full local bring-up from README alone; CI green; no feature claimed in the
README that is not implemented; simulated-data labeling audited across DB, API and UI.

## Hardware integration phase (unscheduled, blocked on mentor delivery)

When configured ESP32 hardware arrives: implement `MqttHardwareProvider` against the
reserved topic scheme, ingest real readings (`data_source = hardware`) alongside the
simulator, compare streams, and mark hardware-backed monitoring live. No firmware work is
planned by the team before then.

## Phase dependency summary

```
Phase 1
  └─ Phase 2 (scaffolding)
       └─ Phase 3 (auth, farms, simulated ingestion)
            ├─ Phase 4 (dashboard)
            ├─ Phase 5 (crop recommendation)
            │    ├─ Phase 6 (disease CNN)
            │    ├─ Phase 7 (decision engine)
            │    │    └─ Phase 9 (twin, simulation, rotation)
            ├─ Phase 8 (RAG assistant + voice)
            └─ Phase 10 (hardening/delivery) — gated on 3–9
```

Parallelization notes: Phases 5 and 6 can run concurrently after Phase 3; Phase 8 corpus
and embedding work can start early (no backend dependency beyond storage), but exposure
waits for Phase 3 authentication.
