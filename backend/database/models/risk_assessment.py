import uuid
from datetime import date
from sqlalchemy import ForeignKey, Float, Date, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class RiskAssessment(Base, AuditMixin):
    """
    Evaluated risk composite indices representing epidemiologic and infrastructural vulnerability.
    """
    __tablename__ = "risk_assessments"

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
    overall_risk_score: Mapped[float] = mapped_column(
        Float(),
        nullable=False  # Composite score from 0.0 to 100.0
    )
    travel_risk_score: Mapped[float] = mapped_column(
        Float(),
        nullable=False  # Border control / transit risk score from 0.0 to 100.0
    )
    healthcare_strain_score: Mapped[float] = mapped_column(
        Float(),
        nullable=False  # Hospital system vulnerability score from 0.0 to 100.0
    )
    transmission_index: Mapped[float] = mapped_column(
        Float(),
        nullable=False  # Local transmission coefficient index from 0.0 to 5.0
    )

    # Relationships
    country: Mapped["Country"] = relationship(
        "Country",
        back_populates="risk_assessments"
    )

    __table_args__ = (
        UniqueConstraint("country_id", "date", name="uq_risk_assessment_country_date"),
    )

    def __repr__(self) -> str:
        return f"<RiskAssessment GID={self.country_id} Date={self.date} Risk={self.overall_risk_score}>"
