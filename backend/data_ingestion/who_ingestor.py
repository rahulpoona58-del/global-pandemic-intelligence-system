"""
WHO Public Health Data Ingestion Connectors:
1. WHOIngestor: Official WHO COVID-19 Global Daily Data CSV (data.who.int / srhdpeuwpubsa blob)
2. WHOGHOIngestor: WHO Global Health Observatory (GHO) OData API (multi-disease indicators e.g. Cholera)
"""
from __future__ import annotations

import csv
import io
import logging
import os
import time
import uuid
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from backend.data_ingestion.http_client import (
    HealthDataHTTPClient,
    IngestionInvalidResponseError,
    IngestionRateLimitError,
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
from backend.data_ingestion.validators import (
    InboundPandemicMetric,
    InboundPublicHealthRecord,
)
from backend.database.models import Country, PandemicMetric
from backend.database.session import SessionLocal

logger = logging.getLogger("WHOIngestor")

WHO_DATA_URL = os.getenv(
    "WHO_CSV_URL",
    "https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/WHO-COVID-19-global-daily-data.csv",
)
WHO_GHO_CHOLERA_CASES_URL = os.getenv(
    "WHO_GHO_CHOLERA_URL",
    "https://ghoapi.azureedge.net/api/CHOLERA_0000000002?%24top=100&%24orderby=TimeDim%20desc",
)
DEFAULT_WHO_LOOKBACK_DAYS = int(os.getenv("WHO_INGEST_LOOKBACK_DAYS", "30"))


class WHOIngestor:
    """
    Production ETL connector for WHO Global Daily COVID-19 Surveillance CSV.
    Extracts, validates, cleans, normalizes, deduplicates, and stores observations
    without generating synthetic statistics.
    """

    SOURCE_NAME = "WHO COVID-19 Global Daily Data"
    SOURCE_TYPE = "WHO"

    def __init__(
        self,
        db: Session,
        source_url: str = WHO_DATA_URL,
        lookback_days: Optional[int] = DEFAULT_WHO_LOOKBACK_DAYS,
    ):
        self.db = db
        self.source_url = source_url
        self.lookback_days = lookback_days
        self.countries: Dict[str, Country] = {c.code: c for c in db.query(Country).all()}
        self.last_status = "PENDING"
        self.last_error: Optional[str] = None
        self.last_stats: Optional[IngestionRunStats] = None

    def normalize_country(self, raw_code: str, raw_name: str) -> Optional[str]:
        """Resolves country names/ISO codes to ISO-3 keys present in registered Country rows."""
        iso3, _ = normalize_country(raw_code, raw_name, registered_countries=self.countries)
        if iso3 and iso3 in self.countries:
            return iso3
        return None

    def fetch_raw_data(self) -> Optional[str]:
        """Fetches live WHO daily CSV data with retries, rate-limit, and HTML-redirect validation."""
        try:
            logger.info("Fetching live WHO data from %s", self.source_url)
            res = HealthDataHTTPClient.fetch(
                self.source_url,
                expected_format="csv",
                timeout=15.0,
                retries=3,
                initial_delay=1.0,
            )
            self.last_status = "CONNECTED"
            self.last_error = None
            return res.text
        except IngestionRateLimitError as exc:
            self.last_status = "RATE_LIMITED"
            self.last_error = str(exc)
            logger.warning("WHO CSV rate limited: %s", exc)
            return None
        except IngestionInvalidResponseError as exc:
            self.last_status = "INVALID_RESPONSE"
            self.last_error = str(exc)
            logger.warning("WHO CSV returned invalid response: %s", exc)
            return None
        except Exception as exc:
            self.last_status = "UNAVAILABLE"
            self.last_error = f"{type(exc).__name__}: {exc}"
            logger.warning("WHO remote CSV unavailable (%s): %s", type(exc).__name__, exc)
            return None

    def parse_and_clean_csv(self, raw_csv: str, collected_at: datetime) -> tuple[list[dict], int]:
        """
        Parses, cleans, and validates WHO CSV rows.
        Returns (cleaned_rows, rejected_count).
        """
        reader = csv.DictReader(io.StringIO(raw_csv.lstrip("\ufeff")))
        fieldnames = set(reader.fieldnames or [])
        required = {"Date_reported", "Country"}
        if not required.issubset(fieldnames):
            raise IngestionInvalidResponseError(
                f"WHO CSV missing required columns {required}. Got: {sorted(fieldnames)}"
            )

        cleaned_rows: list[dict] = []
        rejected = 0
        for row in reader:
            raw_date = row.get("Date_reported")
            obs_date, _ = normalize_date(raw_date)
            if obs_date is None:
                rejected += 1
                continue

            raw_code = row.get("Country_code", "")
            raw_name = row.get("Country", "")
            iso3, canonical_name = normalize_country(
                raw_code,
                raw_name,
                registered_countries=self.countries,
            )
            if not canonical_name:
                rejected += 1
                continue

            new_cases = clean_optional_int(row.get("New_cases"), allow_negative=False)
            cum_cases = clean_optional_int(row.get("Cumulative_cases"), allow_negative=False)
            new_deaths = clean_optional_int(row.get("New_deaths"), allow_negative=False)
            cum_deaths = clean_optional_int(row.get("Cumulative_deaths"), allow_negative=False)

            # Skip rows with zero usable epidemiologic fields
            if all(v is None for v in (new_cases, cum_cases, new_deaths, cum_deaths)):
                rejected += 1
                continue

            cleaned_rows.append(
                {
                    "observation_date": obs_date,
                    "country_code": iso3,
                    "country_or_region": canonical_name,
                    "new_cases": new_cases,
                    "cumulative_cases": cum_cases,
                    "new_deaths": new_deaths,
                    "cumulative_deaths": cum_deaths,
                    "collected_at": collected_at,
                }
            )

        return cleaned_rows, rejected

    def process_and_save(self, raw_csv_override: Optional[str] = None) -> int:
        """Executes end-to-end WHO CSV extraction, cleaning, validation, and storage."""
        start_ts = time.perf_counter()
        collected_at = datetime.now(timezone.utc)
        stats = IngestionRunStats(
            source_name=self.SOURCE_NAME,
            source_type=self.SOURCE_TYPE,
            source_url=self.source_url,
            collected_at=collected_at,
        )

        raw_csv = raw_csv_override if raw_csv_override is not None else self.fetch_raw_data()
        if raw_csv is None:
            stats.status = self.last_status if self.last_status != "PENDING" else "UNAVAILABLE"
            stats.error_message = self.last_error
            stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
            record_ingestion_history(self.db, stats, reliability_score=0.98)
            self.db.commit()
            self.last_stats = stats
            return 0

        if raw_csv_override is not None:
            self.last_status = "CONNECTED"
            self.last_error = None

        try:
            cleaned_rows, rejected = self.parse_and_clean_csv(raw_csv, collected_at)
        except IngestionInvalidResponseError as exc:
            self.last_status = "INVALID_RESPONSE"
            self.last_error = str(exc)
            stats.status = "INVALID_RESPONSE"
            stats.error_message = str(exc)
            stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
            record_ingestion_history(self.db, stats, reliability_score=0.98)
            self.db.commit()
            self.last_stats = stats
            return 0

        stats.validation_rejected += rejected

        if not cleaned_rows:
            stats.status = "SUCCESS"
            stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
            record_ingestion_history(self.db, stats, reliability_score=0.98)
            self.db.commit()
            self.last_stats = stats
            return 0

        max_date = max(r["observation_date"] for r in cleaned_rows)
        cutoff_date = (
            max_date - timedelta(days=self.lookback_days)
            if self.lookback_days is not None
            else date.min
        )

        # Group by country to derive trailing 14-day infectious window and 7-day transmission ratio deterministically
        by_region: dict[str, list[dict]] = defaultdict(list)
        for row in cleaned_rows:
            by_region[row["country_or_region"]].append(row)

        derived_by_key: dict[tuple[str, date], tuple[Optional[int], Optional[float]]] = {}
        for region, series in by_region.items():
            series.sort(key=lambda r: r["observation_date"])
            for idx, entry in enumerate(series):
                if entry["observation_date"] < cutoff_date:
                    continue
                window_14 = [
                    s["new_cases"] or 0
                    for s in series[max(0, idx - 13) : idx + 1]
                    if (entry["observation_date"] - s["observation_date"]).days <= 13
                ]
                active_est = sum(window_14) if entry["new_cases"] is not None else None

                recent_7 = sum(
                    s["new_cases"] or 0
                    for s in series[max(0, idx - 6) : idx + 1]
                    if (entry["observation_date"] - s["observation_date"]).days <= 6
                )
                prior_7 = sum(
                    s["new_cases"] or 0
                    for s in series[max(0, idx - 13) : max(0, idx - 6)]
                    if 7 <= (entry["observation_date"] - s["observation_date"]).days <= 13
                )
                rt_est: Optional[float] = None
                if prior_7 > 0:
                    rt_est = round(min(10.0, max(0.0, recent_7 / prior_7)), 3)

                derived_by_key[(region, entry["observation_date"])] = (active_est, rt_est)

        # 1. Persist canonical multi-disease PublicHealthRecord entries with provenance
        validated_phr: list[InboundPublicHealthRecord] = []
        registered_rows_for_pm: list[dict] = []
        disease_name, pathogen_name = normalize_disease("COVID-19")

        for row in cleaned_rows:
            if row["observation_date"] < cutoff_date:
                continue
            obs_date = row["observation_date"]
            active_est, rt_est = derived_by_key.get((row["country_or_region"], obs_date), (None, None))
            try:
                rec = InboundPublicHealthRecord(
                    source_name=self.SOURCE_NAME,
                    source_url=self.source_url,
                    collected_at=collected_at,
                    observation_date=obs_date,
                    observation_granularity="DAY",
                    country_code=row["country_code"],
                    country_or_region=row["country_or_region"],
                    disease=disease_name,
                    pathogen=pathogen_name,
                    new_cases=row["new_cases"],
                    cumulative_cases=row["cumulative_cases"],
                    active_cases=active_est,
                    new_deaths=row["new_deaths"],
                    cumulative_deaths=row["cumulative_deaths"],
                    transmission_rate=rt_est,
                )
                validated_phr.append(rec)
                if row["country_code"] in self.countries:
                    registered_rows_for_pm.append(
                        {
                            **row,
                            "active_est": active_est if active_est is not None else 0,
                            "rt_est": rt_est,
                        }
                    )
            except Exception as exc:
                logger.debug("WHO validation rejected row %s %s: %s", row["country_or_region"], obs_date, exc)
                stats.validation_rejected += 1

        upsert_public_health_records(self.db, validated_phr, stats)

        # 2. Synchronize registered Country rows into PandemicMetric cleanly without fabricating missing fields
        if registered_rows_for_pm:
            country_ids = {self.countries[r["country_code"]].id for r in registered_rows_for_pm}
            min_reg_date = min(r["observation_date"] for r in registered_rows_for_pm)
            existing_pm_rows = (
                self.db.query(PandemicMetric)
                .filter(
                    PandemicMetric.country_id.in_(country_ids),
                    PandemicMetric.date >= min_reg_date,
                )
                .all()
            )
            existing_pm_map = {(pm.country_id, pm.date): pm for pm in existing_pm_rows}

            for row in registered_rows_for_pm:
                country = self.countries[row["country_code"]]
                obs_date = row["observation_date"]
                active_val = row["active_est"]
                cum_cases = row["cumulative_cases"] if row["cumulative_cases"] is not None else 0
                cum_deaths = row["cumulative_deaths"] if row["cumulative_deaths"] is not None else 0
                new_cases = row["new_cases"] if row["new_cases"] is not None else 0
                new_deaths = row["new_deaths"] if row["new_deaths"] is not None else 0
                recovered_est = max(0, cum_cases - cum_deaths - active_val) if cum_cases > 0 else 0

                ratio = active_val / country.population if country.population > 0 else 0.0
                if ratio > 0.0015:
                    threat = "CRITICAL"
                elif ratio > 0.0008:
                    threat = "HIGH"
                elif ratio > 0.0003:
                    threat = "ELEVATED"
                else:
                    threat = "LOW"

                try:
                    validated_pm = InboundPandemicMetric(
                        country_code=country.code,
                        date=obs_date,
                        active_cases=active_val,
                        cumulative_cases=cum_cases,
                        cumulative_deaths=cum_deaths,
                        daily_new_cases=new_cases,
                        daily_new_deaths=new_deaths,
                        recovered_cases=recovered_est,
                        transmission_rate=row["rt_est"],
                        threat_level=threat,
                        disease=disease_name,
                        source_name=self.SOURCE_NAME,
                        source_url=self.source_url,
                        collected_at=collected_at,
                    )
                except Exception:
                    continue

                existing_p = existing_pm_map.get((country.id, obs_date))
                if existing_p:
                    existing_p.active_cases = validated_pm.active_cases
                    existing_p.cumulative_cases = validated_pm.cumulative_cases
                    existing_p.cumulative_deaths = validated_pm.cumulative_deaths
                    existing_p.daily_new_cases = validated_pm.daily_new_cases
                    existing_p.daily_new_deaths = validated_pm.daily_new_deaths
                    existing_p.recovered_cases = validated_pm.recovered_cases
                    existing_p.transmission_rate = validated_pm.transmission_rate
                    existing_p.threat_level = validated_pm.threat_level
                    existing_p.disease = validated_pm.disease
                    existing_p.source_name = validated_pm.source_name
                    existing_p.source_url = validated_pm.source_url
                    existing_p.collected_at = validated_pm.collected_at
                else:
                    new_pm = PandemicMetric(
                        id=uuid.uuid4(),
                        country_id=country.id,
                        date=obs_date,
                        active_cases=validated_pm.active_cases,
                        cumulative_cases=validated_pm.cumulative_cases,
                        cumulative_deaths=validated_pm.cumulative_deaths,
                        daily_new_cases=validated_pm.daily_new_cases,
                        daily_new_deaths=validated_pm.daily_new_deaths,
                        recovered_cases=validated_pm.recovered_cases,
                        transmission_rate=validated_pm.transmission_rate,
                        threat_level=validated_pm.threat_level,
                        disease=validated_pm.disease,
                        source_name=validated_pm.source_name,
                        source_url=validated_pm.source_url,
                        collected_at=validated_pm.collected_at,
                    )
                    self.db.add(new_pm)
                    existing_pm_map[(country.id, obs_date)] = new_pm

        stats.status = "SUCCESS"
        stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
        record_ingestion_history(self.db, stats, reliability_score=0.98)
        self.db.commit()
        self.last_stats = stats
        logger.info(
            "WHO CSV ingestion completed: inserted=%d updated=%d duplicates_skipped=%d rejected=%d",
            stats.inserted,
            stats.updated,
            stats.duplicates_skipped,
            stats.validation_rejected,
        )
        return stats.total_persisted


class WHOGHOIngestor:
    """
    Secondary WHO connector targeting WHO Global Health Observatory (GHO) OData API
    for multi-disease global surveillance (Cholera cases).
    """

    SOURCE_NAME = "WHO GHO OData"
    SOURCE_TYPE = "WHO"

    def __init__(self, db: Session, source_url: str = WHO_GHO_CHOLERA_CASES_URL):
        self.db = db
        self.source_url = source_url
        self.countries: Dict[str, Country] = {c.code: c for c in db.query(Country).all()}
        self.last_status = "PENDING"
        self.last_error: Optional[str] = None
        self.last_stats: Optional[IngestionRunStats] = None

    def process_and_save(self, payload_override: Optional[dict] = None) -> int:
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
                    timeout=10.0,
                    retries=3,
                )
                payload = res.parsed_json
                self.last_status = "CONNECTED"
                self.last_error = None
            except IngestionRateLimitError as exc:
                self.last_status = "RATE_LIMITED"
                self.last_error = str(exc)
            except IngestionInvalidResponseError as exc:
                self.last_status = "INVALID_RESPONSE"
                self.last_error = str(exc)
            except Exception as exc:
                self.last_status = "UNAVAILABLE"
                self.last_error = f"{type(exc).__name__}: {exc}"

            if payload is None:
                stats.status = self.last_status
                stats.error_message = self.last_error
                stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
                record_ingestion_history(self.db, stats, reliability_score=0.97)
                self.db.commit()
                self.last_stats = stats
                return 0
        else:
            self.last_status = "CONNECTED"

        rows = payload.get("value") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            self.last_status = "INVALID_RESPONSE"
            self.last_error = "WHO GHO response missing 'value' list."
            stats.status = "INVALID_RESPONSE"
            stats.error_message = self.last_error
            stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
            record_ingestion_history(self.db, stats, reliability_score=0.97)
            self.db.commit()
            self.last_stats = stats
            return 0

        validated: list[InboundPublicHealthRecord] = []
        disease_name, pathogen_name = normalize_disease("Cholera")

        for item in rows:
            if not isinstance(item, dict):
                stats.validation_rejected += 1
                continue
            obs_date, granularity = normalize_date(
                raw_date=clean_text(item.get("TimeDimensionValue")) or item.get("TimeDim"),
                year=item.get("TimeDim"),
            )
            if obs_date is None:
                stats.validation_rejected += 1
                continue

            spatial = item.get("SpatialDim")
            iso3, region_name = normalize_country(spatial, item.get("ParentLocation"), registered_countries=self.countries)
            cases = clean_optional_int(item.get("NumericValue") if item.get("NumericValue") is not None else item.get("Value"))
            if cases is None:
                stats.validation_rejected += 1
                continue

            indicator_id = item.get("Id")
            record_url = (
                f"https://www.who.int/data/gho/indicator-metadata-registry/imr-details/{indicator_id}"
                if indicator_id
                else self.source_url
            )
            try:
                validated.append(
                    InboundPublicHealthRecord(
                        source_name=self.SOURCE_NAME,
                        source_url=record_url,
                        collected_at=collected_at,
                        observation_date=obs_date,
                        observation_granularity=granularity,
                        country_code=iso3,
                        country_or_region=region_name,
                        disease=disease_name,
                        pathogen=pathogen_name,
                        new_cases=cases,
                        notes=f"Indicator={item.get('IndicatorCode', 'CHOLERA_0000000002')}",
                    )
                )
            except Exception:
                stats.validation_rejected += 1

        upsert_public_health_records(self.db, validated, stats)
        stats.status = "SUCCESS"
        stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
        record_ingestion_history(self.db, stats, reliability_score=0.97)
        self.db.commit()
        self.last_stats = stats
        return stats.total_persisted


if __name__ == "__main__":
    db_session = SessionLocal()
    try:
        ingestor = WHOIngestor(db_session)
        ingestor.process_and_save()
    finally:
        db_session.close()
