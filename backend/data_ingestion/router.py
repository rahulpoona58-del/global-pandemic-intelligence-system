"""
API routes for Data Ingestion observability, Data Freshness Monitoring,
Audit History, Normalized Multi-Disease Records, and Manual Sync Triggers.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session, joinedload

from backend.auth.deps import RoleChecker
from backend.data_ingestion.freshness import compute_source_freshness
from backend.data_ingestion.scheduler import global_scheduler
from backend.database.models import IngestionHistory, IntelligenceSource, PublicHealthRecord, User
from backend.database.session import get_db

router = APIRouter(prefix="/api/ingestion", tags=["Data Ingestion & Freshness Monitoring"])
allow_admin = RoleChecker(["admin", "administrator"])


class IngestionHistoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_name: str
    source_type: str
    source_url: Optional[str] = None
    ingested_at: datetime
    status: str
    records_count: int
    records_skipped_duplicates: int
    records_rejected_validation: int
    latest_observation_date: Optional[date] = None
    duration_ms: Optional[float] = None
    error_message: Optional[str] = None


class PublicHealthRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_name: str
    source_url: Optional[str] = None
    collected_at: datetime
    observation_date: date
    observation_granularity: str
    country_code: Optional[str] = None
    country_or_region: str
    disease: str
    pathogen: Optional[str] = None
    new_cases: Optional[int] = None
    cumulative_cases: Optional[int] = None
    active_cases: Optional[int] = None
    new_deaths: Optional[int] = None
    cumulative_deaths: Optional[int] = None
    recovered_cases: Optional[int] = None
    people_vaccinated: Optional[int] = None
    icu_patients: Optional[int] = None
    transmission_rate: Optional[float] = None


@router.get("/status", response_model=Dict[str, Any])
@router.get("/freshness", response_model=Dict[str, Any])
def get_data_freshness_status(
    stale_threshold_hours: float = Query(48.0, ge=1.0, le=720.0, description="Freshness threshold in hours"),
    db: Session = Depends(get_db),
):
    """
    Returns live source availability and data freshness monitoring across all registered health datasets.
    When a source is unavailable or rate-limited, explicitly surfaces the last successful update timestamp
    and error detail without masking failures.
    """
    freshness = compute_source_freshness(db, stale_threshold_hours=stale_threshold_hours)
    freshness["scheduler_running"] = global_scheduler.is_running
    freshness["scheduler_telemetry"] = {
        k: v
        for k, v in global_scheduler.telemetry.items()
        if k != "freshness_summary"
    }
    return freshness


@router.get("/history", response_model=List[IngestionHistoryItemResponse])
def get_ingestion_history(
    source_name: Optional[str] = Query(None, description="Filter by source name"),
    status: Optional[str] = Query(None, description="Filter by run status (SUCCESS, UNAVAILABLE, RATE_LIMITED, FAILED)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Retrieves paginated ETL run history logs with duplicate/validation rejection counts."""
    query = db.query(IngestionHistory).options(joinedload(IngestionHistory.source)).join(IngestionHistory.source)
    if source_name:
        query = query.filter(IntelligenceSource.name.ilike(f"%{source_name.strip()}%"))
    if status:
        query = query.filter(IngestionHistory.status == status.strip().upper())

    rows = query.order_by(IngestionHistory.ingested_at.desc()).offset(skip).limit(limit).all()
    return [
        IngestionHistoryItemResponse(
            id=row.id,
            source_name=row.source.name,
            source_type=row.source.source_type,
            source_url=row.source_url or row.source.url,
            ingested_at=row.ingested_at,
            status=row.status,
            records_count=row.records_count,
            records_skipped_duplicates=row.records_skipped_duplicates,
            records_rejected_validation=row.records_rejected_validation,
            latest_observation_date=row.latest_observation_date,
            duration_ms=row.duration_ms,
            error_message=row.error_message,
        )
        for row in rows
    ]


@router.get("/records", response_model=List[PublicHealthRecordResponse])
def get_public_health_records(
    disease: Optional[str] = Query(None, description="Filter by normalized disease name"),
    country_code: Optional[str] = Query(None, description="Filter by ISO-3 country code"),
    source_name: Optional[str] = Query(None, description="Filter by source name"),
    start_date: Optional[date] = Query(None, description="Minimum observation date"),
    end_date: Optional[date] = Query(None, description="Maximum observation date"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """
    Queries normalized public health records retaining source provenance, collection timestamp,
    observation date, country/region, disease, and case/mortality metrics.
    """
    query = db.query(PublicHealthRecord)
    if disease:
        query = query.filter(PublicHealthRecord.disease.ilike(f"%{disease.strip()}%"))
    if country_code:
        query = query.filter(PublicHealthRecord.country_code == country_code.strip().upper())
    if source_name:
        query = query.filter(PublicHealthRecord.source_name.ilike(f"%{source_name.strip()}%"))
    if start_date:
        query = query.filter(PublicHealthRecord.observation_date >= start_date)
    if end_date:
        query = query.filter(PublicHealthRecord.observation_date <= end_date)

    return (
        query.order_by(PublicHealthRecord.observation_date.desc(), PublicHealthRecord.collected_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post("/run", response_model=Dict[str, Any])
async def trigger_ingestion_pipeline(
    current_user: User = Depends(allow_admin),
):
    """
    Protected Admin Route. Executes an immediate synchronization pass across all configured
    public health sources (WHO, OWID, CDC) and returns updated freshness metrics.
    """
    result = await global_scheduler.run_pipeline()
    return {
        "triggered_by": current_user.email,
        **result,
    }
