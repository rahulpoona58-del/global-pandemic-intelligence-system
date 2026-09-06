import uuid
from sqlalchemy import ForeignKey, String, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class EvidenceLink(Base, AuditMixin):
    """
    Connects a specific claim to external intelligence sources with weights.
    """
    __tablename__ = "evidence_links"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    claim_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("claims.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("intelligence_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    snippet: Mapped[str | None] = mapped_column(Text(), nullable=True)
    relationship_type: Mapped[str] = mapped_column(String(50), nullable=False)  # SUPPORTING, CONFLICTING
    confidence_weight: Mapped[float] = mapped_column(Float(), default=0.0, nullable=False)

    # Relationships
    claim = relationship("Claim", back_populates="evidence_links")
    source = relationship("IntelligenceSource", back_populates="evidence_links")

    def __repr__(self) -> str:
        return f"<EvidenceLink ClaimID={self.claim_id} SourceID={self.source_id} Type={self.relationship_type}>"
