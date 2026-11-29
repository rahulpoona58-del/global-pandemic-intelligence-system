# Global Pandemic Intelligence System — Complete Technical Audit (`PROJECT_AUDIT.md`)

**Audit Date:** 2026-11-29
**Repository State:** `main` branch (`nothing to commit, working tree clean`)
**Audit Scope:** Full-stack inspection of backend, frontend, database, ML pipelines, ETL ingestion, AI Advisor, authentication/RBAC, Docker/Nginx, dependencies, environment variables, tests, and documentation.
**Verification Policy:** Every classification below is derived directly from source code inspection and verified command execution. No unverified claims or previous AI-generated status reports were accepted at face value.

---

## Executive Summary & Completion Assessment

The repository contains a substantial FastAPI + Next.js codebase with 22 SQLAlchemy models, 5 Alembic migrations, a local SQLite fallback database (`pandemic_intel.db`), and a clean TypeScript type check. However, **the project is NOT currently production-complete** and contains multiple **critical runtime bugs, authentication/RBAC failures, disconnected ML/ETL pipelines, hardcoded/mock fallback data masking real failures, missing dependencies, and stale documentation**.

* **Overall Verified Completion Assessment:** **~55%–60% functionally complete** (high code volume, but critical vertical slices—authentication, password reset, live ETL, ML pipelines, Evidence Verification, Digital Twin UI, and production deployment—are broken, disconnected, or backed by mock/hardcoded logic).
* **Production Readiness:** **NOT READY** (blocker bugs in auth, RBAC, ETL, ML Python 3.11 compatibility, frontend API configuration, and Docker build-time env injection must be fixed first).

---

## 1. Existing Architecture

The codebase follows a four-layer monorepo layout:
* **Presentation Tier (`frontend/`):** Next.js 15.0.3 (`app/` router), React 19, Tailwind CSS, TanStack React Query v5, Recharts, Mapbox GL JS v3, Three.js (`LoginModal` globe). Primary active entry point is `frontend/app/page.tsx` -> `LoginModal.tsx` / `SituationRoom.tsx`.
* **Gateway & Proxy (`nginx/nginx.conf`, `docker-compose.yml`):** Nginx reverse proxy routing `/api/`, `/docs`, `/openapi.json` to `backend:8000` and `/` to `frontend:3000`.
* **API & Business Logic Tier (`backend/`):** FastAPI application (`backend/main.py`) mounting 8 routers (`auth`, `risk_engine`, `healthcare`, `ai_advisor`, `situation_room_router`, `mutations`, `disease_intelligence`, `integration_router`), security headers middleware, CORS middleware, and an `asyncio` background `IngestionScheduler`.
* **Analytical & ML Tier (`backend/ml/`, `backend/ai_advisor/`, `backend/risk_engine/`, `backend/services/`):**
  * Risk Calculator (`backend/risk_engine/calculator.py`, `service.py`) and Risk Fusion (`backend/services/risk_fusion.py`).
  * ML modules: LSTM (`backend/ml/lstm/`), Prophet (`backend/ml/prophet/`), Anomaly Detection (`backend/ml/anomaly_detection/`).
  * AI Advisor RAG (`backend/ai_advisor/`: `ContextExtractor`, `TFIDFRetriever`, `RAGResponseGenerator`, plus `backend/services/advisor_engine.py`).
  * Disease Intelligence & Digital Twin (`backend/services/`: `news_ingestion.py`, `claim_extractor.py`, `evidence_collector.py`, `verification_engine.py`, `pipeline_orchestrator.py`, `simulation_engine.py`).
* **Persistence & Caching Tier (`backend/database/`, `backend/services/cache.py`):** SQLAlchemy 2.0 ORM (22 tables) with Alembic migrations, PostgreSQL primary target with automatic SQLite (`pandemic_intel.db`) fallback, and Redis cache client (`RedisCache`, 300s TTL, 1s socket timeout, 30s failure cooldown fallback).

---

## 2. Feature Classification Matrix

