import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.ai_advisor.extractor import ContextExtractor
from backend.ai_advisor.providers import (
    GeminiBackendProvider,
    LLMGenerationResult,
    LocalDeterministicProvider,
    OpenAICompatibleProvider,
    get_configured_llm_provider,
)
from backend.database.session import SessionLocal
from backend.main import app
from backend.test_auth_helpers import ensure_test_operator


class TestAIPandemicAdvisorEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["DISABLE_BACKGROUND_SCHEDULER"] = "true"
        cls.client = TestClient(app)
        admin_email, admin_password = ensure_test_operator("administrator")
        login_resp = cls.client.post(
            "/api/auth/login",
            json={"email": admin_email, "password": admin_password},
        )
        assert login_resp.status_code == 200, login_resp.text
        cls.auth_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    def test_advisor_status_and_context_extractor_freshness(self):
        status_resp = self.client.get("/api/advisor")
        self.assertEqual(status_resp.status_code, 200)
        body = status_resp.json()
        self.assertEqual(body["status"], "READY")
        self.assertIn("llm_provider", body)
        self.assertIn("data_last_updated", body)
        self.assertFalse(body["medically_validated"])
        self.assertIn("NOT a medical diagnosis tool", body["disclaimer"])

        db = SessionLocal()
        try:
            docs = ContextExtractor.extract_all_documents(db)
            doc_types = {d["metadata"]["type"] for d in docs}
            self.assertIn("DATA_FRESHNESS", doc_types)
            self.assertIn("EPIDEMIOLOGY", doc_types)
            self.assertIn("CLINICAL_CAPACITY", doc_types)
        finally:
            db.close()

    def test_all_eight_advisor_capabilities_grounded_with_citations(self):
        queries_and_checks = [
            (
                "What pandemic data is currently available and when was it last updated?",
                ["Availability", "Tracked Diseases", "Last Live Ingestion Sync"],
            ),
            (
                "Summarize current outbreak information and recent reports.",
                ["Outbreak", "Observed", "Supporting Data Sources"],
            ),
            (
                "Explain any unusual changes or anomalies in USA metrics.",
                ["Anomaly", "Isolation Forest", "OBSERVED"],
            ),
            (
                "Explain USA risk score and how it is calculated.",
                ["Risk Assessment Explanation", "OBSERVED", "active_caseload_density"],
            ),
            (
                "Summarize available forecasting results for USA.",
                ["PREDICTED", "Supporting Data Sources"],
            ),
            (
                "Compare United States and Brazil pandemic metrics.",
                ["Comparative", "United States", "Brazil"],
            ),
            (
                "Compare outbreak metrics by region.",
                ["WHO Region", "Observed"],
            ),
            (
                "Explain healthcare capacity indicators such as ICU occupancy and PPE.",
                ["Healthcare Capacity", "ICU Occupancy", "Stress Index"],
            ),
        ]

        for query_text, expected_substrings in queries_and_checks:
            resp = self.client.post(
                "/api/advisor/chat",
                json={"query": query_text},
                headers=self.auth_headers,
            )
            self.assertEqual(resp.status_code, 200, f"Failed for '{query_text}': {resp.text}")
            data = resp.json()
            self.assertFalse(data["medically_validated"])
            self.assertIn("NOT a medical diagnosis tool", data["response"])
            self.assertIsNotNone(data["data_last_updated"])
            self.assertIsInstance(data["citations"], list)
            self.assertGreater(len(data["citations"]), 0)
            for fragment in expected_substrings:
                self.assertIn(fragment, data["response"], f"Missing '{fragment}' in reply to '{query_text}'")

    def test_unavailable_information_handled_honestly(self):
        resp = self.client.post(
            "/api/advisor/chat",
            json={"query": "Tell me about xylophonitis on Atlantis Mars Colony."},
            headers=self.auth_headers,
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn("No matching records were found", body["response"])
        self.assertIn("NOT a medical diagnosis tool", body["response"])

    def test_llm_provider_interface_and_safe_fallback(self):
        # Default with no API keys falls back to local deterministic provider
        with patch.dict(os.environ, {"OPENAI_API_KEY": "", "GEMINI_API_KEY": "", "LLM_PROVIDER": ""}, clear=False):
            p = get_configured_llm_provider()
            self.assertIsInstance(p, LocalDeterministicProvider)

        # OpenAI config auto-selection when OPENAI_API_KEY set
        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test-placeholder", "LLM_PROVIDER": ""}, clear=False):
            p = get_configured_llm_provider()
            self.assertIsInstance(p, OpenAICompatibleProvider)
            self.assertTrue(p.is_configured())

        # Gemini config selection when LLM_PROVIDER=gemini
        with patch.dict(os.environ, {"GEMINI_API_KEY": "gm-test-placeholder", "LLM_PROVIDER": "gemini"}, clear=False):
            p = get_configured_llm_provider()
            self.assertIsInstance(p, GeminiBackendProvider)
            self.assertTrue(p.is_configured())

        # Verify external LLM call reuse + safe fallback on upstream error
        mock_provider = OpenAICompatibleProvider(api_key="sk-test-placeholder")
        with patch("backend.ai_advisor.generator.get_configured_llm_provider", return_value=mock_provider):
            with patch.object(
                mock_provider,
                "generate",
                return_value=LLMGenerationResult(
                    text="Synthesized answer citing WHO data. NOT a medical diagnosis tool.",
                    provider_name="openai",
                    model_name="gpt-4o-mini",
                    used_external_llm=True,
                ),
            ):
                ok_resp = self.client.post(
                    "/api/advisor/chat",
                    json={"query": "Explain USA risk score."},
                    headers=self.auth_headers,
                )
                self.assertEqual(ok_resp.status_code, 200)
                self.assertEqual(ok_resp.json()["provider_used"], "openai")

            with patch.object(mock_provider, "generate", side_effect=RuntimeError("Upstream LLM timeout")):
                fallback_resp = self.client.post(
                    "/api/advisor/chat",
                    json={"query": "Explain USA risk score."},
                    headers=self.auth_headers,
                )
                self.assertEqual(fallback_resp.status_code, 200)
                fb_data = fallback_resp.json()
                self.assertEqual(fb_data["provider_used"], "local_grounded_engine")
                self.assertEqual(fb_data["fallback_reason"], "RuntimeError")
                self.assertIn("Risk Assessment Explanation", fb_data["response"])


if __name__ == "__main__":
    unittest.main()
