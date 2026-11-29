from datetime import date as dt_date
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session, joinedload

from backend.database.models import Alert, Country, Forecast, PandemicMetric, RiskAssessment
from backend.database.session import get_db
from backend.services.cache import RedisCache

router = APIRouter(tags=["EOC Situation Room APIs"])


class CountryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    latitude: float
    longitude: float
    population: int
    region: Optional[str]


class LiveOutbreakResponse(BaseModel):
    country_id: str
    country_code: str
    country_name: str
    date: str
    active_cases: int
    cumulative_cases: int
    cumulative_deaths: int
    daily_new_cases: int
    daily_new_deaths: int
    recovered_cases: int
    transmission_rate: Optional[float]
    threat_level: str


class RiskScoreSummaryResponse(BaseModel):
    country_id: str
    country_code: str
    country_name: str
    date: str
    overall_risk_score: float
    travel_risk_score: float
    healthcare_strain_score: float
    transmission_index: float


class ForecastHorizonResponse(BaseModel):
    country_code: str
    country_name: str
    forecast_date: str
    target_date: str
    predicted_cases: int
    predicted_deaths: Optional[int]
    confidence_lower: int
    confidence_upper: int
    model_name: str
    trend_explanation: Optional[str]


class AlertResponse(BaseModel):
    id: str
    country_code: Optional[str]
    country_name: Optional[str]
    type: str
    severity: str
    title: str
    message: str
    timestamp: str
    is_resolved: bool


@router.get("/countries", response_model=List[CountryResponse])
@router.get("/api/countries", response_model=List[CountryResponse])
def get_countries(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(250, ge=1, le=500, description="Maximum countries to return"),
    db: Session = Depends(get_db),
):
    """
    Retrieve all registered countries in the EOC with optional pagination.
    """
    countries = db.query(Country).order_by(Country.name.asc()).offset(skip).limit(limit).all()
    return [
        CountryResponse(
            id=str(c.id),
            code=c.code,
            name=c.name,
            latitude=c.latitude,
            longitude=c.longitude,
            population=c.population,
            region=c.region,
        )
        for c in countries
    ]


@router.get("/country/{id}", response_model=CountryResponse)
@router.get("/api/country/{id}", response_model=CountryResponse)
def get_country(id: str, db: Session = Depends(get_db)):
    """Retrieve a specific country by its UUID or ISO 3-letter code."""
    try:
        country_uuid = uuid.UUID(id)
        country = db.query(Country).filter(Country.id == country_uuid).first()
    except ValueError:
        country = db.query(Country).filter(Country.code == id.upper()).first()

    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country with ID or code '{id}' not found in registry.",
        )

    return CountryResponse(
        id=str(country.id),
        code=country.code,
        name=country.name,
        latitude=country.latitude,
        longitude=country.longitude,
        population=country.population,
        region=country.region,
    )


