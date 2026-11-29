from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import hashlib
import logging
import re
import time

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
    InboundNewsReport,
    InboundPublicHealthRecord,
)
from backend.database.models import NewsReport

logger = logging.getLogger("NewsIngestion")

WHO_DON_ODATA_URL = (
    "https://www.who.int/api/news/diseaseoutbreaknews"
    "?%24top=10&%24orderby=PublicationDate%20desc"
)
WHO_GHO_CHOLERA_URL = (
    "https://ghoapi.azureedge.net/api/CHOLERA_0000000002"
    "?%24top=5&%24orderby=TimeDim%20desc"
)
CDC_CASE_SURV_URL = "https://data.cdc.gov/resource/vbim-akqf.json?%24limit=5"


class NewsProvider(ABC):
    """
    Abstract interface that all disease intelligence news source providers must implement.
    """

    @abstractmethod
    def fetch_reports(self) -> List[Dict[str, Any]]:
        """Fetches reports and returns normalized dictionaries."""
        pass

    @abstractmethod
    def get_status(self) -> str:
        """Returns provider connectivity status: CONNECTED, NOT_CONFIGURED, RATE_LIMITED, UNAVAILABLE, ERROR."""
        pass


def fetch_with_retry_and_backoff(url: str, retries: int = 3, initial_delay: float = 1.0) -> bytes:
    """Fetches a public URL with bounded retries, backoff, and rate-limit handling."""
    res = HealthDataHTTPClient.fetch(
        url,
        expected_format="any",
        timeout=5.0,
        retries=retries,
        initial_delay=initial_delay,
    )
    return res.raw_bytes


