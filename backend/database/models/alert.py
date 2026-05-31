import uuid
from datetime import datetime, timezone
from sqlalchemy import ForeignKey, String, Text, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class Alert(Base, AuditMixin):
    """
    Tactical alerts generated automatically by intelligence triggers or analyst reviews.
    """
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True
    )
    country_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("countries.id", ondelete="SET NULL"),
        nullable=True,
        index=True  # Null represents a global operations alert
    )
    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True  # HOTSPOT, MUTATION, SHORTAGE, CAPACITY
    )
    severity: Mapped[str] = mapped_column(
        String(20),
        default="INFO",  # INFO, WARNING, CRITICAL
        nullable=False,
        index=True
    )
    title: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )
    message: Mapped[str] = mapped_column(
        Text(),
        nullable=False
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )
    is_resolved: Mapped[bool] = mapped_column(
        Boolean(),
        default=False,
        nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    country: Mapped["Country | None"] = relationship(
        "Country",
        back_populates="alerts"
    )

    def __repr__(self) -> str:
        return f"<Alert [{self.severity}] Type={self.type} Title={self.title[:20]}>"
