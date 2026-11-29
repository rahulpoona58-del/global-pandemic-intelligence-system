import uuid
from datetime import date, datetime, timezone
from sqlalchemy import ForeignKey, String, Integer, Float, Text, Date, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class IngestionHistory(Base, AuditMixin):
    """
    Logs ETL data injection cycles status and records ingest counts.
    """
    __tablename__ = "ingestion_history"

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
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )
    status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)  # SUCCESS, PARTIAL, RATE_LIMITED, UNAVAILABLE, FAILED
    records_count: Mapped[int] = mapped_column(Integer(), default=0, nullable=False)
    records_skipped_duplicates: Mapped[int] = mapped_column(Integer(), default=0, server_default="0", nullable=False)
    records_rejected_validation: Mapped[int] = mapped_column(Integer(), default=0, server_default="0", nullable=False)
    latest_observation_date: Mapped[date | None] = mapped_column(Date(), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    duration_ms: Mapped[float | None] = mapped_column(Float(), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text(), nullable=True)

    # Relationships
    source = relationship("IntelligenceSource", back_populates="ingestion_logs")

    def __repr__(self) -> str:
        return f"<IngestionHistory SourceID={self.source_id} Status={self.status} Count={self.records_count}>"
