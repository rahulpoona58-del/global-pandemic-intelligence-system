import uuid
from sqlalchemy import String, Text, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class VerificationHistory(Base, AuditMixin):
    """
    Historical record tracking the lifecycle and audits of news report verification cycles.
    """
    __tablename__ = "verification_history"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    news_report_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("news_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    confidence_score: Mapped[float] = mapped_column(Float(), nullable=False)
    reasoning: Mapped[str] = mapped_column(Text(), nullable=False)
    triggered_by: Mapped[str | None] = mapped_column(String(100), default="system", nullable=True)

    # Relationships
    news_report = relationship("NewsReport", back_populates="history")

    def __repr__(self) -> str:
        return f"<VerificationHistory ReportID={self.news_report_id} Status={self.status} Confidence={self.confidence_score}>"
