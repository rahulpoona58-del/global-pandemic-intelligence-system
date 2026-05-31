from sqlalchemy.orm import Session
from datetime import date
from typing import List, Dict, Any

from backend.database.models import (
    Country, PandemicMetric, VaccinationMetric,
    HealthcareCapacity, RiskAssessment, Alert, Mutation
)

class ContextExtractor:
    """
    RAG Data Context Extractor. Programmatically converts database tables
    into descriptive, natural language text documents representing chronological
    EOC epidemiologic files.
    """

    @staticmethod
    def extract_all_documents(db: Session, target_date: date = date(2026, 5, 30)) -> List[Dict[str, Any]]:
        """
        Queries all active tables and compiles a list of structured text chunks
        with metadata fields for indexing and retrieval.
        """
        documents = []

        # 1. Fetch Countries & Daily Telemetry Logs
        countries = db.query(Country).all()
        for country in countries:
            # Fetch latest metrics up to target_date
            metric = db.query(PandemicMetric).filter(
                PandemicMetric.country_id == country.id,
                PandemicMetric.date <= target_date
            ).order_by(PandemicMetric.date.desc()).first()

            vax = db.query(VaccinationMetric).filter(
                VaccinationMetric.country_id == country.id,
                VaccinationMetric.date <= target_date
            ).order_by(VaccinationMetric.date.desc()).first()

            capacity = db.query(HealthcareCapacity).filter(
                HealthcareCapacity.country_id == country.id,
                HealthcareCapacity.date <= target_date
            ).order_by(HealthcareCapacity.date.desc()).first()

            risk = db.query(RiskAssessment).filter(
                RiskAssessment.country_id == country.id,
                RiskAssessment.date <= target_date
            ).order_by(RiskAssessment.date.desc()).first()

            if metric:
                # Format Outbreak & Risk Text Chunk
                doc_text = (
                    f"Epidemiologic Log: In {country.name} ({country.code}) on {metric.date}, "
                    f"the daily new outbreak cases are {metric.daily_new_cases:,} and daily new deaths are {metric.daily_new_deaths:,}. "
                    f"Active outbreak cases are estimated at {metric.active_cases:,} with a cumulative cases total of {metric.cumulative_cases:,}. "
                    f"The current virus transmission rate (R-value) is {metric.transmission_rate:.2f}, placing the sector in a '{metric.threat_level}' threat status."
                )
                if risk:
                    doc_text += (
                        f" The calculated composite risk index is {risk.overall_risk_score:.1f} out of 100, "
                        f"with a travel risk score of {risk.travel_risk_score:.1f} and a transmission index multiplier of {risk.transmission_index:.2f}."
                    )
                documents.append({
                    "text": doc_text,
                    "metadata": {"type": "EPIDEMIOLOGY", "country": country.code, "date": str(metric.date)}
                })

            if capacity:
                # Format Clinical Capacity Text Chunk
                bed_occupancy = (capacity.occupied_icu_beds / capacity.total_icu_beds * 100.0) if capacity.total_icu_beds > 0 else 0.0
                doc_text = (
                    f"Clinical Capacity Log: In {country.name} ({country.code}) on {capacity.date}, "
                    f"Intensive Care Unit (ICU) load stands at {capacity.occupied_icu_beds:,} occupied beds out of {capacity.total_icu_beds:,} total capacity "
                    f"({bed_occupancy:.1f}% ICU occupancy rate). The clinical ventilator demand rate is {(capacity.ventilator_utilization_rate * 100.0):.1f}% utilization. "
                    f"The daily composite hospital stress index is evaluated at {capacity.hospital_stress_index:.1f} out of 100. "
                    f"Workforce tracking shows {capacity.healthcare_workers_infected:,} active medical staff infections, "
                    f"with protective PPE gear inventories showing {capacity.ppe_supply_days if capacity.ppe_supply_days is not None else 'depleted'} days remaining."
                )
                documents.append({
                    "text": doc_text,
                    "metadata": {"type": "CLINICAL_CAPACITY", "country": country.code, "date": str(capacity.date)}
                })

            if vax:
                # Format Immunization Text Chunk
                doc_text = (
                    f"Immunization Log: In {country.name} ({country.code}) on {vax.date}, "
                    f"total vaccine doses administered is {vax.doses_administered:,}, with the fully vaccinated population at {vax.people_fully_vaccinated:,} citizens, "
                    f"covering {vax.population_vaccinated_pct:.1f}% of the sector's population. "
                    f"The projected date to reach herd immunity thresholds is estimated for {vax.projected_herd_immunity_date or 'complete (exceeded 80%)'}."
                )
                documents.append({
                    "text": doc_text,
                    "metadata": {"type": "VACCINATION", "country": country.code, "date": str(vax.date)}
                })

        # 2. Fetch Active System Alerts
        alerts = db.query(Alert).filter(Alert.is_resolved == False).all()
        for al in alerts:
            c_code = al.country.code if al.country else "GLOBAL"
            c_name = al.country.name if al.country else "Global Corridor"
            doc_text = (
                f"Emergency Operations Center Active Alert: Type={al.type}, Severity={al.severity}. "
                f"Title: {al.title}. Description: {al.message}. "
                f"Affected Sector: {c_name} ({c_code}), Timestamp: {al.timestamp}."
            )
            documents.append({
                "text": doc_text,
                "metadata": {"type": "ALERT", "country": c_code, "severity": al.severity}
            })

        # 3. Fetch Pathogen Genomic Mutations
        mutations = db.query(Mutation).all()
        for mut in mutations:
            doc_text = (
                f"Genomic Variant File: Variant variant_name='{mut.variant_name}' ({mut.lineage}) "
                f"first detected in sector {mut.country.name} ({mut.country.code}) on {mut.first_detected_date}. "
                f"Transmission rate deviation is +{mut.transmission_increase_pct:.1f}%, antibody immune evasion score is {mut.immune_evasion_score:.2f}, "
                f"and pathogen clinical severity multiplier stands at {mut.severity_multiplier:.2f}x compared to baseline strains."
            )
            documents.append({
                "text": doc_text,
                "metadata": {"type": "MUTATION", "country": mut.country.code, "variant": mut.variant_name}
            })

        return documents
