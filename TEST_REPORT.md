# Global Pandemic Intelligence System — QA & Security Audit Report

**Audit Date:** 2026-11-29
**Scope:** Backend APIs, Database & Migrations, Authentication & RBAC, Machine Learning Pipeline, Next.js Frontend, Docker & Environment Infrastructure, Dependency & Application Security.

---

## 1. Tests Executed

| Domain | Command / Check | Scope Covered | Execution Outcome |
|---|---|---|---|
| **Backend + ML + Security (`pytest`)** | `pytest -p no:cacheprovider -v` (with `DISABLE_BACKGROUND_SCHEDULER=true`, run outside sandbox due to AnyIO/Windows sandbox socket restriction) | 75 automated tests across AI Advisor, Auth/JWT, Ingestion Pipeline, ML Forecasting/Anomaly Detection, Risk Engine, Backend Hardening, Disease Verification, Mutations, Phase 8/13 Integration, Situation Room, and new Security/QA Audit suite | **Passed** (`75 passed, 8 warnings in 44.80s`, exit code `0`) |
| **Frontend TypeScript Check** | `cd frontend; npx tsc --noEmit --incremental false` | Full TypeScript typechecking across App Router pages, `lib/api.ts`, and all dashboard components | **Passed** (`tsc_exit=0`, exit code `0`) |
| **Frontend Production Build** | `cd frontend; npm run build` | Next.js `15.0.3` production bundle compilation & static prerendering (`/` and `/_not-found`) | **Passed** (exit code `0`) |
| **Live Full-Stack Server Probe** | Uvicorn (`127.0.0.1:8001`) + Next.js (`127.0.0.1:3001`) smoke check | Live HTTP probing of `/api/health`, `/api/countries`, `/api/risk/explain/USA`, and Next.js `/` HTML serving | **Passed** (`health=200 countries=200 risk_explain=200 frontend_root=200 html_has_who=True`) |
| **Database Schema / Alembic** | `python -m alembic -c backend/alembic.ini heads` & `current` | Migration chain integrity check against persisted database (`pandemic_intel.db`) | **Passed** (`ec56b5f477dc (head)` current & head aligned, exit code `0`) |
| **Docker Compose Validation** | `docker-compose config -q` | YAML syntax, service schema, healthcheck, build args, and env interpolation check | **Passed** (`compose_exit=0`, zero schema warnings) |
| **Python Dependency Check** | `python -m pip check` | Installed Python dependency compatibility check | **Passed** (`No broken requirements found.`, exit code `0`) |
| **Frontend Dependency Audit** | `cd frontend; npm audit --omit=dev --json` | Production npm dependency CVE/advisory scan | **Reported Findings** (exit code `1`: 5 vulnerabilities — `1 critical`, `4 high`) |
| **Frontend ESLint** | `cd frontend; npm run lint` | Next.js ESLint runner | **Failed / Unconfigured** (exit code `1`: prompts interactively for ESLint setup because no `.eslintrc*` config exists) |
| **Docker Daemon & Image Build** | `docker info --format "{{.ServerVersion}}"` | Live container build / `docker compose up` runtime check | **Blocked / Not Running** (`docker_exit=1`: `//./pipe/dockerDesktopLinuxEngine` unavailable; Docker Desktop daemon not running) |

---

## 2. Tests Passed (`75 / 75` Pytest Cases + Build & Live Probes)

All 75 Python backend, ML, ingestion, and security tests passed after the final code changes:

