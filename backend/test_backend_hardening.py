import os
import unittest
from fastapi.testclient import TestClient

os.environ.setdefault("DISABLE_BACKGROUND_SCHEDULER", "true")

from backend.main import app
from backend.test_auth_helpers import ensure_test_operator


class TestBackendHardening(unittest.TestCase):
    """
    Verifies core FastAPI routes, health probes, pagination, Pydantic validation,
    RBAC roles, password reset safety, structured error payloads, and Swagger docs CSP.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.admin_email, cls.admin_password = ensure_test_operator("administrator")
        cls.researcher_email, cls.researcher_password = ensure_test_operator("researcher")

    def _login(self, email: str, password: str):
        return self.client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )

    def test_health_endpoints_and_security_headers(self):
        for path in ("/health", "/api/health"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data["status"], "OPERATIONAL")
            self.assertEqual(data["database"]["status"], "healthy")
            self.assertIn(data["database"]["dialect"], ("postgresql", "sqlite"))
            self.assertIn("redis", data)
            self.assertIn("services", data)
            self.assertIn("X-Request-ID", resp.headers)
            self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(resp.headers["X-Frame-Options"], "DENY")

    def test_swagger_docs_accessible_and_csp_allows_assets(self):
        docs_resp = self.client.get("/docs")
        self.assertEqual(docs_resp.status_code, 200)
        self.assertIn("cdn.jsdelivr.net", docs_resp.headers.get("Content-Security-Policy", ""))
        openapi_resp = self.client.get("/openapi.json")
        self.assertEqual(openapi_resp.status_code, 200)
        paths = openapi_resp.json().get("paths", {})
        for expected in ("/health", "/api/health", "/api/risk", "/api/healthcare", "/api/alerts", "/api/forecast", "/api/advisor"):
            self.assertIn(expected, paths)

    def test_risk_routes_pagination_and_validation(self):
        resp_root = self.client.get("/api/risk?skip=0&limit=3")
        self.assertEqual(resp_root.status_code, 200)
        self.assertLessEqual(len(resp_root.json()), 3)

        resp_global = self.client.get("/api/risk/global?skip=0&limit=3")
        self.assertEqual(resp_global.status_code, 200)
        self.assertEqual(resp_root.json(), resp_global.json())

        # Invalid pagination must trigger Pydantic/FastAPI 422 with structured error format
        bad_resp = self.client.get("/api/risk?limit=9999")
        self.assertEqual(bad_resp.status_code, 422)
        self.assertEqual(bad_resp.json()["error"], "VALIDATION_ERROR")

    def test_healthcare_routes_and_validation(self):
        resp = self.client.get("/api/healthcare?skip=0&limit=4")
        self.assertEqual(resp.status_code, 200)
        self.assertLessEqual(len(resp.json()), 4)

        resp_global = self.client.get("/api/healthcare/global?skip=0&limit=4")
        self.assertEqual(resp_global.status_code, 200)
        self.assertEqual(resp.json(), resp_global.json())

        resp_hist = self.client.get("/api/healthcare/country/USA?skip=0&limit=5")
        self.assertEqual(resp_hist.status_code, 200)
        self.assertLessEqual(len(resp_hist.json()), 5)

    def test_alerts_pagination_and_filtering(self):
        resp = self.client.get("/api/alerts?skip=0&limit=2")
        self.assertEqual(resp.status_code, 200)
        self.assertLessEqual(len(resp.json()), 2)

        resp_crit = self.client.get("/api/alerts?severity=CRITICAL")
        self.assertEqual(resp_crit.status_code, 200)
        for item in resp_crit.json():
            self.assertEqual(item["severity"], "CRITICAL")

    def test_forecast_routes_and_pagination(self):
        resp = self.client.get("/api/forecast?country_code=USA&skip=0&limit=5")
        self.assertEqual(resp.status_code, 200)
        self.assertLessEqual(len(resp.json()), 5)

        resp_country = self.client.get("/api/forecast/country/USA?skip=0&limit=2")
        self.assertEqual(resp_country.status_code, 200)
        self.assertLessEqual(len(resp_country.json()), 2)

        resp_404 = self.client.get("/api/forecast/country/ZZZ")
        self.assertEqual(resp_404.status_code, 404)
        self.assertEqual(resp_404.json()["error"], "HTTP_ERROR")

    def test_advisor_routes_and_auth_guards(self):
        resp_status = self.client.get("/api/advisor")
        self.assertEqual(resp_status.status_code, 200)
        self.assertEqual(resp_status.json()["status"], "READY")

        resp_sector = self.client.get("/api/advisor/sector/USA")
        self.assertEqual(resp_sector.status_code, 200)
        self.assertEqual(resp_sector.json()["country_code"], "USA")

        unauth_chat = self.client.post("/api/advisor/chat", json={"query": "Why is Brazil risk increasing?"})
        self.assertEqual(unauth_chat.status_code, 401)

        login = self._login(self.admin_email, self.admin_password)
        self.assertEqual(login.status_code, 200)
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        for query_text in (
            "Why is Brazil risk increasing?",
            "Which countries are improving?",
            "Where is the next likely hotspot?",
        ):
            chat_resp = self.client.post(
                "/api/advisor/chat",
                json={"query": query_text},
                headers=headers,
            )
            self.assertEqual(chat_resp.status_code, 200)
            payload = chat_resp.json()
            self.assertEqual(payload["query"], query_text)
            self.assertTrue(len(payload["response"]) > 20)

    def test_auth_login_rbac_and_password_reset(self):
        # 1. Administrator login works and can trigger risk calculation
        admin_login = self._login(self.admin_email, self.admin_password)
        self.assertEqual(admin_login.status_code, 200)
        admin_token = admin_login.json()["access_token"]

        calc_resp = self.client.post(
            "/api/risk/calculate",
            json={"country_code": "USA"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        self.assertEqual(calc_resp.status_code, 201)

        # 2. Researcher cannot trigger risk calculation (403 Forbidden)
        res_login = self._login(self.researcher_email, self.researcher_password)
        self.assertEqual(res_login.status_code, 200)
        res_token = res_login.json()["access_token"]
        forbidden_resp = self.client.post(
            "/api/risk/calculate",
            json={"country_code": "USA"},
            headers={"Authorization": f"Bearer {res_token}"},
        )
        self.assertEqual(forbidden_resp.status_code, 403)

        # 3. Password reset request must not crash and must not expose raw reset_token
        reset_resp = self.client.post(
            "/api/auth/password-reset-request",
            json={"email": self.admin_email},
        )
        self.assertEqual(reset_resp.status_code, 200)
        self.assertNotIn("reset_token", reset_resp.json())


if __name__ == "__main__":
    unittest.main()