| Feature / Subsystem | Classification | Evidence & Verification Notes |
| :--- | :--- | :--- |
| **FastAPI Core & Routing (`backend/main.py`)** | **Implemented but needs fixing** | Mounts routers and middleware, but duplicates `/api/alerts`, uses deprecated `@app.on_event`, and sets global CSP `default-src 'none'` which breaks `/docs` Swagger UI in browsers. |
| **Database Models & Alembic Migrations** | **Implemented but needs fixing** | All 22 tables exist in `pandemic_intel.db` and `alembic current` reports `a66858e0a306 (head)`. However, `0001_initial_schema.py` uses `postgresql.UUID` while later migrations use `sa.UUID()` and SQLite-specific `CURRENT_TIMESTAMP` syntax. |
| **Database Seeder (`backend/database/seed.py`)** | **Implemented but needs fixing** | Populates 8 countries, 31 days of metrics (`2026-04-30` to `2026-05-30`), 3 mutations, 4 alerts, 24 forecasts, 4 users. Uses unsalted `sha256` passwords incompatible with `verify_password`, assigns role `"administrator"` instead of `"admin"`, and wipes/re-seeds metric tables on every run. |
| **Authentication & RBAC (`backend/auth/`)** | **Implemented but needs fixing** | JWT creation/decoding passes unit tests (`test_auth.py`), and `ops-admin@who.int` / `ops-analyst@who.int` / `ops-researcher@who.int` verify in DB (they were hashed with bcrypt separately). **Critical bugs:** the legacy personal dev account fails `verify_password` (`False`); `POST /api/auth/password-reset-request` crashes with `TypeError`; `RoleChecker(["admin", "analyst"])` rejects seeded `"administrator"` users; most API endpoints lack auth guards; `LoginModal.tsx` falls back to fake admin tokens on 401/error. |
| **Redis Caching (`backend/services/cache.py`)** | **Implemented but needs fixing** | Safe 1s timeout + 30s cooldown fallback works when Redis is offline. Never invalidates cache on writes (`update_capacity_metrics`, `trigger_risk_calculation`). Live Redis connection **Cannot verify** (no Redis server running locally). |
| **Risk Engine (`backend/risk_engine/`)** | **Fully implemented and working** | `calculator.py` math passes all 4 unit tests in `test_engine.py`. `service.py` and `router.py` query real DB tables (`get_global_risk`, `get_country_risk_history`). (`POST /api/risk/calculate` is blocked for `"administrator"` due to RBAC bug above). |
| **Healthcare Capacity (`backend/healthcare/`)** | **Fully implemented and working** | `service.py` and `router.py` read/compute stress index and occupancy from DB (`248` records). (`POST /api/healthcare/update` has the same `"administrator"` RBAC bug). |
| **Mutation Intelligence (`backend/mutations/`)** | **Implemented but needs fixing** | Backend API (`/api/mutations`, `/api/mutations/{country_code}`, `/api/mutations/lineage/{lineage}`) queries real DB (`3` rows). **Broken frontend integration:** `ForecastPanel.tsx` reads `mut.pathogen`, `mut.mutation_count`, `mut.transmission_speed_multiplier`, `mut.clinical_significance`, none of which exist in backend `MutationResponse`. |
| **Vaccination Intelligence** | **Partially implemented** | Backend `/api/vaccines/country/{code}` works against DB (`7,310` rows). Frontend `SituationRoom.tsx` reads `latestVaxPct`, **but `VaccineIntelligence.tsx` modal renders completely hardcoded `COMPARISON_DATA` (with `ZAF` not even in DB!) and client-side decay/efficacy formulas**. |
| **WHO & OWID Data Ingestion (`backend/data_ingestion/`)** | **Implemented but needs fixing** | `OWIDIngestor` fetched `7,062` rows in prior run logs, **but** `WHOIngestor` logged `0` rows and its offline fallback `generate_synthetic_who_updates()` crashes with `AttributeError` (`order_type = ...`). Also lacks `import uuid` in `else:` branch, crashes on empty CSV numeric strings, and fabricates synthetic metrics when offline. |
| **LSTM Forecasting (`backend/ml/lstm/`)** | **Partially implemented** | `tensorflow` is missing (`MISSING` in `pip list` and `requirements.txt`), so `NumPyLSTMEmulator` runs instead of a trained LSTM. `model.py` and `predictor.py` lack `from typing import Any` (crashes Python 3.11 at import; deferred only in Python 3.14). `LSTMTrainer` requires `>= 45` days of data while seeder provides `31`. Not wired into `IngestionScheduler` or API triggers. |
| **Prophet Forecasting (`backend/ml/prophet/`)** | **Partially implemented** | `prophet` is missing (`MISSING` in `pip list` and `requirements.txt`), so `_additive_decompose_predict` quadratic polynomial + weekday mean emulator runs instead. Not wired into `IngestionScheduler` or API triggers. |
| **Isolation Forest Anomaly Detection (`backend/ml/anomaly_detection/`)** | **Implemented but needs fixing** | `scikit-learn` (`1.8.0`) IS installed and `AnomalyDetector` imports cleanly (`IsolationForest` + `DBSCAN` + `StandardScaler`). However, `AnomalyDetectionService` is **never called** by `IngestionScheduler` or any API route (dead pipeline unless invoked manually via `__main__`). |
| **AI Pandemic Advisor (`backend/ai_advisor/`, `backend/services/advisor_engine.py`)** | **Implemented but needs fixing** | `TFIDFRetriever` and `ContextExtractor` work and pass `test_rag.py` unit tests. However: `openai` is missing from `requirements.txt`; `RAGResponseGenerator` still contains hardcoded fallbacks (`Brazil` 84.3 / 98.4%, `Australia` 14.4, `South Africa` ZAF); `AdvisorEngine` (`/api/advisor/sector/{code}`) has no auth guard; `ChatTerminal.tsx` hardcodes `localhost:8000` and hides API failures with `generateSimulatedRAGResponse`. |
| **Disease Intelligence & Evidence Verification (`backend/services/`, `disease_intelligence/`)** | **Partially implemented** | `NewsIngestionService` (`news_ingestion.py`) has real HTTP adapters for `WHOProvider` (OData GHO Cholera + empty DON feed) and `CDCProvider` (historic COVID JSON) with SHA-256 deduplication. However: `EvidenceCollectorService` (`evidence_collector.py`) used by `VerificationEngine` is **100% hardcoded/simulated** (no real WHO/CDC/PubMed/Reuters queries); `ClaimExtractor` only parses 5 hardcoded diseases and 3 hardcoded locations; `WHOProvider` stamps historical GHO data with `datetime.now(timezone.utc)`; `GovernmentProvider`, `ResearchProvider`, `NewsProviderAdapter` are stubs returning `NOT_CONFIGURED`; `IngestionScheduler` never runs `NewsIngestionService`. |
| **Real-Time Intelligence, Evidence Graph, Digital Twin, Investigations, Timeline (`backend/integration_router.py`)** | **Partially implemented** | Backend endpoints exist and `SimulationEngineService` (SIR, not SEIR) + `RiskFusionService` + `PipelineOrchestratorService` exist. **Critical gaps:** `PipelineOrchestratorService` reads `claims_data.get("country_code")` which doesn't exist (always defaults to `"USA"`), and queries unordered `first()` for healthcare/vax; `get_investigation_details` leaves `verifications = []` and hardcodes `vaccination_coverage=75.0`; `intelligence_sources`, `source_reliability`, `ingestion_history`, `evidence_links` have `0` rows in DB; **zero frontend UI integration** exists for any of these 9 endpoints. |
| **Global Outbreak Visualization (`WorldMap.tsx`, `SituationRoom.tsx`)** | **Implemented but needs fixing** | `SituationRoom.tsx` consumes real backend endpoints, **but** `WorldMap.tsx` hardcodes `COUNTRY_COORDINATES` (not from `/api/countries`) and `TRANSMISSION_VECTORS`; `NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN` is unset so Mapbox falls back to a bare canvas grid with no continent map; `ThreatBanner.tsx` shows hardcoded `194 Countries`, `8 Active`, `94.6% Avg`, `99.9%` health. |
| **Frontend General / Dead Code / Env Config** | **Implemented but needs fixing** | Clean WHO EOC light theme in active components, **but** `next.config.ts` sets `ignoreBuildErrors: true` and `ignoreDuringBuilds: true`; ESLint is unconfigured; 9 legacy dark-cyberpunk / mock-data components (`CommandHeader`, `AlertCenter`, `ForecastEngine`, `MapSituationRoom`, `AnimatedOutbreakMap`, `PandemicAdvisor`, `TimelineReplay`, `EnterpriseIntelligence`, `IntelligenceModules`) remain unmounted in `frontend/components/`; `LoginModal.tsx` and `ChatTerminal.tsx` hardcode `http://localhost:8000`. |
| **Docker, Nginx & CI/CD** | **Implemented but needs fixing** | `docker-compose.yml`, `Dockerfiles`, `nginx.conf`, and `.github/workflows/production-readiness.yml` exist. **Cannot verify** Docker runtime locally (`docker` CLI not installed). Static audit shows critical issues: `frontend/Dockerfile` bakes `NEXT_PUBLIC_API_URL` at build time (breaking `docker-compose.yml` runtime env); `docker-compose.yml` runs `seed.py` (deleting data!) without `alembic upgrade head`; `production-readiness.yml` uses Python 3.11 (where `lstm/model.py` lacks `Any`) and ignores missing `httpx`/ESLint. |
| **Existing Backend Tests (`pytest`)** | **Cannot verify (full suite in sandbox) / Partial pass** | Unit tests without `TestClient` (`test_rag.py`, `test_auth.py`, `test_engine.py`: 13/13) **PASSED** in 2.27s. Tests using `starlette.testclient.TestClient` (`test_disease_intel.py`, `test_mutations.py`, `test_situation_room.py`, `test_phase8_integration.py`) hang inside Windows sandbox due to blocked `_fallback_socketpair` loopback pipe creation; `test_phase13_live_data.py` requires outbound internet (blocked in sandbox). |

