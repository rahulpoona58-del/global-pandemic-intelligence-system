import uuid
from datetime import date as dt_date
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.database.models import Country, PandemicMetric, RiskAssessment, Forecast, Alert
from backend.services.cache import RedisCache

# Create router for Situation Room APIs
router = APIRouter(tags=["EOC Situation Room APIs"])

@router.get("/countries")
@router.get("/api/countries")
def get_countries(db: Session = Depends(get_db)):
    """
    Retrieve all registered countries in the EOC.
    Returns ISO code, name, coordinates, population, and region metadata.
    """
    countries = db.query(Country).all()
    return [{
        "id": str(c.id),
        "code": c.code,
        "name": c.name,
        "latitude": c.latitude,
        "longitude": c.longitude,
        "population": c.population,
        "region": c.region
    } for c in countries]


@router.get("/country/{id}")
@router.get("/api/country/{id}")
def get_country(id: str, db: Session = Depends(get_db)):
    """
    Retrieve a specific country by its UUID or ISO 3-letter code.
    """
    # 1. Try to parse as UUID first
    try:
        country_uuid = uuid.UUID(id)
        country = db.query(Country).filter(Country.id == country_uuid).first()
    except ValueError:
        # 2. Bypasses UUID, look up by 3-letter uppercase ISO code
        country = db.query(Country).filter(Country.code == id.upper()).first()

    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country with ID or code '{id}' not found in registry."
        )

    return {
        "id": str(country.id),
        "code": country.code,
        "name": country.name,
        "latitude": country.latitude,
        "longitude": country.longitude,
        "population": country.population,
        "region": country.region
    }


@router.get("/outbreaks/live")
@router.get("/api/outbreaks/live")
def get_live_outbreaks(db: Session = Depends(get_db)):
    """
    Retrieve the latest dynamic pandemic metrics (active cases, cumulative totals, R-value, threat level)
    for all global sectors. Fetches metrics from the latest available date.
    """
    cache_key = "situation_room:outbreaks_live"
    cached = RedisCache.get(cache_key)
    if cached is not None:
        return cached

    # Find the latest date registered in the metrics table
    latest_date_row = db.query(PandemicMetric.date).order_by(PandemicMetric.date.desc()).first()
    if not latest_date_row:
        return []
    latest_date = latest_date_row[0]

    metrics = db.query(PandemicMetric).join(
        Country, PandemicMetric.country_id == Country.id
    ).filter(
        PandemicMetric.date == latest_date
    ).all()

    res = [{
        "country_id": str(m.country_id),
        "country_code": m.country.code,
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
    } for m in metrics]

    RedisCache.set(cache_key, res, 300)
    return res


@router.get("/risk-scores")
@router.get("/api/risk-scores")
def get_risk_scores(db: Session = Depends(get_db)):
    """
    Retrieve overall risk, travel threat risk, and healthcare strain coefficients
    for all global sectors based on the latest assessments date.
    """
    latest_date_row = db.query(RiskAssessment.date).order_by(RiskAssessment.date.desc()).first()
    if not latest_date_row:
        return []
    latest_date = latest_date_row[0]

    assessments = db.query(RiskAssessment).join(
        Country, RiskAssessment.country_id == Country.id
    ).filter(
        RiskAssessment.date == latest_date
    ).all()

    return [{
        "country_id": str(r.country_id),
        "country_code": r.country.code,
        "country_name": r.country.name,
        "date": r.date.isoformat(),
        "overall_risk_score": r.overall_risk_score,
        "travel_risk_score": r.travel_risk_score,
        "healthcare_strain_score": r.healthcare_strain_score,
        "transmission_index": r.transmission_index
    } for r in assessments]


@router.get("/forecasts/7days")
@router.get("/api/forecasts/7days")
def get_7day_forecasts(db: Session = Depends(get_db)):
    """
    Retrieve 7-day predictive projections (horizon delta = 7 days) comparing LSTM and Prophet outputs.
    """
    forecasts = db.query(Forecast).join(Country, Forecast.country_id == Country.id).all()
    res = []
    for f in forecasts:
        if (f.target_date - f.forecast_date).days == 7:
            res.append({
                "country_code": f.country.code,
                "country_name": f.country.name,
                "forecast_date": f.forecast_date.isoformat(),
                "target_date": f.target_date.isoformat(),
                "predicted_cases": f.predicted_cases,
                "predicted_deaths": f.predicted_deaths,
                "confidence_lower": f.confidence_interval_lower,
                "confidence_upper": f.confidence_interval_upper,
                "model_name": f.model_name,
                "trend_explanation": f.trend_explanation
            })
    return res


@router.get("/forecasts/14days")
@router.get("/api/forecasts/14days")
def get_14day_forecasts(db: Session = Depends(get_db)):
    """
    Retrieve 14-day predictive projections (horizon delta = 14 days) comparing LSTM and Prophet outputs.
    """
    forecasts = db.query(Forecast).join(Country, Forecast.country_id == Country.id).all()
    res = []
    for f in forecasts:
        if (f.target_date - f.forecast_date).days == 14:
            res.append({
                "country_code": f.country.code,
                "country_name": f.country.name,
                "forecast_date": f.forecast_date.isoformat(),
                "target_date": f.target_date.isoformat(),
                "predicted_cases": f.predicted_cases,
                "predicted_deaths": f.predicted_deaths,
                "confidence_lower": f.confidence_interval_lower,
                "confidence_upper": f.confidence_interval_upper,
                "model_name": f.model_name,
                "trend_explanation": f.trend_explanation
            })
    return res


@router.get("/forecasts/30days")
@router.get("/api/forecasts/30days")
def get_30day_forecasts(db: Session = Depends(get_db)):
    """
    Retrieve 30-day predictive projections (horizon delta = 30 days) comparing LSTM and Prophet outputs.
    """
    forecasts = db.query(Forecast).join(Country, Forecast.country_id == Country.id).all()
    res = []
    for f in forecasts:
        if (f.target_date - f.forecast_date).days == 30:
            res.append({
                "country_code": f.country.code,
                "country_name": f.country.name,
                "forecast_date": f.forecast_date.isoformat(),
                "target_date": f.target_date.isoformat(),
                "predicted_cases": f.predicted_cases,
                "predicted_deaths": f.predicted_deaths,
                "confidence_lower": f.confidence_interval_lower,
                "confidence_upper": f.confidence_interval_upper,
                "model_name": f.model_name,
                "trend_explanation": f.trend_explanation
            })
    return res


@router.get("/alerts")
@router.get("/api/alerts")
def get_situation_room_alerts(db: Session = Depends(get_db)):
    """
    Retrieve all EOC active alerts (hotspots, mutations, hospital stress shortages) sorted chronologically.
    """
    alerts = db.query(Alert).join(
        Country, Alert.country_id == Country.id, isouter=True
    ).order_by(
        Alert.timestamp.desc()
    ).all()

    return [{
        "id": str(al.id),
        "country_code": al.country.code if al.country else None,
        "country_name": al.country.name if al.country else None,
        "type": al.type,
        "severity": al.severity,
        "title": al.title,
        "message": al.message,
        "timestamp": al.timestamp.isoformat(),
        "is_resolved": al.is_resolved
    } for al in alerts]