- `backend/ai_advisor/test_advisor_evidence.py`: **4 passed** (`test_advisor_status_and_context_extractor_freshness`, `test_all_eight_advisor_capabilities_grounded_with_citations`, `test_llm_provider_interface_and_safe_fallback`, `test_unavailable_information_handled_honestly`)
- `backend/ai_advisor/test_rag.py`: **5 passed** (`test_brazil_report_generation`, `test_improving_countries_generation`, `test_next_hotspot_prediction`, `test_relevance_score_cos_sim`, `test_tokenization`)
- `backend/auth/test_auth.py`: **4 passed** (`test_access_token_creation`, `test_password_hashing`, `test_refresh_token_creation`, `test_token_expiration`)
- `backend/data_ingestion/test_ingestion_pipeline.py`: **7 passed** (`test_freshness_monitoring_preserves_last_success_on_unavailability`, `test_http_client_rejects_html_and_handles_rate_limits`, `test_ingestion_api_endpoints_and_rbac`, `test_normalization_cleaning_and_missing_values`, `test_owid_ingestor_missing_values_and_no_fabrication`, `test_who_csv_ingestor_validation_dedup_and_provenance`, `test_who_gho_and_cdc_nndss_multi_disease_storage`)
- `backend/ml/test_ml_pipeline.py`: **6 passed** (`test_evaluation_metrics_and_mape_zero_guards`, `test_isolation_forest_explanations_and_non_outbreak_classification`, `test_lstm_leakage_prevention_training_eval_and_reproducibility`, `test_preprocessing_missing_dates_and_validation`, `test_prophet_missing_dates_intervals_evaluation_and_persistence`, `test_risk_transparency_model_comparison_and_ml_endpoints`)
- `backend/risk_engine/test_engine.py`: **4 passed** (`test_cases_score_bounds_and_math`, `test_death_growth_score`, `test_icu_score_exponential_growth`, `test_composite_country_risk`)
- `backend/test_backend_hardening.py`: **8 passed** (`test_advisor_routes_and_auth_guards`, `test_alerts_pagination_and_filtering`, `test_auth_login_rbac_and_password_reset`, `test_forecast_routes_and_pagination`, `test_health_endpoints_and_security_headers`, `test_healthcare_routes_and_validation`, `test_risk_routes_pagination_and_validation`, `test_swagger_docs_accessible_and_csp_allows_assets`)
- `backend/test_disease_intel.py`: **4 passed** (`test_claim_extraction`, `test_disease_intel_api_workflow`, `test_verification_engine_confirmed`, `test_verification_engine_unverified`)
- `backend/test_mutations.py`: **4 passed** (`test_get_all_mutations`, `test_get_mutations_by_country`, `test_get_mutations_by_country_404`, `test_get_mutations_by_lineage`)
- `backend/test_phase13_live_data.py`: **5 passed** (`test_cdc_provider_fetch_and_normalization`, `test_duplicate_detection`, `test_provider_failure_handling`, `test_timeout_handling`, `test_who_provider_fetch_and_normalization`)
- `backend/test_phase8_integration.py`: **8 passed** (`test_apis_events_and_sources`, `test_apis_evidence_graph`, `test_apis_investigations`, `test_apis_simulation_run`, `test_apis_timeline`, `test_pipeline_orchestration_flow`, `test_risk_fusion_service`, `test_simulation_engine_service`)
- `backend/test_security_qa_audit.py` *(newly added)*: **6 passed** (`test_sql_injection_payloads_safely_parameterized`, `test_authentication_token_weaknesses_and_secret_enforcement`, `test_authorization_guards_on_mutating_and_privileged_routes`, `test_input_validation_and_error_handling`, `test_cors_and_security_headers`, `test_infrastructure_files_present_and_hardened`)
- `backend/test_situation_room.py`: **10 passed** (`test_get_14day_forecasts`, `test_get_30day_forecasts`, `test_get_7day_forecasts`, `test_get_alerts`, `test_get_countries`, `test_get_countries_api_path`, `test_get_country_404`, `test_get_country_by_code`, `test_get_live_outbreaks`, `test_get_risk_scores`)

Frontend & infrastructure verified checks passed:
- `npx tsc --noEmit --incremental false` -> **exit code 0**
- `npm run build` (`next build`) -> **exit code 0** (`/` static bundle `316 kB`, first load `422 kB`)
- `docker-compose config -q` -> **exit code 0**
- `python -m alembic -c backend/alembic.ini current` -> `ec56b5f477dc (head)`
- `python -m pip check` -> `No broken requirements found.`
- Live Uvicorn + Next.js smoke probe -> HTTP `200` on `/api/health`, `/api/countries`, `/api/risk/explain/USA`, and `/`