---

## 3. Existing Working Features (Verified)

1. **Database Engine & SQLite Fallback (`backend/database/session.py`):** Automatically probes PostgreSQL (`2s` timeout) and cleanly falls back to local `pandemic_intel.db` with PostgreSQL `UUID` -> `CHAR(36)` compilation rule. All 22 tables exist (`alembic current` -> `a66858e0a306 (head)`).
2. **Risk Scoring Formulas (`backend/risk_engine/calculator.py`):** Sigmoid caseload per 100k, death growth velocity, exponential ICU occupancy curve, composite score (`5.0`–`100.0`), travel risk, and transmission index all execute cleanly and pass `test_engine.py` (4/4).
3. **JWT Signing & Bcrypt Verification (`backend/auth/security.py`):** Token creation (`access` and `refresh`), expiry validation, and bcrypt hashing pass `test_auth.py` (4/4). Three seeded accounts (`ops-admin@who.int`, `ops-analyst@who.int`, `ops-researcher@who.int`) in `pandemic_intel.db` pass `verify_password`.
4. **TF-IDF Semantic Retrieval & Context Extraction (`backend/ai_advisor/retriever.py`, `extractor.py`):** Pure-Python cosine similarity retriever and SQLAlchemy context extraction pass `test_rag.py` (5/5).
5. **Isolation Forest + DBSCAN Module (`backend/ml/anomaly_detection/detector.py`):** `scikit-learn 1.8.0` loads and initializes cleanly.
6. **Additive Decomposition Fallback (`backend/ml/prophet/forecaster.py`):** Clean NumPy quadratic trend + weekday seasonality decomposition runs when `prophet` is absent.
7. **Redis Graceful Failover (`backend/services/cache.py`):** 1s timeout + 30s cooldown prevents cascading request hangs when Redis is unreachable.
8. **TypeScript Type Checking (`frontend/`):** `.\node_modules\.bin\tsc.cmd --noEmit --incremental false` exits with code `0` (0 type errors).
9. **WHO EOC UI Design System & Core Views (`frontend/components/UI/DesignSystem.tsx`, `SituationRoom.tsx`, `ThreatBanner.tsx`, `HealthcareCapacity.tsx`, `TimelineControl.tsx`):** Clean light-mode WHO styling, React Query polling (`30s`), error/loading/not-found routes, and interactive timeline scrubbing.

