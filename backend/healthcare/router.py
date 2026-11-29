from datetime import date as dt_date
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session, joinedload

from backend.auth.deps import RoleChecker
from backend.database.models import Country, HealthcareCapacity, User
from backend.database.session import get_db
from backend.healthcare.service import HealthcareCapacityService
from backend.services.cache import RedisCache

router = APIRouter(prefix="/api/healthcare", tags=["Healthcare Capacity Monitor"])


class HealthcareCapacityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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


class UpdateCapacityRequest(BaseModel):
    country_code: str = Field(..., min_length=3, max_length=3, description="ISO-3 alpha country code, e.g. USA")
    date: Optional[dt_date] = Field(None, description="Date for the capacity entry. Defaults to latest baseline date.")
    total_icu_beds: int = Field(..., gt=0, description="Total ICU beds configuration")
    occupied_icu_beds: int = Field(..., ge=0, description="Currently occupied beds count")
    ventilator_utilization_rate: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Ratio of occupied beds utilizing ventilators (0.0 to 1.0)",
    )
    ppe_supply_days: Optional[int] = Field(None, ge=0, description="Active inventory protective gear days reserve")
    healthcare_workers_infected: int = Field(0, ge=0, description="Active workforce quarantines / infection count")


def _resolve_latest_capacity_date(db: Session, target_date: Optional[dt_date]) -> dt_date:
    if target_date:
        return target_date
    latest_row = db.query(HealthcareCapacity.date).order_by(HealthcareCapacity.date.desc()).first()
    return latest_row[0] if latest_row else dt_date(2026, 5, 30)


@router.get("", response_model=List[HealthcareCapacityResponse])
@router.get("/global", response_model=List[HealthcareCapacityResponse])
def get_global_capacity_status(
    target_date: Optional[dt_date] = Query(None, description="Target UTC date (YYYY-MM-DD)"),
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum records to return"),
    db: Session = Depends(get_db),
):
    """
    Fetches the healthcare capacity matrix across registered countries for a target date
    (defaults to the latest available capacity telemetry date).
    """
    resolved_date = _resolve_latest_capacity_date(db, target_date)
    cache_key = f"healthcare:global:{resolved_date.isoformat()}:{skip}:{limit}"
    cached = RedisCache.get(cache_key)
    if cached is not None:
        return cached

    capacity_records = (
        db.query(HealthcareCapacity)
        .options(joinedload(HealthcareCapacity.country))
        .filter(HealthcareCapacity.date == resolved_date)
        .order_by(HealthcareCapacity.hospital_stress_index.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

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
            "hospital_stress_index": rec.hospital_stress_index,
        })

    RedisCache.set(cache_key, response_list, 300)
    return response_list


@router.get("/country/{code}", response_model=List[HealthcareCapacityResponse])
def get_country_capacity_history(
    code: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum records to return"),
    db: Session = Depends(get_db),
):
    """
    Fetches historical healthcare capacity telemetry for a specific country.
    """
    country = db.query(Country).filter(Country.code == code.upper()).first()
    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country ISO code '{code}' not registered in WHO command system.",
        )

    records = (
        db.query(HealthcareCapacity)
        .filter(HealthcareCapacity.country_id == country.id)
        .order_by(HealthcareCapacity.date.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    response_list = []
    for rec in records:
        occupancy_rate = (rec.occupied_icu_beds / rec.total_icu_beds * 100.0) if rec.total_icu_beds > 0 else 0.0
        response_list.append(
            HealthcareCapacityResponse(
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
                hospital_stress_index=rec.hospital_stress_index,
            )
        )
    return response_list


@router.post("/update", response_model=HealthcareCapacityResponse, status_code=status.HTTP_201_CREATED)
def update_capacity_telemetry(
    request: UpdateCapacityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker(["admin", "analyst"])),
):
    """
    Updates or registers new healthcare capacity telemetry metrics for a given day.
    Calculates the composite hospital stress index dynamically.
    """
    eval_date = _resolve_latest_capacity_date(db, request.date)

    if request.occupied_icu_beds > request.total_icu_beds:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Occupied beds count cannot exceed configured total beds capacity limits.",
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
            healthcare_workers_infected=request.healthcare_workers_infected,
        )

        RedisCache.delete_pattern("healthcare:global:")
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
            hospital_stress_index=record.hospital_stress_index,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
