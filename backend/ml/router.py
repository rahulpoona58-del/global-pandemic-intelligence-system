"""
ML Evaluation, Model Comparison, Configurable LSTM Forecasting, and Explainable Anomaly APIs.
"""
from __future__ import annotations

from datetime import date as dt_date
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.auth.deps import RoleChecker
from backend.core.schemas import ForecastCountryResponse
from backend.database.models import Country, PandemicMetric, User
from backend.database.session import get_db
from backend.ml.anomaly_detection.service import AnomalyDetectionService
from backend.ml.comparison import ModelComparator
from backend.ml.evaluation import get_ml_runtime_status
from backend.ml.lstm.predictor import LSTMPredictionService

router = APIRouter(prefix="/api/ml", tags=["ML Evaluation & Explainability"])
allow_analyst = RoleChecker(["admin", "administrator", "analyst"])


@router.get("/status", response_model=Dict[str, Any])
def get_ml_dependency_status():
    """
    Reports installed optional ML dependencies (TensorFlow, Prophet, scikit-learn) and
    explicitly identifies whether active forecasting/anomaly models use fallback engines.
    """
    return get_ml_runtime_status()


@router.get("/evaluate/{code}", response_model=Dict[str, Any])
def evaluate_country_models(
    code: str,
    lookback_window: int = Query(14, ge=3, le=60, description="LSTM lookback sequence length"),
    horizons: str = Query("7,14,30", description="Comma-separated forecast horizons in days"),
    db: Session = Depends(get_db),
):
    """
    Evaluates and compares LSTM, Prophet, and a Naive Persistence baseline on chronological
    out-of-sample splits for a country, returning real MAE, RMSE, MAPE, and saved artifacts.
    """
    try:
        parsed_horizons = [int(x.strip()) for x in horizons.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="horizons must be comma-separated positive integers (e.g. '7,14,30').",
        ) from exc

    if not parsed_horizons or any(h < 1 for h in parsed_horizons):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="horizons must contain positive integers.",
        )

    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Country '{code}' not found.")

    return ModelComparator.compare_country_models(
        db,
        country.code,
        lookback_window=lookback_window,
        horizons=parsed_horizons,
    )


@router.get("/anomalies/{code}", response_model=Dict[str, Any])
def detect_country_anomalies(
    code: str,
    target_date: Optional[dt_date] = Query(None, description="Optional cutoff date (YYYY-MM-DD)"),
    lookback_days: int = Query(30, ge=8, le=180, description="Evaluation window size"),
    contamination: float = Query(0.08, gt=0.0, le=0.4, description="Expected outlier proportion"),
    db: Session = Depends(get_db),
):
    """
    Runs explainable Isolation Forest + DBSCAN anomaly detection on aligned telemetry,
    returning per-feature Z-score drivers and distinguishing sustained outbreaks from data artifacts.
    """
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Country '{code}' not found.")

    service = AnomalyDetectionService(db)
    result = service.inspect_country_anomalies(
        country.code,
        target_date=target_date,
        lookback_days=lookback_days,
        contamination=contamination,
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result.get("error", "Insufficient telemetry for anomaly detection."),
        )
    return result


@router.post("/forecast/lstm/{code}", response_model=List[ForecastCountryResponse])
def generate_configurable_lstm_forecast(
    code: str,
    lookback_window: int = Query(14, ge=3, le=60, description="Sequence lookback days"),
    horizons: str = Query("7,14,30", description="Comma-separated forecast horizons in days"),
    target_date: Optional[dt_date] = Query(None, description="Reference date (defaults to latest observation)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(allow_analyst),
):
    """
    Protected Route. Trains/loads leak-free LSTM model and generates configurable horizon forecasts.
    """
    try:
        parsed_horizons = [int(x.strip()) for x in horizons.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="horizons must be comma-separated integers.",
        ) from exc

    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Country '{code}' not found.")

    if target_date is None:
        latest = (
            db.query(PandemicMetric.date)
            .filter(PandemicMetric.country_id == country.id)
            .order_by(PandemicMetric.date.desc())
            .first()
        )
        if not latest:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"No telemetry found for '{country.code}'.",
            )
        target_date = latest[0]

    service = LSTMPredictionService(
        db,
        lookback_window=lookback_window,
        horizons=parsed_horizons,
    )
    forecasts = service.generate_and_save_forecasts(country.code, target_date)
    if not forecasts:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Insufficient historical data for LSTM horizons {parsed_horizons} up to {target_date}.",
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