class WHOProvider(NewsProvider):
    """
    Legitimate WHO Live Data Ingestion Provider connecting to:
    1. WHO Disease Outbreak News (DON) OData feed
    2. WHO Global Health Observatory (GHO) OData API
    """

    def __init__(self):
        self.status = "NOT_CONFIGURED"
        self.last_error: Optional[str] = None

    def get_status(self) -> str:
        return self.status

    @staticmethod
    def _extract_country_from_title(title: str) -> str:
        if " - " in title:
            candidate = title.rsplit(" - ", 1)[-1].strip()
            _, canonical = normalize_country(None, candidate)
            if canonical and canonical != "Global":
                return canonical
        _, canonical = normalize_country(None, title)
        return canonical

    @staticmethod
    def _extract_cases_deaths_from_text(text: str) -> tuple[Optional[int], Optional[int]]:
        cases_match = re.search(r"(\d[\d,]*)\s+(?:confirmed\s+|suspected\s+|reported\s+)?cases\b", text, re.I)
        deaths_match = re.search(r"(\d[\d,]*)\s+(?:reported\s+)?deaths\b", text, re.I)
        cases = clean_optional_int(cases_match.group(1)) if cases_match else None
        deaths = clean_optional_int(deaths_match.group(1)) if deaths_match else None
        return cases, deaths

    def fetch_reports(self) -> List[Dict[str, Any]]:
        reports: List[Dict[str, Any]] = []
        any_connected = False
        errors: List[str] = []

        # 1. WHO Disease Outbreak News OData Feed
        try:
            res = HealthDataHTTPClient.fetch(WHO_DON_ODATA_URL, expected_format="json", timeout=8.0, retries=3)
            data = res.parsed_json if isinstance(res.parsed_json, dict) else {}
            any_connected = True
            for item in data.get("value", []):
                title = clean_text(item.get("OverrideTitle") or item.get("Title"), max_len=250) or "WHO Disease Outbreak Bulletin"
                body_raw = item.get("Summary") or item.get("Overview") or item.get("Epidemiology") or item.get("Assessment") or title
                content = clean_text(body_raw) or title
                pub_raw = item.get("PublicationDate") or item.get("PublicationDateAndTime") or item.get("DateCreated")
                pub_date_parsed, _ = normalize_date(pub_raw)
                pub_dt = (
                    datetime.combine(pub_date_parsed, datetime.min.time(), tzinfo=timezone.utc)
                    if pub_date_parsed
                    else datetime.now(timezone.utc)
                )
                disease_name, pathogen_name = normalize_disease(text_hint=f"{title} {content[:300]}")
                country_name = self._extract_country_from_title(title)
                cases, deaths = self._extract_cases_deaths_from_text(content)
                default_url = item.get("ItemDefaultUrl") or ""
                item_url = (
                    f"https://www.who.int/emergencies/disease-outbreak-news/item{default_url}"
                    if str(default_url).startswith("/")
                    else (str(default_url) if str(default_url).startswith("http") else "https://www.who.int/emergencies/disease-outbreak-news")
                )

                reports.append({
                    "title": title,
                    "content": content,
                    "disease": disease_name,
                    "pathogen": pathogen_name,
                    "country": country_name,
                    "state": None,
                    "city": None,
                    "publication_date": pub_dt,
                    "report_date": pub_dt,
                    "reported_cases": cases,
                    "reported_deaths": deaths,
                    "source": "WHO Disease Outbreak News",
                    "url": item_url,
                    "language": "en",
                })
        except IngestionRateLimitError as exc:
            errors.append(f"WHO DON rate-limited: {exc}")
        except Exception as exc:
            errors.append(f"WHO DON failed: {exc}")
            logger.warning("WHO Disease Outbreak News endpoint failed: %s", exc)

        # 2. WHO GHO OData API
        try:
            res = HealthDataHTTPClient.fetch(WHO_GHO_CHOLERA_URL, expected_format="json", timeout=8.0, retries=3)
            data = res.parsed_json if isinstance(res.parsed_json, dict) else {}
            any_connected = True
            for row in data.get("value", []):
                val_str = clean_text(row.get("Value")) or "N/A"
                cases = clean_optional_int(row.get("NumericValue") if row.get("NumericValue") is not None else val_str)
                spatial_dim = row.get("SpatialDim")
                _, country_name = normalize_country(spatial_dim, row.get("ParentLocation"))
                obs_date, _ = normalize_date(raw_date=row.get("TimeDimensionValue"), year=row.get("TimeDim"))
                obs_dt = (
                    datetime.combine(obs_date, datetime.min.time(), tzinfo=timezone.utc)
                    if obs_date
                    else datetime.now(timezone.utc)
                )
                reports.append({
                    "title": f"WHO GHO Cholera Surveillance ({row.get('TimeDim', 'Annual')}): {country_name}",
                    "content": f"WHO Global Health Observatory indicator CHOLERA_0000000002 reported {val_str} cases for {country_name} ({obs_dt.date()}).",
                    "disease": "Cholera",
                    "pathogen": "Vibrio cholerae",
                    "country": country_name,
                    "state": None,
                    "city": None,
                    "publication_date": obs_dt,
                    "report_date": obs_dt,
                    "reported_cases": cases,
                    "reported_deaths": None,
                    "source": "WHO GHO OData",
                    "url": f"https://www.who.int/data/gho/indicator-metadata-registry/imr-details/{row.get('Id', '')}",
                    "language": "en",
                })
        except IngestionRateLimitError as exc:
            errors.append(f"WHO GHO rate-limited: {exc}")
        except Exception as exc:
            errors.append(f"WHO GHO failed: {exc}")
            logger.warning("WHO GHO indicator failed: %s", exc)

        if any_connected:
            self.status = "CONNECTED"
            self.last_error = "; ".join(errors) if errors else None
        else:
            self.status = "ERROR"
            self.last_error = "; ".join(errors) if errors else "WHO providers unreachable"

        return reports


