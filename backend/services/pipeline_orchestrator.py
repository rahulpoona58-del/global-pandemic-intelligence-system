from sqlalchemy.orm import Session
import uuid
from datetime import datetime, timezone
import json

from backend.database.models import (
    NewsReport, DiseaseEvent, Claim, EvidenceSource,
    EvidenceLink, IntelligenceSource, VerificationResult, SimulationRun
)
from backend.services.verification_engine import VerificationEngine
from backend.services.claim_extractor import ClaimExtractor
from backend.services.risk_fusion import RiskFusionService
from backend.services.simulation_engine import SimulationEngineService

class PipelineOrchestratorService:
    """
    Orchestrates the complete decision support pipeline:
    Disease Report -> Claim -> Evidence Links -> Verification -> Risk Assessment -> Simulation Scenario.
    """
    @classmethod
    def process_report(cls, db: Session, report_id: uuid.UUID) -> dict:
        # 1. Fetch Ingested Disease Report
        report = db.query(NewsReport).filter(NewsReport.id == report_id).first()
        if not report:
            raise ValueError(f"NewsReport ID {report_id} not found.")

        # 2. Extract Claim
        claims_data = ClaimExtractor.extract_claim(report.title, report.content)
        
        # 3. Create or Fetch Monitored Disease Event
        disease_name = claims_data.get("disease") or report.disease or "Unknown Pathogen"
        raw_country = claims_data.get("country") or report.country or "United States"

        # Match country coordinates or lookup from database by code or name
        from backend.database.models import Country
        country = db.query(Country).filter(
            (Country.code == str(raw_country).upper()) |
            (Country.name.ilike(f"%{raw_country}%"))
        ).first()
        if not country:
            country = db.query(Country).first()
        country_code = country.code if country else "USA"

        # Check for existing disease event
        disease_event = db.query(DiseaseEvent).filter(
            DiseaseEvent.disease == disease_name,
            DiseaseEvent.country_code == country_code
        ).first()

        # Gather latest health and vax metrics for risk calculations
        from backend.database.models import HealthcareCapacity, VaccinationMetric
        hc = None
        vax = None
        if country:
            hc = db.query(HealthcareCapacity).filter(
                HealthcareCapacity.country_id == country.id
            ).order_by(HealthcareCapacity.date.desc()).first()
            vax = db.query(VaccinationMetric).filter(
                VaccinationMetric.country_id == country.id
            ).order_by(VaccinationMetric.date.desc()).first()

        cases_count = claims_data.get("cases") or report.reported_cases or 100
        deaths_count = claims_data.get("deaths") or report.reported_deaths or 0
        vax_coverage = float(vax.population_vaccinated_pct) if vax else 70.0
        hosp_pressure = "LOW"
        if hc and hc.occupied_icu_beds and hc.total_icu_beds:
            occupancy = hc.occupied_icu_beds / hc.total_icu_beds
            if occupancy > 0.85:
                hosp_pressure = "CRITICAL"
            elif occupancy > 0.6:
                hosp_pressure = "MODERATE"

        if not disease_event:
            disease_event = DiseaseEvent(
                id=uuid.uuid4(),
                disease=disease_name,
                pathogen=claims_data.get("pathogen") or report.pathogen or "Unknown",
                country_code=country_code,
                location=claims_data.get("state") or report.state or "Localized Outbreak",
                current_cases=cases_count,
                growth_rate=1.1, # default active spread
                deaths=deaths_count,
                transmission_indicators="HIGH",
                geographic_spread="LOCALIZED",
                healthcare_pressure=hosp_pressure,
                vaccination_coverage=vax_coverage,
                mutation_activity="STABLE",
                evidence_confidence=80.0
            )
            db.add(disease_event)
            db.flush()
        else:
            # Update event metrics
            disease_event.current_cases += cases_count
            disease_event.deaths += deaths_count
            db.flush()

        # 4. Create Claim record
        claim = Claim(
            id=uuid.uuid4(),
            disease_event_id=disease_event.id,
            text=f"Outbreak report of {disease_name} in {country_code} with {cases_count} cases.",
            source=report.source,
            status="UNVERIFIED",
            confidence_score=0.0
        )
        db.add(claim)
        db.flush()

        # 5. Run Verification Engine
        engine = VerificationEngine()
        verif_data = engine.verify_report(report.title, report.content)
        
        # 6. Save or Update Verification Result
        verification = db.query(VerificationResult).filter(VerificationResult.news_report_id == report_id).first()
        if not verification:
            verification = VerificationResult(
                id=uuid.uuid4(),
                news_report_id=report_id,
                status=verif_data["status"],
                confidence_score=verif_data["confidence_score"],
                evidence_summary=verif_data.get("provider_summary", ""),
                reasoning=verif_data["reasoning"]
            )
            db.add(verification)
        else:
            verification.status = verif_data["status"]
            verification.confidence_score = verif_data["confidence_score"]
            verification.reasoning = verif_data["reasoning"]
        db.flush()

        # Update event and claim confidence
        claim.status = verif_data["status"]
        claim.confidence_score = verif_data["confidence_score"]
        disease_event.evidence_confidence = verif_data["confidence_score"]
        db.flush()

        # 7. Create Evidence Links
        for ev in verif_data.get("supporting_evidence", []) + verif_data.get("conflicting_evidence", []):
            # Check or create target IntelligenceSource registry
            source_reg = db.query(IntelligenceSource).filter(IntelligenceSource.name == ev["provider_name"]).first()
            if not source_reg:
                source_reg = IntelligenceSource(
                    id=uuid.uuid4(),
                    name=ev["provider_name"],
                    source_type=ev.get("source_type") or "NEWS",
                    url=ev.get("source_url") or "",
                    reliability_score=80.0,
                    is_active=True
                )
                db.add(source_reg)
                db.flush()

            link = EvidenceLink(
                id=uuid.uuid4(),
                claim_id=claim.id,
                source_id=source_reg.id,
                url=ev.get("source_url") or "",
                snippet=ev.get("snippet") or "",
                relationship_type="SUPPORTING" if ev.get("claim_supported", True) else "CONFLICTING",
                confidence_weight=20.0
            )
            db.add(link)
        db.flush()

        # 8. Trigger Digital Twin Simulation Run Scenario (labeled model prediction)
        sim_data = SimulationEngineService.run_scenario(
            population=country.population if country else 1000000,
            infection_rate=0.2,
            recovery_rate=0.1,
            vaccination_coverage=vax_coverage,
            intervention_level=0.5,
            healthcare_capacity=float(hc.total_icu_beds) if hc else 5000.0,
            duration_days=90
        )

        sim_run = SimulationRun(
            id=uuid.uuid4(),
            event_id=disease_event.id,
            duration_days=90,
            transmission_rate=0.2,
            vaccination_coverage=vax_coverage,
            intervention_level=0.5,
            healthcare_capacity=float(hc.total_icu_beds) if hc else 5000.0,
            projected_cases=json.dumps(sim_data["projected_cases"]),
            projected_hospital_demand=json.dumps(sim_data["projected_hospital_demand"]),
            projected_deaths=sim_data["projected_deaths"],
            peak_date=sim_data["peak_date"],
            healthcare_overload_probability=sim_data["healthcare_overload_probability"],
            scenario_assumptions=sim_data["scenario_assumptions"]
        )
        db.add(sim_run)
        db.commit()

        return {
            "disease_event_id": str(disease_event.id),
            "claim_id": str(claim.id),
            "verification_status": verif_data["status"],
            "confidence_score": verif_data["confidence_score"],
            "simulation_deaths_estimate": sim_data["projected_deaths"],
            "simulation_overload_prob": sim_data["healthcare_overload_probability"]
        }
