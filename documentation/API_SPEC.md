# AgriSmart — API Module Structure (design)

REST API served by FastAPI under `/api/v1`, documented automatically at `/docs`
(OpenAPI). This document fixes the module structure and response conventions before
implementation; per-endpoint request/response schemas will be finalized as Pydantic
models during implementation and remain visible in the OpenAPI document.

## Router modules (`backend/app/api/v1/routes/`)

| Module | Prefix | Purpose |
| --- | --- | --- |
| `auth.py` (**shipped**) | `/auth` | Register, login, token refresh, current user |
| `users.py` (**shipped**) | `/users` | Profile, preferred language |
| `farms.py` (**shipped**) | `/farms` | Farm CRUD |
| `plots.py` (**shipped**) | `/plots` | Plot CRUD, soil baseline, crop assignment |
| `sensors.py` (**shipped**) | `/sensors` | Device registration/status; reading queries with time-range + aggregation params |
| `sensor_readings.py` (**shipped**) | `/sensors/{id}/readings`, `/plots/{id}/readings` | Historical sensor reading queries |
| `alerts.py` (**shipped**) | `/alerts` | Sensor alert feed, farm/plot scoping, resolve |
| `anomalies.py` | `/anomalies` | List/acknowledge anomaly events |
| `crops.py` | `/crops` | Crop catalog |
| `recommendations_crop.py` | `/recommendations/crop` | Create/list crop recommendations |
| `disease.py` | `/disease` | Upload leaf image, fetch detection results and Grad-CAM artifacts |
| `disease_risks.py` | `/disease-risks` | Risk predictions per plot |
| `recommendations_irrigation.py` | `/recommendations/irrigation` | Irrigation plans |
| `recommendations_fertilizer.py` | `/recommendations/fertilizer` | Fertilizer plans |
| `recommendations_rotation.py` | `/recommendations/rotation` | Rotation plans |
| `weather.py` | `/weather` | Current weather and forecasts per farm |
| `advisories.py` | `/advisories` | Weather-aware advisories |
| `assistant.py` | `/assistant` | Conversations, messages (text), speech-in/speech-out endpoints |
| `simulations.py` | `/simulations` | What-if scenario runs and results |
| `twin.py` | `/twin` | Digital twin snapshots and queries |
| `languages.py` | `/languages` | Validated languages and per-capability status |
| `health.py` | `/health` | Liveness/readiness (DB, MQTT, model availability) |

Service layer (`backend/app/services/`) mirrors these domains one-to-one; routes stay
thin (parse → authorize → call service → serialize).

## Response conventions

- Success: resource JSON directly or a paginated envelope
  `{ "items": [...], "total": n }` for lists.
- Errors: consistent problem body `{ "type", "title", "status", "detail", "trace_id" }`
  with proper HTTP status codes; validation errors include field-level details.
- AI-bearing payloads include: `prediction` (typed per domain), `confidence`
  (0–1), `explanation` (SHAP values, Grad-CAM artifact URL, or textual rationale where
  the model type has no native explainer), `model_name`, `model_version`, and, for
  sensor-derived outputs, `data_source` lineage of contributing readings
  (`simulated`/`hardware`).
- Timestamps are UTC ISO 8601.

## Planned endpoint sketch (per module)

Representative endpoints (final shapes live in OpenAPI once implemented):

```
POST /auth/register            POST /auth/login           POST /auth/refresh
GET  /users/me                 PATCH /users/me
GET/POST /farms                GET/PATCH/DELETE /farms/{id}
GET/POST /farms/{id}/plots     GET/PATCH/DELETE /plots/{id}
GET/POST /plots/{id}/sensors   GET /sensors/{id}          PATCH /sensors/{id}
GET  /sensors/{id}/readings?from=&to=&agg=
GET  /plots/{id}/anomalies     POST /anomalies/{id}/acknowledge
GET  /crops                    GET /crops/{code}
POST /plots/{id}/recommendations/crop        GET /plots/{id}/recommendations/crop
POST /plots/{id}/disease-detections          GET /disease-detections/{id}
GET /plots/{id}/disease-risks
POST /plots/{id}/recommendations/irrigation  POST /plots/{id}/recommendations/fertilizer
POST /farms/{id}/recommendations/rotation
GET  /farms/{id}/weather        GET /farms/{id}/advisories
GET/POST /assistant/conversations             POST /assistant/conversations/{id}/messages
POST /assistant/conversations/{id}/speech      POST /assistant/speech/intent
GET/POST /farms/{id}/simulations               GET /simulations/{id}
GET  /farms/{id}/twin/latest
GET  /languages
GET  /health/live              GET /health/ready
```

## Security model

- JWT bearer tokens; role-based access on admin-sensitive routers.
- Object-level authorization: every farm/plot-scoped route verifies the authenticated
  user owns (or is an agronomist/admin for) the target farm.
- File uploads restricted to allowed image MIME types and size limits.
- Rate limiting on auth and assistant endpoints.

## Documentation plan

- OpenAPI/Swagger served by FastAPI at `/docs` and `/redoc`.
- Pydantic schemas are the single source of truth; frontend TypeScript types under
  `frontend/src/types/` are generated or manually mirrored from them and verified by
  contract tests in `tests/contract/`.