class CDCProvider(NewsProvider):
    """
    Legitimate CDC Open Data Ingestion Provider connecting to CDC Case Surveillance records.
    """

    def __init__(self):
        self.status = "NOT_CONFIGURED"
        self.last_error: Optional[str] = None

    def get_status(self) -> str:
        return self.status

    def fetch_reports(self) -> List[Dict[str, Any]]:
        reports: List[Dict[str, Any]] = []
        try:
            res = HealthDataHTTPClient.fetch(CDC_CASE_SURV_URL, expected_format="json", timeout=20.0, retries=3, initial_delay=1.5)
            data = res.parsed_json
            if not isinstance(data, list):
                raise IngestionInvalidResponseError("CDC API response was not a JSON array.")
            for item in data:
                if not isinstance(item, dict):
                    continue
                case_status = clean_text(item.get("current_status")) or "Reported Case"
                sex = clean_text(item.get("sex")) or "Unknown"
                age = clean_text(item.get("age_group")) or "Unknown"
                onset = item.get("onset_dt") or item.get("cdc_report_dt") or item.get("cdc_case_earliest_dt")
                obs_date, _ = normalize_date(onset)
                pub_dt = (
                    datetime.combine(obs_date, datetime.min.time(), tzinfo=timezone.utc)
                    if obs_date
                    else datetime.now(timezone.utc)
                )
                death_flag = clean_text(item.get("death_yn"))

                reports.append({
                    "title": f"CDC Case Surveillance ({pub_dt.date()}): {case_status} in USA",
                    "content": f"Epidemiological surveillance case event ({pub_dt.date()}). Sex={sex}, Age Group={age}, Hospitalized={clean_text(item.get('hosp_yn')) or 'Unknown'}.",
                    "disease": "COVID-19",
                    "pathogen": "SARS-CoV-2",
                    "country": "United States",
                    "state": None,
                    "city": None,
                    "publication_date": pub_dt,
                    "report_date": pub_dt,
                    "reported_cases": 1,
                    "reported_deaths": 1 if death_flag and death_flag.lower() == "yes" else 0,
                    "source": "CDC Case Surveillance",
                    "url": "https://data.cdc.gov/resource/vbim-akqf",
                    "language": "en",
                })
            self.status = "CONNECTED"
            self.last_error = None
        except IngestionRateLimitError as exc:
            self.status = "RATE_LIMITED"
            self.last_error = str(exc)
            logger.warning("CDC Data API rate-limited: %s", exc)
        except Exception as exc:
            self.status = "ERROR"
            self.last_error = f"{type(exc).__name__}: {exc}"
            logger.warning("CDC Data API failed: %s", exc)

        return reports


class GovernmentProvider(NewsProvider):
    def get_status(self) -> str:
        return "NOT_CONFIGURED"

    def fetch_reports(self) -> List[Dict[str, Any]]:
        return []


class ResearchProvider(NewsProvider):
    def get_status(self) -> str:
        return "NOT_CONFIGURED"

    def fetch_reports(self) -> List[Dict[str, Any]]:
        return []


class NewsProviderAdapter(NewsProvider):
    def get_status(self) -> str:
        return "NOT_CONFIGURED"

    def fetch_reports(self) -> List[Dict[str, Any]]:
        return []


