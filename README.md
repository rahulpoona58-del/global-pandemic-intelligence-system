# Global Pandemic Intelligence System

An end-to-end epidemiological surveillance, forecasting, risk attribution, and emergency operations command platform built with **FastAPI**, **SQLAlchemy**, **scikit-learn**, and **Next.js**.

[![CI & Quality Verification](.github/workflows/production-readiness.yml)](.github/workflows/production-readiness.yml)
[![License: MIT](LICENSE)](LICENSE)

---

## 1. Project Introduction

The **Global Pandemic Intelligence System** (styled as an Emergency Operations Command / EOC workbench) ingests public health telemetry from authoritative feeds, normalizes and persists multi-disease surveillance series, runs reproducible statistical and machine-learning pipelines (short/medium-term forecasting, multivariate anomaly detection, and transparent factor-weighted risk scoring), and exposes the results through a dark-theme operational web dashboard and an evidence-grounded AI Pandemic Advisor.

> **Disclaimer:** Statistical outputs, risk scores, anomaly flags, and AI advisor summaries are experimental decision-support indicators. They are **not clinically validated** and must not be used for medical diagnosis or individual clinical care.

---

## 2. Problem Statement

Public health data is fragmented across heterogeneous portals—daily CSVs, OData indicator feeds, weekly notifiable-disease APIs, and unstructured outbreak bulletins—making it difficult for analysts to:

- Reconcile country names, ISO codes, dates, and missing reporting intervals without fabricating values.
- Separate genuine sustained outbreak surges from single-day reporting backlogs or data artifacts.
- Inspect why a country's composite risk score changed and distinguish **observed telemetry** from **unobserved model predictions**.
- Track upstream feed outages and data staleness without silent failures.

This project addresses those gaps by combining strict ingestion provenance, explainable ML pipelines, role-based API governance, and a unified interactive command interface.

---

## 3. Main Features

- **Global Outbreak Command Center (`frontend/`):** Interactive dark-navy operations dashboard featuring a world outbreak surveillance map (Canvas dark backdrop + optional Mapbox Dark GL), country/threat/time-window filters, historical timeline replay, and global KPI summaries.
- **Data Source & Freshness Monitor (`/api/ingestion/status`):** Tracks per-source availability (`AVAILABLE`, `STALE`, `UNAVAILABLE`), last successful sync timestamp, latest observation cutoff date, stored row counts, and explicit error messages when an upstream feed is unreachable.
- **Disease Outbreak & Anomaly Monitoring:** Combines news bulletins (`/api/news`), normalized multi-disease public health records (`/api/ingestion/records`), claim verification (`/api/verify`), and Isolation Forest + DBSCAN anomaly detection (`/api/ml/anomalies/{code}`) with Z-score feature drivers.
- **Country-Level Intelligence & Forecasting (`/api/forecast`, `/api/ml/evaluate/{code}`):** Displays observed epidemiological trajectories alongside 7/14/30-day predictions with upper/lower uncertainty bounds, walk-forward backtest metrics (`MAE`, `RMSE`, `MAPE`), and genomic variant tracking (`/api/mutations/country/{code}`).
- **Transparent Risk Attribution (`/api/risk/explain/{code}`):** Decomposes each country's `0–100` composite risk score into weighted factors (`active_caseload_density`, `mortality_velocity`, `icu_bed_pressure`, `hospital_stress_index`, `immunization_mitigation`) tagged as `OBSERVED` vs `DEFAULT_MISSING`.
- **Healthcare Capacity & Vaccine Intelligence:** Monitors ICU occupancy rates, ventilator utilization, PPE reserve days, hospital stress index trends, and cross-country vaccination rollout coverage (`/api/healthcare`, `/api/vaccines/country/{code}`).
- **Evidence-Grounded AI Pandemic Advisor (`/api/advisor/chat`):** TF-IDF retrieval-augmented assistant grounded in persisted database records, returning source citations, observation timestamps, and pluggable LLM provider support (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or local deterministic synthesis).
- **JWT Authentication & RBAC (`/api/auth`):** Short-lived HS256 access tokens, refresh tokens, password reset token workflow, and role enforcement (`administrator`, `analyst`, `researcher`).

