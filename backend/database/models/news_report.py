import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class NewsReport(Base, AuditMixin):
    """
    Ingested disease intelligence reports from public feeds and news agencies.
    """
    __tablename__ = "news_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text(), nullable=False)
    disease: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    pathogen: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    publication_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    report_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reported_cases: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    reported_deaths: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    source: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)

    # Ingestion Metadata
    retrieval_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=True
    )
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    provider: Mapped[str | None] = mapped_column(String(100), nullable=True)


    # Relationships
    verification_result = relationship(
        "VerificationResult",
        back_populates="news_report",
        uselist=False,
        cascade="all, delete-orphan"
    )
    history = relationship(
        "VerificationHistory",
        back_populates="news_report",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<NewsReport ID={self.id} Disease={self.disease} Source={self.source}>"
