# AgriSmart — AI and IoT-Based Smart Farming System

AgriSmart is an integrated software platform for smart farming. It combines IoT farm
monitoring, machine-learning crop and input recommendations, CNN-based plant disease
detection, a multilingual AI farmer assistant built on retrieval-augmented generation
(RAG), a farm digital twin, and what-if simulation.

**Status: Phase 1 (architecture and planning) is complete. No application code has been
implemented yet.** Every capability described below is a design target, not a shipped
feature. This project will not present unimplemented or simulated behavior as finished
functionality.

## Important scope note: hardware

The project mentor is responsible for all hardware: ESP32 wiring, configuration, sensor
installation and calibration. The team delivers **software only**.

Until hardware is delivered:

- All sensor readings come from a **simulated sensor provider**.
- Every reading carries an explicit `data_source` field (`simulated` or `hardware`), so
  simulated and real data are always distinguishable in the database, the API and the UI.
- Sensor ingestion goes through one provider interface (see
  `documentation/SENSOR_DATA_INTERFACE.md`). Switching to real hardware means adding one
  new provider implementation, not changing the application.

## Repository layout

```
agrismart/
├── frontend/       React + Vite + TypeScript web application
├── backend/        Python FastAPI service (API, persistence, MQTT ingestion)
├── ai/             Model training and inference packages (ML/DL/RAG/explainability)
├── datasets/       Dataset staging area (large files are not committed)
├── documentation/  Architecture, roadmap and design documents
├── scripts/        Development and data-preparation helper scripts
├── tests/          Cross-package contract and end-to-end tests
└── .github/        CI workflows (added in the scaffolding phase)
```

Each package has its own deeper structure; see
`documentation/PROJECT_ARCHITECTURE.md` for the complete tree and the responsibility of
every directory.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | React.js, Vite, TypeScript, Chart.js |
| Backend | Python, FastAPI |
| Database | PostgreSQL (schema managed by Alembic migrations) |
| Classical ML | Scikit-learn, XGBoost |
| Deep learning | TensorFlow / Keras |
| Image processing | OpenCV |
| Explainability | SHAP, Grad-CAM |
| IoT transport | MQTT |
| Assistant / RAG | LLM + FAISS + multilingual embeddings |
| Testing | pytest (backend/AI), Vitest (frontend), contract tests |

## Core feature set

1. IoT real-time farm monitoring
2. ML-based crop recommendation
3. CNN plant disease detection
4. Multilingual AI farmer assistant
5. Context-aware agricultural decision engine
6. Confidence-aware AI and explainability
7. Smart fertilizer recommendation
8. Intelligent irrigation recommendation
9. Disease risk prediction
10. Weather-aware advisory
11. Sensor anomaly detection
12. Multilingual voice assistant
13. Farm digital twin
14. What-if simulation
15. Crop rotation intelligence

## Language support

The target is all 22 languages of the Eighth Schedule of the Indian Constitution plus
English (23 languages in total). Languages are onboarded individually and validated per
language for UI translation, text-to-speech/speech-to-text and RAG retrieval quality, so a
language is exposed only when it actually passes validation. The per-language status
matrix lives in `documentation/LANGUAGE_SUPPORT.md`.

## Documentation

- `documentation/PROJECT_ARCHITECTURE.md` — system architecture, folder structure,
  database entities and relationships, API module map, sensor integration design.
- `documentation/DEVELOPMENT_ROADMAP.md` — development phases, dependencies and exit
  criteria.
- `documentation/DATABASE_SCHEMA.md` — entity and relationship reference.
- `documentation/API_SPEC.md` — planned REST API module structure.
- `documentation/SENSOR_DATA_INTERFACE.md` — sensor reading contract for simulated and
  future hardware providers.
- `documentation/LANGUAGE_SUPPORT.md` — language matrix and validation policy.

## Running the project

Nothing is runnable yet. Phase 1 produced documentation and the directory skeleton only;
dependencies are intentionally not installed and no service code exists. The commands
below become available as Phase 2 scaffolding lands:

```bash
# Backend (once implemented)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload          # API docs at http://localhost:8000/docs

# Frontend (once implemented)
cd frontend
npm install
npm run dev

# Infrastructure (once the compose file lands in Phase 2)
docker compose up -d                   # PostgreSQL + MQTT broker
```

Configuration is read exclusively from environment variables. See `.env.example` for the
planned variable names; never commit real secrets.

## Development principles

- Modular architecture: backend, AI and frontend are separate packages with explicit
  interfaces between them.
- No fabricated results: model metrics, benchmark numbers and validation outcomes are
  reported only after real experiments are run, with reproducible scripts.
- Simulated sensor data is always labeled as simulated end to end.
- Database changes go through Alembic migrations.
- All endpoints are documented (FastAPI auto-docs plus `documentation/API_SPEC.md`).
- Automated tests accompany each phase (unit, integration and contract levels).
