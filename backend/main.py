import asyncio
from contextlib import asynccontextmanager
from datetime import date as dt_date, datetime, timezone
import importlib.util
import logging
import os
from pathlib import Path
import sys
import time
import types
import uuid
from typing import Dict, List, Optional

# Ensure `backend.*` imports resolve both from repository root (local/Docker)
# and when Vercel Services deploys `root: "backend"` with entrypoint `main:app`.
_BACKEND_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _BACKEND_DIR.parent
if (_REPO_ROOT / "backend" / "main.py").is_file() and str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if "backend" not in sys.modules and importlib.util.find_spec("backend") is None:
    _virtual_pkg = types.ModuleType("backend")
    _virtual_pkg.__path__ = [str(_BACKEND_DIR)]
    _virtual_pkg.__file__ = str(_BACKEND_DIR / "__init__.py")
    sys.modules["backend"] = _virtual_pkg

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.core.logging_config import setup_logging
from backend.core.schemas import (
    ForecastCountryResponse,
    ForecastListResponse,
    HealthCheckResponse,
    PandemicHistoryResponse,
    SituationRoomTelemetryResponse,
    VaccinationHistoryResponse,
)
from backend.database.models import (
    Base,
    Country,
    Forecast,
    PandemicMetric,
    VaccinationMetric,
)
from backend.database.session import (
    IS_PRODUCTION_ENV,
    IS_SQLITE_FALLBACK,
    check_database_health,
    engine,
    get_db,
)
from backend.data_ingestion.scheduler import global_scheduler
from backend.services.cache import RedisCache
from backend.auth.deps import RoleChecker
from backend.auth.security import validate_security_configuration
from backend.database.models import User

from backend.risk_engine.router import router as risk_router
from backend.healthcare.router import router as healthcare_router
from backend.auth.router import router as auth_router
from backend.ai_advisor.router import router as chat_router
from backend.situation_room_router import router as situation_room_router
from backend.mutations.router import router as mutations_router
from backend.disease_intelligence.router import router as disease_intel_router
from backend.integration_router import router as integration_router
from backend.data_ingestion.router import router as ingestion_router
from backend.ml.evaluation import get_ml_runtime_status
from backend.ml.router import router as ml_router
from backend.data_ingestion.freshness import compute_source_freshness
from backend.database.session import SessionLocal

# Initialize structured logging
setup_logging()
logger = logging.getLogger("WHO_EOC_Backend")

