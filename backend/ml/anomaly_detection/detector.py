import logging
import numpy as np
import pandas as pd

# Configure logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AnomalyDetector")

# Safe dual-mode Scikit-Learn import layer
try:
    from sklearn.ensemble import IsolationForest
    from sklearn.cluster import DBSCAN
    from sklearn.preprocessing import StandardScaler
    SKLEARN_AVAILABLE = True
    logger.info("Scikit-Learn anomaly models loaded successfully.")
except ImportError:
    SKLEARN_AVAILABLE = False
    logger.warning("Scikit-Learn not found. Activating mathematical statistical Z-Score & density emulator.")

class AnomalyDetector:
    """
    Multilayer anomaly detector combining Isolation Forest outlier scores
    and DBSCAN density clustering noise mapping.
    """
    def __init__(self, contamination: float = 0.05):
        self.contamination = contamination
        self.iforest = None
        self.dbscan = None

    def fit_and_detect(self, feature_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """
        Fits outlier models on the features matrix.
        Returns:
            anomaly_flags: Boolean array of shape (N,) where True represents an anomaly.
            anomaly_scores: Float array of shape (N,) mapping severity from 0.0 to 100.0.
        """
        n_samples = feature_matrix.shape[0]
        if n_samples < 5:
            logger.warning("Insufficient samples to model anomalies. Using basic boundary threshold checks.")
            return self._basic_threshold_detect(feature_matrix)

        if SKLEARN_AVAILABLE:
            try:
                # 1. Scale metrics
                scaler = StandardScaler()
                scaled_features = scaler.fit_transform(feature_matrix)

                # 2. Fit Isolation Forest
                self.iforest = IsolationForest(
                    contamination=self.contamination,
                    random_state=42,
                    n_estimators=100
                )
                if_preds = self.iforest.fit_predict(scaled_features) # -1 is outlier, 1 is inlier
                # raw anomaly score from iforest (ranges from 0.0 to 1.0, higher is more anomalous)
                if_scores = self.iforest.decision_function(scaled_features)
                
                # Normalize iforest scores to 0.0 - 100.0 scale where higher is anomalous
                # if_scores are standard offset: higher is normal, lower is outlier.
                min_score = np.min(if_scores)
                max_score = np.max(if_scores)
                range_score = max_score - min_score if max_score != min_score else 1.0
                norm_if_scores = 100.0 * (1.0 - (if_scores - min_score) / range_score)

                # 3. Fit DBSCAN
                # A core epsilon radius of 1.5, minimum 3 points to cluster
                self.dbscan = DBSCAN(eps=1.5, min_samples=3)
                dbscan_preds = self.dbscan.fit_predict(scaled_features) # -1 represents noise outliers

                # 4. Synthesize composite indicators
                # A day is flagged if EITHER Isolation Forest isolates it OR DBSCAN classifies it as noise
                anomaly_flags = (if_preds == -1) | (dbscan_preds == -1)
                
                # Combine scores: elevate score if DBSCAN flags it as noise
                composite_scores = []
                for idx, flag in enumerate(anomaly_flags):
                    score = norm_if_scores[idx]
                    if dbscan_preds[idx] == -1:
                        # Elevate score by 15% for double consensus confirmation
                        score = min(100.0, score * 1.15)
                    composite_scores.append(round(score, 2))

                return np.array(anomaly_flags), np.array(composite_scores)
            except Exception as e:
                logger.error(f"Scikit-Learn anomaly engine encountered error: {e}. Defaulting to mathematical emulator.")

        # Fallback Additive Z-Score Density Engine
        return self._numpy_zscore_detect(feature_matrix)

    def _numpy_zscore_detect(self, feature_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """
        Numpy-based multivariate Z-score and distance density emulator.
        Simulates Isolation Forest and DBSCAN by mapping distance coefficients.
        """
        logger.info("Executing mathematical Z-Score density anomaly evaluations...")
        # feature_matrix shape: (N, 4)
        mean_vector = np.mean(feature_matrix, axis=0)
        std_vector = np.std(feature_matrix, axis=0)
        
        # Avoid division by zero
        std_vector = np.where(std_vector == 0.0, 1e-8, std_vector)

        anomaly_flags = []
        anomaly_scores = []

        for idx in range(feature_matrix.shape[0]):
            row = feature_matrix[idx]
            # Calculate Z-Scores for all 4 features
            z_scores = (row - mean_vector) / std_vector
            abs_z = np.abs(z_scores)

            # Max absolute Z-Score captures the extreme outlier feature
            max_z = np.max(abs_z)

            # Standard statistical threshold: max Z-score > 2.5 indicates strong anomaly
            is_anomaly = max_z > 2.5
            anomaly_flags.append(is_anomaly)

            # Convert max Z-Score to 0.0 - 100.0 scale using a sigmoidal saturation
            # A Z-score of 3.0 maps to around 80 points
            score = 100.0 / (1.0 + np.exp(-1.5 * (max_z - 2.0)))
            anomaly_scores.append(round(max(0.0, min(100.0, score)), 2))

        return np.array(anomaly_flags), np.array(anomaly_scores)

    def _basic_threshold_detect(self, feature_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Simple absolute boundary fallback for extremely short timelines."""
        anomaly_flags = []
        anomaly_scores = []
        for idx in range(feature_matrix.shape[0]):
            row = feature_matrix[idx]
            # row: [cases_pct, death_pct, icu_occupancy, vax_daily_delta]
            cases_pct = row[0]
            icu_occupancy = row[2]
            
            # Simple threshold rules
            is_anomaly = (cases_pct > 0.40) or (icu_occupancy > 0.95)
            score = 85.0 if is_anomaly else 20.0
            anomaly_flags.append(is_anomaly)
            anomaly_scores.append(score)
        return np.array(anomaly_flags), np.array(anomaly_scores)
