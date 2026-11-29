import uuid
from datetime import date, datetime, timezone
from sqlalchemy import String, Integer, BigInteger, Float, Date, DateTime, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from backend.database.base import Base, AuditMixin


class PublicHealthRecord(Base, AuditMixin):
    """
    Canonical normalized multi-disease epidemiological surveillance record retaining full provenance.
    Stores observations across WHO, Our World in Data, CDC, and other verified public health feeds.
    """
    __tablename__ = "public_health_records"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )
    source_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    observation_date: Mapped[date] = mapped_column(Date(), nullable=False, index=True)
    observation_granularity: Mapped[str] = mapped_column(
        String(20),
        default="DAY",
        server_default="DAY",
        nullable=False,
    )  # DAY, WEEK, YEAR
    country_code: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)
    country_or_region: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    disease: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    pathogen: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Case & mortality metrics (None denotes uncollected/unreported metric, never fabricated zero)
    new_cases: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    cumulative_cases: Mapped[int | None] = mapped_column(BigInteger(), nullable=True)
    active_cases: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    new_deaths: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    cumulative_deaths: Mapped[int | None] = mapped_column(BigInteger(), nullable=True)
    recovered_cases: Mapped[int | None] = mapped_column(BigInteger(), nullable=True)
    people_vaccinated: Mapped[int | None] = mapped_column(BigInteger(), nullable=True)
    icu_patients: Mapped[int | None] = mapped_column(Integer(), nullable=True)
    transmission_rate: Mapped[float | None] = mapped_column(Float(), nullable=True)

    # Deterministic deduplication key over (source_name, observation_date, country_or_region, disease)
    record_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    # Content fingerprint over normalized metrics to detect unchanged vs updated values
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text(), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "source_name",
            "observation_date",
            "country_or_region",
            "disease",
            name="uq_phr_source_date_region_disease",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<PublicHealthRecord Source={self.source_name} Disease={self.disease} "
            f"Region={self.country_or_region} Date={self.observation_date}>"
        )
