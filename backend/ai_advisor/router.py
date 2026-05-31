from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Dict, Any

from backend.database.session import get_db
from backend.database.models import User
from backend.auth.deps import get_current_user
from backend.ai_advisor.extractor import ContextExtractor
from backend.ai_advisor.retriever import TFIDFRetriever
from backend.ai_advisor.generator import RAGResponseGenerator

router = APIRouter(prefix="/api/advisor", tags=["EOC AI Pandemic Advisor"])

# Pydantic validation schemas
class ChatRequest(BaseModel):
    query: str = Field(..., description="Natural language query, e.g. Why is Brazil risk increasing?")

class RAGSource(BaseModel):
    text: str
    metadata: Dict[str, Any]
    relevance_score: float

class ChatResponse(BaseModel):
    query: str
    response: str
    sources: List[RAGSource]


@router.post("/chat", response_model=ChatResponse)
def execute_rag_chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Protected Route. Executes a conversational RAG pipeline:
    1. Extracts real-time text chunks from PostgreSQL.
    2. Runs semantic TF-IDF Cosine Similarity calculations to identify top-3 sources.
    3. Fuses the context in a prompt and generates a high-fidelity Markdown EOC report.
    """
    if not request.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The chat query cannot be empty."
        )

    try:
        # 1. Extract context chunks
        documents = ContextExtractor.extract_all_documents(db)

        # 2. Retrieve top-3 most relevant chunks
        sources = TFIDFRetriever.retrieve(
            query=request.query,
            documents=documents,
            top_k=3
        )

        # 3. Generate response
        response_text = RAGResponseGenerator.generate_response(
            db=db,
            query=request.query,
            retrieved_sources=sources
        )

        # 4. Map sources to pydantic model schema
        pydantic_sources = [
            RAGSource(
                text=src["text"],
                metadata=src["metadata"],
                relevance_score=src["relevance_score"]
            )
            for src in sources
        ]

        return ChatResponse(
            query=request.query,
            response=response_text,
            sources=pydantic_sources
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG Engine failed during execution: {str(e)}"
        )
