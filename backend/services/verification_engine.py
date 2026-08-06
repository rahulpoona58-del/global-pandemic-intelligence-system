from typing import Dict, Any, List
import logging

from backend.services.claim_extractor import ClaimExtractor
from backend.services.evidence_collector import EvidenceCollectorService

logger = logging.getLogger("VerificationEngine")

class VerificationEngine:
    """
    Core AI reasoning layer verifying news reports against collected evidence.
    Classifies validity strictly using authoritative corroboration.
    """
    def __init__(self):
        self.evidence_service = EvidenceCollectorService()

    def verify_report(self, title: str, content: str) -> Dict[str, Any]:
        """
        Extracts claims, gathers evidence, and calculates verification metrics.
        Returns a dictionary with verification results.
        """
        # 1. Claim Extraction
        claim = ClaimExtractor.extract_claim(title, content)
        
        # 2. Evidence Collection
        evidence_list = self.evidence_service.gather_all_evidence(claim)
        
        # 3. Separate Supporting vs. Conflicting evidence
        supporting = []
        conflicting = []
        provider_summary_parts = []
        
        has_authoritative_support = False
        confidence_score = 0.0

        for ev in evidence_list:
            provider = ev["provider_name"]
            status = ev["status"]
            snippet = ev.get("snippet", "")
            
            # If the integration is unavailable, log it but do not count as verified evidence
            if status == "INTEGRATION_UNAVAILABLE":
                provider_summary_parts.append(f"{provider}: Integration Offline (Using cached records)")
                continue

            provider_summary_parts.append(f"{provider}: Online")

            if "No matching active outbreaks" in snippet or "No CDC Health Alert" in snippet:
                # This is uncorroborated, not necessarily conflicting, unless it contradicts a specific number
                continue

            if ev["claim_supported"]:
                supporting.append(ev)
                # Assign confidence weights based on provider authority
                if "WHO" in provider or "World Health" in provider:
                    confidence_score += 45.0
                    has_authoritative_support = True
                elif "CDC" in provider or "Centers for Disease" in provider:
                    confidence_score += 45.0
                    has_authoritative_support = True
                elif "PubMed" in provider or "Research" in provider:
                    confidence_score += 30.0
                elif "Reuters" in provider or "News Agencies" in provider:
                    confidence_score += 20.0
            else:
                conflicting.append(ev)
                confidence_score -= 30.0

        # Cap confidence score between 0 and 100
        confidence_score = max(0.0, min(100.0, confidence_score))

        # 4. Classify Verification Status
        # Default to UNVERIFIED if there is no authoritative supporting evidence
        if not has_authoritative_support and len(supporting) == 0:
            status = "UNVERIFIED"
            reasoning = "Insufficient corroborating evidence was found in trusted public health repositories (WHO, CDC, or Research publications). Claims are classified as UNVERIFIED pending official reporting."
        elif len(conflicting) > 0:
            status = "CONFLICTING_EVIDENCE"
            reasoning = "Authoritative databases returned conflicting statements regarding this outbreak report. Verify case/death counts against local ministries of health."
        elif confidence_score >= 60.0:
            status = "CONFIRMED"
            reasoning = f"The reported outbreak is officially CONFIRMED. Both the disease, location, and case telemetry align with statements published by the {supporting[0]['provider_name']}."
        elif confidence_score >= 30.0:
            status = "LIKELY_TRUE"
            reasoning = "The reported outbreak is LIKELY_TRUE. Corroborating scientific or news agency bulletins support the claim, though official WHO/CDC dashboard synchronization is pending."
        else:
            # Fallback
            status = "UNVERIFIED"
            reasoning = "Evidence was insufficient or of low confidence to authenticate this report. Classified as UNVERIFIED."

        # If a report explicitly contradicts known parameters, it can be marked LIKELY_FALSE
        if len(supporting) == 0 and len(conflicting) > 0:
            status = "LIKELY_FALSE"
            reasoning = "The claim is actively contradicted by public health reports and is LIKELY_FALSE."

        return {
            "status": status,
            "confidence_score": round(confidence_score, 2),
            "supporting_evidence": supporting,
            "conflicting_evidence": conflicting,
            "provider_summary": "; ".join(provider_summary_parts),
            "reasoning": reasoning,
            "extracted_claim": claim
        }
