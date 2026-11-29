import contextlib
import io
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from alembic import command
from alembic.config import Config

from backend.database.session import (
    _mask_db_url,
    initialize_database_engine,
    normalize_database_url,
)
from backend.services.cache import RedisCache


class TestInfrastructureVerification(unittest.TestCase):
    """
    Verifies database URL handling, REQUIRE_POSTGRES fail-fast behavior,
    Redis health/fallback checks, PostgreSQL Alembic DDL generation,
    and Docker Compose startup/healthcheck/volume configuration.
    """

    def test_database_url_masking_and_postgres_scheme_handling(self):
        normalized = normalize_database_url("postgres://postgres:pw@db:5432/pandemic_intel")
        self.assertTrue(normalized.startswith("postgresql://"))
        masked = _mask_db_url("postgresql://postgres:super-secret-pw@db:5432/pandemic_intel")
        self.assertNotIn("super-secret-pw", masked)
        self.assertIn("***", masked)
        self.assertIn("db:5432/pandemic_intel", masked)

    def test_require_postgres_fails_fast_when_unreachable(self):
        with self.assertRaises(RuntimeError) as ctx:
            initialize_database_engine(
                "postgres://postgres:invalidpw@127.0.0.1:59999/nonexistent",
                require_postgres=True,
            )
        msg = str(ctx.exception)
        self.assertIn("REQUIRE_POSTGRES", msg)
        self.assertNotIn("invalidpw", msg)

    def test_redis_health_check_handles_healthy_and_offline(self):
        mock_client = MagicMock()
        mock_client.ping.return_value = True
        with patch("backend.services.cache.redis.Redis.from_url", return_value=mock_client):
            res_ok = RedisCache.health_check()
            self.assertEqual(res_ok["status"], "healthy")
            self.assertEqual(res_ok["mode"], "redis")

        with patch("backend.services.cache.redis.Redis.from_url", side_effect=ConnectionError("Redis offline")):
            res_err = RedisCache.health_check()
            self.assertEqual(res_err["status"], "degraded_fallback")
            self.assertEqual(res_err["mode"], "database_fallback")
            self.assertEqual(res_err["reason"], "ConnectionError")

    def test_postgresql_alembic_offline_ddl_compiles(self):
        root = Path(__file__).resolve().parent.parent
        buf = io.StringIO()
        cfg = Config(str(root / "backend" / "alembic.ini"), stdout=buf)
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://postgres:postgres@localhost:5432/pandemic_intel"},
            clear=False,
        ):
            with patch("backend.database.session.RAW_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/pandemic_intel"):
                with contextlib.redirect_stdout(buf):
                    command.upgrade(cfg, "head", sql=True)

        ddl = buf.getvalue()
        self.assertIn("CREATE TABLE alembic_version", ddl)
        self.assertIn("CREATE TABLE users", ddl)
        self.assertIn("ec56b5f477dc", ddl)

    def test_docker_compose_production_architecture_wiring(self):
        root = Path(__file__).resolve().parent.parent
        compose_text = (root / "docker-compose.yml").read_text(encoding="utf-8")
        for expected in (
            "postgres:15-alpine",
            "redis:7-alpine",
            "pg_isready",
            "redis-cli",
            "pgdata:/var/lib/postgresql/data",
            "redisdata:/data",
            "alembic -c backend/alembic.ini upgrade head",
            "REQUIRE_POSTGRES",
            "http://localhost:8000/api/health",
            "http://127.0.0.1:3000/",
        ):
            self.assertIn(expected, compose_text)


if __name__ == "__main__":
    unittest.main()