---

## 3. Tests Failed / Checks Not Green

1. **Frontend npm Security Audit (`npm audit --omit=dev --json`):** Failed with exit code `1` reporting **5 production dependency vulnerabilities** (`1 critical`, `4 high`).
2. **Frontend ESLint (`npm run lint`):** Failed with exit code `1` because no ESLint config file exists in `frontend/`, causing `next lint` to halt on an interactive prompt.
3. **Live Docker Container Build (`docker info` / `docker build` / `docker compose up`):** Not runnable on host because Docker Desktop Linux Engine (`//./pipe/dockerDesktopLinuxEngine`) is stopped (`docker_exit=1`).
4. **PostgreSQL & Redis Live Connectivity:** Local PostgreSQL (`localhost:5432`) and Redis (`localhost:6379`) services are not running on the workstation; runtime and tests exercised the SQLite fallback database (`pandemic_intel.db`) and DB fallback cache path.

---

## 4. Bugs Fixed During Audit

1. **Unauthenticated Mutating Endpoints (`backend/disease_intelligence/router.py`, `backend/integration_router.py`):**
   - **Bug:** `POST /api/verify`, `POST /api/simulation/run`, `POST /api/intelligence/simulate/{event_id}`, and `POST /api/investigations` permitted anonymous callers to mutate `VerificationResult`, `VerificationHistory`, `SimulationRun`, and `Investigation` records. Moreover, `/api/verify` hardcoded `triggered_by="system"`.
   - **Fix:** Added `current_user: User = Depends(get_current_user)` authentication enforcement to all 4 mutating `POST` routes and recorded `triggered_by=current_user.email` in verification audit logs. Updated integration tests in `backend/test_disease_intel.py` and `backend/test_phase8_integration.py` to test both `401` rejection for unauthenticated calls and authenticated execution.
2. **Healthcare Occupancy Chart 100x Scale Bug (`frontend/components/HealthcareCapacity.tsx`):**
   - **Bug:** `backend/healthcare/router.py` emits `occupancy_rate` on a `0..100` percentage scale, whereas `HealthcareCapacity.tsx` multiplied `row.occupancy_rate * 100` when building `trendData`, plotting inflated percentages (up to `10000%`).
   - **Fix:** Updated chart mapping to use `Number(row.occupancy_rate.toFixed(1))` directly (keeping `100` multiplication only on raw `occupied_icu_beds / total_icu_beds` fallback).
3. **Production Secret & Timing-Attack Hardening (`backend/auth/security.py`, `backend/main.py`):**
   - **Bug:** Fallback SHA-256 verification used `==` instead of constant-time comparison, and production startup did not reject the fallback default `JWT_SECRET_KEY`.
   - **Fix:** Switched digest comparison to `hmac.compare_digest` and added `validate_security_configuration()`, invoked in FastAPI `lifespan`, which raises `RuntimeError` if `ENVIRONMENT=production` uses the default or a `<32`-char `JWT_SECRET_KEY`.
4. **CORS Wildcard Credential Guard (`backend/main.py`):**
   - **Bug:** `ALLOWED_ORIGINS` accepted `"*"` alongside `allow_credentials=True` and allowed `allow_methods=["*"]` and `allow_headers=["*"]`.
   - **Fix:** Filtered out `"*"` from `CORS_ORIGINS` and restricted allowed methods/headers explicitly (`["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]` and `["Authorization", "Content-Type", "X-Request-ID"]`).
