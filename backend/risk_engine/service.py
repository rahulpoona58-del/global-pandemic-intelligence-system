import logging
import uuid
from datetime import date, timedelta, datetime, timezone
from sqlalchemy.orm import Session
from backend.database.models import (
    Country, PandemicMetric, VaccinationMetric,
    HealthcareCapacity, RiskAssessment, Alert, Forecast
)
from backend.ml.evaluation import MEDICAL_DISCLAIMER
from backend.risk_engine.calculator import RiskCalculator

logger = logging.getLogger("RiskAssessmentService")

class RiskAssessmentService:
    @staticmethod
    def evaluate_country_risk(db: Session, country_code: str, target_date: date) -> RiskAssessment | None:
        """
        Extracts daily telemetry inputs, computes mathematical threat metrics,
        and upserts the RiskAssessment record. Generates alerts for rapid escalation.
        """
        # 1. Fetch Country
        country = db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            logger.error(f"Failed to find country code '{country_code}' in registry.")
            return None

        # 2. Fetch Pandemic Metrics
        p_metric = db.query(PandemicMetric).filter(
            PandemicMetric.country_id == country.id,
            PandemicMetric.date == target_date
        ).first()

        if not p_metric:
            logger.warning(f"No epidemiological metric found for {country_code} on {target_date}.")
            return None

        # Fetch yesterday's metric to compute death growth trajectories
        yesterday_date = target_date - timedelta(days=1)
        yesterday_p = db.query(PandemicMetric).filter(
            PandemicMetric.country_id == country.id,
            PandemicMetric.date == yesterday_date
        ).first()
        yesterday_deaths = yesterday_p.daily_new_deaths if yesterday_p else 0

        # 3. Fetch Vaccination Metrics
        v_metric = db.query(VaccinationMetric).filter(
            VaccinationMetric.country_id == country.id,
            VaccinationMetric.date == target_date
        ).first()
        vax_pct = v_metric.population_vaccinated_pct if v_metric else 0.0

        # 4. Fetch Healthcare Capacity
        hc_metric = db.query(HealthcareCapacity).filter(
            HealthcareCapacity.country_id == country.id,
            HealthcareCapacity.date == target_date
        ).first()

        if not hc_metric:
            logger.warning(f"No capacity record found for {country_code} on {target_date}. Using safe defaults.")
            total_icu = 1000
            occupied_icu = 0
            stress_idx = 0.0
        else:
            total_icu = hc_metric.total_icu_beds
            occupied_icu = hc_metric.occupied_icu_beds
            stress_idx = hc_metric.hospital_stress_index

        # 5. Core Mathematical Evaluations
        overall_risk = RiskCalculator.calculate_country_risk_score(
            active_cases=p_metric.active_cases,
            population=country.population,
            daily_deaths=p_metric.daily_new_deaths,
            yesterday_deaths=yesterday_deaths,
            vaccination_pct=vax_pct,
            occupied_icu=occupied_icu,
            total_icu=total_icu,
            hospital_stress_idx=stress_idx
        )

        travel_risk = RiskCalculator.calculate_travel_risk_score(
            overall_risk=overall_risk,
            transmission_rate=p_metric.transmission_rate
        )

        transmission_idx = RiskCalculator.calculate_transmission_index(
            transmission_rate=p_metric.transmission_rate,
            active_cases=p_metric.active_cases,
            population=country.population
        )

        # 6. Upsert RiskAssessment record
        existing_r = db.query(RiskAssessment).filter(
            RiskAssessment.country_id == country.id,
            RiskAssessment.date == target_date
        ).first()

        if existing_r:
            existing_r.overall_risk_score = overall_risk
            existing_r.travel_risk_score = travel_risk
            existing_r.healthcare_strain_score = stress_idx
            existing_r.transmission_index = transmission_idx
            assessment = existing_r
        else:
            assessment = RiskAssessment(
                id=uuid.uuid4(),
                country_id=country.id,
                date=target_date,
                overall_risk_score=overall_risk,
                travel_risk_score=travel_risk,
                healthcare_strain_score=stress_idx,
                transmission_index=transmission_idx
            )
            db.add(assessment)

        # Flush details to resolve relationships for alert hooks
        db.flush()

        # 7. Check Risk Escalation (Triggers automated Hotspot Alerts)
        # Compare risk score with 7 days ago to detect rapid surges
        week_ago_date = target_date - timedelta(days=7)
        week_ago_r = db.query(RiskAssessment).filter(
            RiskAssessment.country_id == country.id,
            RiskAssessment.date == week_ago_date
        ).first()

        if week_ago_r:
            risk_delta = overall_risk - week_ago_r.overall_risk_score
            if risk_delta >= 15.0:
                # Urgent risk escalation! Trigger Hotspot Alert.
                existing_alert = db.query(Alert).filter(
                    Alert.country_id == country.id,
                    Alert.type == "HOTSPOT",
                    Alert.timestamp >= datetime.now(timezone.utc) - timedelta(days=3),
                    Alert.is_resolved == False
                ).first()

                if not existing_alert:
                    alert = Alert(
                        id=uuid.uuid4(),
                        country_id=country.id,
                        type="HOTSPOT",
                        severity="CRITICAL" if overall_risk > 70 else "WARNING",
                        title=f"Rapid Risk Escalation Detected in {country.name}",
                        message=f"Country risk score rose by +{risk_delta:.1f} points over the last 7 days to {overall_risk:.1f}. Active cases: {p_metric.active_cases:,}. ICU occupancy: {occupied_icu:,}/{total_icu:,}.",
                        timestamp=datetime.now(timezone.utc),
                        is_resolved=False
                    )
                    db.add(alert)
                    logger.info(f"[-] Triggered automated RISK ESCALATION alert for {country.name}.")

        db.commit()
        logger.info(f"[-] Re-evaluated risk for {country_code} on {target_date}: Composite Risk = {overall_risk}")
        return assessment

    @classmethod
    def evaluate_all_countries(cls, db: Session, target_date: date) -> int:
        """
        Iterates over all registered countries and updates risk models.
        """
        countries = db.query(Country).all()
        success_count = 0
        for country in countries:
            res = cls.evaluate_country_risk(db, country.code, target_date)
            if res:
                success_count += 1
        return success_count

    @staticmethod
    def explain_country_risk(
        db: Session,
        country_code: str,
        target_date: date | None = None,
    ) -> dict | None:
        """
        Builds a transparent risk explanation distinguishing OBSERVED surveillance inputs
        (and any defaulted missing auxiliary series) from separate ML PREDICTED forecasts.
        """
        country = db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            return None

        pm_q = db.query(PandemicMetric).filter(PandemicMetric.country_id == country.id)
        if target_date:
            p_metric = pm_q.filter(PandemicMetric.date == target_date).first()
        else:
            p_metric = pm_q.order_by(PandemicMetric.date.desc()).first()

        if not p_metric:
            return {
                "success": False,
                "country_code": country.code,
                "error": f"No observed PandemicMetric telemetry exists for {country.code}.",
            }

        obs_date = p_metric.date
        yesterday_p = (
            db.query(PandemicMetric)
            .filter(
                PandemicMetric.country_id == country.id,
                PandemicMetric.date == obs_date - timedelta(days=1),
            )
            .first()
        )
        yesterday_deaths = yesterday_p.daily_new_deaths if yesterday_p else 0

        v_metric = (
            db.query(VaccinationMetric)
            .filter(VaccinationMetric.country_id == country.id, VaccinationMetric.date <= obs_date)
            .order_by(VaccinationMetric.date.desc())
            .first()
        )
        hc_metric = (
            db.query(HealthcareCapacity)
            .filter(HealthcareCapacity.country_id == country.id, HealthcareCapacity.date <= obs_date)
            .order_by(HealthcareCapacity.date.desc())
            .first()
        )

        has_vax = v_metric is not None
        has_hc = hc_metric is not None
        vax_pct = v_metric.population_vaccinated_pct if v_metric else 0.0
        total_icu = hc_metric.total_icu_beds if hc_metric and hc_metric.total_icu_beds > 0 else 1000
        occupied_icu = hc_metric.occupied_icu_beds if hc_metric else 0
        stress_idx = hc_metric.hospital_stress_index if hc_metric else 0.0

        breakdown = RiskCalculator.explain_country_risk_score(
            active_cases=p_metric.active_cases,
            population=country.population,
            daily_deaths=p_metric.daily_new_deaths,
            yesterday_deaths=yesterday_deaths,
            vaccination_pct=vax_pct,
            occupied_icu=occupied_icu,
            total_icu=total_icu,
            hospital_stress_idx=stress_idx,
            transmission_rate=p_metric.transmission_rate,
            has_healthcare_observation=has_hc,
            has_vaccination_observation=has_vax,
        )

        # Fetch separate ML forecasts strictly tagged as PREDICTED (never mixed into observed risk score)
        future_forecasts = (
            db.query(Forecast)
            .filter(Forecast.country_id == country.id)
            .order_by(Forecast.forecast_date.desc(), Forecast.target_date.asc())
            .limit(6)
            .all()
        )

        return {
            "success": True,
            "country_code": country.code,
            "country_name": country.name,
            "observed_risk_assessment": {
                "data_classification": "OBSERVED" if (has_vax and has_hc) else "PARTIAL_OBSERVED",
                "observation_date": obs_date.isoformat(),
                "source_name": p_metric.source_name,
                "vaccination_observation_date": v_metric.date.isoformat() if v_metric else None,
                "healthcare_observation_date": hc_metric.date.isoformat() if hc_metric else None,
                **breakdown,
            },
            "predicted_forecast_outlook": {
                "data_classification": "PREDICTED",
                "note": "ML predictions are strictly separated from observed risk scoring and are NOT factored into composite_risk_score.",
                "horizons": [
                    {
                        "model_name": f.model_name,
                        "forecast_date": f.forecast_date.isoformat(),
                        "target_date": f.target_date.isoformat(),
                        "predicted_cases": f.predicted_cases,
                        "predicted_deaths": f.predicted_deaths,
                        "confidence_lower": f.confidence_interval_lower,
                        "confidence_upper": f.confidence_interval_upper,
                    }
                    for f in future_forecasts
                ],
            },
            "medically_validated": False,
            "disclaimer": MEDICAL_DISCLAIMER,
        }