---

## 4. Technology Stack

| Layer | Technologies |
|---|---|
| **Backend API** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, PyJWT (`pyjwt[crypto]`), `bcrypt`, `httpx` |
| **Database & ORM** | PostgreSQL 15 (production), SQLite fallback (local/CI), SQLAlchemy 2.0, Alembic migrations |
| **Caching & Scheduling** | Redis 7 (optional with automatic cooldown DB fallback), Asyncio background ingestion scheduler |
| **Machine Learning & Data** | `scikit-learn` (Ridge, Isolation Forest, DBSCAN, StandardScaler, TF-IDF), `pandas`, `numpy`, `joblib`; optional `tensorflow` & `prophet` |
| **Frontend UI** | Next.js `15.5.29` (App Router), React 19, TypeScript, Tailwind CSS, TanStack React Query, Recharts, Lucide Icons, Framer Motion, Three.js, Mapbox GL |
| **Infrastructure & CI** | Docker, Docker Compose, Nginx reverse proxy, GitHub Actions |

---

## 5. System Architecture

```mermaid
flowchart TD
    subgraph Sources["Upstream Public Health Feeds"]
        WHO["WHO CSV / GHO OData / DON"]
        OWID["OWID Vaccinations & Epidemiology"]
        CDC["CDC NNDSS Weekly Open Data"]
    end

    subgraph Ingestion["Ingestion & Validation Pipeline"]
        HTTP["Resilient HTTP Client & Retry"]
        NORM["Validators, Normalizers & Dedup"]
        SCHED["Background Scheduler & Freshness Monitor"]
    end

    subgraph Persistence["Storage & Cache"]
        DB[("PostgreSQL 15 / SQLite Fallback")]
        REDIS[("Redis Cache (with DB Fallback)")]
    end

    subgraph Analytics["Analytical & AI Core"]
        RISK["Weighted Risk Attribution Engine"]
        LSTM["Sequence Forecaster (TF LSTM / Ridge-Recurrent)"]
        PROPHET["Seasonal Forecaster (Prophet / Damped-Trend Ridge)"]
        ANOM["Isolation Forest + DBSCAN Anomaly Detector"]
        ADV["TF-IDF RAG Advisor + Pluggable LLM"]
    end

    subgraph Gateway["FastAPI Backend + Nginx Proxy"]
        AUTH["JWT Auth & RoleChecker RBAC"]
        API["REST Endpoints (/api/*) & OpenAPI Docs"]
    end

    subgraph Frontend["Next.js 15 Command Center"]
        UI["Map, Outbreak/Anomaly Feed, Forecasts, Risk, Capacity, Vaccines, Chat"]
    end

    WHO --> HTTP
    OWID --> HTTP
    CDC --> HTTP
    HTTP --> NORM --> DB
    SCHED --> HTTP
    SCHED --> DB

    DB <--> REDIS
    DB --> RISK
    DB --> LSTM
    DB --> PROPHET
    DB --> ANOM
    DB --> ADV

    AUTH --> API
    RISK --> API
    LSTM --> API
    PROPHET --> API
    ANOM --> API
    ADV --> API
    API <--> UI
```

Additional technical design documentation is included in the repository:
- [System Architecture](Architecture.md)
- [REST API Specification](API.md)
- [Database Schema](Database.md)
- [Developer Guide](DeveloperGuide.md)
- [Deployment Guide](Deployment.md)
- [User Guide](UserGuide.md)

---

## 6. Data Sources

The ingestion subsystem (`backend/data_ingestion/`) integrates and tracks the following public health connectors:

