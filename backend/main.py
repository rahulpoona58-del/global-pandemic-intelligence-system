import asyncio
import os
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import date as dt_date
from typing import List, Dict, Any, Optional
import logging

from backend.database.session import get_db, engine
from backend.database.models import Base, Alert, Forecast, VaccinationMetric, PandemicMetric, Country
from backend.risk_engine.router import router as risk_router
from backend.healthcare.router import router as healthcare_router
from backend.services.advisor_engine import AdvisorEngine
from backend.data_ingestion.scheduler import global_scheduler
from backend.auth.router import router as auth_router
from backend.ai_advisor.router import router as chat_router
from backend.situation_room_router import router as situation_room_router
from backend.mutations.router import router as mutations_router
from backend.disease_intelligence.router import router as disease_intel_router
from backend.integration_router import router as integration_router

# Configure application logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("WHO_EOC_Backend")

# Initialize FastAPI App with descriptive command center metadata
app = FastAPI(
    title="WHO Global Pandemic Intelligence System Backend",
    description="Emergency Operations Command Center (EOC) server delivering live outbreak metrics, AI predictions, risk vectors, and healthcare capacity telemetry.",
    version="1.0.0"
)

# Parse CORS Allowed Origins from environment variable
CORS_ORIGINS = [
    origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",") if origin.strip()
]

# Configure CORS middleware to securely bridge Next.js and FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inject standard security headers middleware on every API response
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none';"
    return response

# Register tactical sub-routers
app.include_router(risk_router)
app.include_router(healthcare_router)
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(situation_room_router)
app.include_router(mutations_router)
app.include_router(disease_intel_router)
app.include_router(integration_router)

# Persistent background scheduler task reference
scheduler_task = None

@app.on_event("startup")
async def startup_event():
    """
    Triggers on server boot. Establishes database schema models
    and launches the persistent ETL Scheduler loop inside a non-blocking async thread.
    """
    logger.info("[+] WHO Backend Starting up...")
    
    # Auto-compile SQLAlchemy schema metadata (safe production fallback check)
    Base.metadata.create_all(bind=engine)
    logger.info("    - Database schema verified.")

    # Start ETL scheduler loop in background
    global scheduler_task
    scheduler_task = asyncio.create_task(global_scheduler.start())
    logger.info("    - Background Ingestion Scheduler launched.")

@app.on_event("shutdown")
async def shutdown_event():
    """
    Triggers on server shutdown. Safely terminates locks,
    stops database connections, and cancels persistent ETL loops.
    """
    logger.info("[-] WHO Backend Shutting down...")
    global_scheduler.stop()
    if scheduler_task:
        scheduler_task.cancel()
        try:
            await scheduler_task
        except asyncio.CancelledError:
            pass
    logger.info("    - Background Scheduler safely stopped.")


# --- ADDITIONAL UNIFIED API ENDPOINTS ---

@app.get("/api/health", tags=["System Diagnostics"])
def health_check():
    """Standard health check confirming server operation and ETL scheduler status."""
    return {
        "status": "OPERATIONAL",
        "system_time": dt_date.today().isoformat(),
        "scheduler_active": global_scheduler.is_running,
        "scheduler_telemetry": global_scheduler.telemetry
    }


@app.get("/api/alerts", tags=["Alert Center"])
def get_active_alerts(db: Session = Depends(get_db)):
    """
    Retrieves a list of all active EOC alerts (hotspots, mutations, resource shortages).
    Used to drive the scrolling marquee and live left outbreak feed.
    """
    alerts = db.query(Alert).join(
        Country, Alert.country_id == Country.id, isouter=True
    ).order_by(
        Alert.timestamp.desc()
    ).all()

    response = []
    for al in alerts:
        response.append({
            "id": str(al.id),
            "country_code": al.country.code if al.country else None,
            "country_name": al.country.name if al.country else None,
            "type": al.type,
            "severity": al.severity,
            "title": al.title,
            "message": al.message,
            "timestamp": al.timestamp.isoformat(),
            "is_resolved": al.is_resolved
        })
    return response


