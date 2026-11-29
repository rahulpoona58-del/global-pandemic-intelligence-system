import asyncio
import logging
import time
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.data_ingestion.cdc_ingestor import CDCNNDSSIngestor
from backend.data_ingestion.freshness import compute_source_freshness
from backend.data_ingestion.owid_ingestor import OWIDIngestor
from backend.data_ingestion.who_ingestor import WHOGHOIngestor, WHOIngestor
from backend.database.session import SessionLocal
from backend.services.news_ingestion import CDCProvider, NewsIngestionService, WHOProvider

logger = logging.getLogger("IngestionScheduler")


class IngestionScheduler:
    """
    Asynchronous ETL Pipeline Scheduler for the Global Pandemic Intelligence System.
    Coordinates periodic synchronization across WHO, OWID, and CDC public health feeds,
    persists per-source IngestionHistory audit logs, and exposes freshness telemetry.
    """

    def __init__(self, interval_seconds: int = 86400):
        self.interval_seconds = interval_seconds
        self.is_running = False
        self.lock = asyncio.Lock()

        self.telemetry = {
            "last_run_timestamp": None,
            "last_successful_update": None,
            "last_run_status": "PENDING",
            "last_who_processed": 0,
            "last_who_gho_processed": 0,
            "last_owid_processed": 0,
            "last_cdc_processed": 0,
            "last_news_processed": 0,
            "who_status": "PENDING",
            "who_gho_status": "PENDING",
            "owid_status": "PENDING",
            "cdc_status": "PENDING",
            "news_status": "PENDING",
            "total_runs": 0,
            "consecutive_failures": 0,
            "freshness_summary": None,
        }

    def _execute_sync_cycle(self) -> dict:
        """Runs all public health ingestors independently so one failure never blocks others."""
        db: Session = SessionLocal()

        def _run_step(label: str, runner):
            try:
                return runner()
            except Exception as exc:
                db.rollback()
                logger.warning("Isolated ingestion step '%s' failed cleanly: %s", label, exc)
                return None

        try:
            who_ingestor = WHOIngestor(db)
            who_count = _run_step("who_csv", who_ingestor.process_and_save) or 0

            who_gho_ingestor = WHOGHOIngestor(db)
            who_gho_count = _run_step("who_gho", who_gho_ingestor.process_and_save) or 0

            owid_ingestor = OWIDIngestor(db)
            owid_count = _run_step("owid", owid_ingestor.process_and_save) or 0

            cdc_ingestor = CDCNNDSSIngestor(db)
            cdc_count = _run_step("cdc_nndss", cdc_ingestor.process_and_save) or 0

            who_news = WHOProvider()
            cdc_news = CDCProvider()
            news_count = _run_step(
                "news",
                lambda: NewsIngestionService.ingest_from_providers(db, [who_news, cdc_news]),
            ) or 0
            news_status = (
                "CONNECTED"
                if who_news.get_status() == "CONNECTED" or cdc_news.get_status() == "CONNECTED"
                else "UNAVAILABLE"
            )

            freshness = compute_source_freshness(db)
            return {
                "who_rows": who_count,
                "who_gho_rows": who_gho_count,
                "owid_rows": owid_count,
                "cdc_rows": cdc_count,
                "news_rows": news_count,
                "who_status": who_ingestor.last_status if who_ingestor.last_status != "PENDING" else "UNAVAILABLE",
                "who_gho_status": who_gho_ingestor.last_status if who_gho_ingestor.last_status != "PENDING" else "UNAVAILABLE",
                "owid_status": owid_ingestor.last_status if owid_ingestor.last_status != "PENDING" else "UNAVAILABLE",
                "cdc_status": cdc_ingestor.last_status if cdc_ingestor.last_status != "PENDING" else "UNAVAILABLE",
                "news_status": news_status,
                "freshness": freshness,
            }
        finally:
            db.close()

    async def run_pipeline(self) -> dict:
        """Executes the scheduled public health ingestion pipeline safely under an async lock."""
        async with self.lock:
            start_time = time.time()
            logger.info("ETL pipeline run started: WHO, OWID, and CDC Synchronization")

            try:
                result = await asyncio.to_thread(self._execute_sync_cycle)
                statuses = [
                    result["who_status"],
                    result["who_gho_status"],
                    result["owid_status"],
                    result["cdc_status"],
                    result["news_status"],
                ]
                connected_count = sum(1 for st in statuses if st == "CONNECTED")

                now_iso = datetime.now(timezone.utc).isoformat()
                if connected_count == len(statuses):
                    run_status = "SUCCESS"
                    consecutive_failures = 0
                    last_ok = now_iso
                elif connected_count > 0:
                    run_status = "PARTIAL"
                    consecutive_failures = 0
                    last_ok = now_iso
                else:
                    run_status = "UNAVAILABLE"
                    consecutive_failures = self.telemetry["consecutive_failures"] + 1
                    last_ok = self.telemetry["last_successful_update"]

                elapsed = round(time.time() - start_time, 2)
                self.telemetry.update(
                    {
                        "last_run_timestamp": now_iso,
                        "last_successful_update": last_ok,
                        "last_run_status": run_status,
                        "last_who_processed": result["who_rows"],
                        "last_who_gho_processed": result["who_gho_rows"],
                        "last_owid_processed": result["owid_rows"],
                        "last_cdc_processed": result["cdc_rows"],
                        "last_news_processed": result["news_rows"],
                        "who_status": result["who_status"],
                        "who_gho_status": result["who_gho_status"],
                        "owid_status": result["owid_status"],
                        "cdc_status": result["cdc_status"],
                        "news_status": result["news_status"],
                        "total_runs": self.telemetry["total_runs"] + 1,
                        "consecutive_failures": consecutive_failures,
                        "freshness_summary": result["freshness"],
                    }
                )
                logger.info(
                    "ETL pipeline completed: status=%s connected=%d/%d elapsed=%.2fs",
                    run_status,
                    connected_count,
                    len(statuses),
                    elapsed,
                )
                return {
                    "status": run_status,
                    "time_taken": elapsed,
                    **{k: v for k, v in result.items() if k != "freshness"},
                    "freshness": result["freshness"],
                }

            except Exception as exc:
                logger.error("ETL pipeline critical failure: %s", exc, exc_info=True)
                self.telemetry.update(
                    {
                        "last_run_timestamp": datetime.now(timezone.utc).isoformat(),
                        "last_run_status": "FAILED",
                        "consecutive_failures": self.telemetry["consecutive_failures"] + 1,
                    }
                )
                return {"status": "FAILED", "error": str(exc)}

    async def start(self):
        """Launches the persistent background loop scheduler."""
        if self.is_running:
            logger.warning("Scheduler loop already active.")
            return

        self.is_running = True
        logger.info("Persistent ETL scheduler initialized (interval=%ds).", self.interval_seconds)

        await self.run_pipeline()

        while self.is_running:
            try:
                sleep_chunk = 60
                slept = 0
                while slept < self.interval_seconds and self.is_running:
                    await asyncio.sleep(sleep_chunk)
                    slept += sleep_chunk

                if self.is_running:
                    await self.run_pipeline()
            except asyncio.CancelledError:
                logger.info("ETL scheduler loop cancelled.")
                break
            except Exception as exc:
                logger.error("ETL scheduler loop error: %s. Retrying in 60s.", exc)
                await asyncio.sleep(60)

    def stop(self):
        """Stops the persistent background loop scheduler."""
        logger.info("Stopping persistent ETL scheduler.")
        self.is_running = False


global_scheduler = IngestionScheduler()
