import unittest
from datetime import date
from typing import List, Dict, Any

from backend.ai_advisor.retriever import TFIDFRetriever
from backend.ai_advisor.generator import RAGResponseGenerator

class TestRAGEngineMath(unittest.TestCase):
    """
    Unit test suite for validating RAG semantic matching vectorizations,
    cosine similarity computations, and local EOC report generations.
    """

    def setUp(self):
        # Mock database text chunks representing daily EOC logs
        self.mock_docs: List[Dict[str, Any]] = [
            {
                "text": "Epidemiologic Log: In Brazil (BRA) on 2026-05-30, daily new cases are 59,400. Active cases are 60,000. Threat is CRITICAL. Risk is increasing due to surge vectors.",
                "metadata": {"type": "EPIDEMIOLOGY", "country": "BRA"}
            },
            {
                "text": "Clinical Capacity Log: In Brazil (BRA), Intensive Care Unit (ICU) load is 98.4%. Hospital stress index stands at 93.9.",
                "metadata": {"type": "CLINICAL_CAPACITY", "country": "BRA"}
            },
            {
                "text": "Genomic Variant File: Omicron-Tactical (BA.6.12) detected in South Africa (ZAF). Transmission increase is +65.0%, immune evasion is 0.85.",
                "metadata": {"type": "MUTATION", "country": "ZAF"}
            },
            {
                "text": "Epidemiologic Log: In Australia (AUS), daily cases are declining. Risk index stands at 14.4 (LOW THREAT). Transmission is stable.",
                "metadata": {"type": "EPIDEMIOLOGY", "country": "AUS"}
            }
        ]

    def test_tokenization(self):
        """Validates alphanumeric tokenization and lowercase normalizations."""
        tokens = TFIDFRetriever._tokenize("Why is Brazil risk increasing?!")
        self.assertIn("why", tokens)
        self.assertIn("brazil", tokens)
        self.assertIn("risk", tokens)
        self.assertIn("increasing", tokens)
        # Verify symbols are filtered out
        self.assertNotIn("increasing?!", tokens)

    def test_relevance_score_cos_sim(self):
        """Verifies cosine similarity retrieves the most relevant document chunks."""
        # Query for Brazil's risk increases
        query = "Why is Brazil risk increasing?"
        results = TFIDFRetriever.retrieve(query, self.mock_docs, top_k=2)
        
        # Brazil capacity and epidemiology documents should rank highest
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["metadata"]["country"], "BRA")
        self.assertGreater(results[0]["relevance_score"], 0.0)

    def test_brazil_report_generation(self):
        """Verifies EOC rule generator parses and explains Brazil's critical load rates."""
        query = "Why is Brazil risk increasing?"
        # We pass a None session since our EOC rules are self-contained fallbacks on DB failures
        response = RAGResponseGenerator._generate_local_eoc_response(None, query, [])
        
        self.assertIn("BRAZIL", response)
        self.assertIn("ICU Stress Coefficient", response)
        self.assertIn("98.4% capacity", response)
        self.assertIn("Gamma-Amazonas", response)

    def test_improving_countries_generation(self):
        """Verifies EOC rule generator returns improving zones."""
        query = "Which countries are improving?"
        response = RAGResponseGenerator._generate_local_eoc_response(None, query, [])
        
        self.assertIn("IMPROVING GLOBAL SECTORS", response)
        self.assertIn("Australia (AUS)", response)
        self.assertIn("Declining transmission", response)

    def test_next_hotspot_prediction(self):
        """Verifies EOC rule generator predicts next hotspot using genomic variant indicators."""
        query = "Where is the next likely hotspot?"
        response = RAGResponseGenerator._generate_local_eoc_response(None, query, [])
        
        self.assertIn("PENDING SECTOR OUTBREAKS", response)
        self.assertIn("South Africa", response)
        self.assertIn("BA.6.12", response)
        self.assertIn("Immunity Deficits", response)

if __name__ == "__main__":
    unittest.main()
