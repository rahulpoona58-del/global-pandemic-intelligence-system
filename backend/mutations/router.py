from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
import uuid
from datetime import date

from backend.database.session import get_db
from backend.database.models import Country, Mutation

router = APIRouter(prefix="/api/mutations", tags=["Pathogen Genomic Mutation Intelligence"])

# Pydantic Schemas
class MutationResponse(BaseModel):
    id: uuid.UUID
    country_code: str
    country_name: str
    variant_name: str
    lineage: str
    first_detected_date: date
    transmission_increase_pct: float
    immune_evasion_score: float
    severity_multiplier: float

    class Config:
        from_attributes = True

@router.get("", response_model=List[MutationResponse])
def get_all_mutations(db: Session = Depends(get_db)):
    """
    Retrieves all sequenced pathogen genomic mutation records across all global sectors.
    """
    mutations = db.query(Mutation).join(Mutation.country).all()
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
            severity_multiplier=m.severity_multiplier
        )
        for m in mutations
    ]

@router.get("/lineage/{lineage}", response_model=List[MutationResponse])
def get_mutations_by_lineage(lineage: str, db: Session = Depends(get_db)):
    """
    Queries sequenced genomic mutation records by specific lineage identifier (e.g. BA.6.12).
    """
    mutations = db.query(Mutation).join(Mutation.country).filter(Mutation.lineage == lineage).all()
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
            severity_multiplier=m.severity_multiplier
        )
        for m in mutations
    ]

@router.get("/{country_code}", response_model=List[MutationResponse])
def get_mutations_by_country(country_code: str, db: Session = Depends(get_db)):
    """
    Queries genomic mutation records sequenced in a specific country.
    """
    country = db.query(Country).filter(Country.code == country_code.upper()).first()
    if not country:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Country sector code '{country_code}' not found."
        )
    mutations = db.query(Mutation).filter(Mutation.country_id == country.id).all()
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
            severity_multiplier=m.severity_multiplier
        )
        for m in mutations
    ]
