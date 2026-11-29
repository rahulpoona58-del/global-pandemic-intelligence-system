from datetime import date
from typing import List
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session, joinedload

from backend.database.models import Country, Mutation
from backend.database.session import get_db

router = APIRouter(prefix="/api/mutations", tags=["Pathogen Genomic Mutation Intelligence"])


class MutationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    country_code: str
    country_name: str
    variant_name: str
    lineage: str
    first_detected_date: date
    transmission_increase_pct: float
    immune_evasion_score: float
    severity_multiplier: float


@router.get("", response_model=List[MutationResponse])
def get_all_mutations(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum mutation records to return"),
    db: Session = Depends(get_db),
):
    """Retrieves sequenced pathogen genomic mutation records across global sectors."""
    mutations = (
        db.query(Mutation)
        .options(joinedload(Mutation.country))
        .order_by(Mutation.first_detected_date.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        MutationResponse(
            id=m.id,
            country_code=m.country.code,
            country_name=m.country.name,
            variant_name=m.variant_name,
            lineage=m.lineage,
            first_detected_date=m.first_detected_date,
            transmission_increase_pct=m.transmission_increase_pct,
            immune_evasion_score=m.immune_evasion_score,
            severity_multiplier=m.severity_multiplier,
        )
        for m in mutations
    ]


@router.get("/lineage/{lineage}", response_model=List[MutationResponse])
def get_mutations_by_lineage(
    lineage: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum records to return"),
    db: Session = Depends(get_db),
):
    """Queries sequenced genomic mutation records by specific lineage identifier."""
    mutations = (
        db.query(Mutation)
        .options(joinedload(Mutation.country))
        .filter(Mutation.lineage == lineage)
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        MutationResponse(
            id=m.id,
            country_code=m.country.code,
            country_name=m.country.name,
            variant_name=m.variant_name,
            lineage=m.lineage,
            first_detected_date=m.first_detected_date,
            transmission_increase_pct=m.transmission_increase_pct,
            immune_evasion_score=m.immune_evasion_score,
            severity_multiplier=m.severity_multiplier,
        )
        for m in mutations
    ]


@router.get("/{country_code}", response_model=List[MutationResponse])
def get_mutations_by_country(
    country_code: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum records to return"),
    db: Session = Depends(get_db),
):
    """Queries genomic mutation records sequenced in a specific country."""
    country = db.query(Country).filter(Country.code == country_code.upper()).first()
    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country sector code '{country_code}' not found.",
        )
    mutations = (
        db.query(Mutation)
        .filter(Mutation.country_id == country.id)
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        MutationResponse(
            id=m.id,
            country_code=country.code,
            country_name=country.name,
            variant_name=m.variant_name,
            lineage=m.lineage,
            first_detected_date=m.first_detected_date,
            transmission_increase_pct=m.transmission_increase_pct,
            immune_evasion_score=m.immune_evasion_score,
            severity_multiplier=m.severity_multiplier,
        )
        for m in mutations
    ]
