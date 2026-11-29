"""
Shared deduplicated storage repository for PublicHealthRecord and IngestionHistory audit logging.
Tracks inserted, updated, duplicate-skipped, validation-rejected, and latest observation date.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from backend.data_ingestion.normalizer import compute_record_keys
from backend.data_ingestion.validators import InboundPublicHealthRecord
from backend.database.models import IngestionHistory, IntelligenceSource, PublicHealthRecord

logger = logging.getLogger("IngestionStorage")


@dataclass
class IngestionRunStats:
    source_name: str
    source_type: str
    source_url: Optional[str]
    status: str = "PENDING"  # SUCCESS | PARTIAL | RATE_LIMITED | UNAVAILABLE | FAILED
    inserted: int = 0
    updated: int = 0
    duplicates_skipped: int = 0
    validation_rejected: int = 0
    latest_observation_date: Optional[date] = None
    duration_ms: float = 0.0
    error_message: Optional[str] = None
    collected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def total_persisted(self) -> int:
        return self.inserted + self.updated


def ensure_intelligence_source(
    db: Session,
    *,
    name: str,
    source_type: str,
    url: Optional[str] = None,
    reliability_score: float = 0.95,
) -> IntelligenceSource:
    """Gets or registers an IntelligenceSource row idempotently."""
    source = db.query(IntelligenceSource).filter(IntelligenceSource.name == name).first()
    if source:
        if url and source.url != url:
            source.url = url
        return source

    source = IntelligenceSource(
        id=uuid.uuid4(),
        name=name,
        source_type=source_type,
        url=url,
        reliability_score=reliability_score,
        is_active=True,
    )
    db.add(source)
    db.flush()
    return source


def upsert_public_health_records(
    db: Session,
    records: Iterable[InboundPublicHealthRecord],
    stats: IngestionRunStats,
) -> IngestionRunStats:
    """
    Deduplicates and persists validated InboundPublicHealthRecord items into `public_health_records`.
    - Exact duplicate content_hash -> counted in `duplicates_skipped` and not rewritten.
    - Same canonical record_key with changed metric values -> updates row and increments `updated`.
    - New canonical record_key -> inserts row and increments `inserted`.
    """
    records_list = list(records)
    if not records_list:
        return stats

    prepared: list[tuple[InboundPublicHealthRecord, str, str]] = []
    seen_keys_in_batch: dict[str, int] = {}

    for item in records_list:
        metrics_payload = {
            "new_cases": item.new_cases,
            "cumulative_cases": item.cumulative_cases,
            "active_cases": item.active_cases,
            "new_deaths": item.new_deaths,
            "cumulative_deaths": item.cumulative_deaths,
            "recovered_cases": item.recovered_cases,
            "people_vaccinated": item.people_vaccinated,
            "icu_patients": item.icu_patients,
            "transmission_rate": item.transmission_rate,
        }
        r_key, c_hash = compute_record_keys(
            source_name=item.source_name,
            observation_date=item.observation_date,
            country_or_region=item.country_or_region,
            disease=item.disease,
            metrics=metrics_payload,
        )
        if r_key in seen_keys_in_batch:
            stats.duplicates_skipped += 1
            continue
        seen_keys_in_batch[r_key] = 1
        prepared.append((item, r_key, c_hash))

    if not prepared:
        return stats

    # Pre-fetch existing records for the batch in chunks to avoid N+1 DB round-trips
    keys = [entry[1] for entry in prepared]
    existing_by_key: dict[str, PublicHealthRecord] = {}
    chunk_size = 400
    for i in range(0, len(keys), chunk_size):
        chunk = keys[i : i + chunk_size]
        rows = (
            db.query(PublicHealthRecord)
            .filter(PublicHealthRecord.record_key.in_(chunk))
            .all()
        )
        for row in rows:
            existing_by_key[row.record_key] = row

    for item, r_key, c_hash in prepared:
        if stats.latest_observation_date is None or item.observation_date > stats.latest_observation_date:
            stats.latest_observation_date = item.observation_date

        existing = existing_by_key.get(r_key)
        if existing:
            if existing.content_hash == c_hash:
                stats.duplicates_skipped += 1
                continue
            existing.source_url = item.source_url
            existing.collected_at = item.collected_at
            existing.observation_granularity = item.observation_granularity
            existing.country_code = item.country_code
            existing.pathogen = item.pathogen
            existing.new_cases = item.new_cases
            existing.cumulative_cases = item.cumulative_cases
            existing.active_cases = item.active_cases
            existing.new_deaths = item.new_deaths
            existing.cumulative_deaths = item.cumulative_deaths
            existing.recovered_cases = item.recovered_cases
            existing.people_vaccinated = item.people_vaccinated
            existing.icu_patients = item.icu_patients
            existing.transmission_rate = item.transmission_rate
            existing.content_hash = c_hash
            existing.notes = item.notes
            stats.updated += 1
        else:
            new_row = PublicHealthRecord(
                id=uuid.uuid4(),
                source_name=item.source_name,
                source_url=item.source_url,
                collected_at=item.collected_at,
                observation_date=item.observation_date,
                observation_granularity=item.observation_granularity,
                country_code=item.country_code,
                country_or_region=item.country_or_region,
                disease=item.disease,
                pathogen=item.pathogen,
                new_cases=item.new_cases,
                cumulative_cases=item.cumulative_cases,
                active_cases=item.active_cases,
                new_deaths=item.new_deaths,
                cumulative_deaths=item.cumulative_deaths,
                recovered_cases=item.recovered_cases,
                people_vaccinated=item.people_vaccinated,
                icu_patients=item.icu_patients,
                transmission_rate=item.transmission_rate,
                record_key=r_key,
                content_hash=c_hash,
                notes=item.notes,
            )
            db.add(new_row)
            existing_by_key[r_key] = new_row
            stats.inserted += 1

    return stats


def record_ingestion_history(
    db: Session,
    stats: IngestionRunStats,
    reliability_score: float = 0.95,
) -> IngestionHistory:
    """Persists an immutable audit entry in `ingestion_history` for data freshness monitoring."""
    src = ensure_intelligence_source(
        db,
        name=stats.source_name,
        source_type=stats.source_type,
        url=stats.source_url,
        reliability_score=reliability_score,
    )
    entry = IngestionHistory(
        id=uuid.uuid4(),
        source_id=src.id,
        ingested_at=stats.collected_at,
        status=stats.status,
        records_count=stats.total_persisted,
        records_skipped_duplicates=stats.duplicates_skipped,
        records_rejected_validation=stats.validation_rejected,
        latest_observation_date=stats.latest_observation_date,
        source_url=stats.source_url,
        duration_ms=round(stats.duration_ms, 2),
        error_message=stats.error_message,
    )
    db.add(entry)
    db.flush()
    return entry
