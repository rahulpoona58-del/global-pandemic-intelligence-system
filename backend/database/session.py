import os
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import UUID

# Register a custom compilation rule to translate PostgreSQL UUID columns to CHAR(36) in SQLite
@compiles(UUID, 'sqlite')
def compile_uuid_sqlite(type_, compiler, **kw):
    return "CHAR(36)"

# Environment-driven database connection string with safe production fallbacks
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/pandemic_intel"
)

# SQLAlchemy 2.0 requires postgresql:// instead of the legacy postgres:// scheme
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = None

# Try PostgreSQL first if database URL specifies postgresql
try:
    if "postgresql" in DATABASE_URL:
        # Create a temporary test engine with a short timeout to check connectivity
        test_engine = create_engine(
            DATABASE_URL,
            connect_args={"connect_timeout": 2}
        )
        with test_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        test_engine.dispose()
        
        # Connection succeeded! Build the full production PostgreSQL engine
        engine = create_engine(
            DATABASE_URL,
            pool_size=20,
            max_overflow=10,
            pool_timeout=30,
            pool_recycle=1800,
            pool_pre_ping=True,
            echo=False
        )
        print("[DB] Connected successfully to PostgreSQL database.")
except Exception as e:
    print(f"[DB WARNING] Failed to connect to PostgreSQL: {e}")
    print("[DB INFO] Falling back to self-healing local SQLite database...")

# If PostgreSQL engine wasn't successfully created or if DATABASE_URL isn't postgres, fallback to SQLite
if engine is None:
    # Use an absolute SQLite database path in the workspace root
    sqlite_db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "pandemic_intel.db"))
    DATABASE_URL = f"sqlite:///{sqlite_db_path}"
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}, # Required for SQLite multi-threaded access in FastAPI
        echo=False
    )
    print(f"[DB] Initialized local SQLite database at: {sqlite_db_path}")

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
