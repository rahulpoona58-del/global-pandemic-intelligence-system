import uuid
from sqlalchemy import ForeignKey, String, Integer, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class DiseaseEvent(Base, AuditMixin):
    """
    Structured active disease events summarizing monitored epidemiological data points.
    """
    __tablename__ = "disease_events"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    disease: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    pathogen: Mapped[str] = mapped_column(String(100), nullable=False)
    country_code: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(150), nullable=False)  # State or Province
    current_cases: Mapped[int] = mapped_column(Integer(), default=0, nullable=False)
    growth_rate: Mapped[float] = mapped_column(Float(), default=1.0, nullable=False)
    deaths: Mapped[int] = mapped_column(Integer(), default=0, nullable=False)
    transmission_indicators: Mapped[str] = mapped_column(String(50), default="UNKNOWN", nullable=False)  # LOW, MODERATE, HIGH
    geographic_spread: Mapped[str] = mapped_column(String(50), default="UNKNOWN", nullable=False)  # LOCALIZED, REGIONAL, PANDEMIC
    healthcare_pressure: Mapped[str] = mapped_column(String(50), default="UNKNOWN", nullable=False)  # LOW, MODERATE, CRITICAL
    vaccination_coverage: Mapped[float] = mapped_column(Float(), default=0.0, nullable=False)
    mutation_activity: Mapped[str] = mapped_column(String(50), default="UNKNOWN", nullable=False)  # LOW, STABLE, HIGH
    evidence_confidence: Mapped[float] = mapped_column(Float(), default=0.0, nullable=False)

    source_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("intelligence_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Relationships
    source = relationship("IntelligenceSource", back_populates="disease_events")
    claims = relationship("Claim", back_populates="disease_event", cascade="all, delete-orphan")
    simulation_runs = relationship("SimulationRun", back_populates="disease_event", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<DiseaseEvent Disease={self.disease} Location={self.location} Cases={self.current_cases}>"
