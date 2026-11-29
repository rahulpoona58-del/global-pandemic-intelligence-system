"""
Evidence-Based AI Pandemic Advisor API Router.
Preserves existing `/api/advisor`, `/api/advisor/sector/{code}`, and `/api/advisor/chat` contracts
while adding structured source citations, data freshness timestamps, observed-vs-predicted flags,
active LLM provider reporting (without leaking secrets), and non-medical notices.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.ai_advisor.extractor import ContextExtractor
from backend.ai_advisor.generator import ADVISOR_MEDICAL_NOTICE, RAGResponseGenerator
from backend.ai_advisor.providers import get_configured_llm_provider
from backend.ai_advisor.retriever import TFIDFRetriever
from backend.auth.deps import get_current_user
from backend.database.models import User
from backend.database.session import get_db
from backend.services.advisor_engine import AdvisorEngine

logger = logging.getLogger("AIAdvisorRouter")

router = APIRouter(prefix="/api/advisor", tags=["EOC AI Pandemic Advisor"])


class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Natural language query, e.g. Explain USA risk score or Summarize latest outbreaks.",
    )


class RAGSource(BaseModel):
    text: str
    metadata: Dict[str, Any]
    relevance_score: float


class SourceCitation(BaseModel):
    source_name: str
    source_url: Optional[str] = None
    data_classification: str = "OBSERVED"
    last_updated: Optional[str] = None
    relevance_score: Optional[float] = None


class ChatResponse(BaseModel):
    query: str
    response: str
    sources: List[RAGSource]
    citations: List[SourceCitation] = Field(default_factory=list)
    data_last_updated: Optional[str] = None
    provider_used: str = "local_grounded_engine"
    fallback_reason: Optional[str] = None
    medically_validated: bool = False
    disclaimer: str = ADVISOR_MEDICAL_NOTICE


class AdvisorSectorResponse(BaseModel):
    success: bool
    country_name: str
    country_code: str
    phase: str
    threat_status: str
    risk_score: float
    stress_index: float
    recommendations: List[str]
    insights: List[str]
    markdown: str


class AdvisorStatusResponse(BaseModel):
    status: str
    engine: str
    llm_provider: str
    llm_configured: bool
    indexed_documents: int
    data_last_updated: Optional[str] = None
    available_diseases: List[str] = Field(default_factory=list)
    medically_validated: bool = False
    disclaimer: str = ADVISOR_MEDICAL_NOTICE
    endpoints: List[str]


@router.get("", response_model=AdvisorStatusResponse)
def get_advisor_status(db: Session = Depends(get_db)):
    """Reports AI Advisor operational status, configured LLM mode (without secrets), and data freshness."""
    documents = ContextExtractor.extract_all_documents(db)
    freshness = ContextExtractor.get_last_updated_summary(db)
    provider = get_configured_llm_provider()
    last_updated = (
        freshness.get("last_successful_ingestion")
        or freshness.get("latest_observed_telemetry_date")
    )
    return AdvisorStatusResponse(
        status="READY",
        engine="Evidence-Grounded TF-IDF RAG + Pluggable LLM Provider",
        llm_provider=provider.provider_name,
        llm_configured=provider.provider_name != "local_grounded_engine" and provider.is_configured(),
        indexed_documents=len(documents),
        data_last_updated=last_updated,
        available_diseases=freshness.get("available_diseases", []),
        medically_validated=False,
        disclaimer=ADVISOR_MEDICAL_NOTICE,
        endpoints=["/api/advisor/chat", "/api/advisor/sector/{code}"],
    )


@router.get("/sector/{code}", response_model=AdvisorSectorResponse)
def get_pandemic_advisor_plan(code: str, db: Session = Depends(get_db)):
    """
    Generates WHO-grade tactical intervention policies for a country
    based on persisted database telemetry and healthcare capacity indices.
    """
    result = AdvisorEngine.generate_intervention_plan(db, code)
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result.get("error", "Advisor evaluation failed."),
        )
    return AdvisorSectorResponse(**result)


@router.post("/chat", response_model=ChatResponse)
def execute_rag_chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Protected Route. Executes an evidence-grounded RAG pipeline over persisted surveillance,
    risk, healthcare capacity, anomaly, and forecasting data. Safely handles failures without
    exposing secrets or fabricating outbreak statistics.
    """
    cleaned_query = request.query.strip()
    if not cleaned_query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The chat query cannot be empty.",
        )

    try:
        documents = ContextExtractor.extract_all_documents(db)
        sources = TFIDFRetriever.retrieve(
            query=cleaned_query,
            documents=documents,
            top_k=5,
        )
        generated = RAGResponseGenerator.generate_structured_response(
            db=db,
            query=cleaned_query,
            retrieved_sources=sources,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("AI Advisor processing error: %s", type(exc).__name__, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI Pandemic Advisor encountered a temporary backend retrieval error. Please retry.",
        ) from exc

    pydantic_sources = [
        RAGSource(
            text=src["text"],
            metadata=src["metadata"],
            relevance_score=src["relevance_score"],
        )
        for src in sources
    ]
    pydantic_citations = [SourceCitation(**c) for c in generated.get("citations", [])]

    return ChatResponse(
        query=cleaned_query,
        response=generated["response"],
        sources=pydantic_sources,
        citations=pydantic_citations,
        data_last_updated=generated.get("data_last_updated"),
        provider_used=generated.get("provider_used", "local_grounded_engine"),
        fallback_reason=generated.get("fallback_reason"),
        medically_validated=False,
        disclaimer=ADVISOR_MEDICAL_NOTICE,
    )