---

## 4. Incomplete Features

1. **Real-Time Disease Evidence Verification (`backend/services/evidence_collector.py`):** Only `news_ingestion.py` has live WHO/CDC HTTP adapters (`WHOProvider`, `CDCProvider`). `EvidenceCollectorService`—which actually drives `POST /api/verify` and `PipelineOrchestratorService`—still uses hardcoded `if "nipah" in disease` / `if "avian" in disease` stubs and never queries live WHO/CDC/PubMed/Gov/News sources or persisted `NewsReport` records.
2. **Genomic Mutation Frontend-Backend Integration (`ForecastPanel.tsx` vs `backend/mutations/router.py`):** Frontend expects fields (`pathogen`, `mutation_count`, `transmission_speed_multiplier`, `clinical_significance`) that the backend does not return (`variant_name`, `transmission_increase_pct`, `immune_evasion_score`, `severity_multiplier`).
3. **Vaccination Intelligence Modal (`frontend/components/VaccineIntelligence.tsx`):** Uses static `COMPARISON_DATA` (with `ZAF` instead of `CHN`) and hardcoded decay/efficacy math instead of `/api/vaccines/country/{code}` and backend mutation/risk telemetry.
4. **LSTM & Prophet Real Model Training (`backend/ml/lstm/`, `backend/ml/prophet/`):** Neither `tensorflow` nor `prophet` is in `backend/requirements.txt` or installed. `LSTMTrainer` requires 45 days of history while `seed.py` seeds 31 days. Neither ML service nor `AnomalyDetectionService` is scheduled in `IngestionScheduler` or exposed via API triggers.
5. **Phase 8 Intelligence Integration UI (`backend/integration_router.py`):** None of the 9 integration endpoints (`/api/intelligence/events`, `/api/intelligence/sources`, `/api/evidence/{disease}`, `/api/simulation/run`, `/api/simulation/{id}`, `/api/intelligence/simulate/{event_id}`, `/api/investigations`, `/api/investigations/{id}`, `/api/intelligence/timeline/{disease}`) are connected to any frontend component.
6. **ThreatBanner Live Telemetry (`frontend/components/ThreatBanner.tsx`):** `countriesCount=194`, `verifiedOutbreaksCount=8`, `aiConfidencePct=94.6`, and `System Health 99.9%` are hardcoded defaults because `SituationRoom.tsx` never passes real values.
7. **SSO Login (`frontend/components/Auth/LoginModal.tsx`):** Google, Microsoft, and WHO SSO buttons trigger a fake `setTimeout` returning `"mock-sso-access-token-2026"` with `"admin"` role.
8. **ESLint & Production Build Gates (`frontend/`):** `npm run lint` is unconfigured (interactive setup prompt), and `frontend/next.config.ts` disables TypeScript and ESLint checks during `next build`.
9. **Empty Phase 8 Ingestion Audit Tables:** `intelligence_sources`, `source_reliability`, `ingestion_history`, and `evidence_links` all contain `0` rows in `pandemic_intel.db`.