| Source | Connector | Primary Telemetry | Notes |
|---|---|---|---|
| **WHO Daily COVID-19 CSV** | `WHOIngestor` | Daily & cumulative cases and deaths | Normalizes ISO-3 codes & dates; skips duplicates via upsert provenance |
| **WHO GHO OData API** | `WHOGHOIngestor` | Multi-disease indicators (e.g., Cholera) | Stores normalized `PublicHealthRecord` entries with source URLs |
| **WHO Disease Outbreak News** | `NewsIngestionService` | Outbreak bulletins & incident metadata | Persists publication/report timestamps and reported counts |
| **Our World in Data (OWID)** | `OWIDIngestor` | Vaccination doses, coverage %, compact epidemiologic metrics | Rejects malformed HTML/rate-limited responses; avoids synthetic imputation |
| **CDC NNDSS Weekly Open Data** | `CDCNNDSSIngestor` | US notifiable diseases (`data.cdc.gov`) | Normalizes MMWR epidemiological week dates and pathogen labels |

Every ingested record stores `source_name`, `source_url`, `collected_at`, `observation_date`, country/region, and disease/pathogen metadata. If any upstream provider fails or is rate-limited, `/api/ingestion/status` surfaces the error and retains the last successful update timestamp.

---

## 7. Machine Learning Methodology

All machine learning code resides in `backend/ml/` and `backend/risk_engine/`. The base installation (`backend/requirements.txt`) ships a lightweight, deterministic **scikit-learn + Ridge + joblib** stack (`tensorflow` and `prophet` are **intentionally optional** and omitted from default requirements due to Python 3.14 wheel and C++/Stan build constraints). Active implementations are reported live at `GET /api/ml/status` and inside `GET /api/health` (`ml_runtime`):

1. **Preprocessing (`backend/ml/preprocessing.py`):** Validates chronological ordering, aligns continuous daily calendars without peeking at future holdout partitions, and explicitly reports missing/imputed intervals.
2. **Sequence Forecasting (`backend/ml/lstm/`):** By default runs **`TrainableSequenceForecaster`** (`RidgeRecurrentSequence` fallback: EMA, finite-difference velocity, volatility, and interaction features paired with L2-regularized `Ridge` regression). Optionally upgrades to Keras LSTM if `tensorflow` is installed (`TENSORFLOW_AVAILABLE=True`). Features and scalers are fit strictly on training slices to prevent data leakage.
3. **Seasonal Time-Series Forecasting (`backend/ml/prophet/`):** By default runs **`ProphetForecaster`** in calibrated **`Ridge-DampedTrend-WeeklySeasonal`** fallback mode with residual 95% confidence intervals and `joblib`/JSON artifact persistence. Optionally delegates to native `prophet` if installed (`PROPHET_AVAILABLE=True`).
4. **Anomaly Detection (`backend/ml/anomaly_detection/`):** Runs native `scikit-learn` **`IsolationForest` + `DBSCAN` + `StandardScaler`** (`SKLEARN_AVAILABLE=True`) over multi-metric feature deltas (`daily_cases_pct_change`, `death_to_active_ratio`, `icu_occupancy_rate`, `vaccine_daily_delta_pct`), providing per-feature Z-score attributions and distinguishing sustained `OUTBREAK_SURGE` signals from single-day reporting spikes.
5. **Walk-Forward Evaluation (`backend/ml/evaluation.py`, `backend/ml/comparison.py`):** Evaluates models against chronological holdout splits and a naive persistence baseline using **MAE**, **RMSE**, **MAPE** (with zero-denominator guards), and prediction interval coverage.

---

## 8. Project Folder Structure

