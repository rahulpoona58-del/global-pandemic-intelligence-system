import uuid
from datetime import date
from sqlalchemy import ForeignKey, Integer, Float, Date, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class HealthcareCapacity(Base, AuditMixin):
    """
    Daily tracking of medical infrastructure stress levels and resources.
    """
    __tablename__ = "healthcare_capacities"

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
    total_icu_beds: Mapped[int] = mapped_column(
        Integer(),
        nullable=False
    )
    occupied_icu_beds: Mapped[int] = mapped_column(
        Integer(),
        nullable=False
    )
    ventilator_utilization_rate: Mapped[float] = mapped_column(
        Float(),
        default=0.0,
        nullable=False
    )
    ppe_supply_days: Mapped[int | None] = mapped_column(
        Integer(),
        nullable=True
    )
    healthcare_workers_infected: Mapped[int] = mapped_column(
        Integer(),
        default=0,
        nullable=False
    )
    hospital_stress_index: Mapped[float] = mapped_column(
        Float(),
        default=0.0,
        nullable=False  # Value from 0.0 to 100.0 representing strain
    )

    # Relationships
    country: Mapped["Country"] = relationship(
        "Country",
        back_populates="healthcare_capacities"
    )

    __table_args__ = (
        UniqueConstraint("country_id", "date", name="uq_healthcare_capacity_country_date"),
    )

    def __repr__(self) -> str:
        return f"<HealthcareCapacity GID={self.country_id} Date={self.date} Stress={self.hospital_stress_index}>"
