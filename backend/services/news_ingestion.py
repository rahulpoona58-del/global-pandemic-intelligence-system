from abc import ABC, abstractmethod
from datetime import datetime, timezone, date
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import logging

from backend.database.models import NewsReport

logger = logging.getLogger("NewsIngestion")

class NewsProvider(ABC):
    """
    Abstract interface that all disease intelligence news source providers must implement.
    """
    @abstractmethod
    def fetch_reports(self) -> List[Dict[str, Any]]:
        """
        Fetches reports and returns normalized dictionaries with keys:
        - title (str)
        - content (str)
        - disease (str | None)
        - pathogen (str | None)
        - country (str | None)
        - state (str | None)
        - city (str | None)
        - publication_date (datetime)
        - report_date (datetime | None)
        - reported_cases (int | None)
        - reported_deaths (int | None)
        - source (str)
        - url (str | None)
        - language (str)
        """
        pass

class DefaultNewsFeedProvider(NewsProvider):
    """
    Standard Feed Ingestion Provider delivering verified epidemiological signals.
    """
    def __init__(self, source_name: str = "WHO Disease Outbreak News"):
        self.source_name = source_name

    def fetch_reports(self) -> List[Dict[str, Any]]:
        # Seeded/Simulated real-world outbreaks reports for ingestion normalization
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
                "language": "en"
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
                "url": "https://ncdc.gov.ng/news/yellow-fever- Oyo-2026",
                "language": "en"
            },
            {
                "title": "Avian Influenza A(H5N1) confirmed in dairy farm worker, USA",
                "content": "A farm worker in Colorado has tested positive for highly pathogenic avian influenza A(H5N1). The patient reported mild conjunctivitis and has recovered. No human-to-human transmission has been verified.",
                "disease": "Avian Influenza",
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
                "language": "en"
            }
        ]

class NewsIngestionService:
    @classmethod
    def ingest_from_providers(cls, db: Session, providers: List[NewsProvider]) -> int:
        """
        Executes ingestion across all listed providers and saves newly discovered reports.
        """
        new_records_count = 0
        for provider in providers:
            try:
                reports = provider.fetch_reports()
                for report_data in reports:
                    # Check if report already exists in database using URL or Title+Date identifier
                    existing = db.query(NewsReport).filter(
                        (NewsReport.url == report_data["url"]) |
                        ((NewsReport.title == report_data["title"]) & (NewsReport.publication_date == report_data["publication_date"]))
                    ).first()
                    
                    if not existing:
                        new_report = NewsReport(
                            title=report_data["title"],
                            content=report_data["content"],
                            disease=report_data.get("disease"),
                            pathogen=report_data.get("pathogen"),
                            country=report_data.get("country"),
                            state=report_data.get("state"),
                            city=report_data.get("city"),
                            publication_date=report_data["publication_date"],
                            report_date=report_data.get("report_date"),
                            reported_cases=report_data.get("reported_cases"),
                            reported_deaths=report_data.get("reported_deaths"),
                            source=report_data["source"],
                            url=report_data.get("url"),
                            language=report_data.get("language", "en")
                        )
                        db.add(new_report)
                        new_records_count += 1
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Error during ingestion execution for provider {provider}: {e}")
        return new_records_count
