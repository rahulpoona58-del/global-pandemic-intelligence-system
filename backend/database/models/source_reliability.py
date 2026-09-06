import uuid
from datetime import datetime, timezone
from sqlalchemy import ForeignKey, Float, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class SourceReliability(Base, AuditMixin):
    """
    Tracks and records historical source reliability scores and verify claims count.
    """
    __tablename__ = "source_reliability"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("intelligence_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    historical_score: Mapped[float] = mapped_column(Float(), default=1.0, nullable=False)
    claims_checked: Mapped[int] = mapped_column(Integer(), default=0, nullable=False)
    claims_verified: Mapped[int] = mapped_column(Integer(), default=0, nullable=False)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationships
    source = relationship("IntelligenceSource", back_populates="reliability_history")

    def __repr__(self) -> str:
        return f"<SourceReliability SourceID={self.source_id} Score={self.historical_score}>"
