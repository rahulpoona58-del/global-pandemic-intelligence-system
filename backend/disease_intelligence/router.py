from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import uuid
from datetime import datetime

from backend.database.session import get_db
from backend.database.models import NewsReport, VerificationResult, EvidenceSource, VerificationHistory
from backend.services.verification_engine import VerificationEngine

router = APIRouter(tags=["Disease Intelligence & Verification Platform"])

# Pydantic Response Schemas
class NewsReportResponse(BaseModel):
    id: uuid.UUID
    title: str
    content: str
    disease: Optional[str] = None
    pathogen: Optional[str] = None
    country: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None
    publication_date: datetime
    report_date: Optional[datetime] = None
    reported_cases: Optional[int] = None
    reported_deaths: Optional[int] = None
    source: str
    url: Optional[str] = None
    language: str

    class Config:
        from_attributes = True

class EvidenceSourceResponse(BaseModel):
    provider_name: str
    source_url: Optional[str] = None
    claim_supported: bool
    snippet: Optional[str] = None

    class Config:
        from_attributes = True

class VerificationResultResponse(BaseModel):
    id: uuid.UUID
    news_report_id: uuid.UUID
    status: str
    confidence_score: float
    evidence_summary: str
    reasoning: str
    evidence_sources: List[EvidenceSourceResponse]

    class Config:
        from_attributes = True

class VerificationHistoryResponse(BaseModel):
    id: uuid.UUID
    news_report_id: uuid.UUID
    status: str
    confidence_score: float
    reasoning: str
    triggered_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Request Schema
class VerifyRequest(BaseModel):
    news_report_id: uuid.UUID

@router.get("/api/news", response_model=List[NewsReportResponse])
def get_news_reports(db: Session = Depends(get_db)):
    """
    Retrieves all ingested disease intelligence reports.
    If the database is empty, seeds default verified records.
    """
    count = db.query(NewsReport).count()
    if count == 0:
        from backend.services.news_ingestion import NewsIngestionService, DefaultNewsFeedProvider
        NewsIngestionService.ingest_from_providers(db, [DefaultNewsFeedProvider()])
    
    reports = db.query(NewsReport).order_by(NewsReport.publication_date.desc()).all()
    return reports

@router.get("/api/news/{id}", response_model=NewsReportResponse)
def get_news_report(id: uuid.UUID, db: Session = Depends(get_db)):
    """
    Retrieves details of a specific ingested news report by UUID.
    """
    report = db.query(NewsReport).filter(NewsReport.id == id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"News report with ID '{id}' not found."
        )
    return report

@router.post("/api/verify", response_model=VerificationResultResponse, status_code=status.HTTP_200_OK)
def verify_news_report(req: VerifyRequest, db: Session = Depends(get_db)):
    """
    Runs the verification cycle against a specific news report.
    Pulls structured claims, gathers authoritative evidence, and writes results to the ledger.
    """
    report = db.query(NewsReport).filter(NewsReport.id == req.news_report_id).first()
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"News report with ID '{req.news_report_id}' not found."
        )

    # 1. Run Verification Engine
    engine = VerificationEngine()
    eval_result = engine.verify_report(report.title, report.content)

    # 2. Check for existing verification result to overwrite, maintaining 1-to-1 mapping
    existing_result = db.query(VerificationResult).filter(VerificationResult.news_report_id == report.id).first()
    if existing_result:
        db.delete(existing_result)
        db.commit()

    # 3. Create VerificationResult record
    verification_result = VerificationResult(
        news_report_id=report.id,
        status=eval_result["status"],
        confidence_score=eval_result["confidence_score"],
        evidence_summary=eval_result["provider_summary"],
        reasoning=eval_result["reasoning"]
    )
    db.add(verification_result)
    db.flush()  # Gain UUID

    # 4. Create EvidenceSource records
    for ev in eval_result["supporting_evidence"] + eval_result["conflicting_evidence"]:
        evidence_source = EvidenceSource(
            verification_result_id=verification_result.id,
            provider_name=ev["provider_name"],
            source_url=ev.get("source_url"),
            claim_supported=ev["claim_supported"],
            snippet=ev.get("snippet")
        )
        db.add(evidence_source)

    # 5. Write to audit verification history log
    history_record = VerificationHistory(
        news_report_id=report.id,
        status=eval_result["status"],
        confidence_score=eval_result["confidence_score"],
        reasoning=eval_result["reasoning"],
        triggered_by="system"
    )
    db.add(history_record)
    
    db.commit()
    db.refresh(verification_result)
    return verification_result

@router.get("/api/verification/history", response_model=List[VerificationHistoryResponse])
def get_verification_history(db: Session = Depends(get_db)):
    """
    Retrieves the entire verification audit log history.
    """
    history = db.query(VerificationHistory).order_by(VerificationHistory.created_at.desc()).all()
    return history

@router.get("/api/verification/{id}", response_model=VerificationResultResponse)
def get_verification_result(id: uuid.UUID, db: Session = Depends(get_db)):
    """
    Retrieves the verification result by ID or by news report ID.
    """
    # Try querying by verification result ID first
    result = db.query(VerificationResult).filter(VerificationResult.id == id).first()
    if not result:
        # Fallback query by news report ID
        result = db.query(VerificationResult).filter(VerificationResult.news_report_id == id).first()
        
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification result matching identifier '{id}' not found."
        )
    return result
