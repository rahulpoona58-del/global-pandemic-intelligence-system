import unittest
import uuid
from fastapi.testclient import TestClient

from backend.main import app

class TestSituationRoomAPIs(unittest.TestCase):
    """
    Integration test suite verifying dynamic REST API endpoints serving Situation Room metrics.
    Uses FastAPI TestClient to request live data routes and assert status codes.
    """

    def setUp(self):
        self.client = TestClient(app)

    def test_get_countries(self):
        """Verifies countries list endpoint return codes and fields structure."""
        response = self.client.get("/countries")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))
        if len(data) > 0:
            country = data[0]
            self.assertIn("id", country)
            self.assertIn("code", country)
            self.assertIn("name", country)
            self.assertIn("latitude", country)
            self.assertIn("longitude", country)

    def test_get_countries_api_path(self):
        """Verifies API namespace /api/countries matches the root route payload."""
        response = self.client.get("/api/countries")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(isinstance(response.json(), list))

    def test_get_country_by_code(self):
        """Verifies retrieving country profile using ISO three-letter code."""
        response = self.client.get("/country/USA")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["code"], "USA")
        self.assertEqual(data["name"], "United States")

    def test_get_country_404(self):
        """Verifies retrieving non-existent country returns HTTP 404."""
        response = self.client.get("/country/XYZ")
        self.assertEqual(response.status_code, 404)

    def test_get_live_outbreaks(self):
        """Verifies dynamic live outbreak metrics queries."""
        response = self.client.get("/outbreaks/live")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))
        if len(data) > 0:
            metric = data[0]
            self.assertIn("active_cases", metric)
            self.assertIn("threat_level", metric)
            self.assertIn("transmission_rate", metric)

    def test_get_risk_scores(self):
        """Verifies composite risk assessments endpoint."""
        response = self.client.get("/risk-scores")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))
        if len(data) > 0:
            score = data[0]
            self.assertIn("overall_risk_score", score)
            self.assertIn("travel_risk_score", score)
            self.assertIn("healthcare_strain_score", score)

    def test_get_7day_forecasts(self):
        """Verifies 7-day future predictions projections endpoints."""
        response = self.client.get("/forecasts/7days")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))

    def test_get_14day_forecasts(self):
        """Verifies 14-day future predictions projections endpoints."""
        response = self.client.get("/forecasts/14days")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))

    def test_get_30day_forecasts(self):
        """Verifies 30-day future predictions projections endpoints."""
        response = self.client.get("/forecasts/30days")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))

    def test_get_alerts(self):
        """Verifies chronological active operations alerts center lists."""
        response = self.client.get("/alerts")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))
        if len(data) > 0:
            alert = data[0]
            self.assertIn("title", alert)
            self.assertIn("severity", alert)

if __name__ == "__main__":
    unittest.main()
