from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import date as dt_date, datetime
from typing import List, Optional
import uuid

from backend.database.session import get_db
from backend.database.models import Country, HealthcareCapacity, User
from backend.auth.deps import RoleChecker
from backend.healthcare.service import HealthcareCapacityService
from backend.services.cache import RedisCache

router = APIRouter(prefix="/api/healthcare", tags=["Healthcare Capacity Monitor"])

# Pydantic Schemas for Requests and Responses
class HealthcareCapacityResponse(BaseModel):
    id: uuid.UUID
    country_code: str
    country_name: str
    date: dt_date
    total_icu_beds: int
    occupied_icu_beds: int
    occupancy_rate: float
    ventilator_utilization_rate: float
    ppe_supply_days: Optional[int]
    healthcare_workers_infected: int
    hospital_stress_index: float

    class Config:
        from_attributes = True

class UpdateCapacityRequest(BaseModel):
    country_code: str = Field(..., description="ISO-3 alpha country code, e.g. USA")
    date: Optional[dt_date] = Field(None, description="Date for the capacity entry. Defaults to today.")
    total_icu_beds: int = Field(..., gt=0, description="Total ICU beds configuration")
    occupied_icu_beds: int = Field(..., ge=0, description="Currently occupied beds count")
    ventilator_utilization_rate: float = Field(..., ge=0.0, le=1.0, description="Ratio of occupied beds utilizing ventilators (0.0 to 1.0)")
    ppe_supply_days: Optional[int] = Field(None, ge=0, description="Active inventory protective gear days reserve")
    healthcare_workers_infected: int = Field(0, ge=0, description="Active workforce quarantines / infection count")

@router.get("/global", response_model=List[HealthcareCapacityResponse])
def get_global_capacity_status(
    target_date: Optional[dt_date] = None,
    db: Session = Depends(get_db)
):
    """
    Fetches the healthcare capacity matrix for all countries for a specific date
    (defaults to the system operational baseline: 2026-05-30).
    Used to drive real-time command center alerts and regional load status overlays.
    """
    if not target_date:
        target_date = dt_date(2026, 5, 30)

    cache_key = f"healthcare:global:{target_date.isoformat()}"
    cached = RedisCache.get(cache_key)
    if cached is not None:
        return cached

    capacity_records = db.query(HealthcareCapacity).join(
        Country, HealthcareCapacity.country_id == Country.id
    ).filter(
        HealthcareCapacity.date == target_date
    ).all()

    response_list = []
    for rec in capacity_records:
        occupancy_rate = (rec.occupied_icu_beds / rec.total_icu_beds * 100.0) if rec.total_icu_beds > 0 else 0.0
        response_list.append({
            "id": str(rec.id),
            "country_code": rec.country.code,
            "country_name": rec.country.name,
            "date": rec.date.isoformat(),
            "total_icu_beds": rec.total_icu_beds,
            "occupied_icu_beds": rec.occupied_icu_beds,
            "occupancy_rate": round(occupancy_rate, 2),
            "ventilator_utilization_rate": rec.ventilator_utilization_rate,
            "ppe_supply_days": rec.ppe_supply_days,
            "healthcare_workers_infected": rec.healthcare_workers_infected,
            "hospital_stress_index": rec.hospital_stress_index
        })

    RedisCache.set(cache_key, response_list, 300)
    return response_list

@router.get("/country/{code}", response_model=List[HealthcareCapacityResponse])
def get_country_capacity_history(
    code: str,
    limit: Optional[int] = 30,
    db: Session = Depends(get_db)
):
    """
    Fetches historical capacity telemetry (default 30 days) for a specific country.
    Powers the command center's real-time dials and capacity trends.
    """
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country ISO code '{code}' not registered in WHO command system."
        )

    records = HealthcareCapacityService.get_history(db, code, limit=limit)

    response_list = []
    for rec in records:
        occupancy_rate = (rec.occupied_icu_beds / rec.total_icu_beds * 100.0) if rec.total_icu_beds > 0 else 0.0
        response_list.append(HealthcareCapacityResponse(
            id=rec.id,
            country_code=country.code,
            country_name=country.name,
            date=rec.date,
            total_icu_beds=rec.total_icu_beds,
            occupied_icu_beds=rec.occupied_icu_beds,
            occupancy_rate=round(occupancy_rate, 2),
            ventilator_utilization_rate=rec.ventilator_utilization_rate,
            ppe_supply_days=rec.ppe_supply_days,
            healthcare_workers_infected=rec.healthcare_workers_infected,
            hospital_stress_index=rec.hospital_stress_index
        ))
    return response_list

@router.post("/update", response_model=HealthcareCapacityResponse, status_code=status.HTTP_201_CREATED)
def update_capacity_telemetry(
    request: UpdateCapacityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin", "analyst"]))
):
    """
    Updates or registers new healthcare capacity telemetry metrics for a given day.
    Calculates the composite hospital stress index dynamically.
    """
    eval_date = request.date if request.date else dt_date(2026, 5, 30)

    if request.occupied_icu_beds > request.total_icu_beds:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Occupied beds count cannot exceed configured total beds capacity limits."
        )

    try:
        record = HealthcareCapacityService.update_capacity_metrics(
            db=db,
            country_code=request.country_code,
            assessment_date=eval_date,
            total_icu_beds=request.total_icu_beds,
            occupied_icu_beds=request.occupied_icu_beds,
            ventilator_utilization_rate=request.ventilator_utilization_rate,
            ppe_supply_days=request.ppe_supply_days,
            healthcare_workers_infected=request.healthcare_workers_infected
        )
        
        occupancy_rate = (record.occupied_icu_beds / record.total_icu_beds * 100.0) if record.total_icu_beds > 0 else 0.0
        return HealthcareCapacityResponse(
            id=record.id,
            country_code=request.country_code.upper(),
            country_name=record.country.name,
            date=record.date,
            total_icu_beds=record.total_icu_beds,
            occupied_icu_beds=record.occupied_icu_beds,
            occupancy_rate=round(occupancy_rate, 2),
            ventilator_utilization_rate=record.ventilator_utilization_rate,
            ppe_supply_days=record.ppe_supply_days,
            healthcare_workers_infected=record.healthcare_workers_infected,
            hospital_stress_index=record.hospital_stress_index
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
