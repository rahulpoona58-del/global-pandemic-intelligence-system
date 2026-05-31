import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

class Base(DeclarativeBase):
    """
    SQLAlchemy 2.0 declarative base class.
    All models inherit from this base class.
    """
    pass

class AuditMixin:
    """
    Reusable audit mixin providing timezone-aware created_at and updated_at timestamps.
    Automatically populated on create/update.
    """
    created_at: Mapped[datetime] = mapped_column(
        index=True,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        index=True,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )
