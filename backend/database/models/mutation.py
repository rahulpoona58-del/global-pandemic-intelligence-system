import uuid
from datetime import date
from sqlalchemy import ForeignKey, String, Float, Date, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class Mutation(Base, AuditMixin):
    """
    Genomic tracking record representing detected variants, lineages, and fitness indices.
    """
    __tablename__ = "mutations"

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
    variant_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True  # e.g., Omicron, Delta
    )
    lineage: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True  # e.g., B.1.1.529, BA.5
    )
    first_detected_date: Mapped[date] = mapped_column(
        Date(),
        nullable=False
    )
    transmission_increase_pct: Mapped[float] = mapped_column(
        Float(),
        default=0.0,
        nullable=False  # Percentage e.g. 50.0 = 1.5x transmission rate
    )
    immune_evasion_score: Mapped[float] = mapped_column(
        Float(),
        default=0.0,
        nullable=False  # 0.0 to 1.0 representing evasion efficiency
    )
    severity_multiplier: Mapped[float] = mapped_column(
        Float(),
        default=1.0,
        nullable=False  # 1.0 means baseline severity, e.g. 1.2 means 20% more severe
    )

    # Relationships
    country: Mapped["Country"] = relationship(
        "Country",
        back_populates="mutations"
    )

    __table_args__ = (
        UniqueConstraint("country_id", "lineage", name="uq_mutation_country_lineage"),
    )

    def __repr__(self) -> str:
        return f"<Mutation Variant={self.variant_name} Lineage={self.lineage} GID={self.country_id}>"
