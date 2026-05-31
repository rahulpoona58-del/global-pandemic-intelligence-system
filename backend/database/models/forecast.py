import uuid
from datetime import date
from sqlalchemy import ForeignKey, Integer, Date, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin

class Forecast(Base, AuditMixin):
    """
    Predictive modeling targets representing LSTM, Prophet, or ensemble outcomes.
    """
    __tablename__ = "forecasts"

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
    forecast_date: Mapped[date] = mapped_column(
        Date(),
        nullable=False,
        index=True  # The date when the forecast run was generated
    )
    target_date: Mapped[date] = mapped_column(
        Date(),
        nullable=False,
        index=True  # The specific date in the future being predicted
    )
    predicted_cases: Mapped[int] = mapped_column(
        Integer(),
        nullable=False
    )
    predicted_deaths: Mapped[int | None] = mapped_column(
        Integer(),
        nullable=True
    )
    confidence_interval_lower: Mapped[int] = mapped_column(
        Integer(),
        nullable=False
    )
    confidence_interval_upper: Mapped[int] = mapped_column(
        Integer(),
        nullable=False
    )
    model_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False  # LSTM, Prophet, Ensemble, etc.
    )
    trend_explanation: Mapped[str | None] = mapped_column(
        Text(),
        nullable=True  # Synthesized description of trends
    )

    # Relationships
    country: Mapped["Country"] = relationship(
        "Country",
        back_populates="forecasts"
    )

    __table_args__ = (
        UniqueConstraint(
            "country_id", "forecast_date", "target_date", "model_name",
            name="uq_forecast_country_run_target_model"
        ),
    )

    def __repr__(self) -> str:
        return f"<Forecast GID={self.country_id} Target={self.target_date} Predicted={self.predicted_cases} Model={self.model_name}>"
