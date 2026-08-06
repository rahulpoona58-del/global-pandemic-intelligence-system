import asyncio
import logging
import time
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.database.session import SessionLocal
from backend.data_ingestion.who_ingestor import WHOIngestor
from backend.data_ingestion.owid_ingestor import OWIDIngestor

# Configure scheduler logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("IngestionScheduler")

class IngestionScheduler:
    """
    Asynchronous ETL Pipeline Scheduler for the Global Pandemic Intelligence System.
    Manages periodic synchronizations, transaction locks, and operational run logs.
    """
    def __init__(self, interval_seconds: int = 86400):  # Default 24 hours
        self.interval_seconds = interval_seconds
        self.is_running = False
        self.lock = asyncio.Lock()  # Ensure only one ETL pipeline runs at a time
        
        # Telemetry metrics for operations center auditing
        self.telemetry = {
            "last_run_timestamp": None,
            "last_run_status": "PENDING",
            "last_who_processed": 0,
            "last_owid_processed": 0,
            "total_runs": 0,
            "consecutive_failures": 0
        }

    async def run_pipeline(self) -> dict:
        """Executes the ingestion pipeline for both WHO and OWID datasets."""
        async with self.lock:
            start_time = time.time()
            logger.info("========================================")
            logger.info("ETL PIPELINE RUN STARTED: Global Ops Synchronization")
            logger.info(f"Timestamp: {datetime.now(timezone.utc).isoformat()}")
            logger.info("========================================")
            
            db: Session = SessionLocal()
            try:
                # 1. Trigger WHO Ingestion
                who_ingestor = WHOIngestor(db)
                who_count = await asyncio.to_thread(who_ingestor.process_and_save)
                logger.info(f"[-] WHO Outbreak Ingestion completed. Rows written: {who_count}")

                # 2. Trigger OWID Ingestion
                owid_ingestor = OWIDIngestor(db)
                owid_count = await asyncio.to_thread(owid_ingestor.process_and_save)
                logger.info(f"[-] OWID Vaccination Ingestion completed. Rows written: {owid_count}")

                # Update operational telemetry
                elapsed = round(time.time() - start_time, 2)
                self.telemetry.update({
                    "last_run_timestamp": datetime.now(timezone.utc).isoformat(),
                    "last_run_status": "SUCCESS",
                    "last_who_processed": who_count,
                    "last_owid_processed": owid_count,
                    "total_runs": self.telemetry["total_runs"] + 1,
                    "consecutive_failures": 0
                })
                logger.info("========================================")
                logger.info(f"ETL PIPELINE SUCCESS. Time elapsed: {elapsed}s")
                logger.info("========================================")
                return {"status": "SUCCESS", "who_rows": who_count, "owid_rows": owid_count, "time_taken": elapsed}

            except Exception as e:
                logger.error("========================================")
                logger.error(f"ETL PIPELINE CRITICAL FAILURE: {e}")
                logger.error("========================================")
                self.telemetry.update({
                    "last_run_timestamp": datetime.now(timezone.utc).isoformat(),
                    "last_run_status": "FAILED",
                    "consecutive_failures": self.telemetry["consecutive_failures"] + 1
                })
                return {"status": "FAILED", "error": str(e)}
            finally:
                db.close()

    async def start(self):
        """Launches the persistent background loop scheduler."""
        if self.is_running:
            logger.warning("Scheduler loop already active.")
            return

        self.is_running = True
        logger.info(f"Persistent ETL scheduler initialized. Synchronization interval: {self.interval_seconds}s")
        
        # Trigger an immediate synchronization run on startup to guarantee active operational records
        await self.run_pipeline()

        while self.is_running:
            try:
                # Sleep in intervals, allowing checking of is_running state periodically
                sleep_chunk = 60
                slept = 0
                while slept < self.interval_seconds and self.is_running:
                    await asyncio.sleep(sleep_chunk)
                    slept += sleep_chunk
                
                if self.is_running:
                    await self.run_pipeline()
            except asyncio.CancelledError:
                logger.info("ETL Scheduler loop cancelled by host.")
                break
            except Exception as e:
                logger.error(f"ETL Scheduler loop encountered error: {e}. Attempting restart in 60s...")
                await asyncio.sleep(60)

    def stop(self):
        """Stops the persistent background loop scheduler."""
        logger.info("Stopping persistent ETL scheduler...")
        self.is_running = False

# Global scheduler instance for app startup hooks
global_scheduler = IngestionScheduler()
