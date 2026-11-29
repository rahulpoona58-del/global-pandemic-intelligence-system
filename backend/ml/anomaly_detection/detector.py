"""
Explainable Multivariate Anomaly Detector combining Isolation Forest, DBSCAN density clustering,
per-feature Z-score attribution explanations, and reproducible joblib/JSON persistence.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from backend.ml.evaluation import MEDICAL_DISCLAIMER, load_ml_artifact, save_ml_artifact

logger = logging.getLogger("AnomalyDetector")

try:
    from sklearn.cluster import DBSCAN
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler

    SKLEARN_AVAILABLE = True
    logger.info("Scikit-Learn anomaly models loaded successfully.")
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("Scikit-Learn not found. Activating mathematical statistical Z-Score emulator.")


class AnomalyDetector:
    """
    Explainable anomaly detector combining Isolation Forest and DBSCAN.
    Computes per-feature drivers explaining WHY each observation was flagged
    and supports saving/loading trained scaler + IsolationForest artifacts.
    """

    DEFAULT_FEATURES = [
        "daily_cases_pct_change",
        "death_to_active_ratio",
        "icu_occupancy_rate",
        "vaccine_daily_delta_pct",
    ]

    def __init__(self, contamination: float = 0.05, random_state: int = 42):
        if not (0.0 < contamination <= 0.5):
            raise ValueError("contamination must be in (0.0, 0.5].")
        self.contamination = contamination
        self.random_state = random_state
        self.scaler: Any = None
        self.iforest: Any = None
        self.dbscan: Any = None
        self.feature_names: List[str] = list(self.DEFAULT_FEATURES)
        self.baseline_mean: Optional[np.ndarray] = None
        self.baseline_std: Optional[np.ndarray] = None
        self.baseline_median: Optional[np.ndarray] = None

    def fit_and_detect(self, feature_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Backwards-compatible API returning (anomaly_flags, anomaly_scores)."""
        flags, scores, _ = self.fit_detect_and_explain(feature_matrix)
        return flags, scores

    def fit_detect_and_explain(
        self,
        feature_matrix: np.ndarray,
        feature_names: Optional[Sequence[str]] = None,
    ) -> tuple[np.ndarray, np.ndarray, List[Dict[str, Any]]]:
        """
        Validates features, fits StandardScaler + IsolationForest + DBSCAN,
        and generates human-readable per-feature explanations for every observation.
        """
        matrix = np.asarray(feature_matrix, dtype=float)
        if matrix.ndim != 2 or matrix.shape[0] == 0 or matrix.shape[1] == 0:
            raise ValueError(f"Expected non-empty 2D feature_matrix, got {matrix.shape}")
        if not np.all(np.isfinite(matrix)):
            matrix = np.nan_to_num(matrix, nan=0.0, posinf=0.0, neginf=0.0)

        if feature_names and len(feature_names) == matrix.shape[1]:
            self.feature_names = list(feature_names)
        else:
            self.feature_names = [
                self.DEFAULT_FEATURES[i] if i < len(self.DEFAULT_FEATURES) else f"feature_{i}"
                for i in range(matrix.shape[1])
            ]

        self.baseline_mean = np.mean(matrix, axis=0)
        raw_std = np.std(matrix, axis=0)
        self.baseline_std = np.where(raw_std < 1e-8, 1e-8, raw_std)
        self.baseline_median = np.median(matrix, axis=0)

        n_samples = matrix.shape[0]
        if n_samples < 5:
            flags, scores = self._basic_threshold_detect(matrix)
            explanations = [
                self._explain_row(
                    matrix[i],
                    bool(flags[i]),
                    float(scores[i]),
                    iforest_flag=bool(flags[i]),
                    dbscan_flag=False,
                )
                for i in range(n_samples)
            ]
            return flags, scores, explanations

        if SKLEARN_AVAILABLE:
            try:
                self.scaler = StandardScaler()
                scaled = self.scaler.fit_transform(matrix)

                self.iforest = IsolationForest(
                    contamination=self.contamination,
                    random_state=self.random_state,
                    n_estimators=100,
                )
                if_preds = self.iforest.fit_predict(scaled)  # -1 outlier, 1 inlier
                if_scores = self.iforest.decision_function(scaled)

                min_score = float(np.min(if_scores))
                max_score = float(np.max(if_scores))
                span = max_score - min_score if max_score != min_score else 1.0
                norm_if_scores = 100.0 * (1.0 - (if_scores - min_score) / span)

                self.dbscan = DBSCAN(eps=1.5, min_samples=3)
                db_preds = self.dbscan.fit_predict(scaled)

                flags = (if_preds == -1) | (db_preds == -1)
                scores_list = []
                explanations: List[Dict[str, Any]] = []

                for i in range(n_samples):
                    sc = float(norm_if_scores[i])
                    if db_preds[i] == -1:
                        sc = min(100.0, sc * 1.15)
                    sc = round(sc, 2)
                    scores_list.append(sc)
                    explanations.append(
                        self._explain_row(
                            matrix[i],
                            bool(flags[i]),
                            sc,
                            iforest_flag=bool(if_preds[i] == -1),
                            dbscan_flag=bool(db_preds[i] == -1),
                        )
                    )
                return np.asarray(flags, dtype=bool), np.asarray(scores_list, dtype=float), explanations
            except Exception as exc:
                logger.error("Scikit-Learn anomaly engine error: %s. Falling back to Z-score.", exc)

        flags, scores = self._numpy_zscore_detect(matrix)
        explanations = [
            self._explain_row(matrix[i], bool(flags[i]), float(scores[i]), iforest_flag=bool(flags[i]), dbscan_flag=False)
            for i in range(n_samples)
        ]
        return flags, scores, explanations

    def _explain_row(
        self,
        row: np.ndarray,
        is_anomaly: bool,
        score: float,
        *,
        iforest_flag: bool,
        dbscan_flag: bool,
    ) -> Dict[str, Any]:
        z_scores = (row - self.baseline_mean) / self.baseline_std
        abs_z = np.abs(z_scores)
        total_abs_z = float(np.sum(abs_z)) or 1.0

        drivers = []
        for idx, fname in enumerate(self.feature_names):
            z_val = float(z_scores[idx])
            share = round((float(abs_z[idx]) / total_abs_z) * 100.0, 1)
            direction = "ABOVE_BASELINE" if z_val > 1.0 else ("BELOW_BASELINE" if z_val < -1.0 else "NORMAL")
            drivers.append(
                {
                    "feature": fname,
                    "observed_value": round(float(row[idx]), 6),
                    "baseline_mean": round(float(self.baseline_mean[idx]), 6),
                    "baseline_median": round(float(self.baseline_median[idx]), 6),
                    "z_score": round(z_val, 3),
                    "contribution_pct": share,
                    "direction": direction,
                }
            )
        drivers.sort(key=lambda d: abs(d["z_score"]), reverse=True)

        top = drivers[0]
        if is_anomaly:
            summary = (
                f"Flagged anomaly (score={score:.1f}): primary driver is '{top['feature']}' "
                f"(value={top['observed_value']:.4f}, z={top['z_score']:+.2f}, "
                f"{top['contribution_pct']:.1f}% share, {top['direction']})."
            )
        else:
            summary = f"Within expected multivariate baseline (score={score:.1f})."

        return {
            "is_anomaly": is_anomaly,
            "anomaly_score": score,
            "detector_votes": {
                "isolation_forest": iforest_flag,
                "dbscan_noise": dbscan_flag,
            },
            "drivers": drivers,
            "summary": summary,
        }

    def save(self, artifact_dir: str, prefix: str) -> tuple[str, str]:
        """Saves trained scaler, IsolationForest, and baseline statistics reproducibly."""
        payload = {
            "contamination": self.contamination,
            "random_state": self.random_state,
            "feature_names": self.feature_names,
            "scaler": self.scaler,
            "iforest": self.iforest,
            "baseline_mean": self.baseline_mean,
            "baseline_std": self.baseline_std,
            "baseline_median": self.baseline_median,
        }
        return save_ml_artifact(
            artifact_dir=artifact_dir,
            prefix=prefix,
            model_payload=payload,
            metadata={
                "model_type": "IsolationForest+DBSCAN" if SKLEARN_AVAILABLE else "ZScore-Emulator",
                "contamination": self.contamination,
                "feature_names": self.feature_names,
                "medically_validated": False,
                "disclaimer": MEDICAL_DISCLAIMER,
            },
        )

    @classmethod
    def load(cls, artifact_dir: str, prefix: str) -> "AnomalyDetector":
        payload, _ = load_ml_artifact(artifact_dir, prefix)
        det = cls(contamination=payload["contamination"], random_state=payload["random_state"])
        det.feature_names = payload["feature_names"]
        det.scaler = payload["scaler"]
        det.iforest = payload["iforest"]
        det.baseline_mean = payload["baseline_mean"]
        det.baseline_std = payload["baseline_std"]
        det.baseline_median = payload["baseline_median"]
        return det

    def _numpy_zscore_detect(self, feature_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        anomaly_flags = []
        anomaly_scores = []
        for idx in range(feature_matrix.shape[0]):
            row = feature_matrix[idx]
            z_scores = (row - self.baseline_mean) / self.baseline_std
            max_z = float(np.max(np.abs(z_scores)))
            is_anomaly = max_z > 2.5
            anomaly_flags.append(is_anomaly)
            score = 100.0 / (1.0 + np.exp(-1.5 * (max_z - 2.0)))
            anomaly_scores.append(round(max(0.0, min(100.0, float(score))), 2))
        return np.asarray(anomaly_flags, dtype=bool), np.asarray(anomaly_scores, dtype=float)

    def _basic_threshold_detect(self, feature_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        anomaly_flags = []
        anomaly_scores = []
        for idx in range(feature_matrix.shape[0]):
            row = feature_matrix[idx]
            cases_pct = row[0] if len(row) > 0 else 0.0
            icu_occupancy = row[2] if len(row) > 2 else 0.0
            is_anomaly = (cases_pct > 0.40) or (icu_occupancy > 0.95)
            score = 85.0 if is_anomaly else 20.0
            anomaly_flags.append(is_anomaly)
            anomaly_scores.append(score)
        return np.asarray(anomaly_flags, dtype=bool), np.asarray(anomaly_scores, dtype=float)
