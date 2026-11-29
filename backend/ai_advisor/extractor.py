"""
Evidence-Grounded RAG Context Extractor.
Converts live database observations, forecasts, multi-disease surveillance records,
news bulletins, healthcare indicators, mutations, and ingestion freshness metadata into
cited documents retaining provenance and observed-vs-predicted classification.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.data_ingestion.freshness import compute_source_freshness
from backend.database.models import (
    Alert,
    Country,
    Forecast,
    HealthcareCapacity,
    Mutation,
    NewsReport,
    PandemicMetric,
    PublicHealthRecord,
    RiskAssessment,
    VaccinationMetric,
)


class ContextExtractor:
    """
    Programmatically extracts structured, source-cited documents across all persisted
    tables for TF-IDF retrieval and evidence-based synthesis.
    """

    @staticmethod
    def get_last_updated_summary(db: Session) -> Dict[str, Any]:
        """Summarizes real database timestamps, counts, available diseases, and source freshness."""
        freshness = compute_source_freshness(db)
        latest_pm_date = db.query(func.max(PandemicMetric.date)).scalar()
        latest_pm_collected = db.query(func.max(PandemicMetric.collected_at)).scalar()
        latest_fc_date = db.query(func.max(Forecast.forecast_date)).scalar()
        latest_news_dt = db.query(func.max(NewsReport.retrieval_time)).scalar()

        country_count = db.query(func.count(Country.id)).scalar() or 0
        phr_diseases = [
            row[0]
            for row in db.query(PublicHealthRecord.disease).distinct().limit(25).all()
            if row[0]
        ]
        news_diseases = [
            row[0]
            for row in db.query(NewsReport.disease).filter(NewsReport.disease.isnot(None)).distinct().limit(25).all()
            if row[0]
        ]
        diseases = sorted(set(phr_diseases + news_diseases + (["COVID-19"] if latest_pm_date else [])))

        last_sync = freshness.get("last_successful_global_sync")
        return {
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "last_successful_ingestion": last_sync,
            "latest_observed_telemetry_date": latest_pm_date.isoformat() if latest_pm_date else None,
            "latest_telemetry_collected_at": latest_pm_collected.isoformat() if latest_pm_collected else None,
            "latest_forecast_generated_date": latest_fc_date.isoformat() if latest_fc_date else None,
            "latest_news_retrieved_at": latest_news_dt.isoformat() if latest_news_dt else None,
            "registered_countries": int(country_count),
            "available_diseases": diseases,
            "source_freshness": freshness,
        }

    @staticmethod
    def extract_all_documents(db: Session, target_date: Optional[date] = None) -> List[Dict[str, Any]]:
        """
        Queries all active surveillance tables and builds provenance-tagged context chunks.
        Uses latest persisted records when `target_date` is omitted.
        """
        documents: List[Dict[str, Any]] = []

        # 1. Data availability & freshness overview chunk
        summary = ContextExtractor.get_last_updated_summary(db)
        fresh = summary["source_freshness"]
        source_links = [
            {"name": s["source_name"], "url": s["source_url"], "status": s["availability_status"]}
            for s in fresh.get("sources", [])
        ]
        documents.append(
            {
                "text": (
                    f"OBSERVED System Data Availability Summary: Registered countries={summary['registered_countries']}, "
                    f"available diseases={', '.join(summary['available_diseases']) or 'None'}, "
                    f"latest observed surveillance date={summary['latest_observed_telemetry_date']}, "
                    f"last successful live ingestion={summary['last_successful_ingestion'] or 'No scheduled sync recorded yet'}, "
                    f"latest forecast date={summary['latest_forecast_generated_date'] or 'None'}. "
                    f"Monitored sources={fresh.get('total_sources', 0)} (available={fresh.get('available_sources', 0)}, "
                    f"unavailable={len(fresh.get('unavailable_sources', []))})."
                ),
                "metadata": {
                    "type": "DATA_FRESHNESS",
                    "country": "GLOBAL",
                    "date": summary["latest_observed_telemetry_date"] or "N/A",
                    "last_updated": summary["last_successful_ingestion"] or summary["latest_observed_telemetry_date"],
                    "source_name": "GPIS Ingestion Freshness Monitor",
                    "source_url": "/api/ingestion/status",
                    "data_classification": "OBSERVED",
                    "supporting_sources": source_links,
                },
            }
        )

        # 2. Country-level OBSERVED epidemiologic, healthcare, immunization, risk & PREDICTED forecasts
        countries = db.query(Country).all()
        for country in countries:
            pm_q = db.query(PandemicMetric).filter(PandemicMetric.country_id == country.id)
            vax_q = db.query(VaccinationMetric).filter(VaccinationMetric.country_id == country.id)
            hc_q = db.query(HealthcareCapacity).filter(HealthcareCapacity.country_id == country.id)
            risk_q = db.query(RiskAssessment).filter(RiskAssessment.country_id == country.id)

            if target_date:
                pm_q = pm_q.filter(PandemicMetric.date <= target_date)
                vax_q = vax_q.filter(VaccinationMetric.date <= target_date)
                hc_q = hc_q.filter(HealthcareCapacity.date <= target_date)
                risk_q = risk_q.filter(RiskAssessment.date <= target_date)

            metric = pm_q.order_by(PandemicMetric.date.desc()).first()
            vax = vax_q.order_by(VaccinationMetric.date.desc()).first()
            capacity = hc_q.order_by(HealthcareCapacity.date.desc()).first()
            risk = risk_q.order_by(RiskAssessment.date.desc()).first()

            if metric:
                rt_str = f"{metric.transmission_rate:.2f}" if metric.transmission_rate is not None else "unavailable"
                src_label = metric.source_name or "GPIS Persisted Telemetry"
                src_url = metric.source_url or "/api/outbreaks/live"
                collected = metric.collected_at.isoformat() if metric.collected_at else str(metric.date)
                doc_text = (
                    f"OBSERVED Epidemiologic Record ({src_label}): In {country.name} ({country.code}, region={country.region}) "
                    f"for {metric.disease} on observation date {metric.date} (collected {collected}): "
                    f"daily new cases={metric.daily_new_cases:,}, daily new deaths={metric.daily_new_deaths:,}, "
                    f"active cases={metric.active_cases:,}, cumulative cases={metric.cumulative_cases:,}, "
                    f"cumulative deaths={metric.cumulative_deaths:,}, transmission R-value={rt_str}, threat level={metric.threat_level}."
                )
                if risk:
                    doc_text += (
                        f" Calculated composite risk score ({risk.date})={risk.overall_risk_score:.1f}/100, "
                        f"travel risk={risk.travel_risk_score:.1f}, healthcare strain={risk.healthcare_strain_score:.1f}."
                    )
                documents.append(
                    {
                        "text": doc_text,
                        "metadata": {
                            "type": "EPIDEMIOLOGY",
                            "country": country.code,
                            "country_name": country.name,
                            "region": country.region,
                            "disease": metric.disease,
                            "date": str(metric.date),
                            "last_updated": collected,
                            "source_name": src_label,
                            "source_url": src_url,
                            "data_classification": "OBSERVED",
                        },
                    }
                )

            if capacity:
                bed_occ = (
                    (capacity.occupied_icu_beds / capacity.total_icu_beds) * 100.0
                    if capacity.total_icu_beds and capacity.total_icu_beds > 0
                    else 0.0
                )
                documents.append(
                    {
                        "text": (
                            f"OBSERVED Healthcare Capacity Indicator: In {country.name} ({country.code}) on {capacity.date}: "
                            f"ICU occupancy={bed_occ:.1f}% ({capacity.occupied_icu_beds:,}/{capacity.total_icu_beds:,} beds), "
                            f"ventilator utilization={(capacity.ventilator_utilization_rate * 100.0):.1f}%, "
                            f"hospital stress index={capacity.hospital_stress_index:.1f}/100, "
                            f"infected healthcare workers={capacity.healthcare_workers_infected:,}, "
                            f"PPE supply days={capacity.ppe_supply_days if capacity.ppe_supply_days is not None else 'unreported'}."
                        ),
                        "metadata": {
                            "type": "CLINICAL_CAPACITY",
                            "country": country.code,
                            "country_name": country.name,
                            "date": str(capacity.date),
                            "last_updated": str(capacity.date),
                            "source_name": "GPIS Healthcare Capacity Registry",
                            "source_url": f"/api/healthcare/country/{country.code}",
                            "data_classification": "OBSERVED",
                        },
                    }
                )

            if vax:
                vax_src = vax.source_name or "GPIS Immunization Telemetry"
                vax_url = vax.source_url or f"/api/vaccines/country/{country.code}"
                vax_collected = vax.collected_at.isoformat() if vax.collected_at else str(vax.date)
                documents.append(
                    {
                        "text": (
                            f"OBSERVED Immunization Record ({vax_src}): In {country.name} ({country.code}) on {vax.date}: "
                            f"doses administered={vax.doses_administered:,}, people fully vaccinated={vax.people_fully_vaccinated:,}, "
                            f"population vaccinated={vax.population_vaccinated_pct:.1f}%."
                        ),
                        "metadata": {
                            "type": "VACCINATION",
                            "country": country.code,
                            "country_name": country.name,
                            "disease": vax.disease,
                            "date": str(vax.date),
                            "last_updated": vax_collected,
                            "source_name": vax_src,
                            "source_url": vax_url,
                            "data_classification": "OBSERVED",
                        },
                    }
                )

            # Forecasts strictly tagged as PREDICTED (never mixed with OBSERVED)
            fc_rows = (
                db.query(Forecast)
                .filter(Forecast.country_id == country.id)
                .order_by(Forecast.forecast_date.desc(), Forecast.target_date.asc())
                .limit(6)
                .all()
            )
            for fc in fc_rows:
                documents.append(
                    {
                        "text": (
                            f"PREDICTED ML Forecast ({fc.model_name}, NOT ACTUAL OBSERVATION): For {country.name} ({country.code}) "
                            f"generated {fc.forecast_date} targeting {fc.target_date}: predicted cases={fc.predicted_cases:,} "
                            f"(95% interval {fc.confidence_interval_lower:,}..{fc.confidence_interval_upper:,}), "
                            f"predicted deaths={fc.predicted_deaths if fc.predicted_deaths is not None else 'unreported'}. "
                            f"{fc.trend_explanation or ''}"
                        ),
                        "metadata": {
                            "type": "FORECAST",
                            "country": country.code,
                            "country_name": country.name,
                            "model_name": fc.model_name,
                            "date": str(fc.target_date),
                            "last_updated": str(fc.forecast_date),
                            "source_name": f"GPIS {fc.model_name}",
                            "source_url": f"/api/forecast/country/{country.code}",
                            "data_classification": "PREDICTED",
                        },
                    }
                )

        # 3. Latest multi-disease outbreak bulletins (NewsReport) & PublicHealthRecord samples
        recent_news = (
            db.query(NewsReport)
            .order_by(NewsReport.publication_date.desc())
            .limit(20)
            .all()
        )
        for rep in recent_news:
            ret_str = rep.retrieval_time.isoformat() if rep.retrieval_time else rep.publication_date.isoformat()
            documents.append(
                {
                    "text": (
                        f"OBSERVED Outbreak Report ({rep.source}): {rep.title}. "
                        f"Disease={rep.disease or 'Unspecified'}, Location={rep.country or 'Global'}, "
                        f"Published={rep.publication_date.date()}, Cases={rep.reported_cases if rep.reported_cases is not None else 'unreported'}, "
                        f"Deaths={rep.reported_deaths if rep.reported_deaths is not None else 'unreported'}. "
                        f"Summary: {rep.content[:260]}"
                    ),
                    "metadata": {
                        "type": "OUTBREAK_BULLETIN",
                        "country": rep.country or "GLOBAL",
                        "disease": rep.disease,
                        "date": str(rep.publication_date.date()),
                        "last_updated": ret_str,
                        "source_name": rep.source,
                        "source_url": rep.url,
                        "data_classification": "OBSERVED",
                    },
                }
            )

        # Sample latest non-COVID or cross-source surveillance rows so Cholera / Measles / Dengue queries ground cleanly
        non_covid_phr = (
            db.query(PublicHealthRecord)
            .filter(PublicHealthRecord.disease != "COVID-19")
            .order_by(PublicHealthRecord.observation_date.desc(), PublicHealthRecord.collected_at.desc())
            .limit(20)
            .all()
        )
        for phr in non_covid_phr:
            documents.append(
                {
                    "text": (
                        f"OBSERVED Surveillance Record ({phr.source_name}): Disease={phr.disease}, "
                        f"Region={phr.country_or_region} ({phr.country_code or 'REGION'}), "
                        f"Observation date={phr.observation_date} ({phr.observation_granularity}), "
                        f"new cases={phr.new_cases if phr.new_cases is not None else 'unreported'}, "
                        f"cumulative cases={phr.cumulative_cases if phr.cumulative_cases is not None else 'unreported'}, "
                        f"deaths={phr.new_deaths if phr.new_deaths is not None else 'unreported'}."
                    ),
                    "metadata": {
                        "type": "SURVEILLANCE",
                        "country": phr.country_code or phr.country_or_region,
                        "disease": phr.disease,
                        "date": str(phr.observation_date),
                        "last_updated": phr.collected_at.isoformat(),
                        "source_name": phr.source_name,
                        "source_url": phr.source_url,
                        "data_classification": "OBSERVED",
                    },
                }
            )

        # 4. Active Alerts & Mutations
        alerts = db.query(Alert).options(joinedload(Alert.country)).filter(Alert.is_resolved == False).limit(20).all()
        for al in alerts:
            c_code = al.country.code if al.country else "GLOBAL"
            c_name = al.country.name if al.country else "Global Corridor"
            documents.append(
                {
                    "text": (
                        f"OBSERVED Active Alert [{al.type} / {al.severity}] for {c_name} ({c_code}) at {al.timestamp}: "
                        f"{al.title} — {al.message}"
                    ),
                    "metadata": {
                        "type": "ALERT",
                        "country": c_code,
                        "severity": al.severity,
                        "date": str(al.timestamp.date()) if al.timestamp else "N/A",
                        "last_updated": al.timestamp.isoformat() if al.timestamp else None,
                        "source_name": "GPIS Alert Engine",
                        "source_url": "/api/alerts",
                        "data_classification": "OBSERVED",
                    },
                }
            )

        mutations = db.query(Mutation).options(joinedload(Mutation.country)).limit(25).all()
        for mut in mutations:
            documents.append(
                {
                    "text": (
                        f"OBSERVED Pathogen Variant Record: {mut.variant_name} ({mut.lineage}) in {mut.country.name} ({mut.country.code}), "
                        f"first detected {mut.first_detected_date}: transmission increase +{mut.transmission_increase_pct:.1f}%, "
                        f"immune evasion {mut.immune_evasion_score:.2f}, severity multiplier {mut.severity_multiplier:.2f}x."
                    ),
                    "metadata": {
                        "type": "MUTATION",
                        "country": mut.country.code,
                        "variant": mut.variant_name,
                        "date": str(mut.first_detected_date),
                        "last_updated": str(mut.first_detected_date),
                        "source_name": "GPIS Genomic Variant Tracker",
                        "source_url": f"/api/mutations/country/{mut.country.code}",
                        "data_classification": "OBSERVED",
                    },
                }
            )

        return documents