@router.get("/outbreaks/live", response_model=List[LiveOutbreakResponse])
@router.get("/api/outbreaks/live", response_model=List[LiveOutbreakResponse])
def get_live_outbreaks(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(250, ge=1, le=500, description="Maximum outbreak records to return"),
    db: Session = Depends(get_db),
):
    """
    Retrieve the latest dynamic pandemic metrics across global sectors.
    """
    cache_key = f"situation_room:outbreaks_live:{skip}:{limit}"
    cached = RedisCache.get(cache_key)
    if cached is not None:
        return cached

    latest_date_row = db.query(PandemicMetric.date).order_by(PandemicMetric.date.desc()).first()
    if not latest_date_row:
        return []
    latest_date = latest_date_row[0]

    metrics = (
        db.query(PandemicMetric)
        .options(joinedload(PandemicMetric.country))
        .filter(PandemicMetric.date == latest_date)
        .order_by(PandemicMetric.active_cases.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    res = [
        {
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
            "threat_level": m.threat_level,
        }
        for m in metrics
    ]

    RedisCache.set(cache_key, res, 300)
    return res


@router.get("/risk-scores", response_model=List[RiskScoreSummaryResponse])
@router.get("/api/risk-scores", response_model=List[RiskScoreSummaryResponse])
def get_risk_scores(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(250, ge=1, le=500, description="Maximum records to return"),
    db: Session = Depends(get_db),
):
    """Retrieve latest overall risk, travel risk, and healthcare strain scores."""
    latest_date_row = db.query(RiskAssessment.date).order_by(RiskAssessment.date.desc()).first()
    if not latest_date_row:
        return []
    latest_date = latest_date_row[0]

    assessments = (
        db.query(RiskAssessment)
        .options(joinedload(RiskAssessment.country))
        .filter(RiskAssessment.date == latest_date)
        .order_by(RiskAssessment.overall_risk_score.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        {
            "country_id": str(r.country_id),
            "country_code": r.country.code,
            "country_name": r.country.name,
            "date": r.date.isoformat(),
            "overall_risk_score": r.overall_risk_score,
            "travel_risk_score": r.travel_risk_score,
            "healthcare_strain_score": r.healthcare_strain_score,
            "transmission_index": r.transmission_index,
        }
        for r in assessments
    ]


def _query_forecasts_by_horizon(db: Session, horizon_days: int, skip: int, limit: int) -> List[dict]:
    forecasts = (
        db.query(Forecast)
        .options(joinedload(Forecast.country))
        .order_by(Forecast.target_date.asc())
        .all()
    )
    filtered = [
        {
            "country_code": f.country.code,
            "country_name": f.country.name,
            "forecast_date": f.forecast_date.isoformat(),
            "target_date": f.target_date.isoformat(),
            "predicted_cases": f.predicted_cases,
            "predicted_deaths": f.predicted_deaths,
            "confidence_lower": f.confidence_interval_lower,
            "confidence_upper": f.confidence_interval_upper,
            "model_name": f.model_name,
            "trend_explanation": f.trend_explanation,
        }
        for f in forecasts
        if (f.target_date - f.forecast_date).days == horizon_days
    ]
    return filtered[skip : skip + limit]


@router.get("/forecasts/7days", response_model=List[ForecastHorizonResponse])
@router.get("/api/forecasts/7days", response_model=List[ForecastHorizonResponse])
def get_7day_forecasts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Retrieve 7-day predictive projections comparing LSTM and Prophet outputs."""
    return _query_forecasts_by_horizon(db, 7, skip, limit)


@router.get("/forecasts/14days", response_model=List[ForecastHorizonResponse])
@router.get("/api/forecasts/14days", response_model=List[ForecastHorizonResponse])
def get_14day_forecasts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Retrieve 14-day predictive projections comparing LSTM and Prophet outputs."""
    return _query_forecasts_by_horizon(db, 14, skip, limit)


@router.get("/forecasts/30days", response_model=List[ForecastHorizonResponse])
@router.get("/api/forecasts/30days", response_model=List[ForecastHorizonResponse])
def get_30day_forecasts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Retrieve 30-day predictive projections comparing LSTM and Prophet outputs."""
    return _query_forecasts_by_horizon(db, 30, skip, limit)


@router.get("/alerts", response_model=List[AlertResponse], tags=["Alert Center"])
@router.get("/api/alerts", response_model=List[AlertResponse], tags=["Alert Center"])
def get_situation_room_alerts(
    severity: Optional[str] = Query(None, description="Optional severity filter (INFO, WARNING, CRITICAL)"),
    alert_type: Optional[str] = Query(None, description="Optional type filter (HOTSPOT, MUTATION, CAPACITY, SHORTAGE)"),
    resolved: Optional[bool] = Query(None, description="Optional resolution status filter"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum alerts to return"),
    db: Session = Depends(get_db),
):
    """
    Retrieve EOC active alerts sorted chronologically, with optional filtering and pagination.
    """
    query = db.query(Alert).options(joinedload(Alert.country))
    if severity:
        query = query.filter(Alert.severity == severity.upper())
    if alert_type:
        query = query.filter(Alert.type == alert_type.upper())
    if resolved is not None:
        query = query.filter(Alert.is_resolved == resolved)

    alerts = query.order_by(Alert.timestamp.desc()).offset(skip).limit(limit).all()
    return [
        AlertResponse(
            id=str(al.id),
            country_code=al.country.code if al.country else None,
            country_name=al.country.name if al.country else None,
            type=al.type,
            severity=al.severity,
            title=al.title,
            message=al.message,
            timestamp=al.timestamp.isoformat(),
            is_resolved=al.is_resolved,
        )
        for al in alerts
    ]
