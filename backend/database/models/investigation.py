import uuid
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class Investigation(Base, AuditMixin):
    """
    Analyst case investigation files aggregating claims, risk indices, and simulation runs.
    """
    __tablename__ = "investigations"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    disease: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    country_code: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)
    outbreak_id: Mapped[uuid.UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    variant: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    claim_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("claims.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    
    notes: Mapped[str | None] = mapped_column(Text(), nullable=True)

    # Relationships
    claim = relationship("Claim", back_populates="investigations")

    def __repr__(self) -> str:
        return f"<Investigation Title={self.title} Disease={self.disease}>"