class DefaultNewsFeedProvider(NewsProvider):
    """Standard feed baseline for offline initialization & verification tests."""

    def __init__(self, source_name: str = "WHO Disease Outbreak News"):
        self.source_name = source_name

    def get_status(self) -> str:
        return "CONNECTED"

    def fetch_reports(self) -> List[Dict[str, Any]]:
        return [
            {
                "title": "Nipah virus outbreak reported in Kerala, India",
                "content": "Local health authorities in Kerala have reported a cluster of Nipah virus cases in the Kozhikode district. Currently, 25 cases have been confirmed with 3 deaths. Isolations are underway.",
                "disease": "Nipah virus disease",
                "pathogen": "Nipah virus",
                "country": "India",
                "state": "Kerala",
                "city": "Kozhikode",
                "publication_date": datetime(2026, 8, 1, 10, 0, 0, tzinfo=timezone.utc),
                "report_date": datetime(2026, 8, 1, tzinfo=timezone.utc),
                "reported_cases": 25,
                "reported_deaths": 3,
                "source": self.source_name,
                "url": "https://www.who.int/emergencies/disease-outbreak-news/item/2026-DON-nipah-kerala",
                "language": "en",
            },
            {
                "title": "Suspected Yellow Fever cluster detected in Oyo, Nigeria",
                "content": "Health ministries have flagged an increase in acute hemorrhagic fever cases in Oyo state. Laboratory samples confirm Yellow Fever in at least 5 patients. Vector control campaigns have commenced.",
                "disease": "Yellow Fever",
                "pathogen": "Yellow fever virus",
                "country": "Nigeria",
                "state": "Oyo",
                "city": "Ibadan",
                "publication_date": datetime(2026, 8, 3, 14, 30, 0, tzinfo=timezone.utc),
                "report_date": datetime(2026, 8, 2, tzinfo=timezone.utc),
                "reported_cases": 5,
                "reported_deaths": 0,
                "source": "Nigeria Centre for Disease Control",
                "url": "https://ncdc.gov.ng/news/yellow-fever-Oyo-2026",
                "language": "en",
            },
            {
                "title": "Avian Influenza A(H5N1) confirmed in dairy farm worker, USA",
                "content": "A farm worker in Colorado has tested positive for highly pathogenic avian influenza A(H5N1). The patient reported mild conjunctivitis and has recovered. No human-to-human transmission has been verified.",
                "disease": "Avian Influenza A(H5N1)",
                "pathogen": "Influenza A virus subtype H5N1",
                "country": "United States",
                "state": "Colorado",
                "city": "Weld",
                "publication_date": datetime(2026, 8, 5, 8, 15, 0, tzinfo=timezone.utc),
                "report_date": datetime(2026, 8, 4, tzinfo=timezone.utc),
                "reported_cases": 1,
                "reported_deaths": 0,
                "source": "CDC Health Alert Network",
                "url": "https://emergency.cdc.gov/han/2026/han00512.asp",
                "language": "en",
            },
        ]