```text
Global Pandemic Intelligence System/
├── .github/workflows/
│   └── production-readiness.yml      # GitHub Actions CI (pytest, tsc, next build, compose check)
├── backend/
│   ├── ai_advisor/                   # TF-IDF retriever, context extractor, LLM provider interface, router
│   ├── auth/                         # JWT helpers, bcrypt hashing, RoleChecker RBAC, auth router
│   ├── core/                         # Structured JSON logging config & Pydantic schemas
│   ├── data_ingestion/               # WHO, OWID, CDC connectors, freshness monitor, scheduler
│   ├── database/                     # SQLAlchemy models, session fallback, seed script, Alembic migrations
│   ├── disease_intelligence/         # News ingestion ledger & claim verification router
│   ├── healthcare/                   # ICU/ventilator capacity monitor service & router
│   ├── ml/                           # Preprocessing, LSTM/Ridge, Prophet, Isolation Forest, evaluation
│   ├── mutations/                    # Pathogen genomic variant & lineage router
│   ├── risk_engine/                  # Transparent weighted risk scoring & attribution
│   ├── services/                     # Cache, risk fusion, SEIR simulation, verification orchestration
│   ├── main.py                       # FastAPI entrypoint, CORS, security headers, health & core routes
│   ├── alembic.ini                   # Alembic configuration (relative to project root)
│   ├── requirements.txt              # Python dependencies
│   └── Dockerfile                    # Backend container build
├── frontend/
│   ├── app/                          # Next.js 15 App Router entry, layout, global dark theme CSS
│   ├── components/                   # Command Center panels (Map, Feed, Forecast, Risk, Capacity, Vaccines, Chat)
│   ├── lib/api.ts                    # Shared API base URL resolver & fetchEOC helper
│   ├── next.config.ts                # Next.js configuration
│   ├── tailwind.config.ts            # Dark-navy Tailwind palette
│   ├── package.json                  # Frontend dependencies & scripts
│   └── Dockerfile                    # Production Next.js build container
├── nginx/nginx.conf                  # Unified HTTP port 80 gateway (/api/*, /docs, frontend)
├── docs/screenshots/                 # Verified UI screenshots from live app
├── docker-compose.yml                # Multi-service orchestration (db, redis, backend, frontend, nginx)
├── .env.example                      # Safe environment variable template
├── TEST_REPORT.md                    # QA & Security Audit report
├── LICENSE                           # MIT License
└── README.md                         # Project overview & setup guide
```

---

## 9. Installation Instructions

### Prerequisites

- **Python** 3.11+
- **Node.js** 18+ and **npm**
- **PostgreSQL** 15+ and **Redis** 7+ *(optional locally; the backend falls back to SQLite and database queries if unavailable)*
- **Docker** & **Docker Compose** *(optional, for containerized deployment)*

### Clone & Install

```bash
git clone https://github.com/<your-org>/global-pandemic-intelligence-system.git
cd global-pandemic-intelligence-system
```

**Backend setup:**

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r backend/requirements.txt
```

**Frontend setup:**

```bash
cd frontend
npm install --legacy-peer-deps
cd ..
```

---

## 10. Environment Variable Configuration

Copy [.env.example](.env.example) to `.env` before running in staging or production:

```bash
cp .env.example .env
```

Key variables documented in `.env.example`:

- `ENVIRONMENT`: `development` or `production`. When set to `production`, startup enforces strong secret validation.
- `REQUIRE_POSTGRES`: `true` or `false`. Set to `true` in production to fail fast if PostgreSQL is unreachable instead of falling back to SQLite.
- `DATABASE_URL`: PostgreSQL DSN (e.g., `postgresql://postgres:<password>@localhost:5432/pandemic_intel`).
- `REDIS_URL`: Redis connection URL (default `redis://localhost:6379/0`).
- `JWT_SECRET_KEY`: Cryptographically random signing secret (minimum 32 characters required in production).
- `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS`: JWT lifetimes (`15` minutes / `7` days by default).
- `ALLOWED_ORIGINS`: Comma-separated list of trusted frontend origins (wildcard `*` is stripped when credentials are enabled).
- `ALLOW_INSECURE_RESET_TOKEN_RESPONSE`: Keep `false` outside automated/local testing so password-reset tokens are never returned in HTTP responses.
- `GEMINI_API_KEY` / `OPENAI_API_KEY`: Optional server-side LLM keys for the AI Pandemic Advisor (never expose via `NEXT_PUBLIC_*`).
- `NEXT_PUBLIC_API_URL`: Optional build-time API base URL for Next.js. Leave empty when serving both frontend and API behind the Nginx proxy.

