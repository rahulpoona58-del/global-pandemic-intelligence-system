import os
import time
import logging
from typing import Generator, Dict, Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import UUID

logger = logging.getLogger("DatabaseSession")

# Register a custom compilation rule to translate PostgreSQL UUID columns to CHAR(36) in SQLite
@compiles(UUID, "sqlite")
def compile_uuid_sqlite(type_, compiler, **kw):
    return "CHAR(36)"


def _mask_db_url(url: str) -> str:
    """Masks user credentials in a database URL so passwords are never logged."""
    try:
        parsed = urlparse(url)
        if parsed.password:
            netloc = parsed.netloc.replace(f":{parsed.password}@", ":***@")
            return parsed._replace(netloc=netloc).geturl()
    except Exception:
        pass
    return url.split("@")[-1] if "@" in url else url


def normalize_database_url(raw_url: str) -> str:
    """
    Rewrites legacy postgres:// URL scheme to SQLAlchemy 2.0 postgresql:// and ensures
    Neon managed PostgreSQL hostnames enforce TLS (sslmode=require) when unspecified.
    """
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)

    if url.startswith("postgresql"):
        try:
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower()
            query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
            if host.endswith(".neon.tech") and "sslmode" not in query_params:
                query_params["sslmode"] = "require"
                url = urlunparse(parsed._replace(query=urlencode(query_params)))
        except Exception:
            pass
    return url


def initialize_database_engine(
    raw_url: str,
    require_postgres: bool = False,
):
    """
    Establishes the SQLAlchemy engine with PostgreSQL preferred, strict fail-fast
    when `require_postgres=True`, and SQLite fallback only when permitted.
    """
    normalized_url = normalize_database_url(raw_url)
    active_engine = None
    sqlite_fallback = False
    pg_error: str | None = None

    if "postgresql" in normalized_url:
        connect_timeout = int(os.getenv("PG_CONNECT_TIMEOUT", "10"))
        is_serverless = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
        try:
            test_engine = create_engine(
                normalized_url,
                connect_args={"connect_timeout": connect_timeout},
            )
            with test_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            test_engine.dispose()

            if is_serverless:
                active_engine = create_engine(
                    normalized_url,
                    poolclass=NullPool,
                    pool_pre_ping=True,
                    echo=False,
                )
            else:
                active_engine = create_engine(
                    normalized_url,
                    pool_size=20,
                    max_overflow=10,
                    pool_timeout=30,
                    pool_recycle=1800,
                    pool_pre_ping=True,
                    echo=False,
                )
            logger.info("Connected successfully to PostgreSQL database (%s).", _mask_db_url(normalized_url))
        except Exception as e:
            pg_error = f"{type(e).__name__}: PostgreSQL host unreachable"
            logger.warning(
                "PostgreSQL connection check failed for %s (%s).",
                _mask_db_url(normalized_url),
                type(e).__name__,
            )
            if require_postgres:
                raise RuntimeError(
                    f"REQUIRE_POSTGRES is enabled and PostgreSQL connection failed for {_mask_db_url(normalized_url)}"
                ) from e
            logger.info("Falling back to local SQLite database for non-production/offline continuity.")

    effective_url = normalized_url
    if active_engine is None:
        if "sqlite" in normalized_url:
            effective_url = normalized_url
        else:
            sqlite_fallback = True
            sqlite_db_path = os.path.abspath(
                os.path.join(os.path.dirname(__file__), "..", "..", "pandemic_intel.db")
            )
            effective_url = f"sqlite:///{sqlite_db_path}"

        active_engine = create_engine(
            effective_url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
            echo=False,
        )
        logger.info("Initialized SQLite database engine (%s).", _mask_db_url(effective_url))

    return active_engine, effective_url, sqlite_fallback, pg_error


# Environment-driven database connection string with safe local fallback
RAW_DATABASE_URL = normalize_database_url(
    os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/pandemic_intel")
)
IS_PRODUCTION_ENV = os.getenv("ENVIRONMENT", "development").strip().lower() in {"production", "prod"}
REQUIRE_POSTGRES = (os.getenv("REQUIRE_POSTGRES", "false").strip().lower() == "true") or IS_PRODUCTION_ENV

engine, DATABASE_URL, IS_SQLITE_FALLBACK, POSTGRES_CONNECTION_ERROR = initialize_database_engine(
    RAW_DATABASE_URL,
    require_postgres=REQUIRE_POSTGRES,
)

# Define a transaction-safe local session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False
)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI Context Dependency. Yields an isolated transactional session
    to the active API router and guarantees resource clean-up / closing
    when execution is finished or encounters errors.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_health() -> Dict[str, Any]:
    """
    Performs a lightweight live query (`SELECT 1`) against the active database engine.
    Never returns credentials or connection strings with secrets.
    """
    started = time.perf_counter()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return {
            "status": "healthy",
            "dialect": engine.dialect.name,
            "fallback_active": IS_SQLITE_FALLBACK,
            "latency_ms": latency_ms,
            "postgresql_configured": "postgresql" in RAW_DATABASE_URL,
            "postgresql_error": POSTGRES_CONNECTION_ERROR,
        }
    except Exception as e:
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        logger.error("Database health probe failed: %s", type(e).__name__)
        return {
            "status": "unhealthy",
            "dialect": engine.dialect.name if engine else "unknown",
            "fallback_active": IS_SQLITE_FALLBACK,
            "latency_ms": latency_ms,
            "error": type(e).__name__,
        }
