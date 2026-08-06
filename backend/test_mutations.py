import unittest
from fastapi.testclient import TestClient
from backend.main import app

class TestMutationsAPIs(unittest.TestCase):
    """
    Integration test suite verifying the genomic variant mutation REST APIs.
    """
    def setUp(self):
        self.client = TestClient(app)

    def test_get_all_mutations(self):
        """Verifies GET /api/mutations returns a list of all mutations."""
        response = self.client.get("/api/mutations")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))
        if len(data) > 0:
            mutation = data[0]
            self.assertIn("id", mutation)
            self.assertIn("country_code", mutation)
            self.assertIn("country_name", mutation)
            self.assertIn("variant_name", mutation)
            self.assertIn("lineage", mutation)
            self.assertIn("first_detected_date", mutation)
            self.assertIn("transmission_increase_pct", mutation)
            self.assertIn("immune_evasion_score", mutation)
            self.assertIn("severity_multiplier", mutation)

    def test_get_mutations_by_country(self):
        """Verifies GET /api/mutations/{country_code} returns mutations for the country."""
        response = self.client.get("/api/mutations/USA")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))
        for mutation in data:
            self.assertEqual(mutation["country_code"], "USA")

    def test_get_mutations_by_country_404(self):
        """Verifies GET /api/mutations/{country_code} returns 404 for invalid country."""
        response = self.client.get("/api/mutations/XYZ")
        self.assertEqual(response.status_code, 404)

    def test_get_mutations_by_lineage(self):
        """Verifies GET /api/mutations/lineage/{lineage} returns matching mutations."""
        # Find a lineage from the full list first, or fallback BA.6.12
        response_all = self.client.get("/api/mutations")
        self.assertEqual(response_all.status_code, 200)
        data_all = response_all.json()
        
        target_lineage = "BA.6.12"
        if len(data_all) > 0:
            target_lineage = data_all[0]["lineage"]

        response = self.client.get(f"/api/mutations/lineage/{target_lineage}")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(isinstance(data, list))
        for mutation in data:
            self.assertEqual(mutation["lineage"], target_lineage)

if __name__ == "__main__":
    unittest.main()