Never commit `.env`, API keys, or real operator passwords to version control.

---

## 11. Database Setup

Run Alembic migrations from the **repository root** (`alembic.ini` expects `backend/database/migrations` relative to root):

```bash
python -m alembic -c backend/alembic.ini upgrade head
```

Seed initial country coordinates, baseline telemetry, and development operator roles:

```bash
python -m backend.database.seed
```

> **Note:** Replace or disable the development seed accounts in `backend/database/seed.py` before exposing a deployment to external users.

---

## 12. Docker Setup

Validate the compose configuration:

```bash
docker compose config --quiet
```

Build and launch the full 5-service stack (`db`, `redis`, `backend`, `frontend`, `nginx`):

```bash
docker compose up --build -d
```

Service topology:

- **PostgreSQL (`db`)**: Port `5432` with `pg_isready` health check.
- **Redis (`redis`)**: Port `6379` with `redis-cli ping` health check.
- **FastAPI (`backend`)**: Port `8000` with HTTP `/api/health` health check, running `python -m backend.database.seed` on startup.
- **Next.js (`frontend`)**: Port `3000`, receiving optional `NEXT_PUBLIC_API_URL` build argument.
- **Nginx (`nginx`)**: Port `80`, routing `/api/*`, `/docs`, and `/openapi.json` to `backend:8000` and `/` to `frontend:3000`.

---

## 13. Running the Frontend and Backend

**1. Start the FastAPI backend (from project root):**

```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

*(Set `DISABLE_BACKGROUND_SCHEDULER=true` if you want to disable periodic background ingestion during local debugging.)*

**2. Start the Next.js frontend (in a second terminal):**

```bash
cd frontend
npm run dev
```

Access the application:

- **Command Center UI:** `http://localhost:3000`
- **API Health Check:** `http://localhost:8000/api/health`

---

## 14. API Documentation

Interactive OpenAPI specifications are mounted automatically by FastAPI:

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **OpenAPI Schema:** `http://localhost:8000/openapi.json`

Core endpoint groups (full specification in [API.md](API.md)):

- **System:** `GET /health`, `GET /api/health`
- **Authentication:** `POST /api/auth/login`, `POST /api/auth/refresh`, `GET /api/auth/me`, `POST /api/auth/password-reset-request`, `POST /api/auth/password-reset-confirm`
- **Situation Room:** `GET /api/countries`, `GET /api/outbreaks/live`, `GET /api/risk-scores`, `GET /api/alerts`, `GET /api/pandemic/country/{code}`
- **Risk & Healthcare:** `GET /api/risk`, `GET /api/risk/explain/{code}`, `POST /api/risk/calculate` *(Analyst/Admin)*, `GET /api/healthcare`, `GET /api/healthcare/country/{code}`
- **ML & Forecasting:** `GET /api/ml/status`, `GET /api/forecast/country/{code}`, `POST /api/forecast/generate/{code}` *(Analyst/Admin)*, `GET /api/ml/evaluate/{code}`, `POST /api/ml/forecast/lstm/{code}` *(Analyst/Admin)*, `GET /api/ml/anomalies/{code}`
- **Ingestion & Verification:** `GET /api/ingestion/status`, `GET /api/ingestion/records`, `GET /api/news`, `POST /api/verify` *(Authenticated)*
- **Vaccines, Variants & Advisor:** `GET /api/vaccines/country/{code}`, `GET /api/mutations/{code}`, `GET /api/advisor`, `POST /api/advisor/chat` *(Authenticated)*

