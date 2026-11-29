import uuid
from datetime import date, datetime, timezone
from sqlalchemy import ForeignKey, BigInteger, Float, Date, DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class VaccinationMetric(Base, AuditMixin):
    """
    Daily tracking of vaccination metrics, doses, and herd immunity forecasts.
    """
    __tablename__ = "vaccination_metrics"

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
    doses_administered: Mapped[int] = mapped_column(
        BigInteger(),
        default=0,
        nullable=False
    )
    people_vaccinated: Mapped[int] = mapped_column(
        BigInteger(),
        default=0,
        nullable=False
    )
    people_fully_vaccinated: Mapped[int] = mapped_column(
        BigInteger(),
        default=0,
        nullable=False
    )
    population_vaccinated_pct: Mapped[float] = mapped_column(
        Float(),
        default=0.0,
        nullable=False
    )
    projected_herd_immunity_date: Mapped[date | None] = mapped_column(
        Date(),
        nullable=True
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
        back_populates="vaccination_metrics"
    )

    __table_args__ = (
        UniqueConstraint("country_id", "date", name="uq_vaccination_metric_country_date"),
    )

    def __repr__(self) -> str:
        return f"<VaccinationMetric GID={self.country_id} Date={self.date} Doses={self.doses_administered}>"
