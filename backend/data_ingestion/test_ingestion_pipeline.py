import io
import os
import unittest
import urllib.error
import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.data_ingestion.cdc_ingestor import CDCNNDSSIngestor
from backend.data_ingestion.freshness import compute_source_freshness
from backend.data_ingestion.http_client import (
    HealthDataHTTPClient,
    IngestionInvalidResponseError,
    IngestionRateLimitError,
)
from backend.data_ingestion.normalizer import (
    clean_optional_float,
    clean_optional_int,
    clean_text,
    normalize_country,
    normalize_date,
    normalize_disease,
)
from backend.data_ingestion.owid_ingestor import OWIDIngestor
from backend.data_ingestion.storage import (
    IngestionRunStats,
    record_ingestion_history,
)
from backend.data_ingestion.validators import InboundPublicHealthRecord
from backend.data_ingestion.who_ingestor import WHOGHOIngestor, WHOIngestor
from backend.database.models import IngestionHistory, IntelligenceSource, PublicHealthRecord
from backend.database.session import SessionLocal
from backend.main import app


class _DummyHTTPResponse:
    def __init__(self, body: bytes, status: int = 200, url: str = "https://example.org/data.csv", content_type: str = "text/csv"):
        self._body = body
        self.status = status
        self._url = url
        self.headers = {"Content-Type": content_type}

    def read(self) -> bytes:
        return self._body

    def geturl(self) -> str:
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestDataIngestionPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["DISABLE_BACKGROUND_SCHEDULER"] = "true"
        cls.client = TestClient(app)

    def setUp(self):
        self.db = SessionLocal()
        self.test_tag = f"TEST_INGEST_{uuid.uuid4().hex[:8]}"
        self.created_source_names: list[str] = []

    def tearDown(self):
        try:
            self.db.query(PublicHealthRecord).filter(
                PublicHealthRecord.source_name.like("TEST_INGEST_%")
            ).delete(synchronize_session=False)
            for src_name in self.created_source_names:
                src = self.db.query(IntelligenceSource).filter(IntelligenceSource.name == src_name).first()
                if src:
                    self.db.query(IngestionHistory).filter(IngestionHistory.source_id == src.id).delete(synchronize_session=False)
                    self.db.delete(src)
            self.db.commit()
        finally:
            self.db.close()

    def test_normalization_cleaning_and_missing_values(self):
        # Text & HTML cleaning
        self.assertEqual(clean_text("<p>Confirmed <b>25</b>&nbsp;cases</p>"), "Confirmed 25 cases")
        self.assertIsNone(clean_text("   "))
        self.assertIsNone(clean_text("NaN"))
        self.assertIsNone(clean_text("-"))

        # Missing numeric tokens preserve None (no fabricated zeros)
        self.assertIsNone(clean_optional_int(""))
        self.assertIsNone(clean_optional_int("NULL"))
        self.assertIsNone(clean_optional_int(float("nan")))
        self.assertEqual(clean_optional_int("1,250"), 1250)
        self.assertIsNone(clean_optional_float("N/A"))
        self.assertEqual(clean_optional_float("1.45"), 1.45)

        # Country normalization
        self.assertEqual(normalize_country("US", ""), ("USA", "United States"))
        self.assertEqual(normalize_country("", "United States of America"), ("USA", "United States"))
        self.assertEqual(normalize_country("GB", "United Kingdom"), ("GBR", "United Kingdom"))
        self.assertEqual(normalize_country("OWID_WRL", "World"), (None, "Global"))

        # Disease normalization
        self.assertEqual(normalize_disease("SARS-CoV-2"), ("COVID-19", "SARS-CoV-2"))
        self.assertEqual(
            normalize_disease(text_hint="Influenza A(H5N1) - United States"),
            ("Avian Influenza A(H5N1)", "Influenza A virus subtype H5N1"),
        )
        self.assertEqual(normalize_disease("Vibrio cholerae"), ("Cholera", "Vibrio cholerae"))

        # Date normalization
        self.assertEqual(normalize_date("2026-11-24T10:52:39Z"), (date(2026, 11, 24), "DAY"))
        self.assertEqual(normalize_date("2024"), (date(2024, 1, 1), "YEAR"))
        self.assertEqual(normalize_date(year=2025, week=10), (date(2025, 3, 3), "WEEK"))
        # Future date rejected
        self.assertEqual(normalize_date("2099-01-01"), (None, "DAY"))
        # Garbage date rejected
        self.assertEqual(normalize_date("not-a-date"), (None, "DAY"))

    def test_http_client_rejects_html_and_handles_rate_limits(self):
        # 1. HTML redirect when expecting CSV must raise IngestionInvalidResponseError
        html_resp = _DummyHTTPResponse(b"<!DOCTYPE html><html><body>Dashboard</body></html>", content_type="text/html")
        with patch("urllib.request.urlopen", return_value=html_resp):
            with self.assertRaises(IngestionInvalidResponseError):
                HealthDataHTTPClient.fetch("https://covid19.who.int/old.csv", expected_format="csv", retries=2)

        # 2. HTTP 429 rate-limit raises IngestionRateLimitError cleanly after retries
        err_429 = urllib.error.HTTPError(
            url="https://api.example.org/data.json",
            code=429,
            msg="Too Many Requests",
            hdrs={"Retry-After": "0.1"},
            fp=io.BytesIO(b"rate limited"),
        )
        with patch("urllib.request.urlopen", side_effect=err_429):
            with self.assertRaises(IngestionRateLimitError):
                HealthDataHTTPClient.fetch(
                    "https://api.example.org/data.json",
                    expected_format="json",
                    retries=2,
                    initial_delay=0.05,
                    max_retry_after=0.1,
                )

    def test_who_csv_ingestor_validation_dedup_and_provenance(self):
        src_name = f"{self.test_tag}_WHO_CSV"
        self.created_source_names.append(src_name)

        class _TestWHOIngestor(WHOIngestor):
            SOURCE_NAME = src_name

        # Use synthetic CSV with BOM, missing new_deaths, invalid future row, and an isolate test region
        bom_csv = (
            "\ufeffDate_reported,Country_code,Country,WHO_region,New_cases,Cumulative_cases,New_deaths,Cumulative_deaths\n"
            "2026-11-10,MW,Malawi,AFR,120,89000,,2686\n"
            "2026-11-11,MW,Malawi,AFR,140,89140,2,2688\n"
            "2099-12-31,MW,Malawi,AFR,999,999,0,0\n"
            "bad-date,MW,Malawi,AFR,5,10,0,0\n"
        )
        ingestor = _TestWHOIngestor(self.db, source_url="https://data.who.int/test.csv", lookback_days=None)
        persisted = ingestor.process_and_save(raw_csv_override=bom_csv)
        self.assertEqual(persisted, 2)
        self.assertEqual(ingestor.last_stats.validation_rejected, 2)

        stored = (
            self.db.query(PublicHealthRecord)
            .filter(PublicHealthRecord.source_name == src_name)
            .order_by(PublicHealthRecord.observation_date.asc())
            .all()
        )
        self.assertEqual(len(stored), 2)
        self.assertEqual(stored[0].country_code, "MWI")
        self.assertEqual(stored[0].disease, "COVID-19")
        self.assertIsNone(stored[0].new_deaths)  # Unreported death stays None
        self.assertEqual(stored[0].source_url, "https://data.who.int/test.csv")
        self.assertIsNotNone(stored[0].collected_at)

        # Second identical run must deduplicate cleanly
        persisted_2 = ingestor.process_and_save(raw_csv_override=bom_csv)
        self.assertEqual(persisted_2, 0)
        self.assertEqual(ingestor.last_stats.duplicates_skipped, 2)

        # Changed value on 2026-11-11 updates existing row cleanly without creating duplicate
        updated_csv = bom_csv.replace("2026-11-11,MW,Malawi,AFR,140,89140,2,2688", "2026-11-11,MW,Malawi,AFR,155,89155,3,2689")
        persisted_3 = ingestor.process_and_save(raw_csv_override=updated_csv)
        self.assertEqual(persisted_3, 1)
        self.assertEqual(ingestor.last_stats.updated, 1)

    def test_owid_ingestor_missing_values_and_no_fabrication(self):
        src_name = f"{self.test_tag}_OWID"
        self.created_source_names.append(src_name)

        class _TestOWIDIngestor(OWIDIngestor):
            SOURCE_NAME = src_name

        # Only people_vaccinated is reported on day 2; cumulative doses missing -> forward-filled only from day 1;
        # no fake doses synthesized when completely missing
        owid_csv = (
            "location,iso_code,date,total_vaccinations,people_vaccinated,people_fully_vaccinated,people_vaccinated_per_hundred\n"
            "World,OWID_WRL,2026-11-01,1000,600,500,50.0\n"
            "World,OWID_WRL,2026-11-02,,650,,\n"
        )
        ingestor = _TestOWIDIngestor(self.db, source_url="https://catalog.ourworldindata.org/test.csv", lookback_days=None)
        persisted = ingestor.process_and_save(raw_csv_override=owid_csv)
        self.assertEqual(persisted, 2)

        rows = (
            self.db.query(PublicHealthRecord)
            .filter(PublicHealthRecord.source_name == src_name)
            .order_by(PublicHealthRecord.observation_date.asc())
            .all()
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].country_or_region, "Global")
        self.assertEqual(rows[1].people_vaccinated, 650)

        # Second identical run skips duplicates
        self.assertEqual(ingestor.process_and_save(raw_csv_override=owid_csv), 0)
        self.assertEqual(ingestor.last_stats.duplicates_skipped, 2)

    def test_who_gho_and_cdc_nndss_multi_disease_storage(self):
        gho_src = f"{self.test_tag}_WHO_GHO"
        cdc_src = f"{self.test_tag}_CDC_NNDSS"
        self.created_source_names.extend([gho_src, cdc_src])

        class _TestGHO(WHOGHOIngestor):
            SOURCE_NAME = gho_src

        class _TestCDC(CDCNNDSSIngestor):
            SOURCE_NAME = cdc_src

        gho_payload = {
            "value": [
                {"Id": 101, "IndicatorCode": "CHOLERA_0000000002", "SpatialDim": "MWI", "TimeDim": 2024, "NumericValue": 430.0},
                {"Id": 102, "IndicatorCode": "CHOLERA_0000000002", "SpatialDim": "UGA", "TimeDim": 2024, "NumericValue": None, "Value": "-"},
            ]
        }
        gho_ingestor = _TestGHO(self.db)
        self.assertEqual(gho_ingestor.process_and_save(payload_override=gho_payload), 1)
        self.assertEqual(gho_ingestor.last_stats.validation_rejected, 1)

        cdc_payload = [
            {"states": "US RESIDENTS", "year": "2026", "week": "40", "label": "Measles", "m1": "12", "m2": "240"},
            {"states": "US RESIDENTS", "year": "2026", "week": "40", "label": "Anthrax", "m1_flag": "-", "m2_flag": "-"},
        ]
        cdc_ingestor = _TestCDC(self.db)
        self.assertEqual(cdc_ingestor.process_and_save(payload_override=cdc_payload), 1)

        measles = (
            self.db.query(PublicHealthRecord)
            .filter(PublicHealthRecord.source_name == cdc_src, PublicHealthRecord.disease == "Measles")
            .first()
        )
        self.assertIsNotNone(measles)
        self.assertEqual(measles.observation_granularity, "WEEK")
        self.assertEqual(measles.new_cases, 12)
        self.assertEqual(measles.cumulative_cases, 240)

    def test_freshness_monitoring_preserves_last_success_on_unavailability(self):
        src_name = f"{self.test_tag}_FRESHNESS"
        self.created_source_names.append(src_name)

        t1 = datetime.now(timezone.utc) - timedelta(hours=2)
        ok_stats = IngestionRunStats(
            source_name=src_name,
            source_type="WHO",
            source_url="https://data.who.int/feed.csv",
            status="SUCCESS",
            inserted=15,
            latest_observation_date=date(2026, 11, 25),
            collected_at=t1,
        )
        record_ingestion_history(self.db, ok_stats)

        t2 = datetime.now(timezone.utc) - timedelta(minutes=5)
        fail_stats = IngestionRunStats(
            source_name=src_name,
            source_type="WHO",
            source_url="https://data.who.int/feed.csv",
            status="UNAVAILABLE",
            error_message="TimeoutError: upstream timed out",
            collected_at=t2,
        )
        record_ingestion_history(self.db, fail_stats)
        self.db.commit()

        freshness = compute_source_freshness(self.db, stale_threshold_hours=48.0)
        match = next((s for s in freshness["sources"] if s["source_name"] == src_name), None)
        self.assertIsNotNone(match)
        self.assertEqual(match["availability_status"], "UNAVAILABLE")
        self.assertEqual(match["last_attempt_status"], "UNAVAILABLE")
        self.assertIsNotNone(match["last_successful_update"])
        self.assertIn("Last successful update", match["status_message"])
        self.assertIn(src_name, freshness["unavailable_sources"])

        # Simulate stale threshold when a source's latest run is SUCCESS but old
        stale_src = f"{self.test_tag}_STALE"
        self.created_source_names.append(stale_src)
        ok_old = IngestionRunStats(
            source_name=stale_src,
            source_type="WHO",
            source_url="https://data.who.int/feed.csv",
            status="SUCCESS",
            inserted=5,
            collected_at=datetime.now(timezone.utc) - timedelta(hours=5),
        )
        record_ingestion_history(self.db, ok_old)
        self.db.commit()
        stale_report = compute_source_freshness(self.db, stale_threshold_hours=1.0)
        stale_match = next(s for s in stale_report["sources"] if s["source_name"] == stale_src)
        self.assertTrue(stale_match["is_stale"])
        self.assertEqual(stale_match["availability_status"], "STALE")

    def test_ingestion_api_endpoints_and_rbac(self):
        r_status = self.client.get("/api/ingestion/status")
        self.assertEqual(r_status.status_code, 200)
        body = r_status.json()
        self.assertIn("overall_availability", body)
        self.assertIn("sources", body)

        r_hist = self.client.get("/api/ingestion/history?skip=0&limit=5")
        self.assertEqual(r_hist.status_code, 200)
        self.assertIsInstance(r_hist.json(), list)

        r_recs = self.client.get("/api/ingestion/records?skip=0&limit=5")
        self.assertEqual(r_recs.status_code, 200)
        self.assertIsInstance(r_recs.json(), list)

        # Manual ingestion trigger must require admin auth
        unauth_run = self.client.post("/api/ingestion/run")
        self.assertEqual(unauth_run.status_code, 401)

    def test_cdc_nndss_resilience_timeout_http_invalid_empty_retry_and_stale(self):
        import json as _json
        import socket as _socket

        cdc_src = f"{self.test_tag}_CDC_RESILIENCE"
        self.created_source_names.append(cdc_src)

        class _TestCDC(CDCNNDSSIngestor):
            SOURCE_NAME = cdc_src

        ingestor = _TestCDC(self.db, timeout=1.0, retries=3, initial_delay=0.01)

        # 1. Retry behavior + Successful HTTP JSON ingestion (fails twice with 503, succeeds on 3rd attempt)
        valid_rows = [
            {"states": "US RESIDENTS", "year": "2026", "week": "42", "label": "Dengue", "m1": "18", "m2": "310"},
        ]
        err_503 = urllib.error.HTTPError(
            url=ingestor.source_url,
            code=503,
            msg="Service Unavailable",
            hdrs={},
            fp=io.BytesIO(b"busy"),
        )
        ok_resp = _DummyHTTPResponse(
            _json.dumps(valid_rows).encode("utf-8"),
            status=200,
            url=ingestor.source_url,
            content_type="application/json",
        )
        with patch("urllib.request.urlopen", side_effect=[err_503, err_503, ok_resp]) as mocked_open:
            inserted = ingestor.process_and_save()
            self.assertEqual(inserted, 1)
            self.assertEqual(mocked_open.call_count, 3)
            self.assertEqual(ingestor.last_stats.status, "SUCCESS")

        # 2. Timeout preserves persisted records and exposes UNAVAILABLE with last successful update
        with patch("urllib.request.urlopen", side_effect=_socket.timeout("timed out")):
            cnt_timeout = ingestor.process_and_save()
            self.assertEqual(cnt_timeout, 0)
            self.assertEqual(ingestor.last_status, "TIMEOUT")
            self.assertEqual(ingestor.last_stats.status, "TIMEOUT")

        # Existing CDC row remains intact in DB after timeout
        preserved_count = (
            self.db.query(PublicHealthRecord)
            .filter(PublicHealthRecord.source_name == cdc_src)
            .count()
        )
        self.assertEqual(preserved_count, 1)

        # 3. Non-retryable HTTP 404 error handled cleanly without blocking
        err_404 = urllib.error.HTTPError(
            url=ingestor.source_url,
            code=404,
            msg="Not Found",
            hdrs={},
            fp=io.BytesIO(b"not found"),
        )
        with patch("urllib.request.urlopen", side_effect=err_404) as mocked_404:
            self.assertEqual(ingestor.process_and_save(), 0)
            self.assertEqual(mocked_404.call_count, 1)
            self.assertEqual(ingestor.last_status, "HTTP_ERROR")

        # 4. Invalid response (HTML error page or non-array JSON object) -> INVALID_RESPONSE
        html_resp = _DummyHTTPResponse(b"<!DOCTYPE html><html>error</html>", content_type="text/html")
        with patch("urllib.request.urlopen", return_value=html_resp):
            self.assertEqual(ingestor.process_and_save(), 0)
            self.assertEqual(ingestor.last_status, "INVALID_RESPONSE")

        non_list_resp = _DummyHTTPResponse(b'{"error": "unexpected object"}', content_type="application/json")
        with patch("urllib.request.urlopen", return_value=non_list_resp):
            self.assertEqual(ingestor.process_and_save(), 0)
            self.assertEqual(ingestor.last_status, "INVALID_RESPONSE")

        # 5. Empty response (`[]` JSON array) -> EMPTY_RESPONSE & preserves stored rows
        empty_resp = _DummyHTTPResponse(b"[]", content_type="application/json")
        with patch("urllib.request.urlopen", return_value=empty_resp):
            self.assertEqual(ingestor.process_and_save(), 0)
            self.assertEqual(ingestor.last_status, "EMPTY_RESPONSE")
            self.assertEqual(ingestor.last_stats.status, "EMPTY_RESPONSE")

        # 6. Freshness exposes UNAVAILABLE + last successful update after CDC failures
        freshness = compute_source_freshness(self.db, stale_threshold_hours=48.0)
        cdc_fresh = next(s for s in freshness["sources"] if s["source_name"] == cdc_src)
        self.assertEqual(cdc_fresh["availability_status"], "UNAVAILABLE")
        self.assertEqual(cdc_fresh["total_records_stored"], 1)
        self.assertIsNotNone(cdc_fresh["last_successful_update"])

    def test_scheduler_isolates_single_source_failure(self):
        from backend.data_ingestion.scheduler import IngestionScheduler

        sched = IngestionScheduler()
        with patch("backend.data_ingestion.scheduler.WHOIngestor.process_and_save", return_value=3), \
             patch("backend.data_ingestion.scheduler.WHOGHOIngestor.process_and_save", return_value=2), \
             patch("backend.data_ingestion.scheduler.OWIDIngestor.process_and_save", return_value=4), \
             patch("backend.data_ingestion.scheduler.CDCNNDSSIngestor.process_and_save", side_effect=RuntimeError("CDC crashed")), \
             patch("backend.data_ingestion.scheduler.NewsIngestionService.ingest_from_providers", return_value=1):
            summary = sched._execute_sync_cycle()
            self.assertEqual(summary["who_rows"], 3)
            self.assertEqual(summary["who_gho_rows"], 2)
            self.assertEqual(summary["owid_rows"], 4)
            self.assertEqual(summary["cdc_rows"], 0)
            self.assertEqual(summary["cdc_status"], "UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