@app.get("/api/situation-room", tags=["Situation Room"])
def get_situation_room_telemetry(
    target_date: Optional[dt_date] = None,
    db: Session = Depends(get_db)
):
    """
    Retrieves outbreak telemetry (daily cases, deaths, transmission indices, threat levels)
    across all global sectors on a specific date (defaults to operational date 2026-05-30).
    """
    if not target_date:
        target_date = dt_date(2026, 5, 30)

    metrics = db.query(PandemicMetric).join(
        Country, PandemicMetric.country_id == Country.id
    ).filter(
        PandemicMetric.date == target_date
    ).all()

    response = {}
    for m in metrics:
        response[m.country.code] = {
            "country_name": m.country.name,
            "date": m.date.isoformat(),
            "active_cases": m.active_cases,
            "cumulative_cases": m.cumulative_cases,
            "cumulative_deaths": m.cumulative_deaths,
            "daily_new_cases": m.daily_new_cases,
            "daily_new_deaths": m.daily_new_deaths,
            "recovered_cases": m.recovered_cases,
            "transmission_rate": m.transmission_rate,
            "threat_level": m.threat_level
        }
    return response


@app.get("/api/vaccines/country/{code}", tags=["Vaccine Intelligence"])
def get_country_vaccine_history(code: str, db: Session = Depends(get_db)):
    """Retrieves 30-day vaccination history and herd immunity projections for a country."""
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")

    metrics = db.query(VaccinationMetric).filter(
        VaccinationMetric.country_id == country.id
    ).order_by(
        VaccinationMetric.date.asc()
    ).all()

    response = []
    for m in metrics:
        response.append({
            "date": m.date.isoformat(),
            "doses_administered": m.doses_administered,
            "people_vaccinated": m.people_vaccinated,
            "people_fully_vaccinated": m.people_fully_vaccinated,
            "population_vaccinated_pct": m.population_vaccinated_pct,
            "projected_herd_immunity_date": m.projected_herd_immunity_date.isoformat() if m.projected_herd_immunity_date else None
        })
    return response


@app.get("/api/forecast/country/{code}", tags=["AI/ML Forecast Engine"])
def get_country_forecasts(code: str, db: Session = Depends(get_db)):
    """Retrieves the latest AI/ML forecasts (LSTM and Prophet models) for a country."""
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")

    forecasts = db.query(Forecast).filter(
        Forecast.country_id == country.id
    ).order_by(
        Forecast.target_date.asc()
    ).all()

    response = []
    for f in forecasts:
        response.append({
            "forecast_date": f.forecast_date.isoformat(),
            "target_date": f.target_date.isoformat(),
            "predicted_cases": f.predicted_cases,
            "predicted_deaths": f.predicted_deaths,
            "confidence_lower": f.confidence_interval_lower,
            "confidence_upper": f.confidence_interval_upper,
            "model_name": f.model_name,
            "trend_explanation": f.trend_explanation
        })
    return response


@app.get("/api/pandemic/country/{code}", tags=["Pandemic Telemetry History"])
def get_country_pandemic_history(code: str, db: Session = Depends(get_db)):
    """Retrieves 30-day historical cases, deaths, recovered, and transmission rate telemetry for a country."""
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")

    metrics = db.query(PandemicMetric).filter(
        PandemicMetric.country_id == country.id
    ).order_by(
        PandemicMetric.date.asc()
    ).all()

    response = []
    for m in metrics:
        response.append({
            "date": m.date.isoformat(),
            "active_cases": m.active_cases,
            "cumulative_cases": m.cumulative_cases,
            "cumulative_deaths": m.cumulative_deaths,
            "daily_new_cases": m.daily_new_cases,
            "daily_new_deaths": m.daily_new_deaths,
            "recovered_cases": m.recovered_cases,
            "transmission_rate": m.transmission_rate,
            "threat_level": m.threat_level
        })
    return response


@app.get("/api/advisor/sector/{code}", tags=["AI Pandemic Advisor"])

def get_pandemic_advisor_plan(code: str, db: Session = Depends(get_db)):
    """
    Invokes the expert AI advisor to generate WHO-grade tactical intervention policies
    based on active database telemetry and clinical capacity indices.
    """
    result = AdvisorEngine.generate_intervention_plan(db, code)
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result.get("error", "Advisor evaluation failed.")
        )
    return result


if __name__ == "__main__":
    import uvicorn
    # Local direct debugging execution
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