---

## 15. Screenshots

All screenshots below were captured from the live running Next.js + FastAPI application (`1440x920`).

### EOC Access Gateway
![EOC Access Gateway](docs/screenshots/login-gateway.png)

### Global Pandemic Intelligence Command Center
![Command Center Overview](docs/screenshots/command-center-overview.png)

### Transparent Risk Attribution & Healthcare Monitor
![Risk Attribution and Healthcare Monitor](docs/screenshots/risk-and-capacity.png)

### Retrieval-Grounded AI Pandemic Advisor
![AI Pandemic Advisor](docs/screenshots/ai-advisor.png)

---

## 16. Testing Instructions

**Backend, ML & Security Audit Suite (`pytest`):**

```bash
# Disable background scheduler during test runs
DISABLE_BACKGROUND_SCHEDULER=true pytest -p no:cacheprovider -v
```

*(On Windows PowerShell: `$env:DISABLE_BACKGROUND_SCHEDULER="true"; pytest -p no:cacheprovider -v`)*

**Frontend TypeScript & Production Build:**

```bash
cd frontend
npm run lint
npx tsc --noEmit --incremental false
npm run build
```

**Infrastructure Schema Check:**

```bash
docker compose config --quiet
```

See [TEST_REPORT.md](TEST_REPORT.md) for the complete QA & Security Audit execution record.

---

## 17. Deployment Instructions

For detailed cloud instructions (Vercel, Render, managed PostgreSQL/Redis), see [Deployment.md](Deployment.md). Minimum production checklist:

1. Provision managed **PostgreSQL 15+** and **Redis 7+** instances.
2. Set `ENVIRONMENT=production`, `REQUIRE_POSTGRES=true`, `ALLOW_INSECURE_RESET_TOKEN_RESPONSE=false`, and a cryptographically random 32+ character `JWT_SECRET_KEY`.
3. Set `ALLOWED_ORIGINS` strictly to your deployed frontend origin(s) (never `*`).
4. Run `python -m alembic -c backend/alembic.ini upgrade head` during release.
5. Remove or rotate all default operator accounts seeded for local development.
6. Set `NEXT_PUBLIC_API_URL` in your frontend build environment (or serve behind Nginx `/api/`).

---

## 18. Known Limitations

- **Optional ML Dependencies:** `tensorflow` and `prophet` are intentionally optional and not included in `backend/requirements.txt`; unless installed separately (e.g. Python 3.11 + `pip install tensorflow prophet`), forecasting executes the deterministic `scikit-learn` / `Ridge` fallback engines while anomaly detection runs native `IsolationForest` + `DBSCAN`. Inspect `GET /api/ml/status` or `GET /api/health` (`ml_runtime`) to verify active backends at runtime.
- **Local Database Fallback:** In development environments without a running PostgreSQL server (`REQUIRE_POSTGRES=false`), the backend falls back to local `pandemic_intel.db` (SQLite), which is not suitable for concurrent multi-worker production writes.
- **Upstream Feed Availability:** Live ingestion depends on external WHO, OWID, and CDC endpoints; offline or rate-limited providers retain previously stored data and display `UNAVAILABLE`/`STALE` status in `/api/ingestion/status`.
- **Frontend Audit & Testing:** `next.config.ts` skips Next.js build-time type/lint checks (run `npm run lint` and `npx tsc --noEmit --incremental false` explicitly); `npm audit --omit=dev` passes with `0` production vulnerabilities while `npm audit` retains `3` devDependency advisories (`eslint@8.57.1` chain); and `frontend/` has no dedicated Jest/Playwright test suite.
- **Clinical Scope:** Risk scores, anomaly flags, forecasts, and AI Advisor outputs are analytical surveillance tools only and do not provide medical advice or diagnosis.