---

## 5. Critical Bugs & Security Vulnerabilities

### Critical Runtime & Logic Bugs
1. **Seeded Admin Login Fails (`backend/database/seed.py:20-22, 39` vs `backend/auth/security.py:36-54`):**
   * `seed.py` hashes passwords using unsalted `hashlib.sha256(...).hexdigest()`. `security.verify_password()` expects bcrypt `$2b$...` or `"sha256:" + sha256(password + SECRET_KEY[:16])`.
   * **Verified Result:** `verify_password` for the legacy seeded dev email returns **`False`**.
2. **RBAC Role Name Mismatch Breaks Admin Access (`backend/database/seed.py:39-40` vs `backend/auth/deps.py:74`):**
   * `seed.py` creates admin users with `role="administrator"`, whereas `RoleChecker(["admin", "analyst"])` in `risk_engine/router.py:116` and `healthcare/router.py:127` checks `user_role == "admin" or user_role in self.allowed_roles`. Seeded administrators receive **HTTP 403 Forbidden**.
3. **Password Reset Request Always Crashes (`backend/auth/router.py:131`):**
   * `"exp": datetime.now(timezone.utc) + (10 * 60)` adds an `int` (`600`) to a `datetime` object.
   * **Verified Result:** Raises **`TypeError: unsupported operand type(s) for +: 'datetime.datetime' and 'int'`**.
4. **Password Reset & Token Refresh UUID Type Mismatch (`backend/auth/router.py:101, 158`):**
   * Queries `User.id == user_id` with a `str` from JWT `sub` against a `PG_UUID(as_uuid=True)` column without `uuid.UUID(user_id)` conversion.
5. **WHO Ingestor Crashes in Fallback Mode (`backend/data_ingestion/who_ingestor.py:77, 182`):**
   * Line 77: `.order_type = PandemicMetric.date.desc()` raises **`AttributeError: Neither 'UnaryExpression' object nor 'Comparator' object has an attribute 'first'`**.
   * Line 182: Calls `uuid.uuid4()` before `import uuid as py_uuid` on line 195 -> **`NameError: name 'uuid' is not defined`**.
   * Lines 123–126: `int(row.get("New_cases", 0))` crashes on empty strings `""` in WHO CSVs.
6. **Missing `Any` Import in LSTM Modules (`backend/ml/lstm/model.py:21`, `predictor.py:25`):**
   * `-> Any` is used in annotations without `from typing import Any`. Python 3.14 defers annotation evaluation (PEP 649), hiding the bug locally, while **Python 3.11 (used in `Dockerfile` and GitHub Actions) crashes with `NameError: name 'Any' is not defined`**.