class NewsIngestionService:
    @classmethod
    def ingest_from_providers(cls, db: Session, providers: List[NewsProvider]) -> int:
        """
        Executes cleaning, validation, duplicate detection, provenance logging, and persistence
        across all configured NewsProvider instances.
        """
        new_records_count = 0
        for provider in providers:
            start_ts = time.perf_counter()
            provider_name = provider.__class__.__name__
            source_type = "WHO" if "WHO" in provider_name else ("CDC" if "CDC" in provider_name else "NEWS")
            stats = IngestionRunStats(
                source_name=f"{provider_name} Feed",
                source_type=source_type,
                source_url=WHO_DON_ODATA_URL if "WHO" in provider_name else (CDC_CASE_SURV_URL if "CDC" in provider_name else None),
            )

            try:
                reports = provider.fetch_reports()
                provider_status = provider.get_status()
                if provider_status in ("ERROR", "UNAVAILABLE", "RATE_LIMITED") and not reports:
                    stats.status = "RATE_LIMITED" if provider_status == "RATE_LIMITED" else "UNAVAILABLE"
                    stats.error_message = getattr(provider, "last_error", f"{provider_name} returned {provider_status}")
                    stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
                    record_ingestion_history(db, stats, reliability_score=0.9)
                    db.commit()
                    continue

                phr_records: list[InboundPublicHealthRecord] = []

                for report_data in reports:
                    try:
                        cleaned_title = clean_text(report_data.get("title"), max_len=250) or "Health Alert"
                        cleaned_content = clean_text(report_data.get("content")) or cleaned_title
                        canonical_disease, canonical_pathogen = normalize_disease(
                            report_data.get("disease"),
                            text_hint=f"{cleaned_title} {cleaned_content[:200]}",
                        )
                        iso3, canonical_country = normalize_country(None, report_data.get("country"))

                        validated = InboundNewsReport(
                            title=cleaned_title,
                            content=cleaned_content,
                            disease=canonical_disease,
                            pathogen=clean_text(report_data.get("pathogen")) or canonical_pathogen,
                            country=canonical_country,
                            state=clean_text(report_data.get("state"), max_len=100),
                            city=clean_text(report_data.get("city"), max_len=100),
                            publication_date=report_data["publication_date"],
                            report_date=report_data.get("report_date") or report_data["publication_date"],
                            reported_cases=clean_optional_int(report_data.get("reported_cases")),
                            reported_deaths=clean_optional_int(report_data.get("reported_deaths")),
                            source=clean_text(report_data.get("source"), max_len=150) or provider_name,
                            url=clean_text(report_data.get("url"), max_len=500),
                            language=clean_text(report_data.get("language"), max_len=10) or "en",
                        )
                    except Exception as exc:
                        logger.debug("Rejected malformed report from %s: %s", provider_name, exc)
                        stats.validation_rejected += 1
                        continue

                    obs_date = (validated.report_date or validated.publication_date).date()
                    if stats.latest_observation_date is None or obs_date > stats.latest_observation_date:
                        stats.latest_observation_date = obs_date

                    hash_input = f"{validated.title}|||{validated.content}".encode("utf-8")
                    computed_hash = hashlib.sha256(hash_input).hexdigest()

                    url_filter = (
                        (NewsReport.url == validated.url)
                        if validated.url
                        else NewsReport.id.is_(None)
                    )
                    existing = db.query(NewsReport).filter(
                        (NewsReport.content_hash == computed_hash)
                        | url_filter
                        | ((NewsReport.title == validated.title) & (NewsReport.publication_date == validated.publication_date))
                    ).first()

                    if existing:
                        stats.duplicates_skipped += 1
                        continue

                    new_report = NewsReport(
                        title=validated.title,
                        content=validated.content,
                        disease=validated.disease,
                        pathogen=validated.pathogen,
                        country=validated.country,
                        state=validated.state,
                        city=validated.city,
                        publication_date=validated.publication_date,
                        report_date=validated.report_date,
                        reported_cases=validated.reported_cases,
                        reported_deaths=validated.reported_deaths,
                        source=validated.source,
                        url=validated.url,
                        language=validated.language,
                        content_hash=computed_hash,
                        provider=provider_name,
                        retrieval_time=datetime.now(timezone.utc),
                    )
                    db.add(new_report)
                    new_records_count += 1
                    stats.inserted += 1

                    # Mirror quantified surveillance observations into canonical PublicHealthRecord store
                    if validated.reported_cases is not None or validated.reported_deaths is not None:
                        try:
                            phr_records.append(
                                InboundPublicHealthRecord(
                                    source_name=validated.source,
                                    source_url=validated.url,
                                    collected_at=stats.collected_at,
                                    observation_date=obs_date,
                                    observation_granularity="DAY",
                                    country_code=iso3,
                                    country_or_region=validated.country or "Global",
                                    disease=validated.disease or "Unspecified",
                                    pathogen=validated.pathogen,
                                    new_cases=validated.reported_cases,
                                    new_deaths=validated.reported_deaths,
                                    notes=validated.title[:240],
                                )
                            )
                        except Exception:
                            pass

                if phr_records:
                    upsert_public_health_records(db, phr_records, IngestionRunStats(
                        source_name=stats.source_name,
                        source_type=stats.source_type,
                        source_url=stats.source_url,
                        collected_at=stats.collected_at,
                    ))

                stats.status = "SUCCESS"
                stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
                record_ingestion_history(db, stats, reliability_score=0.92)
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error("Error during ingestion execution for provider %s: %s", provider, e)
                stats.status = "FAILED"
                stats.error_message = f"{type(e).__name__}: {e}"
                stats.duration_ms = (time.perf_counter() - start_ts) * 1000.0
                try:
                    record_ingestion_history(db, stats, reliability_score=0.92)
                    db.commit()
                except Exception:
                    db.rollback()
        return new_records_count
