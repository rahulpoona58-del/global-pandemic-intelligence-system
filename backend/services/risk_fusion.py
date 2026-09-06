from typing import Dict, Any, List

class RiskFusionService:
    """
    Consolidates diverse epidemiological data points (cases spread, healthcare pressure,
    vaccine rates, genetic mutations, and evidence verification confidence) into a fused risk index.
    """
    @classmethod
    def calculate_fused_risk(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates composite risk metrics from input telemetry parameters:
        - cases_growth_rate: float
        - healthcare_pressure: str (LOW, MODERATE, CRITICAL)
        - vaccination_coverage: float (0.0 to 100.0)
        - mutation_activity: str (LOW, STABLE, HIGH)
        - geographic_spread: str (LOCALIZED, REGIONAL, PANDEMIC)
        - evidence_confidence: float (0.0 to 100.0)
        """
        # Read parameters with safe default fallbacks
        growth_rate = data.get("cases_growth_rate", 1.0)
        hosp_pressure = (data.get("healthcare_pressure") or "UNKNOWN").upper()
        vax_coverage = data.get("vaccination_coverage", 0.0)
        mut_activity = (data.get("mutation_activity") or "UNKNOWN").upper()
        geo_spread = (data.get("geographic_spread") or "UNKNOWN").upper()
        confidence = data.get("evidence_confidence", 50.0)

        risk_factors = []
        base_score = 30.0 # Base nominal risk

        # 1. Evaluate Spread & Growth Rate
        if growth_rate > 1.25:
            base_score += 20.0
            risk_factors.append("Exponential outbreak growth velocity (growth rate > 1.25)")
        elif growth_rate > 1.05:
            base_score += 10.0
            risk_factors.append("Active disease transmission (growth rate > 1.05)")
        elif growth_rate < 0.95:
            base_score -= 10.0

        # 2. Evaluate Healthcare Pressures
        if hosp_pressure == "CRITICAL":
            base_score += 25.0
            risk_factors.append("Critical hospital bed capacity overload and system pressure")
        elif hosp_pressure == "MODERATE":
            base_score += 10.0
            risk_factors.append("Moderate increase in ICU hospital bed admissions")
        elif hosp_pressure == "UNKNOWN":
            risk_factors.append("Healthcare capacity metrics are UNKNOWN")

        # 3. Evaluate Vaccine Barrier
        if vax_coverage > 80.0:
            base_score -= 15.0
        elif vax_coverage < 40.0:
            base_score += 15.0
            risk_factors.append("Low vaccination barrier protection (coverage < 40.0%)")

        # 4. Evaluate Mutation Activity
        if mut_activity == "HIGH":
            base_score += 15.0
            risk_factors.append("High viral genomic mutation activity with potential immune escape lineages")
        elif mut_activity == "STABLE":
            base_score += 5.0

        # 5. Evaluate Geographic Expansion
        if geo_spread == "PANDEMIC":
            base_score += 20.0
            risk_factors.append("Pandemic-level geographic expansion index")
        elif geo_spread == "REGIONAL":
            base_score += 10.0
            risk_factors.append("Regional multi-state geographic spread")

        # Cap overall risk score between 0.0 and 100.0
        overall_risk_score = max(0.0, min(100.0, base_score))

        # Classify risk level
        if overall_risk_score >= 75.0:
            risk_level = "CRITICAL"
        elif overall_risk_score >= 50.0:
            risk_level = "HIGH"
        elif overall_risk_score >= 25.0:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"

        # Formulate justification reasoning text
        if len(risk_factors) == 0:
            reasoning = "Normal monitoring indices. No active threat indicators detected."
        else:
            reasoning = f"Risk is classified as {risk_level} due to: {'; '.join(risk_factors)}."

        # Safety Check: Return UNKNOWN / UNVERIFIED if confidence is below 30.0
        if confidence < 30.0:
            return {
                "overall_risk_score": 0.0,
                "risk_level": "UNVERIFIED",
                "risk_factors": ["Insufficient evidence confidence"],
                "confidence_score": confidence,
                "reasoning": "Evidence confidence is insufficient to compute risk indicators. Classified as UNVERIFIED."
            }

        return {
            "overall_risk_score": round(overall_risk_score, 2),
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "confidence_score": confidence,
            "reasoning": reasoning
        }