7. **Pipeline Orchestrator Always Maps Claims to `"USA"` (`backend/services/pipeline_orchestrator.py:32, 55-56`):**
   * Reads `claims_data.get("country_code")` when `ClaimExtractor.extract_claim` only returns `"country"` (e.g., `"India"`). Also queries `HealthcareCapacity` and `VaccinationMetric` with `.first()` and no `.order_by(date.desc())`.
8. **Duplicate `/api/alerts` Endpoint (`backend/main.py:119` & `backend/situation_room_router.py:213`):**
   * Both define `GET /api/alerts`.
9. **Frontend-Backend Mismatches & Hardcoded `localhost:8000`:**
   * `LoginModal.tsx` (`160, 190, 222`), `ChatTerminal.tsx` (`73`), `PandemicAdvisor.tsx` (`70`), and `OutbreakFeed.tsx` (`59, 84`) hardcode `http://localhost:8000`, breaking any non-local deployment.
   * `ForecastPanel.tsx` (`285-305`) uses wrong property names for `/api/mutations/{countryCode}` and hardcodes `R0 Factor` (`0.85` / `1.18`) on line `212`.
10. **Fake Data Masking Real API / Auth Failures (`LoginModal.tsx:175, 584-605`, `ChatTerminal.tsx:101-116`):**
    * `LoginModal.tsx` runs `simulateMockLogin()` on **any** error (including HTTP 401 invalid credentials!), granting `"admin"` UI access for any 8+ char password with `@`.
    * `ChatTerminal.tsx` hides API failures with hardcoded `generateSimulatedRAGResponse()`.

