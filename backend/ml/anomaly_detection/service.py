"""
Multivariate Anomaly Detection Service using Isolation Forest + DBSCAN,
per-feature explanation generation, outbreak-vs-artifact discrimination,
and reproducible model artifact persistence.
"""
from __future__ import annotations

import logging
import os
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, Optional
import uuid

import numpy as np
from sqlalchemy.orm import Session

from backend.database.models import Alert, Country
from backend.ml.anomaly_detection.detector import AnomalyDetector, SKLEARN_AVAILABLE
from backend.ml.evaluation import MEDICAL_DISCLAIMER, resolve_ml_artifact_dir
from backend.ml.preprocessing import load_country_multivariate_dataframe

logger = logging.getLogger("AnomalyDetectionService")


class AnomalyDetectionService:
    """
    Analyzes country epidemiologic telemetry with Isolation Forest + DBSCAN,
    explains WHY anomalies were flagged, and separates reporting artifacts or
    isolated single-day blips from sustained epidemiological outbreak signals.
    """

    def __init__(self, db: Session, save_dir: Optional[str] = None):
        self.db = db
        self.save_dir = save_dir or resolve_ml_artifact_dir("backend/ml/anomaly_detection/saved_models")
        os.makedirs(self.save_dir, exist_ok=True)

    @staticmethod
    def _classify_anomaly(
        df,
        feature_matrix: np.ndarray,
        idx: int,
        explanation: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Distinguishes sustained outbreak surges from data reporting artifacts, backlog drops,
        or healthcare capacity bottlenecks instead of labeling every outlier an outbreak.
        """
        row = feature_matrix[idx]
        cases_pct = float(row[0])
        death_ratio = float(row[1])
        icu_rate = float(row[2])
        vax_speed = float(row[3])

        # Check neighboring days vs prior 7-day baseline so a single-day batch dump
        # is separated from a multi-day sustained surge (whether accelerating or sustained step-up).
        cases_series = df["daily_new_cases"].to_numpy(dtype=float)
        recent_3d = float(np.median(cases_series[max(0, idx - 2) : idx + 1]))
        prior_7d = float(np.mean(cases_series[max(0, idx - 9) : max(1, idx - 2)]))
        prev_day_elevated = idx >= 1 and prior_7d > 0 and (cases_series[idx - 1] / prior_7d) >= 1.25
        next_day_elevated = (
            idx + 1 < len(cases_series)
            and prior_7d > 0
            and (cases_series[idx + 1] / prior_7d) >= 1.25
        )
        sustained_growth = bool(
            prior_7d > 0
            and (((recent_3d / prior_7d) >= 1.25 and prev_day_elevated) or next_day_elevated)
        )

        # Case 1: Negative reporting correction or impossible vaccine delta -> DATA_REPORTING_ARTIFACT
        if vax_speed < 0.0 or abs(vax_speed) > 0.05 or cases_pct < -0.5:
            return {
                "anomaly_category": "DATA_REPORTING_ARTIFACT",
                "is_outbreak_signal": False,
                "alert_type": "DATA_QUALITY",
                "severity": "INFO",
                "reason": (
                    "Isolated reporting backlog correction or irregular telemetry delta; "
                    "does NOT reflect sustained epidemic transmission."
                ),
            }

        # Case 2: Healthcare ICU capacity strain
        if icu_rate >= 0.85:
            return {
                "anomaly_category": "HEALTHCARE_STRAIN",
                "is_outbreak_signal": bool(cases_pct > 0.25 and sustained_growth),
                "alert_type": "CAPACITY",
                "severity": "CRITICAL" if icu_rate >= 0.92 else "WARNING",
                "reason": (
                    f"ICU bed utilization reached {icu_rate * 100:.1f}% "
                    + ("concurrently with sustained case acceleration." if sustained_growth else "without a sharp acute case surge.")
                ),
            }

        # Case 3: Single-day case spike WITHOUT sustained multi-day trend -> reporting artifact / batch dump
        if cases_pct > 0.35 and not sustained_growth:
            return {
                "anomaly_category": "SINGLE_DAY_REPORTING_SPIKE",
                "is_outbreak_signal": False,
                "alert_type": "DATA_QUALITY",
                "severity": "WARNING",
                "reason": (
                    f"Daily cases spiked +{cases_pct * 100:.1f}% in a single day, but the 3-day rolling trend "
                    f"({recent_3d:.1f}) does not show sustained growth vs prior 7-day average ({prior_7d:.1f}); "
                    f"likely reporting delay rather than confirmed outbreak."
                ),
            }

        # Case 4: Sustained epidemiological outbreak surge
        if cases_pct > 0.25 and sustained_growth:
            return {
                "anomaly_category": "OUTBREAK_SURGE",
                "is_outbreak_signal": True,
                "alert_type": "HOTSPOT",
                "severity": "CRITICAL" if explanation["anomaly_score"] >= 80.0 else "WARNING",
                "reason": (
                    f"Sustained outbreak escalation confirmed across multi-day window: cases rose +{cases_pct * 100:.1f}% "
                    f"with 3-day mean ({recent_3d:.1f}) exceeding prior 7-day baseline ({prior_7d:.1f})."
                ),
            }

        # Case 5: Mortality divergence (review required, not automatically outbreak)
        if death_ratio > 0.05:
            return {
                "anomaly_category": "MORTALITY_DIVERGENCE",
                "is_outbreak_signal": False,
                "alert_type": "REVIEW_REQUIRED",
                "severity": "WARNING",
                "reason": (
                    f"Death-to-active-case ratio outlier ({death_ratio * 100:.2f}%); "
                    f"may indicate reporting backlog reconciliation or delayed case ascertainment."
                ),
            }

        return {
            "anomaly_category": "STATISTICAL_DEVIATION",
            "is_outbreak_signal": False,
            "alert_type": "REVIEW_REQUIRED",
            "severity": "INFO",
            "reason": explanation["summary"],
        }

    def inspect_country_anomalies(
        self,
        country_code: str,
        target_date: Optional[date] = None,
        lookback_days: int = 30,
        contamination: float = 0.08,
    ) -> Dict[str, Any]:
        """
        Runs Isolation Forest + DBSCAN over aligned country metrics, saves the fitted detector,
        and returns detailed anomaly explanations and outbreak vs non-outbreak classifications.
        """
        country, df, prep_meta = load_country_multivariate_dataframe(
            self.db,
            country_code,
            end_date=target_date,
            lookback_days=lookback_days if target_date else None,
        )
        if country is None or df is None:
            return {"success": False, "error": prep_meta.get("error", "Insufficient data")}

        if target_date is None and len(df) > lookback_days:
            df = df.tail(lookback_days).reset_index(drop=True)

        if len(df) < 8:
            return {
                "success": False,
                "country_code": country.code,
                "error": f"Insufficient daily history ({len(df)} < 8 days) for anomaly detection.",
            }

        feature_rows = []
        dates_list = [ts.date() for ts in df["ds"]]
        cases = df["daily_new_cases"].to_numpy(dtype=float)
        active = df["active_cases"].to_numpy(dtype=float)
        deaths = df["daily_new_deaths"].to_numpy(dtype=float)
        icu_occ = df["icu_occupancy_rate"].to_numpy(dtype=float)
        doses = df["doses_administered"].to_numpy(dtype=float)
        pop = float(max(1, country.population))

        for i in range(len(df)):
            prev_cases = cases[i - 1] if i > 0 else cases[i]
            cases_pct = (cases[i] - prev_cases) / max(1.0, prev_cases)
            death_ratio = deaths[i] / max(1.0, active[i])
            prev_doses = doses[i - 1] if i > 0 else doses[i]
            vax_speed = (doses[i] - prev_doses) / pop
            feature_rows.append([cases_pct, death_ratio, float(icu_occ[i]), vax_speed])

        feature_matrix = np.asarray(feature_rows, dtype=float)
        detector = AnomalyDetector(contamination=contamination)
        flags, scores, explanations = detector.fit_detect_and_explain(
            feature_matrix,
            feature_names=AnomalyDetector.DEFAULT_FEATURES,
        )
        model_path, meta_path = detector.save(self.save_dir, f"iforest_{country.code.lower()}")

        flagged_events = []
        for idx, is_anom in enumerate(flags):
            if not is_anom:
                continue
            cls_info = self._classify_anomaly(df, feature_matrix, idx, explanations[idx])
            flagged_events.append(
                {
                    "date": dates_list[idx].isoformat(),
                    "anomaly_score": float(scores[idx]),
                    "anomaly_category": cls_info["anomaly_category"],
                    "is_outbreak_signal": cls_info["is_outbreak_signal"],
                    "classification_reason": cls_info["reason"],
                    "severity": cls_info["severity"],
                    "detector_summary": explanations[idx]["summary"],
                    "detector_votes": explanations[idx]["detector_votes"],
                    "feature_drivers": explanations[idx]["drivers"],
                }
            )

        outbreak_count = sum(1 for ev in flagged_events if ev["is_outbreak_signal"])
        non_outbreak_count = len(flagged_events) - outbreak_count

        return {
            "success": True,
            "country_code": country.code,
            "country_name": country.name,
            "detector_backend": (
                "Scikit-Learn IsolationForest + DBSCAN"
                if SKLEARN_AVAILABLE
                else "NumPy Statistical Z-Score fallback"
            ),
            "evaluated_days": len(df),
            "flagged_anomalies_count": len(flagged_events),
            "outbreak_signals_count": outbreak_count,
            "non_outbreak_anomalies_count": non_outbreak_count,
            "anomalies": flagged_events,
            "preprocessing": prep_meta,
            "artifacts": {"model_path": model_path, "meta_path": meta_path},
            "medically_validated": False,
            "disclaimer": MEDICAL_DISCLAIMER,
        }

    def analyze_country_anomalies(self, country_code: str, target_date: date) -> bool:
        """
        Inspects target_date for anomalies and only raises high-severity Alert rows when warranted,
        preserving non-outbreak classifications cleanly.
        """
        report = self.inspect_country_anomalies(country_code, target_date=target_date)
        if not report.get("success"):
            return False

        target_str = target_date.isoformat()
        target_ev = next((a for a in report["anomalies"] if a["date"] == target_str), None)
        if not target_ev or target_ev["anomaly_score"] < 70.0:
            return True

        country = self.db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            return False

        # Only generate HOTSPOT/CAPACITY alerts for genuine outbreak/ICU strain; log DATA_QUALITY separately
        cat = target_ev["anomaly_category"]
        if target_ev["is_outbreak_signal"]:
            alert_type = "HOTSPOT"
            title = f"Sustained Epidemiological Surge Detected: {country.name}"
        elif cat == "HEALTHCARE_STRAIN":
            alert_type = "CAPACITY"
            title = f"Healthcare ICU Strain Anomaly: {country.name}"
        else:
            logger.info(
                "Non-outbreak anomaly on %s for %s classified as %s (score=%.1f); suppressing HOTSPOT alert.",
                target_str,
                country.code,
                cat,
                target_ev["anomaly_score"],
            )
            return True

        existing_alert = (
            self.db.query(Alert)
            .filter(
                Alert.country_id == country.id,
                Alert.title == title,
                Alert.timestamp >= datetime.now(timezone.utc) - timedelta(days=1),
                Alert.is_resolved == False,
            )
            .first()
        )
        if not existing_alert:
            self.db.add(
                Alert(
                    id=uuid.uuid4(),
                    country_id=country.id,
                    type=alert_type,
                    severity=target_ev["severity"],
                    title=title,
                    message=f"{target_ev['classification_reason']} ({target_ev['detector_summary']})",
                    timestamp=datetime.now(timezone.utc),
                    is_resolved=False,
                )
            )
            self.db.commit()
        return True
