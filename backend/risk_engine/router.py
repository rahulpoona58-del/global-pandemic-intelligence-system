from datetime import date as dt_date, datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session, joinedload

from backend.auth.deps import RoleChecker
from backend.database.models import Country, RiskAssessment, User
from backend.database.session import get_db
from backend.risk_engine.service import RiskAssessmentService
from backend.services.cache import RedisCache

router = APIRouter(prefix="/api/risk", tags=["Risk Assessment Engine"])


class RiskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    country_code: str
    country_name: str
    date: dt_date
    overall_risk_score: float
    travel_risk_score: float
    healthcare_strain_score: float
    transmission_index: float


class CalculateRiskRequest(BaseModel):
    country_code: Optional[str] = Field(
        None,
        min_length=3,
        max_length=3,
        description="ISO-3 code. If omitted, evaluates all countries."
    )
    target_date: Optional[dt_date] = Field(None, description="Assessment date. Defaults to latest telemetry date.")


class ReevaluationSummary(BaseModel):
    status: str
    countries_processed: int
    timestamp: datetime


def _resolve_latest_risk_date(db: Session, target_date: Optional[dt_date]) -> dt_date:
    if target_date:
        return target_date
    latest_row = db.query(RiskAssessment.date).order_by(RiskAssessment.date.desc()).first()
    return latest_row[0] if latest_row else dt_date(2026, 5, 30)


@router.get("", response_model=List[RiskResponse])
@router.get("/global", response_model=List[RiskResponse])
def get_global_risk(
    target_date: Optional[dt_date] = Query(None, description="Assessment UTC date (YYYY-MM-DD)"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of country risk records to return"),
    db: Session = Depends(get_db),
):
    """
    Fetches the risk matrices across registered countries for a target date
    (defaults to the latest available assessment date).
    """
    resolved_date = _resolve_latest_risk_date(db, target_date)
    cache_key = f"risk:global:{resolved_date.isoformat()}:{skip}:{limit}"
    cached = RedisCache.get(cache_key)
    if cached is not None:
        return cached

    assessments = (
        db.query(RiskAssessment)
        .options(joinedload(RiskAssessment.country))
        .filter(RiskAssessment.date == resolved_date)
        .order_by(RiskAssessment.overall_risk_score.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    response_list = [
        {
            "id": str(ass.id),
            "country_code": ass.country.code,
            "country_name": ass.country.name,
            "date": ass.date.isoformat(),
            "overall_risk_score": ass.overall_risk_score,
            "travel_risk_score": ass.travel_risk_score,
            "healthcare_strain_score": ass.healthcare_strain_score,
            "transmission_index": ass.transmission_index,
        }
        for ass in assessments
    ]

    RedisCache.set(cache_key, response_list, 300)
    return response_list


@router.get("/country/{code}", response_model=List[RiskResponse])
def get_country_risk_history(
    code: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum daily risk records to return"),
    db: Session = Depends(get_db),
):
    """
    Fetches historical risk assessment records for a specific country.
    """
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country ISO code '{code}' not registered in WHO command system.",
        )

    assessments = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.country_id == country.id)
        .order_by(RiskAssessment.date.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return [
        RiskResponse(
            id=ass.id,
            country_code=country.code,
            country_name=country.name,
            date=ass.date,
            overall_risk_score=ass.overall_risk_score,
            travel_risk_score=ass.travel_risk_score,
            healthcare_strain_score=ass.healthcare_strain_score,
            transmission_index=ass.transmission_index,
        )
        for ass in assessments
    ]


@router.post("/calculate", response_model=ReevaluationSummary, status_code=status.HTTP_201_CREATED)
def trigger_risk_calculation(
    request: CalculateRiskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin", "analyst"])),
):
    """
    Forces immediate re-evaluation and recalculation of risk profiles for specified criteria.
    Requires analyst or administrator clearance.
    """
    eval_date = _resolve_latest_risk_date(db, request.target_date)
    processed_count = 0

    if request.country_code:
        country = db.query(Country).filter(Country.code == request.country_code.upper()).first()
        if not country:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid country ISO code '{request.country_code}'.",
            )
        res = RiskAssessmentService.evaluate_country_risk(db, request.country_code, eval_date)
        if res:
            processed_count = 1
    else:
        processed_count = RiskAssessmentService.evaluate_all_countries(db, eval_date)

    if processed_count == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Risk re-evaluation ran but no rows were updated. Verify daily metric registries exist.",
        )

    RedisCache.delete_pattern("risk:global:")
    return ReevaluationSummary(
        status="CALCULATED",
        countries_processed=processed_count,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/explain/{code}", response_model=Dict[str, Any])
def explain_country_risk(
    code: str,
    target_date: Optional[dt_date] = Query(None, description="Optional observation date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    """
    Returns transparent factor-by-factor risk computation breakdown, explicitly separating
    OBSERVED telemetry inputs from defaulted missing series and ML PREDICTED outlook.
    """
    result = RiskAssessmentService.explain_country_risk(db, code, target_date=target_date)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country ISO code '{code}' not registered.",
        )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result.get("error", "Unable to explain risk score without observed metrics."),
        )
    return result