### Security Vulnerabilities
1. **Hardcoded Fallback JWT Secret (`backend/auth/security.py:14`):** `SECRET_KEY = os.getenv("JWT_SECRET_KEY", "who-eoc-emergency-tactical-secret-key-2026")`.
2. **Unauthenticated Sensitive Endpoints:** `/api/verify`, `/api/news`, `/api/advisor/sector/{code}`, `/api/intelligence/*`, `/api/simulation/*`, `/api/investigations*`, `/api/risk/global`, `/api/healthcare/global`, `/api/mutations*`, `/api/outbreaks/live`, `/api/situation-room` have **no `get_current_user` or `RoleChecker` dependency**.
3. **Password Reset Token Leaked in Response (`backend/auth/router.py:140`):** Returns `"reset_token": reset_token` directly in the HTTP JSON body (allowing anyone knowing an email to reset that user's password if the `TypeError` bug is fixed).
4. **Hardcoded Credentials in Source & Docs:** `backend/database/seed.py`, `frontend/components/Auth/LoginModal.tsx`, `UserGuide.md`, and `backend/auth/test_auth.py` contain plaintext credentials including a legacy personal dev email.
5. **Global CSP Blocking Swagger Docs (`backend/main.py:56`):** `Content-Security-Policy: default-src 'none'; frame-ancestors 'none';` prevents `/docs` and `/openapi.json` UI assets from executing in browsers.
6. **Missing Rate Limiting:** No rate limiter exists in `backend/`, despite `Changelog.md` claiming rate limiting is active.

---

## 6. Dependency & Environment Problems

### Backend (`backend/requirements.txt`)
* **Missing Runtime Dependencies Used in Code:**
  * `email-validator` (installed locally as `2.3.0`, required by `EmailStr` in `backend/auth/router.py`, **missing from `requirements.txt`** -> clean Docker/CI install may fail on Pydantic `EmailStr`!).
  * `httpx` (installed locally as `0.28.1`, required by `starlette.testclient.TestClient`, missing from `requirements.txt`).
  * `pytest` (missing from `requirements.txt`, installed separately in CI).
  * `openai` (imported in `backend/ai_advisor/generator.py:30` if `OPENAI_API_KEY` is set; **not installed** and missing from `requirements.txt`).
  * `tensorflow` and `prophet` (both **missing** from `requirements.txt` and environment; forcing permanent fallback to NumPy/polynomial emulators).
* **Environment Variables (All `False` / Unset in Current Environment):**
  * `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET_KEY`, `ALLOWED_ORIGINS`, `OPENAI_API_KEY`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN` are all unset locally (no `.env` or `.env.example` exists).

### Frontend (`frontend/package.json`) & Docker
* **Peer Dependency Conflict:** Uses `"react": "^19.0.0"` and `"react-dom": "^19.0.0"` alongside `"@types/react": "^18"` and `"@types/react-dom": "^18"`, requiring `--legacy-peer-deps`.
* **Next.js Build-Time vs Runtime Env Bug (`frontend/Dockerfile` & `docker-compose.yml`):** `NEXT_PUBLIC_API_URL` is evaluated during `RUN npm run build` inside `frontend/Dockerfile`, not at container startup in `docker-compose.yml`.
* **Docker Migration & Seeder Hazard (`docker-compose.yml:53`):** Executes `python backend/database/seed.py` (which deletes all telemetry/alert/mutation/forecast rows!) on every container restart without running `alembic upgrade head`.
* **Stale Documentation:** `API.md`, `Database.md`, and `Architecture.md` document mismatched endpoint/field names (e.g., `API.md` lists `report_id`, `message`, `US`/`IN` ISO-2 codes, `detected_cases`, whereas actual backend uses `news_report_id`, `query`, `USA`/`IND` ISO-3 codes, `transmission_increase_pct`).

---

## 7. Exact Files That Need Modification

### Priority 1 — Critical Security, Auth & Core Runtime Fixes
* `backend/database/seed.py` — Use `get_password_hash()` from `backend.auth.security`, standardize role `"admin"`, remove personal credentials, make seeding idempotent (don't wipe existing data on startup).
* `backend/auth/deps.py` — Support `"administrator"` or standardize roles consistently across `seed.py` and `RoleChecker`.
* `backend/auth/security.py` — Require `JWT_SECRET_KEY` in production (fail closed when `ENV=production` or warn explicitly in dev).
* `backend/auth/router.py` — Fix `timedelta(minutes=10)` in `request_password_reset`, parse `uuid.UUID(user_id)` in DB lookups, stop returning `reset_token` in public API response.
* `backend/main.py` — Remove duplicate `/api/alerts`, migrate `@app.on_event` to FastAPI `lifespan`, relax CSP only on `/docs` & `/openapi.json` (or separate API CSP), attach auth dependencies to write/sensitive routers, add rate limiting.

### Priority 2 — Ingestion, ML, and Verification Integrity
* `backend/data_ingestion/who_ingestor.py` — Fix `.order_by(PandemicMetric.date.desc())`, add top-level `import uuid`, handle empty/float CSV strings safely, remove synthetic data fabrication when offline (log failure/status instead).
* `backend/data_ingestion/owid_ingestor.py` — Handle float string parsing (`int(float(...))`), remove synthetic data fabrication when offline.
* `backend/data_ingestion/scheduler.py` — Wire in `RiskAssessmentService`, `AnomalyDetectionService`, `ProphetForecastingService`, `LSTMPredictionService`, and `NewsIngestionService` (`WHOProvider`, `CDCProvider`), and record runs in `ingestion_history`.
* `backend/ml/lstm/model.py` & `backend/ml/lstm/predictor.py` — Add missing `from typing import Any`, resolve `LSTMTrainer` 45-day threshold vs 31-day dataset.
* `backend/services/evidence_collector.py` & `backend/services/claim_extractor.py` — Replace hardcoded `if "nipah" in disease` mocks with real database/provider lookups; expand disease/country normalization.
* `backend/services/news_ingestion.py` — Parse actual GHO record dates (`Date` / `TimeDim`) instead of stamping `datetime.now(timezone.utc)` as `publication_date`.
* `backend/services/pipeline_orchestrator.py` — Map `country` -> `country_code` properly, add `.order_by(date.desc())` on capacity/vax queries.
* `backend/integration_router.py` — Populate `verifications` in `get_investigation_details`, query real vaccination/mutation data instead of hardcoded `75.0` / `"HIGH"`.
* `backend/ai_advisor/generator.py` — Remove hardcoded fallback country stats (`Brazil 84.3`, `Australia 14.4`, `South Africa ZAF`) so responses strictly reflect DB state or report missing data.

### Priority 3 — Frontend Integration, Cleanup & Build Hardening
* `frontend/lib/api.ts` (new shared helper) or update `LoginModal.tsx`, `ChatTerminal.tsx`, `OutbreakFeed.tsx`, `SituationRoom.tsx`, `ForecastPanel.tsx` — Centralize `NEXT_PUBLIC_API_URL` (removing all `localhost:8000` and non-existent `antigravity.app` URLs).
* `frontend/components/Auth/LoginModal.tsx` — Remove `simulateMockLogin` bypass on 401/error and fake `handleSSOLogin` admin bypass; display real errors.
* `frontend/components/Advisor/ChatTerminal.tsx` — Remove `generateSimulatedRAGResponse` fake fallback; display explicit API error state.
* `frontend/components/ForecastPanel.tsx` — Align Genetics tab fields with backend `MutationResponse` (`variant_name`, `transmission_increase_pct`, `immune_evasion_score`, `severity_multiplier`) and bind `R0 Factor` to real `pandemicHistory` `transmission_rate`.
* `frontend/components/VaccineIntelligence.tsx` — Consume `/api/vaccines/country/{code}` and `/api/countries` instead of hardcoded `COMPARISON_DATA`.
* `frontend/components/ThreatBanner.tsx` & `SituationRoom.tsx` — Pass real country count, outbreak count, and API health telemetry instead of static defaults.
* `frontend/components/WorldMap.tsx` — Use coordinates from `/api/countries` rather than hardcoded `COUNTRY_COORDINATES` and static `TRANSMISSION_VECTORS`.
* `frontend/components/` (cleanup) — Remove or archive dead legacy/mock components (`CommandHeader.tsx`, `AlertCenter.tsx`, `ForecastEngine.tsx`, `MapSituationRoom.tsx`, `AnimatedOutbreakMap.tsx`, `PandemicAdvisor.tsx`, `TimelineReplay.tsx`, `EnterpriseIntelligence.tsx`, `IntelligenceModules.tsx`).
* `frontend/next.config.ts` & ESLint config — Enable `tsc` and ESLint checks during builds (`ignoreBuildErrors: false`, `ignoreDuringBuilds: false`), configure ESLint non-interactively.

### Priority 4 — Dependencies, Docker, CI/CD & Documentation
* `backend/requirements.txt` — Add `email-validator`, `httpx`, and explicitly decide on `openai` / `tensorflow` / `prophet` (or document emulator-only architecture honestly).
* `docker-compose.yml` & `frontend/Dockerfile` — Pass `NEXT_PUBLIC_API_URL` as Docker build `ARG`, run `alembic upgrade head` instead of destructive re-seeding on every boot, add `JWT_SECRET_KEY` / `ALLOWED_ORIGINS` env configuration.
* `.github/workflows/production-readiness.yml` — Run `tsc --noEmit` strictly, add ESLint step, verify migrations (`alembic upgrade head`), and add Docker compose build check.
* `API.md`, `Database.md`, `Architecture.md`, `README.md`, `Changelog.md` — Update schemas, field names, and capabilities to match actual implemented code.

---

## 8. Recommended Implementation Order

1. **Fix Auth, RBAC, Seed & Security Blockers:** Repair `seed.py`, `auth/deps.py`, `auth/router.py`, `auth/security.py`, remove `LoginModal.tsx` mock auth bypasses, and protect unauthenticated backend routes.
2. **Fix Backend Runtime Crashes & Pipeline Wiring:** Fix `who_ingestor.py`, `ml/lstm/*` (`Any` import), `pipeline_orchestrator.py`, `integration_router.py`, `main.py` (lifespan, duplicate `/api/alerts`, CSP), and add missing entries in `backend/requirements.txt`.
3. **Eliminate Fake/Mock Fallbacks in Analytical & Verification Layers:** Fix `evidence_collector.py`, `news_ingestion.py` (real dates, no fake offline data in `who_ingestor`/`owid_ingestor`), `ai_advisor/generator.py`, and wire `IngestionScheduler` to run risk/ML/anomaly/news pipelines.
4. **Fix Frontend API Contracts & Remove Dead Code:** Centralize `NEXT_PUBLIC_API_URL`, fix `ForecastPanel.tsx` mutation mapping, wire `VaccineIntelligence.tsx` + `ThreatBanner.tsx` + `WorldMap.tsx` to backend data, remove `ChatTerminal.tsx` mock fallback, add UI for Digital Twin / Evidence Graph / Investigations / Timeline (or scope cleanly), and remove unmounted legacy/mock components.
5. **Harden Build, Docker, CI/CD & Docs:** Enable strict TS + ESLint in `next.config.ts`, fix `frontend/Dockerfile` build args and `docker-compose.yml` Alembic startup, update `API.md` / `Database.md` / `Architecture.md` to match reality, and run full end-to-end verification outside sandboxed socket restrictions (including Docker build + live DB/Redis tests).