scheduler_task: Optional[asyncio.Task] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager. Verifies database metadata and launches
    the non-blocking background ETL scheduler cleanly on startup and shutdown.
    """
    global scheduler_task
    logger.info("WHO EOC Backend starting up...")
    validate_security_configuration()
    if IS_SQLITE_FALLBACK or not IS_PRODUCTION_ENV or os.getenv("AUTO_CREATE_TABLES", "false").lower() == "true":
        Base.metadata.create_all(bind=engine)
        logger.info("Database schema metadata verified.")
    else:
        logger.info("Production PostgreSQL mode: automatic create_all skipped (managed via Alembic migrations).")

    if os.getenv("DISABLE_BACKGROUND_SCHEDULER", "false").lower() == "true":
        logger.info("Background Ingestion Scheduler disabled via configuration.")
    elif os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        logger.info(
            "Vercel serverless runtime detected: continuous background ETL scheduler loop is disabled; "
            "trigger scheduled ingestion externally via POST /api/ingestion/run."
        )
    else:
        scheduler_task = asyncio.create_task(global_scheduler.start())
        logger.info("Background Ingestion Scheduler launched.")

    try:
        yield
    finally:
        logger.info("WHO EOC Backend shutting down...")
        global_scheduler.stop()
        if scheduler_task:
            scheduler_task.cancel()
            try:
                await scheduler_task
            except asyncio.CancelledError:
                pass
        logger.info("Background Scheduler safely stopped.")


app = FastAPI(
    title="WHO Global Pandemic Intelligence System Backend",
    description=(
        "Emergency Operations Command Center (EOC) server delivering outbreak metrics, "
        "AI/ML forecasting, risk assessment, healthcare capacity telemetry, evidence verification, "
        "and scenario simulations."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Parse CORS Allowed Origins from environment variable (never combine wildcard '*' with credentials)
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if origin.strip() and origin.strip() != "*"
]

for _vercel_host_var in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
    _vercel_host = os.getenv(_vercel_host_var, "").strip()
    if _vercel_host:
        _vercel_origin = _vercel_host if _vercel_host.startswith("https://") else f"https://{_vercel_host}"
        if _vercel_origin not in CORS_ORIGINS:
            CORS_ORIGINS.append(_vercel_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.middleware("http")
async def request_context_and_security_headers(request: Request, call_next):
    """
    Assigns a correlation request ID, measures request latency for structured logs,
    and attaches security headers (with Swagger-compatible CSP on docs endpoints).
    """
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    started = time.perf_counter()

    response = await call_next(request)
    duration_ms = round((time.perf_counter() - started) * 1000.0, 2)

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(duration_ms)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    path = request.url.path
    if path.startswith("/docs") or path.startswith("/redoc") or path == "/openapi.json":
        response.headers["Content-Security-Policy"] = (
            "default-src 'self' https://cdn.jsdelivr.net; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com; "
            "frame-ancestors 'none';"
        )
    else:
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none';"

    logger.info(
        "HTTP request completed",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


# --- GLOBAL EXCEPTION HANDLERS ---

def _error_payload(request: Request, error_code: str, detail) -> dict:
    return {
        "error": error_code,
        "detail": detail,
        "path": request.url.path,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": getattr(request.state, "request_id", None),
    }


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning("Request validation error on %s: %s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=_error_payload(request, "VALIDATION_ERROR", exc.errors()),
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(request, "HTTP_ERROR", exc.detail),
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error("Database exception on %s: %s", request.url.path, type(exc).__name__, exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_payload(request, "DATABASE_ERROR", "A database error occurred while processing the request."),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception on %s: %s", request.url.path, type(exc).__name__, exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_error_payload(request, "INTERNAL_SERVER_ERROR", "An unexpected internal server error occurred."),
    )


# Register tactical sub-routers
app.include_router(risk_router)
app.include_router(healthcare_router)
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(situation_room_router)
app.include_router(mutations_router)
app.include_router(disease_intel_router)
app.include_router(integration_router)
app.include_router(ingestion_router)
app.include_router(ml_router)


# --- SYSTEM HEALTH & CORE ENDPOINTS ---

@app.get("/health", response_model=HealthCheckResponse, tags=["System Diagnostics"])
@app.get("/api/health", response_model=HealthCheckResponse, tags=["System Diagnostics"])
def health_check():
    """
    Probes live database connectivity, Redis cache status, and background ETL scheduler state.
    Returns HTTP 503 if the database cannot execute queries.
    """
    db_health = check_database_health()
    redis_health = RedisCache.health_check()

    db_ok = db_health.get("status") == "healthy"
    overall_status = "OPERATIONAL" if db_ok else "UNHEALTHY"

    telemetry_payload = dict(global_scheduler.telemetry)
    if db_ok and telemetry_payload.get("freshness_summary") is None:
        fresh_db = SessionLocal()
        try:
            telemetry_payload["freshness_summary"] = compute_source_freshness(fresh_db)
        except Exception as exc:
            logger.debug("Freshness probe skipped: %s", exc)
        finally:
            fresh_db.close()

    ml_status = get_ml_runtime_status()
    ml_mode_label = (
        "ready (sklearn-fallback)"
        if (ml_status["using_sequence_fallback"] or ml_status["using_seasonal_fallback"])
        else "ready (native-tf-prophet)"
    )

    payload = {
        "status": overall_status,
        "version": app.version,
        "system_time": datetime.now(timezone.utc).isoformat(),
        "database": db_health,
        "redis": redis_health,
        "scheduler_active": global_scheduler.is_running,
        "scheduler_telemetry": telemetry_payload,
        "services": {
            "api": "healthy",
            "database": db_health["status"],
            "cache": redis_health["status"],
            "scheduler": (
                "running"
                if global_scheduler.is_running
                else ("serverless_standby" if (os.getenv("VERCEL") or os.getenv("VERCEL_ENV")) else "standby")
            ),
            "risk_engine": "ready" if db_ok else "unavailable",
            "ai_advisor": "ready" if db_ok else "unavailable",
            "ml_forecaster": ml_mode_label if db_ok else "unavailable",
        },
        "ml_runtime": ml_status,
    }

    if not db_ok:
        return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=payload)
    return payload


@app.get("/api/situation-room", response_model=Dict[str, SituationRoomTelemetryResponse], tags=["Situation Room"])
def get_situation_room_telemetry(
    target_date: Optional[dt_date] = Query(None, description="Target UTC date (YYYY-MM-DD)"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(250, ge=1, le=500, description="Maximum number of countries to return"),
    db: Session = Depends(get_db),
):
    """
    Retrieves outbreak telemetry (daily cases, deaths, transmission indices, threat levels)
    across global sectors for a target date (defaults to latest available date in DB).
    """
    if not target_date:
        latest_row = db.query(PandemicMetric.date).order_by(PandemicMetric.date.desc()).first()
        target_date = latest_row[0] if latest_row else dt_date(2026, 5, 30)

    metrics = (
        db.query(PandemicMetric)
        .options(joinedload(PandemicMetric.country))
        .filter(PandemicMetric.date == target_date)
        .order_by(PandemicMetric.active_cases.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    response: Dict[str, SituationRoomTelemetryResponse] = {}
    for m in metrics:
        response[m.country.code] = SituationRoomTelemetryResponse(
            country_name=m.country.name,
            date=m.date,
            active_cases=m.active_cases,
            cumulative_cases=m.cumulative_cases,
            cumulative_deaths=m.cumulative_deaths,
            daily_new_cases=m.daily_new_cases,
            daily_new_deaths=m.daily_new_deaths,
            recovered_cases=m.recovered_cases,
            transmission_rate=m.transmission_rate,
            threat_level=m.threat_level,
        )
    return response


@app.get("/api/vaccines/country/{code}", response_model=List[VaccinationHistoryResponse], tags=["Vaccine Intelligence"])
def get_country_vaccine_history(
    code: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum records to return"),
    db: Session = Depends(get_db),
):
    """Retrieves vaccination history and herd immunity projections for a country."""
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Country not found")

    metrics = (
        db.query(VaccinationMetric)
        .filter(VaccinationMetric.country_id == country.id)
        .order_by(VaccinationMetric.date.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        VaccinationHistoryResponse(
            date=m.date,
            doses_administered=m.doses_administered,
            people_vaccinated=m.people_vaccinated,
            people_fully_vaccinated=m.people_fully_vaccinated,
            population_vaccinated_pct=m.population_vaccinated_pct,
            projected_herd_immunity_date=m.projected_herd_immunity_date,
        )
        for m in metrics
    ]


@app.get("/api/forecast", response_model=List[ForecastListResponse], tags=["AI/ML Forecast Engine"])
def list_forecasts(
    country_code: Optional[str] = Query(None, min_length=3, max_length=3, description="Optional ISO-3 country filter"),
    model_name: Optional[str] = Query(None, description="Optional model filter (e.g., LSTM-Neural, Prophet-Ensemble)"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum forecast records to return"),
    db: Session = Depends(get_db),
):
    """Retrieves paginated AI/ML forecasts across countries with optional country and model filters."""
    query = db.query(Forecast).options(joinedload(Forecast.country))
    if country_code:
        country = db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Country '{country_code}' not found")
        query = query.filter(Forecast.country_id == country.id)
    if model_name:
        query = query.filter(Forecast.model_name == model_name)

    forecasts = query.order_by(Forecast.target_date.asc()).offset(skip).limit(limit).all()
    return [
        ForecastListResponse(
            country_code=f.country.code,
            country_name=f.country.name,
            forecast_date=f.forecast_date,
            target_date=f.target_date,
            predicted_cases=f.predicted_cases,
            predicted_deaths=f.predicted_deaths,
            confidence_lower=f.confidence_interval_lower,
            confidence_upper=f.confidence_interval_upper,
            model_name=f.model_name,
            trend_explanation=f.trend_explanation,
        )
        for f in forecasts
    ]


@app.get("/api/forecast/country/{code}", response_model=List[ForecastCountryResponse], tags=["AI/ML Forecast Engine"])
def get_country_forecasts(
    code: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum forecast records to return"),
    db: Session = Depends(get_db),
):
    """Retrieves the latest AI/ML forecasts (LSTM and Prophet models) for a country."""
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Country not found")

    forecasts = (
        db.query(Forecast)
        .filter(Forecast.country_id == country.id)
        .order_by(Forecast.target_date.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        ForecastCountryResponse(
            forecast_date=f.forecast_date,
            target_date=f.target_date,
            predicted_cases=f.predicted_cases,
            predicted_deaths=f.predicted_deaths,
            confidence_lower=f.confidence_interval_lower,
            confidence_upper=f.confidence_interval_upper,
            model_name=f.model_name,
            trend_explanation=f.trend_explanation,
        )
        for f in forecasts
    ]


@app.post("/api/forecast/generate/{code}", response_model=List[ForecastCountryResponse], tags=["AI/ML Forecast Engine"])
def generate_country_forecast(
    code: str,
    target_date: Optional[dt_date] = Query(None, description="Reference forecast date (defaults to latest telemetry date)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin", "analyst"])),
):
    """
    Runs the Prophet forecasting service on persisted country telemetry and persists generated horizons.
    Fails explicitly with 404/422 when country or sufficient historical metrics are absent.
    """
    from backend.ml.prophet.service import ProphetForecastingService

    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Country '{code}' not found")

    if not target_date:
        latest_metric = (
            db.query(PandemicMetric.date)
            .filter(PandemicMetric.country_id == country.id)
            .order_by(PandemicMetric.date.desc())
            .first()
        )
        if not latest_metric:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"No epidemiological metrics exist for '{code.upper()}' to generate a forecast.",
            )
        target_date = latest_metric[0]

    service = ProphetForecastingService(db)
    forecasts = service.generate_forecasts(country.code, target_date)
    if not forecasts:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Insufficient historical data (< 14 days) for '{country.code}' up to {target_date}.",
        )

    return [
        ForecastCountryResponse(
            forecast_date=f.forecast_date,
            target_date=f.target_date,
            predicted_cases=f.predicted_cases,
            predicted_deaths=f.predicted_deaths,
            confidence_lower=f.confidence_interval_lower,
            confidence_upper=f.confidence_interval_upper,
            model_name=f.model_name,
            trend_explanation=f.trend_explanation,
        )
        for f in forecasts
    ]


@app.get("/api/pandemic/country/{code}", response_model=List[PandemicHistoryResponse], tags=["Pandemic Telemetry History"])
def get_country_pandemic_history(
    code: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum daily telemetry records to return"),
    db: Session = Depends(get_db),
):
    """Retrieves historical cases, deaths, recovered, and transmission rate telemetry for a country."""
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Country not found")

    metrics = (
        db.query(PandemicMetric)
        .filter(PandemicMetric.country_id == country.id)
        .order_by(PandemicMetric.date.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        PandemicHistoryResponse(
            date=m.date,
            active_cases=m.active_cases,
            cumulative_cases=m.cumulative_cases,
            cumulative_deaths=m.cumulative_deaths,
            daily_new_cases=m.daily_new_cases,
            daily_new_deaths=m.daily_new_deaths,
            recovered_cases=m.recovered_cases,
            transmission_rate=m.transmission_rate,
            threat_level=m.threat_level,
        )
        for m in metrics
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
