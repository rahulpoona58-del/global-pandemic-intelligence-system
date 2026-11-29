from sqlalchemy.orm import Session
from datetime import date
from typing import Dict, Any, Optional

from backend.database.models import Country, PandemicMetric, VaccinationMetric, HealthcareCapacity, RiskAssessment

class AdvisorEngine:
    """
    Expert AI Pandemic Advisor Engine. Analyzes real-time pandemic telemetry,
    healthcare capacity strain, and vaccine coverage to generate actionable,
    WHO EOC-grade tactical policy recommendations.
    """

    @staticmethod
    def generate_intervention_plan(db: Session, country_code: str) -> Dict[str, Any]:
        """
        Analyzes a country's active telemetry profile and builds a dynamic,
        multi-phase emergency intervention plan.
        """
        country = db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            return {
                "success": False,
                "error": f"Sector ISO code '{country_code}' not found in registry."
            }

        # Fetch latest metrics
        latest_cases = db.query(PandemicMetric).filter(
            PandemicMetric.country_id == country.id
        ).order_by(PandemicMetric.date.desc()).first()

        latest_vax = db.query(VaccinationMetric).filter(
            VaccinationMetric.country_id == country.id
        ).order_by(VaccinationMetric.date.desc()).first()

        latest_capacity = db.query(HealthcareCapacity).filter(
            HealthcareCapacity.country_id == country.id
        ).order_by(HealthcareCapacity.date.desc()).first()

        latest_risk = db.query(RiskAssessment).filter(
            RiskAssessment.country_id == country.id
        ).order_by(RiskAssessment.date.desc()).first()

        # Fallback values if database is empty
        cases_val = latest_cases.active_cases if latest_cases else 0
        trans_rate = latest_cases.transmission_rate if latest_cases else None
        trans_rate_display = f"{trans_rate:.2f}" if trans_rate is not None else "Unavailable"
        vax_pct = latest_vax.population_vaccinated_pct if latest_vax else 0.0
        stress_idx = latest_capacity.hospital_stress_index if latest_capacity else 0.0
        risk_score = latest_risk.overall_risk_score if latest_risk else 0.0

        # Construct dynamic recommendations based on EOC rules
        recommendations = []
        phase = "PHASE 1: MONITOR & PREVENT"
        threat_status = "STABLE"

        # Threat Assessment
        if risk_score > 75 or stress_idx > 80:
            phase = "PHASE 4: CRITICAL EMERGENCY RESPONSE"
            threat_status = "CRITICAL SHIELD DOWN"
            recommendations.append(
                "🚨 **EMERGENCY DECREE**: Enact immediate regional containment borders and restrict non-essential transit corridors."
            )
            recommendations.append(
                "🏥 **CAPACITY PIPELINE**: Re-allocate military medical reserves to augment hospital staff and deploy mobile field ICUs."
            )
            recommendations.append(
                "📦 **LOGISTICS LOCKDOWN**: Dispatch emergency reserve stocks of PPE and ventilators directly to high-strain sectors."
            )
        elif risk_score > 50 or stress_idx > 50:
            phase = "PHASE 3: TARGETED MITIGATION"
            threat_status = "HIGH THREAT INDEX"
            recommendations.append(
                "⚠️ **MITIGATION PROTOCOLS**: Mandate indoor face shields, reduce public venue capacities by 50%, and transition non-essential work to remote."
            )
            recommendations.append(
                "💉 **BOOSTER EXPANSION**: Initiate fast-track booster clinics targeting healthcare workers and elderly citizens."
            )
            recommendations.append(
                "🧪 **TESTING ESCALATION**: Deploy rapid community diagnostic fleets to isolate transmission hotspots early."
            )
        elif risk_score > 25:
            phase = "PHASE 2: ACTIVE VIGILANCE"
            threat_status = "ELEVATED LEVEL"
            recommendations.append(
                "🛡️ **VIGILANCE PROTOCOLS**: Increase surveillance monitoring, step up wastewater testing, and ensure secure stockpiles."
            )
            recommendations.append(
                "📢 **IMMUNIZATION CAMPAIGN**: Run targeted vaccination drives in under-vaccinated sectors to elevate community coverage."
            )
        else:
            recommendations.append(
                "✅ **MAINTENANCE ROUTINE**: Continue routine genomic sequencing, standard diagnostic testing, and active border screening."
            )

        # Custom tailored insights based on specific capacity stats
        insights = []
        if latest_capacity:
            if latest_capacity.total_icu_beds > 0 and (latest_capacity.occupied_icu_beds / latest_capacity.total_icu_beds) > 0.85:
                insights.append(
                    f"Critically high ICU bed occupancy ({round(latest_capacity.occupied_icu_beds/latest_capacity.total_icu_beds*100, 1)}%). Urgent diversion of stable patients to secondary treatment hubs is advised."
                )
            if latest_capacity.ventilator_utilization_rate > 0.70:
                insights.append(
                    f"Ventilator demand is reaching extreme limits ({round(latest_capacity.ventilator_utilization_rate*100, 1)}% utilization). Request reserve equipment allocation from WHO central logistical hubs."
                )
            if latest_capacity.ppe_supply_days and latest_capacity.ppe_supply_days < 14:
                insights.append(
                    f"Critical shortage warning: PPE reserves stand at only {latest_capacity.ppe_supply_days} days. Restrict non-emergency surgeries to conserve protective shields."
                )

        if latest_vax and vax_pct < 70.0:
            insights.append(
                f"Vaccination levels are lagging at {vax_pct}%. Acceleration of community immunization is highly critical to avoid upcoming stress waves."
            )

        # If no specific insights generated, provide a standard one
        if not insights:
            insights.append("All primary indicators are within safe baseline operating tolerances.")

        # Formatting detailed response markdown
        markdown_plan = f"""### EOC TACTICAL ANALYSIS REPORT // SECTOR: {country.name} ({country.code})
**REPORT DATE**: {date.today().isoformat()} UTC
**STATUS SUMMARY**: {threat_status} (RISK INDEX: {risk_score:.1f})
**CURRENT OPERATIONS STANDARD**: {phase}

---

#### 1. PRIMARY SYSTEM TELEMETRY
* **Active Outbreak Cases**: {cases_val:,}
* **Active R-Transmission Rate**: {trans_rate_display}
* **Immunization Coverage**: {vax_pct:.1f}%
* **Hospital Strains Coefficient**: {stress_idx:.1f} / 100

#### 2. IMMEDIATE STRATEGIC INTERVENTIONS
{chr(10).join(recommendations)}

#### 3. CLINICAL CONSTRAINTS & WARNING DETECTIONS
{chr(10).join([f'* ⚠️ **WARNING**: {ins}' for ins in insights])}

---
*WHO EMERGENCY OPERATIONS CENTER (EOC) // AUTOMATED PANDEMIC INTELLIGENCE ENGINE*
"""

        return {
            "success": True,
            "country_name": country.name,
            "country_code": country.code,
            "phase": phase,
            "threat_status": threat_status,
            "risk_score": risk_score,
            "stress_index": stress_idx,
            "recommendations": recommendations,
            "insights": insights,
            "markdown": markdown_plan
        }
