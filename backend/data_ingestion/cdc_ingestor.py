"""
CDC National Notifiable Diseases Surveillance System (NNDSS) Weekly Open Data Ingestor.
Extracts multi-disease US state/national weekly surveillance counts (Anthrax, Dengue,
Measles, Arboviral, Pertussis, etc.) with MMWR epidemiological week date normalization
and strict deduplicated provenance storage.
"""
from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from backend.data_ingestion.http_client import (
    HealthDataHTTPClient,
    IngestionHTTPError,
    IngestionInvalidResponseError,
    IngestionRateLimitError,
    IngestionTimeoutError,
)
from backend.data_ingestion.normalizer import (
    clean_optional_int,
    clean_text,
    normalize_country,
    normalize_date,
    normalize_disease,
)
from backend.data_ingestion.storage import (
    IngestionRunStats,
    record_ingestion_history,
    upsert_public_health_records,
)
from backend.data_ingestion.validators import InboundPublicHealthRecord

logger = logging.getLogger("CDCNNDSSIngestor")

CDC_NNDSS_URL = os.getenv(
    "CDC_NNDSS_URL",
    "https://data.cdc.gov/resource/x9gk-5huc.json?%24limit=100&%24order=year%20DESC%2Cweek%20DESC",
)
CDC_NNDSS_TIMEOUT_SECONDS = float(os.getenv("CDC_NNDSS_TIMEOUT_SECONDS", "20.0"))
CDC_NNDSS_RETRIES = int(os.getenv("CDC_NNDSS_RETRIES", "3"))
CDC_NNDSS_BACKOFF_SECONDS = float(os.getenv("CDC_NNDSS_BACKOFF_SECONDS", "1.5"))


class CDCNNDSSIngestor:
    """Connector for CDC NNDSS Weekly Multi-Disease Surveillance JSON feed."""

    SOURCE_NAME = "CDC NNDSS Weekly Surveillance"
    SOURCE_TYPE = "CDC"

    def __init__(
        self,
        db: Session,
        source_url: str = CDC_NNDSS_URL,
        timeout: float = CDC_NNDSS_TIMEOUT_SECONDS,
        retries: int = CDC_NNDSS_RETRIES,
        initial_delay: float = CDC_NNDSS_BACKOFF_SECONDS,
    ):
        self.db = db
        self.source_url = source_url
        self.timeout = timeout
        self.retries = retries
        self.initial_delay = initial_delay
        self.last_status = "PENDING"
        self.last_error: Optional[str] = None
        self.last_stats: Optional[IngestionRunStats] = None

    def _record_failure(self, stats: IngestionRunStats, status: str, error_message: str, start_ts: float) -> int:
        self.last_status = status
        self.last_error = error_message
        stats.status = status
        stats.error_message = error_message
        stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
        record_ingestion_history(self.db, stats, reliability_score=0.95)
        self.db.commit()
        self.last_stats = stats
        return 0

    def process_and_save(self, payload_override: Optional[list] = None) -> int:
        start_ts = time.perf_counter()
        collected_at = datetime.now(timezone.utc)
        stats = IngestionRunStats(
            source_name=self.SOURCE_NAME,
            source_type=self.SOURCE_TYPE,
            source_url=self.source_url,
            collected_at=collected_at,
        )

        payload = payload_override
        if payload is None:
            try:
                res = HealthDataHTTPClient.fetch(
                    self.source_url,
                    expected_format="json",
                    timeout=self.timeout,
                    retries=self.retries,
                    initial_delay=self.initial_delay,
                )
                payload = res.parsed_json
                self.last_status = "CONNECTED"
                self.last_error = None
            except IngestionRateLimitError as exc:
                return self._record_failure(stats, "RATE_LIMITED", str(exc), start_ts)
            except IngestionTimeoutError as exc:
                return self._record_failure(stats, "TIMEOUT", str(exc), start_ts)
            except IngestionHTTPError as exc:
                return self._record_failure(stats, "HTTP_ERROR", str(exc), start_ts)
            except IngestionInvalidResponseError as exc:
                return self._record_failure(stats, "INVALID_RESPONSE", str(exc), start_ts)
            except Exception as exc:
                return self._record_failure(stats, "UNAVAILABLE", f"{type(exc).__name__}: {exc}", start_ts)
        else:
            self.last_status = "CONNECTED"

        if not isinstance(payload, list):
            return self._record_failure(
                stats,
                "INVALID_RESPONSE",
                "CDC NNDSS response must be a JSON array.",
                start_ts,
            )

        if len(payload) == 0:
            return self._record_failure(
                stats,
                "EMPTY_RESPONSE",
                "CDC NNDSS returned an empty JSON array; existing persisted records preserved.",
                start_ts,
            )

        validated: list[InboundPublicHealthRecord] = []
        for item in payload:
            if not isinstance(item, dict):
                stats.validation_rejected += 1
                continue

            obs_date, granularity = normalize_date(year=item.get("year"), week=item.get("week"))
            if obs_date is None:
                stats.validation_rejected += 1
                continue

            disease_raw = clean_text(item.get("label"))
            if not disease_raw:
                stats.validation_rejected += 1
                continue
            disease_name, pathogen_name = normalize_disease(disease_raw)

            area_raw = clean_text(item.get("states")) or "US RESIDENTS"
            iso3, canonical_country = normalize_country("USA", area_raw)
            region_label = (
                "United States"
                if area_raw.upper() == "US RESIDENTS"
                else f"United States - {area_raw.title()}"
            )

            weekly_cases = clean_optional_int(item.get("m1"))
            cum_ytd_cases = clean_optional_int(item.get("m2"))
            if weekly_cases is None and cum_ytd_cases is None:
                # Reported as suppressed/missing flag ('-' or 'U') -> skip cleanly without inventing 0
                continue

            try:
                validated.append(
                    InboundPublicHealthRecord(
                        source_name=self.SOURCE_NAME,
                        source_url="https://data.cdc.gov/resource/x9gk-5huc",
                        collected_at=collected_at,
                        observation_date=obs_date,
                        observation_granularity=granularity,
                        country_code=iso3 or "USA",
                        country_or_region=region_label,
                        disease=disease_name,
                        pathogen=pathogen_name,
                        new_cases=weekly_cases,
                        cumulative_cases=cum_ytd_cases,
                        notes=f"MMWR {item.get('year')}-W{item.get('week')} ({canonical_country})",
                    )
                )
            except Exception:
                stats.validation_rejected += 1

        upsert_public_health_records(self.db, validated, stats)
        stats.status = "SUCCESS"
        stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
        record_ingestion_history(self.db, stats, reliability_score=0.95)
        self.db.commit()
        self.last_stats = stats
        return stats.total_persisted
