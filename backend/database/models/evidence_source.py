import uuid
from sqlalchemy import String, Text, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class EvidenceSource(Base, AuditMixin):
    """
    Individual evidence sources collected from authoritative providers (WHO, CDC, etc.)
    used to confirm or challenge an extracted disease report claim.
    """
    __tablename__ = "evidence_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    verification_result_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("verification_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    provider_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True) # WHO, CDC, GOV, RESEARCH, NEWS
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    claim_supported: Mapped[bool] = mapped_column(Boolean(), default=True, nullable=False) # True = Supporting, False = Conflicting
    snippet: Mapped[str | None] = mapped_column(Text(), nullable=True)

    # Relationships
    verification_result = relationship("VerificationResult", back_populates="evidence_sources")

    def __repr__(self) -> str:
        return f"<EvidenceSource Provider={self.provider_name} Supported={self.claim_supported}>"
