import uuid
from sqlalchemy import String, Float, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class IntelligenceSource(Base, AuditMixin):
    """
    Monitored intelligence source registry (WHO, CDC, Gov health portals, research databases, news).
    """
    __tablename__ = "intelligence_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # WHO, CDC, GOV, RESEARCH, NEWS
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reliability_score: Mapped[float] = mapped_column(Float(), default=1.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean(), default=True, nullable=False)

    # Relationships
    reliability_history = relationship("SourceReliability", back_populates="source", cascade="all, delete-orphan")
    ingestion_logs = relationship("IngestionHistory", back_populates="source", cascade="all, delete-orphan")
    disease_events = relationship("DiseaseEvent", back_populates="source")
    evidence_links = relationship("EvidenceLink", back_populates="source")

    def __repr__(self) -> str:
        return f"<IntelligenceSource Name={self.name} Type={self.source_type} Reliability={self.reliability_score}>"
