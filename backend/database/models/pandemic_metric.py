import uuid
from datetime import date, datetime, timezone
from sqlalchemy import ForeignKey, Integer, Float, Date, DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class PandemicMetric(Base, AuditMixin):
    """
    Daily epidemiology record capturing dynamic cases, recovery, and threat state.
    """
    __tablename__ = "pandemic_metrics"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    country_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("countries.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    date: Mapped[date] = mapped_column(
        Date(),
        nullable=False,
        index=True
    )
    active_cases: Mapped[int] = mapped_column(
        Integer(),
        default=0,
        nullable=False
    )
    cumulative_cases: Mapped[int] = mapped_column(
        Integer(),
        default=0,
        nullable=False
    )
    cumulative_deaths: Mapped[int] = mapped_column(
        Integer(),
        default=0,
        nullable=False
    )
    daily_new_cases: Mapped[int] = mapped_column(
        Integer(),
        default=0,
        nullable=False
    )
    daily_new_deaths: Mapped[int] = mapped_column(
        Integer(),
        default=0,
        nullable=False
    )
    recovered_cases: Mapped[int] = mapped_column(
        Integer(),
        default=0,
        nullable=False
    )
    transmission_rate: Mapped[float | None] = mapped_column(
        Float(),
        nullable=True  # R-value (Rt) e.g. 1.25
    )
    threat_level: Mapped[str] = mapped_column(
        String(20),
        default="LOW",  # LOW, ELEVATED, HIGH, CRITICAL
        nullable=False,
        index=True
    )
    disease: Mapped[str] = mapped_column(
        String(100),
        default="COVID-19",
        server_default="COVID-19",
        nullable=False,
        index=True
    )
    source_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True
    )
    source_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )
    collected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=True
    )

    # Relationships
    country: Mapped["Country"] = relationship(
        "Country",
        back_populates="pandemic_metrics"
    )

    __table_args__ = (
        UniqueConstraint("country_id", "date", name="uq_pandemic_metric_country_date"),
    )

    def __repr__(self) -> str:
        return f"<PandemicMetric GID={self.country_id} Date={self.date} Cases={self.active_cases}>"
