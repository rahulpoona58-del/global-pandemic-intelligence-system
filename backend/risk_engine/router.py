from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import date as dt_date, datetime
from typing import List, Optional
import uuid

from backend.database.session import get_db
from backend.database.models import Country, RiskAssessment, User
from backend.auth.deps import RoleChecker
from backend.risk_engine.service import RiskAssessmentService
from backend.services.cache import RedisCache

router = APIRouter(prefix="/api/risk", tags=["Risk Assessment Engine"])

# Pydantic Schemas for API Requests and Responses
class RiskResponse(BaseModel):
    id: uuid.UUID
    country_code: str
    country_name: str
    date: dt_date
    overall_risk_score: float
    travel_risk_score: float
    healthcare_strain_score: float
    transmission_index: float

    class Config:
        from_attributes = True

class CalculateRiskRequest(BaseModel):
    country_code: Optional[str] = Field(None, description="ISO-3 code. If omitted, evaluates all countries.")
    target_date: Optional[dt_date] = Field(None, description="Assessment date. Defaults to today.")

class ReevaluationSummary(BaseModel):
    status: str
    countries_processed: int
    timestamp: datetime

@router.get("/global", response_model=List[RiskResponse])
def get_global_risk(target_date: Optional[dt_date] = None, db: Session = Depends(get_db)):
    """
    Fetches the risk matrices for all countries for a specific date (defaults to today, 2026-05-30).
    Used to color-code countries on the Global Situation Room world map.
    """
    if not target_date:
        # Standard system operational date baseline
        target_date = dt_date(2026, 5, 30)

    cache_key = f"risk:global:{target_date.isoformat()}"
    cached = RedisCache.get(cache_key)
    if cached is not None:
        return cached

    # Perform join to pull country information alongside risk models
    assessments = db.query(RiskAssessment).join(
        Country, RiskAssessment.country_id == Country.id
    ).filter(
        RiskAssessment.date == target_date
    ).all()

    response_list = []
    for ass in assessments:
        response_list.append({
            "id": str(ass.id),
            "country_code": ass.country.code,
            "country_name": ass.country.name,
            "date": ass.date.isoformat(),
            "overall_risk_score": ass.overall_risk_score,
            "travel_risk_score": ass.travel_risk_score,
            "healthcare_strain_score": ass.healthcare_strain_score,
            "transmission_index": ass.transmission_index
        })

    RedisCache.set(cache_key, response_list, 300)
    return response_list


@router.get("/country/{code}", response_model=List[RiskResponse])
def get_country_risk_history(code: str, db: Session = Depends(get_db)):
    """
    Fetches the historical risk assessment record (up to 30 days) for a specific country.
    Powers timeline scrubbers and individual dashboard graphs.
    """
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country ISO code '{code}' not registered in WHO command system."
        )

    assessments = db.query(RiskAssessment).filter(
        RiskAssessment.country_id == country.id
    ).order_by(
        RiskAssessment.date.asc()
    ).all()

    response_list = []
    for ass in assessments:
        response_list.append(RiskResponse(
            id=ass.id,
            country_code=country.code,
            country_name=country.name,
            date=ass.date,
            overall_risk_score=ass.overall_risk_score,
            travel_risk_score=ass.travel_risk_score,
            healthcare_strain_score=ass.healthcare_strain_score,
            transmission_index=ass.transmission_index
        ))
    return response_list


@router.post("/calculate", response_model=ReevaluationSummary, status_code=status.HTTP_201_CREATED)
def trigger_risk_calculation(
    request: CalculateRiskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin", "analyst"]))
):
    """
    Forces immediate re-evaluation and recalculation of risk profiles for specified criteria.
    Requires operator clearance level.
    """
    eval_date = request.target_date if request.target_date else dt_date(2026, 5, 30)
    processed_count = 0

    if request.country_code:
        # Validate country code exists
        country = db.query(Country).filter(Country.code == request.country_code.upper()).first()
        if not country:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid country ISO code '{request.country_code}'."
            )
        
        res = RiskAssessmentService.evaluate_country_risk(db, request.country_code, eval_date)
        if res:
            processed_count = 1
    else:
        processed_count = RiskAssessmentService.evaluate_all_countries(db, eval_date)

    if processed_count == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Risk re-evaluation ran but no rows were updated. Verify daily metric registries exist."
        )

    return ReevaluationSummary(
        status="SUCCESS",
        countries_processed=processed_count,
        timestamp=datetime.now()
    )
