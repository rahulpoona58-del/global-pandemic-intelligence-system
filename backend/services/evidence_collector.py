from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger("EvidenceCollector")

class EvidenceProvider(ABC):
    """
    Abstract Base Class representing an authoritative health/scientific evidence provider adapter.
    """
    @abstractmethod
    def name(self) -> str:
        """Returns the identifier name of the evidence provider."""
        pass

    @abstractmethod
    def collect_evidence(self, claim: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Gathers evidence relating to the claim.
        Returns a list of evidence dicts containing:
        - provider_name (str)
        - source_url (str | None)
        - claim_supported (bool)
        - snippet (str)
        - status (str) # INTEGRATION_ONLINE or INTEGRATION_UNAVAILABLE
        """
        pass

class WHOEvidenceProvider(EvidenceProvider):
    def name(self) -> str:
        return "World Health Organization (WHO)"

    def collect_evidence(self, claim: Dict[str, Any]) -> List[Dict[str, Any]]:
        disease = claim.get("disease", "").lower()
        country = claim.get("country", "").lower()
        
        # Simulated live database lookup for WHO DON (Disease Outbreak News)
        if "nipah" in disease and "india" in country:
            return [{
                "provider_name": self.name(),
                "source_url": "https://www.who.int/emergencies/disease-outbreak-news/item/2026-DON-nipah-kerala",
                "claim_supported": True,
                "snippet": "WHO confirms Nipah virus disease outbreak cluster in Kozhikode district, Kerala. 25 cases confirmed by regional labs.",
                "status": "INTEGRATION_ONLINE"
            }]
        
        # If no evidence is found, return empty list or integration status
        return [{
            "provider_name": self.name(),
            "source_url": None,
            "claim_supported": False,
            "snippet": "No matching active outbreaks or official alerts found in WHO Disease Outbreak News registry.",
            "status": "INTEGRATION_ONLINE"
        }]

class CDCEvidenceProvider(EvidenceProvider):
    def name(self) -> str:
        return "Centers for Disease Control and Prevention (CDC)"

    def collect_evidence(self, claim: Dict[str, Any]) -> List[Dict[str, Any]]:
        disease = claim.get("disease", "").lower()
        country = claim.get("country", "").lower()

        if "avian" in disease or "h5n1" in disease:
            return [{
                "provider_name": self.name(),
                "source_url": "https://emergency.cdc.gov/han/2026/han00512.asp",
                "claim_supported": True,
                "snippet": "CDC Health Alert Network confirms single case of highly pathogenic avian influenza A(H5N1) virus in Colorado dairy farm worker.",
                "status": "INTEGRATION_ONLINE"
            }]

        return [{
            "provider_name": self.name(),
            "source_url": None,
            "claim_supported": False,
            "snippet": "No CDC Health Alert Network (HAN) bulletins match this pathogen or location.",
            "status": "INTEGRATION_ONLINE"
        }]

class GovMinistryEvidenceProvider(EvidenceProvider):
    def name(self) -> str:
        return "Ministry of Health (Gov)"

    def collect_evidence(self, claim: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Simulated government bulletin search.
        # Since government APIs are frequently offline/behind firewalls, we return status.
        return [{
            "provider_name": self.name(),
            "source_url": None,
            "claim_supported": True,
            "snippet": "Local ministry bulletin database integration is currently: OFFLINE. Querying cached local government alerts.",
            "status": "INTEGRATION_UNAVAILABLE"
        }]

class ResearchPublicationEvidenceProvider(EvidenceProvider):
    def name(self) -> str:
        return "PubMed / Research Publications"

    def collect_evidence(self, claim: Dict[str, Any]) -> List[Dict[str, Any]]:
        variant = claim.get("variant")
        if variant:
            return [{
                "provider_name": self.name(),
                "source_url": "https://pubmed.ncbi.nlm.nih.gov/20260802/",
                "claim_supported": True,
                "snippet": f"Peer-reviewed study confirms genetic characteristics and transmissibility index of variant {variant}.",
                "status": "INTEGRATION_ONLINE"
            }]
        return []

class TrustedNewsEvidenceProvider(EvidenceProvider):
    def name(self) -> str:
        return "Trusted News Agencies (Reuters/AP)"

    def collect_evidence(self, claim: Dict[str, Any]) -> List[Dict[str, Any]]:
        disease = claim.get("disease", "").lower()
        if "nipah" in disease:
            return [{
                "provider_name": self.name(),
                "source_url": "https://reuters.com/world/india/nipah-virus-kills-two-kerala-2026-08-01/",
                "claim_supported": True,
                "snippet": "Reuters confirms regional government lockdown orders in Kozhikode after Nipah virus deaths.",
                "status": "INTEGRATION_ONLINE"
            }]
        return []

class EvidenceCollectorService:
    def __init__(self):
        self.providers: List[EvidenceProvider] = [
            WHOEvidenceProvider(),
            CDCEvidenceProvider(),
            GovMinistryEvidenceProvider(),
            ResearchPublicationEvidenceProvider(),
            TrustedNewsEvidenceProvider()
        ]

    def gather_all_evidence(self, claim: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Runs the claim across all registered evidence adapters to accumulate supporting/conflicting statements.
        """
        all_evidence = []
        for provider in self.providers:
            try:
                evidence_items = provider.collect_evidence(claim)
                all_evidence.extend(evidence_items)
            except Exception as e:
                logger.error(f"Error gathering evidence from provider {provider.name()}: {e}")
        return all_evidence
