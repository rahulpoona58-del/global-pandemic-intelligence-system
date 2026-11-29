import unittest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.session import SessionLocal
from backend.database.models import NewsReport, VerificationResult, EvidenceSource, VerificationHistory
from backend.services.claim_extractor import ClaimExtractor
from backend.services.verification_engine import VerificationEngine
from backend.test_auth_helpers import ensure_test_operator

class TestDiseaseIntelligencePlatform(unittest.TestCase):
    """
    Disease Intelligence & Verification Platform Test Suite.
    Verifies claim extraction, verification engine logic, database integrity, and API routes.
    """
    def setUp(self):
        self.client = TestClient(app)
        self.db = SessionLocal()
        admin_email, admin_password = ensure_test_operator("administrator")
        login_resp = self.client.post(
            "/api/auth/login",
            json={"email": admin_email, "password": admin_password},
        )
        self.assertEqual(login_resp.status_code, 200)
        self.auth_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    def tearDown(self):
        self.db.close()

    def test_claim_extraction(self):
        """Verifies that structured claims are parsed correctly from articles."""
        title = "Nipah virus outbreak reported in Kerala, India"
        content = "Local health authorities in Kerala have reported a cluster of Nipah virus cases in the Kozhikode district. Currently, 25 cases have been confirmed with 3 deaths. Isolations are underway."
        
        claim = ClaimExtractor.extract_claim(title, content)
        self.assertEqual(claim["disease"], "Nipah virus disease")
        self.assertEqual(claim["country"], "India")
        self.assertEqual(claim["state"], "Kerala")
        self.assertEqual(claim["city"], "Kozhikode")
        self.assertEqual(claim["cases"], 25)
        self.assertEqual(claim["deaths"], 3)
        self.assertEqual(claim["reporting_organization"], "Unknown") # No explicit mention of WHO/CDC in text

    def test_verification_engine_confirmed(self):
        """Verifies that a well-supported claim resolves to CONFIRMED."""
        title = "Nipah virus outbreak reported in Kerala, India"
        content = "Local health authorities in Kerala have reported a cluster of Nipah virus cases in the Kozhikode district. Currently, 25 cases have been confirmed with 3 deaths. Isolations are underway."
        
        engine = VerificationEngine()
        result = engine.verify_report(title, content)
        
        self.assertEqual(result["status"], "CONFIRMED")
        self.assertGreaterEqual(result["confidence_score"], 60.0)
        self.assertTrue(len(result["supporting_evidence"]) > 0)
        self.assertEqual(len(result["conflicting_evidence"]), 0)

    def test_verification_engine_unverified(self):
        """Verifies that a report with insufficient evidence resolves to UNVERIFIED."""
        title = "Mysterious space flu detected in Antarctica"
        content = "Reports from research bases claim that scientist is suffering from a mysterious cosmic pathogen. No public health agency has made statements."
        
        engine = VerificationEngine()
        result = engine.verify_report(title, content)
        
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["confidence_score"], 0.0)
        self.assertEqual(len(result["supporting_evidence"]), 0)
        self.assertEqual(result["reasoning"], "Insufficient corroborating evidence was found in trusted public health repositories (WHO, CDC, or Research publications). Claims are classified as UNVERIFIED pending official reporting.")

    def test_disease_intel_api_workflow(self):
        """Performs integration check of the full REST API routing tree."""
        # 1. Fetch reports (should trigger seed data on empty database)
        resp_list = self.client.get("/api/news")
        self.assertEqual(resp_list.status_code, 200)
        reports = resp_list.json()
        self.assertTrue(isinstance(reports, list))
        self.assertGreater(len(reports), 0)

        # 2. Detail lookup of first report
        target_id = reports[0]["id"]
        resp_detail = self.client.get(f"/api/news/{target_id}")
        self.assertEqual(resp_detail.status_code, 200)
        self.assertEqual(resp_detail.json()["id"], target_id)

        # 3. Post verification cycle (unauthenticated rejected, authenticated succeeds)
        unauth_verify = self.client.post("/api/verify", json={"news_report_id": target_id})
        self.assertEqual(unauth_verify.status_code, 401)
        resp_verify = self.client.post(
            "/api/verify",
            json={"news_report_id": target_id},
            headers=self.auth_headers,
        )
        self.assertEqual(resp_verify.status_code, 200)
        v_result = resp_verify.json()
        self.assertEqual(v_result["news_report_id"], target_id)
        self.assertIn("status", v_result)
        self.assertIn("confidence_score", v_result)
        self.assertIn("evidence_sources", v_result)

        # 4. GET verification result detail
        resp_get_result = self.client.get(f"/api/verification/{v_result['id']}")
        self.assertEqual(resp_get_result.status_code, 200)
        self.assertEqual(resp_get_result.json()["id"], v_result["id"])

        # 5. GET verification audit logs history
        resp_hist = self.client.get("/api/verification/history")
        self.assertEqual(resp_hist.status_code, 200)
        history_list = resp_hist.json()
        self.assertTrue(isinstance(history_list, list))
        self.assertGreater(len(history_list), 0)
        self.assertEqual(history_list[0]["news_report_id"], target_id)

if __name__ == "__main__":
    unittest.main()
