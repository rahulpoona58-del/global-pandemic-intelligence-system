import uuid
from datetime import date
from sqlalchemy import ForeignKey, BigInteger, Float, Date, UniqueConstraint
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