5. **Docker Compose & Next.js Build-Arg Wiring (`docker-compose.yml`, `frontend/Dockerfile`, `.env.example`):**
   - **Bug:** Deprecated `version: '3.8'` caused Docker Compose warnings; `backend` lacked `PYTHONPATH=/app`, `REQUIRE_POSTGRES`, `JWT_SECRET_KEY`, and healthcheck configuration; `frontend` passed `NEXT_PUBLIC_API_URL` only at container runtime (ineffective for Next.js build-time `NEXT_PUBLIC_*` inlining).
   - **Fix:** Removed obsolete `version:`, parameterized env vars cleanly via `.env.example`, added `PYTHONPATH=/app` and HTTP `/api/health` healthcheck on `backend`, and wired `ARG NEXT_PUBLIC_API_URL=""` into `frontend/Dockerfile` and `docker-compose.yml` build `args`.

---

## 5. Remaining Issues

1. **Docker Desktop, PostgreSQL & Redis Offline Locally:** Full containerized `docker compose up --build` execution and PostgreSQL-specific migration runs (`alembic upgrade head` against Postgres) could not be executed because Docker Desktop, PostgreSQL (`5432`), and Redis (`6379`) are not running on this host.
2. **Frontend Dependency Advisories:** `npm audit --omit=dev` reports **5 vulnerabilities** in `frontend/` (`1 critical`, `4 high`), primarily requiring a Next.js version upgrade from `15.0.3` and transitive dependency updates (`sharp`, `postcss`, `nanoid`, `source-map-js`). Left untouched to avoid breaking major/minor Next.js behavior without explicit dependency upgrade sign-off.
3. **No Automated Frontend E2E/Jest/ESLint Config:** `frontend/` has no `.eslintrc*` configuration (`npm run lint` exits interactively) and no Playwright/Jest component test suite; verification relies on `npx tsc --noEmit --incremental false`, `npm run build`, and live HTTP serving probes.
4. **Hardcoded Demo Seed Accounts (`backend/database/seed.py`):** Default operator accounts (`ops-admin@who.int`, `ops-analyst@who.int`, `ops-researcher@who.int`, plus a personal Gmail entry on line 37) still contain hardcoded development passwords in `seed.py`; remove or parameterize via environment variables before any real multi-tenant deployment.
5. **Framework Deprecation Warnings:** Pytest logged `StarletteDeprecationWarning` (`httpx` / `starlette.testclient`) and `DeprecationWarning` for `starlette.status.HTTP_422_UNPROCESSABLE_ENTITY` under FastAPI/Starlette on Python 3.14.2.

---

## 6. Security Findings Summary

| Severity | Finding | Status | Location / Notes |
|---|---|---|---|
| **Critical / High (Dependencies)** | `next@15.0.3` (critical + high advisories) plus `sharp`, `postcss`, `nanoid`, `source-map-js` in `frontend/` (`npm audit`: 1 critical, 4 high) | **Open** | Upgrade `next` & lockfile dependencies and re-test build |
| **High** | Unauthenticated `POST /api/verify`, `POST /api/simulation/run`, `POST /api/intelligence/simulate/{event_id}`, `POST /api/investigations` | **Fixed & Tested** | Now enforce `Depends(get_current_user)` and log caller identity (`401` verified when unauthenticated) |
| **High** | Default `JWT_SECRET_KEY` accepted silently in production | **Fixed & Tested** | `validate_security_configuration()` blocks `ENVIRONMENT=production` with default or `<32`-char secret |
| **Medium** | Permissive CORS config (`allow_methods=["*"]`, `allow_headers=["*"]`, possible wildcard origin with credentials) | **Fixed & Tested** | Wildcard stripped; explicit methods/headers enforced in `backend/main.py` |
| **Medium** | Seeded operator credentials & personal email stored in `backend/database/seed.py` | **Open (Dev Seed)** | Replace seeded dev credentials / remove personal email before production seeding |
| **Low** | Non-constant-time `==` in SHA-256 fallback password comparison | **Fixed** | Replaced with `hmac.compare_digest` in `backend/auth/security.py` |
| **Verified Secure** | SQL Injection resistance, UUID/Pydantic validation, RBAC role guards (`403`), security response headers (`nosniff`, `DENY`, CSP), masked DB URL logging | **Verified** | Tested in `backend/test_security_qa_audit.py` and `backend/test_backend_hardening.py` |
