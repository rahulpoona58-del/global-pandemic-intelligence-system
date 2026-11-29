import os
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

os.environ.setdefault("DISABLE_BACKGROUND_SCHEDULER", "true")

from backend.auth.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    validate_security_configuration,
)
from backend.database.seed import _load_env_operator_accounts
from backend.main import CORS_ORIGINS, app
from backend.test_auth_helpers import ensure_test_operator


class TestSecurityAndQAAudit(unittest.TestCase):
    """
    Comprehensive QA & Security Audit test suite covering:
    - SQL injection payload resistance across path & query parameters
    - JWT token type confusion, tampering, and production secret enforcement
    - Unauthenticated mutating endpoint guards & RBAC role escalation enforcement
    - Strict input validation & non-leaking structured error handling
    - CORS wildcard & credential safety + security response headers
    - Environment-configured operator seeding safety (no hardcoded defaults)
    - Infrastructure & config file sanity
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.admin_email, admin_password = ensure_test_operator("administrator")
        admin_login = cls.client.post(
            "/api/auth/login",
            json={"email": cls.admin_email, "password": admin_password},
        )
        assert admin_login.status_code == 200, admin_login.text
        cls.admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        researcher_email, researcher_password = ensure_test_operator("researcher")
        researcher_login = cls.client.post(
            "/api/auth/login",
            json={"email": researcher_email, "password": researcher_password},
        )
        assert researcher_login.status_code == 200, researcher_login.text
        cls.researcher_headers = {"Authorization": f"Bearer {researcher_login.json()['access_token']}"}

    def test_sql_injection_payloads_safely_parameterized(self):
        sqli_country_payloads = [
            "USA' OR '1'='1",
            "USA; DROP TABLE countries;--",
            "' UNION SELECT email, hashed_password FROM users--",
        ]
        for payload in sqli_country_payloads:
            resp = self.client.get(f"/api/country/{payload}")
            self.assertIn(resp.status_code, (404, 422))
            body_text = resp.text.lower()
            self.assertNotIn("sqlite", body_text)
            self.assertNotIn("postgresql", body_text)
            self.assertNotIn("traceback", body_text)

        # Query-string SQLi on forecast & evidence & mutation endpoints
        resp_fc = self.client.get("/api/forecast", params={"country_code": "' OR '1'='1"})
        self.assertEqual(resp_fc.status_code, 422)  # min/max length=3 constraint catches it

        resp_ev = self.client.get("/api/evidence/%27%20OR%201%3D1--")
        self.assertEqual(resp_ev.status_code, 200)
        self.assertEqual(resp_ev.json()["edges"], [])

        resp_mut = self.client.get("/api/mutations/lineage/' OR '1'='1")
        self.assertEqual(resp_mut.status_code, 200)
        self.assertEqual(resp_mut.json(), [])

    def test_authentication_token_weaknesses_and_secret_enforcement(self):
        # 1. Refresh token must NOT be accepted as an access Bearer token
        refresh = create_refresh_token(subject="00000000-0000-0000-0000-000000000001")
        resp_me = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {refresh}"})
        self.assertEqual(resp_me.status_code, 401)

        # 2. Access token must NOT be accepted on /api/auth/refresh
        access = create_access_token(
            subject="00000000-0000-0000-0000-000000000001",
            email=self.admin_email,
            role="administrator",
        )
        resp_refresh = self.client.post("/api/auth/refresh", json={"refresh_token": access})
        self.assertEqual(resp_refresh.status_code, 401)

        # 3. Tampered JWT signature rejected cleanly
        tampered = access[:-4] + "XXXX"
        self.assertIsNone(decode_token(tampered))
        resp_tampered = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {tampered}"})
        self.assertEqual(resp_tampered.status_code, 401)

        # 4. Production secret validation rejects default or short JWT secrets
        with self.assertRaises(RuntimeError):
            validate_security_configuration(
                environment="production",
                secret_key="who-eoc-emergency-tactical-secret-key-2026",
            )
        with self.assertRaises(RuntimeError):
            validate_security_configuration(environment="production", secret_key="too-short")
        validate_security_configuration(
            environment="production",
            secret_key="a-very-strong-random-production-secret-at-least-32-chars",
        )

    def test_authorization_guards_on_mutating_and_privileged_routes(self):
        # Unauthenticated POST requests must be blocked with 401
        protected_posts = [
            ("/api/verify", {"news_report_id": "00000000-0000-0000-0000-000000000001"}),
            ("/api/simulation/run", {"population": 10000, "duration_days": 10}),
            ("/api/investigations", {"title": "Unauthorized Ticket"}),
            ("/api/risk/calculate", {"country_code": "USA"}),
            ("/api/forecast/generate/USA", None),
            ("/api/ml/forecast/lstm/USA", None),
            ("/api/advisor/chat", {"query": "Summarize outbreaks"}),
        ]
        for path, payload in protected_posts:
            resp = self.client.post(path, json=payload) if payload is not None else self.client.post(path)
            self.assertEqual(resp.status_code, 401, f"Expected 401 for unauthenticated POST {path}, got {resp.status_code}")

        # Researcher role cannot access analyst/admin-only ML & Risk calculation endpoints (403)
        resp_risk = self.client.post(
            "/api/risk/calculate",
            json={"country_code": "USA"},
            headers=self.researcher_headers,
        )
        self.assertEqual(resp_risk.status_code, 403)

        resp_lstm = self.client.post(
            "/api/ml/forecast/lstm/USA",
            headers=self.researcher_headers,
        )
        self.assertEqual(resp_lstm.status_code, 403)

    def test_input_validation_and_error_handling(self):
        # Malformed UUID path parameters return 422 VALIDATION_ERROR without stack trace
        for url in (
            "/api/news/not-a-valid-uuid",
            "/api/simulation/not-a-valid-uuid",
            "/api/investigations/not-a-valid-uuid",
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 422)
            self.assertEqual(resp.json()["error"], "VALIDATION_ERROR")

        # Empty or oversized advisor prompt rejected
        empty_chat = self.client.post(
            "/api/advisor/chat",
            json={"query": "   "},
            headers=self.admin_headers,
        )
        self.assertEqual(empty_chat.status_code, 400)

        long_chat = self.client.post(
            "/api/advisor/chat",
            json={"query": "A" * 2005},
            headers=self.admin_headers,
        )
        self.assertEqual(long_chat.status_code, 422)

        # Invalid simulation parameters (duration_days > 365, recovery_rate <= 0)
        bad_sim = self.client.post(
            "/api/simulation/run",
            json={"population": 1000, "recovery_rate": 0.0, "duration_days": 999},
            headers=self.admin_headers,
        )
        self.assertEqual(bad_sim.status_code, 422)

        # Nonexistent country ISO code returns structured 404
        missing_country = self.client.get("/api/risk/explain/ZZZ")
        self.assertEqual(missing_country.status_code, 404)
        self.assertEqual(missing_country.json()["error"], "HTTP_ERROR")

    def test_cors_and_security_headers(self):
        # Wildcard origin must never be enabled alongside allow_credentials=True
        self.assertNotIn("*", CORS_ORIGINS)

        allowed_preflight = self.client.get(
            "/api/health",
            headers={"Origin": "http://localhost:3000"},
        )
        self.assertEqual(allowed_preflight.status_code, 200)
        self.assertEqual(allowed_preflight.headers.get("access-control-allow-origin"), "http://localhost:3000")

        disallowed_req = self.client.get(
            "/api/health",
            headers={"Origin": "https://evil-attacker.example"},
        )
        self.assertEqual(disallowed_req.status_code, 200)
        self.assertIsNone(disallowed_req.headers.get("access-control-allow-origin"))
        self.assertEqual(disallowed_req.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(disallowed_req.headers.get("X-Frame-Options"), "DENY")

    def test_infrastructure_files_present_and_hardened(self):
        root = Path(__file__).resolve().parent.parent
        self.assertTrue((root / "docker-compose.yml").is_file())
        self.assertTrue((root / ".env.example").is_file())
        self.assertTrue((root / "backend" / "Dockerfile").is_file())
        self.assertTrue((root / "frontend" / "Dockerfile").is_file())
        self.assertTrue((root / "nginx" / "nginx.conf").is_file())

        compose_text = (root / "docker-compose.yml").read_text(encoding="utf-8")
        self.assertNotIn("version:", compose_text)
        self.assertIn("PYTHONPATH=/app", compose_text)
        self.assertIn("condition: service_healthy", compose_text)

    def test_seed_has_no_hardcoded_passwords_when_env_unset(self):
        from unittest.mock import patch

        with patch.dict(os.environ, {"ENVIRONMENT": "production"}, clear=False):
            for k in (
                "SEED_ADMIN_PASSWORD",
                "SEED_ANALYST_PASSWORD",
                "SEED_RESEARCHER_PASSWORD",
            ):
                os.environ.pop(k, None)
            self.assertEqual(_load_env_operator_accounts(), [])


if __name__ == "__main__":
    unittest.main()
