import unittest
from fastapi.testclient import TestClient
from datetime import date, datetime, timezone
import uuid
import json

from backend.main import app
from backend.database.session import SessionLocal
from backend.database.models import (
    NewsReport, DiseaseEvent, Claim, EvidenceSource,
    EvidenceLink, IntelligenceSource, VerificationResult,
    SimulationRun, Investigation, Country
)
from backend.services.risk_fusion import RiskFusionService
from backend.services.simulation_engine import SimulationEngineService
from backend.services.pipeline_orchestrator import PipelineOrchestratorService
from backend.test_auth_helpers import ensure_test_operator

class TestPhase8Integration(unittest.TestCase):
    """
    Integration and unit test suite verifying Phase 8: Intelligence Integration.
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

        # Seed minimal required lookup data
        self.country = self.db.query(Country).filter(Country.code == "USA").first()
        if not self.country:
            self.country = Country(
                id=uuid.uuid4(),
                code="USA",
                name="United States",
                latitude=37.0902,
                longitude=-95.7129,
                population=331000000,
                region="Americas"
            )
            self.db.add(self.country)
            self.db.commit()

    def tearDown(self):
        self.db.close()

    def test_risk_fusion_service(self):
        """Verifies calculations in RiskFusionService."""
        data = {
            "cases_growth_rate": 1.3,
            "healthcare_pressure": "CRITICAL",
            "vaccination_coverage": 30.0,
            "mutation_activity": "HIGH",
            "geographic_spread": "PANDEMIC",
            "evidence_confidence": 85.0
        }
        res = RiskFusionService.calculate_fused_risk(data)
        self.assertEqual(res["risk_level"], "CRITICAL")
        self.assertGreater(res["overall_risk_score"], 80.0)
        self.assertIn("Exponential outbreak growth velocity", res["reasoning"])

        # Low confidence fallback
        data["evidence_confidence"] = 15.0
        res_low = RiskFusionService.calculate_fused_risk(data)
        self.assertEqual(res_low["risk_level"], "UNVERIFIED")
        self.assertEqual(res_low["overall_risk_score"], 0.0)

    def test_simulation_engine_service(self):
        """Verifies simulation compartment computations in SimulationEngineService."""
        res = SimulationEngineService.run_scenario(
            population=100000,
            infection_rate=0.25,
            recovery_rate=0.1,
            vaccination_coverage=50.0,
            intervention_level=0.2,
            healthcare_capacity=500.0,
            duration_days=30
        )
        self.assertIn("projected_cases", res)
        self.assertIn("projected_hospital_demand", res)
        self.assertGreater(len(res["projected_cases"]), 0)
        self.assertTrue(isinstance(res["projected_deaths"], int))
        self.assertEqual(res["projected_cases"][0]["day"], 0)

    def test_pipeline_orchestration_flow(self):
        """Verifies the end-to-end orchestration pipeline on a report."""
        report = NewsReport(
            id=uuid.uuid4(),
            title="Lassa Fever outbreak in Weld, Colorado",
            content="A new case cluster of Lassa Fever has been detected.",
            disease="Lassa Fever",
            publication_date=datetime.now(timezone.utc),
            source="WHO",
            language="en"
        )
        self.db.add(report)
        self.db.commit()

        # Run orchestrator
        res = PipelineOrchestratorService.process_report(self.db, report.id)
        self.assertIsNotNone(res)
        self.assertIn("disease_event_id", res)
        self.assertIn("claim_id", res)

        # Cleanup
        db_report = self.db.query(NewsReport).filter(NewsReport.id == report.id).first()
        if db_report:
            self.db.delete(db_report)
        self.db.commit()

    def test_apis_events_and_sources(self):
        """Verifies intelligence events and sources endpoints."""
        response = self.client.get("/api/intelligence/events")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(isinstance(response.json(), list))

        response_sources = self.client.get("/api/intelligence/sources")
        self.assertEqual(response_sources.status_code, 200)
        self.assertTrue(isinstance(response_sources.json(), list))

    def test_apis_evidence_graph(self):
        """Verifies GET /api/evidence/{disease} node relationships structure."""
        response = self.client.get("/api/evidence/Lassa")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("nodes", data)
        self.assertIn("edges", data)

    def test_apis_simulation_run(self):
        """Verifies POST /api/simulation/run and GET /api/simulation/{id} endpoints."""
        payload = {
            "population": 100000,
            "infection_rate": 0.2,
            "recovery_rate": 0.1,
            "vaccination_coverage": 60.0,
            "intervention_level": 0.3,
            "healthcare_capacity": 1000.0,
            "duration_days": 30
        }
        unauth_sim = self.client.post("/api/simulation/run", json=payload)
        self.assertEqual(unauth_sim.status_code, 401)
        response = self.client.post("/api/simulation/run", json=payload, headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("id", data)
        sim_id = data["id"]

        # Retrieve simulation run
        response_get = self.client.get(f"/api/simulation/{sim_id}")
        self.assertEqual(response_get.status_code, 200)
        data_get = response_get.json()
        self.assertEqual(data_get["id"], sim_id)

    def test_apis_investigations(self):
        """Verifies POST /api/investigations and GET /api/investigations/{id} endpoints."""
        payload = {
            "title": "Investigation on Nipah Virus Outbreak",
            "disease": "Nipah",
            "country_code": "USA",
            "notes": "Testing investigation case notes."
        }
        unauth_inv = self.client.post("/api/investigations", json=payload)
        self.assertEqual(unauth_inv.status_code, 401)
        response = self.client.post("/api/investigations", json=payload, headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("id", data)
        inv_id = data["id"]

        # Retrieve investigation details
        response_get = self.client.get(f"/api/investigations/{inv_id}")
        self.assertEqual(response_get.status_code, 200)
        data_get = response_get.json()
        self.assertEqual(data_get["investigation_id"], inv_id)
        self.assertEqual(data_get["title"], payload["title"])

    def test_apis_timeline(self):
        """Verifies GET /api/intelligence/timeline/{disease}."""
        response = self.client.get("/api/intelligence/timeline/Lassa")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(isinstance(response.json(), list))

if __name__ == "__main__":
    unittest.main()
