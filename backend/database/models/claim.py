import uuid
from datetime import datetime, timezone
from sqlalchemy import ForeignKey, String, Text, Float, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class Claim(Base, AuditMixin):
    """
    Extracted disease claims from intelligence documents or reports.
    """
    __tablename__ = "claims"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    disease_event_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("disease_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    text: Mapped[str] = mapped_column(Text(), nullable=False)
    source: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="UNVERIFIED", nullable=False, index=True)  # CONFIRMED, LIKELY_TRUE, UNVERIFIED, CONFLICTING_EVIDENCE, LIKELY_FALSE
    confidence_score: Mapped[float] = mapped_column(Float(), default=0.0, nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationships
    disease_event = relationship("DiseaseEvent", back_populates="claims")
    evidence_links = relationship("EvidenceLink", back_populates="claim", cascade="all, delete-orphan")
    investigations = relationship("Investigation", back_populates="claim")

    def __repr__(self) -> str:
        return f"<Claim ID={self.id} Status={self.status} Confidence={self.confidence_score}>"
