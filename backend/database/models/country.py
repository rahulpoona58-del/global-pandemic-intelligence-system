import uuid
from typing import List
from sqlalchemy import String, BigInteger, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class Country(Base, AuditMixin):
    """
    Central country registry mapping coordinates, ISO codes, and region metadata.
    """
    __tablename__ = "countries"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    code: Mapped[str] = mapped_column(
        String(3),
        unique=True,
        index=True,
        nullable=False  # ISO 3166-1 alpha-3 code (e.g. USA, DEU)
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False
    )
    latitude: Mapped[float] = mapped_column(
        Float(),
        nullable=False
    )
    longitude: Mapped[float] = mapped_column(
        Float(),
        nullable=False
    )
    population: Mapped[int] = mapped_column(
        BigInteger(),
        nullable=False
    )
    region: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True  # WHO region e.g. Europe, Western Pacific
    )

    # Relationships
    pandemic_metrics: Mapped[List["PandemicMetric"]] = relationship(
        "PandemicMetric",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="raise"  # Enforce selective explicit joins or subqueries
    )
    vaccination_metrics: Mapped[List["VaccinationMetric"]] = relationship(
        "VaccinationMetric",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="raise"
    )
    healthcare_capacities: Mapped[List["HealthcareCapacity"]] = relationship(
        "HealthcareCapacity",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="raise"
    )
    forecasts: Mapped[List["Forecast"]] = relationship(
        "Forecast",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="raise"
    )
    alerts: Mapped[List["Alert"]] = relationship(
        "Alert",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="raise"
    )
    mutations: Mapped[List["Mutation"]] = relationship(
        "Mutation",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="raise"
    )
    risk_assessments: Mapped[List["RiskAssessment"]] = relationship(
        "RiskAssessment",
        back_populates="country",
        cascade="all, delete-orphan",
        lazy="raise"
    )

    def __repr__(self) -> str:
        return f"<Country {self.name} ({self.code})>"
