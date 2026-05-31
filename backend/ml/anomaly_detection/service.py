import logging
import uuid
import numpy as np
from datetime import date, timedelta, datetime, timezone
from sqlalchemy.orm import Session
from backend.database.session import SessionLocal
from backend.database.models import (
    Country, PandemicMetric, VaccinationMetric,
    HealthcareCapacity, Alert
)
from backend.ml.anomaly_detection.detector import AnomalyDetector

# Configure logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AnomalyDetectionService")

class AnomalyDetectionService:
    """
    Multivariate Anomaly Detection pipeline that monitors daily country logs
    and triggers immediate operations alerts on abnormal surges or infrastructure bottlenecks.
    """
    def __init__(self, db: Session):
        self.db = db

    def analyze_country_anomalies(self, country_code: str, target_date: date) -> bool:
        """
        Gathers 30 days of joined metrics, builds the feature matrix,
        fits anomaly models, and writes active alerts for today if anomalous.
        """
        country = self.db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            logger.error(f"Country {country_code} not found in registry.")
            return False

        # Gather 30 days of history ending at the target date
        start_date = target_date - timedelta(days=29)

        metrics = self.db.query(
            PandemicMetric.date,
            PandemicMetric.daily_new_cases,
            PandemicMetric.daily_new_deaths,
            PandemicMetric.active_cases,
            VaccinationMetric.doses_administered,
            HealthcareCapacity.occupied_icu_beds,
            HealthcareCapacity.total_icu_beds
        ).join(
            VaccinationMetric,
            (PandemicMetric.country_id == VaccinationMetric.country_id) & (PandemicMetric.date == VaccinationMetric.date)
        ).join(
            HealthcareCapacity,
            (PandemicMetric.country_id == HealthcareCapacity.country_id) & (PandemicMetric.date == HealthcareCapacity.date)
        ).filter(
            PandemicMetric.country_id == country.id,
            PandemicMetric.date >= start_date,
            PandemicMetric.date <= target_date
        ).order_by(
            PandemicMetric.date.asc()
        ).all()

        if len(metrics) < 10:
            logger.warning(f"Insufficient daily metrics history ({len(metrics)}) for anomaly detection in {country_code}.")
            return False

        # Compile multivariate feature matrix (Size: N x 4)
        # Feature 1: Cases Percentage Change: (new_cases - yesterday) / max(1, yesterday)
        # Feature 2: Death-to-Active Caseload Ratio: daily_deaths / max(1, active) (abnormal mortality spikes)
        # Feature 3: ICU bed occupancy rate: occupied / total
        # Feature 4: Vaccine Doses Daily Speed: (doses - yesterday) / population (identifies reporting glitches)
        
        feature_rows = []
        target_idx = -1

        for idx in range(len(metrics)):
            row = metrics[idx]
            curr_date = row[0]
            
            if curr_date == target_date:
                target_idx = idx

            # Feature 1
            yesterday_cases = metrics[idx - 1][1] if idx > 0 else row[1]
            cases_pct = (row[1] - yesterday_cases) / max(1.0, float(yesterday_cases))

            # Feature 2
            death_active_ratio = row[2] / max(1.0, float(row[3]))

            # Feature 3
            total_icu = row[6] if row[6] > 0 else 100
            icu_occupancy = row[5] / total_icu

            # Feature 4
            yesterday_doses = metrics[idx - 1][4] if idx > 0 else row[4]
            vax_speed = (row[4] - yesterday_doses) / country.population

            feature_rows.append([cases_pct, death_active_ratio, icu_occupancy, vax_speed])

        feature_matrix = np.array(feature_rows)

        # Run models
        detector = AnomalyDetector(contamination=0.05)
        anomaly_flags, anomaly_scores = detector.fit_and_detect(feature_matrix)

        # If today is identified as anomalous with an anomaly score >= 70.0, trigger an Alert
        if target_idx != -1 and anomaly_flags[target_idx] and anomaly_scores[target_idx] >= 70.0:
            score = anomaly_scores[target_idx]
            
            # Analyze features to identify anomaly type
            today_features = feature_matrix[target_idx]
            cases_pct = today_features[0]
            death_ratio = today_features[1]
            icu_rate = today_features[2]
            vax_speed = today_features[3]

            alert_type = "HOTSPOT"
            severity = "CRITICAL" if score >= 80.0 else "WARNING"
            title = ""
            message = ""

            if icu_rate > 0.90:
                alert_type = "CAPACITY"
                title = f"Emergency ICU Saturation Anomaly: {country.name}"
                message = f"DBSCAN/Isolation-Forest detected severe healthcare bottleneck. ICU occupancy reached {icu_rate*100:.1f}%. Outlier score: {score:.1f}."
            elif cases_pct > 0.35:
                alert_type = "HOTSPOT"
                title = f"Epidemiological Case Spike Detected: {country.name}"
                message = f"Outbreak spike identified. Daily new cases rose by +{cases_pct*100:.1f}% compared to yesterday. Outlier score: {score:.1f}."
            elif death_ratio > 0.05:
                alert_type = "HOTSPOT"
                title = f"Abnormal Mortality Ratio Outlier: {country.name}"
                message = f"Daily deaths are disproportionate to active cases (ratio={death_ratio*100:.2f}%). Potential high-lethality variant or reporting backlog. Outlier score: {score:.1f}."
            elif abs(vax_speed) > 0.05 or vax_speed < 0.0:
                alert_type = "SHORTAGE"
                title = f"Vaccination Telemetry Reporting Anomaly: {country.name}"
                message = f"Improbable daily delta vaccination doses logged (daily speed change={vax_speed*100:.2f}%). Reporting synchronization error or logistics halt. Outlier score: {score:.1f}."
            else:
                alert_type = "HOTSPOT"
                title = f"Composite Outbreak Anomaly: {country.name}"
                message = f"Multivariate time-series anomaly detected with standard error deviation bounds. Outlier score: {score:.1f}."

            # Check if this alert has already been written within the last 24 hours to prevent spam
            existing_alert = self.db.query(Alert).filter(
                Alert.country_id == country.id,
                Alert.title == title,
                Alert.timestamp >= datetime.now(timezone.utc) - timedelta(days=1),
                Alert.is_resolved == False
            ).first()

            if not existing_alert:
                alert = Alert(
                    id=uuid.uuid4(),
                    country_id=country.id,
                    type=alert_type,
                    severity=severity,
                    title=title,
                    message=message,
                    timestamp=datetime.now(timezone.utc),
                    is_resolved=False
                )
                self.db.add(alert)
                logger.info(f"[-] Triggered AUTOMATED ANOMALY alert: '{title}' (score={score:.1f}).")
                self.db.commit()
                return True

        logger.info(f"[-] Anomaly analysis completed for {country_code} on {target_date}. Flagged={anomaly_flags[target_idx] if target_idx != -1 else 'N/A'}")
        return False

    @classmethod
    def analyze_all_countries(cls, db: Session, target_date: date) -> int:
        """Runs the anomaly monitoring pipeline for all countries."""
        countries = db.query(Country).all()
        count = 0
        service = cls(db)
        for country in countries:
            if service.analyze_country_anomalies(country.code, target_date):
                count += 1
        return count

if __name__ == "__main__":
    db_session = SessionLocal()
    try:
        service = AnomalyDetectionService(db_session)
        service.analyze_country_anomalies("BRA", date(2026, 5, 30))
    finally:
        db_session.close()
