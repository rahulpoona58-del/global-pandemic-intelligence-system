"""
Leak-free LSTM Training, Chronological Train/Test Evaluation, and Reproducible Artifact Persistence.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Sequence

import numpy as np
from sqlalchemy.orm import Session

from backend.database.models import Country
from backend.database.session import SessionLocal
from backend.ml.evaluation import MEDICAL_DISCLAIMER, compute_regression_metrics, resolve_ml_artifact_dir
from backend.ml.lstm.model import TENSORFLOW_AVAILABLE, build_lstm_model
from backend.ml.preprocessing import load_country_multivariate_dataframe

logger = logging.getLogger("LSTMTrainer")


class NumpyMinMaxScaler:
    """
    Deterministic Min-Max scaler fit strictly on training observations to prevent data leakage.
    """

    def __init__(self):
        self.min_vals: Optional[np.ndarray] = None
        self.max_vals: Optional[np.ndarray] = None

    def fit(self, data: np.ndarray) -> "NumpyMinMaxScaler":
        if data.ndim != 2 or data.shape[0] == 0:
            raise ValueError("Scaler expects non-empty 2D array (n_samples, n_features).")
        self.min_vals = np.min(data, axis=0)
        raw_max = np.max(data, axis=0)
        self.max_vals = np.where(raw_max == self.min_vals, raw_max + 1e-8, raw_max)
        return self

    def transform(self, data: np.ndarray) -> np.ndarray:
        if self.min_vals is None or self.max_vals is None:
            raise RuntimeError("Scaler must be fitted before transform().")
        return (data - self.min_vals) / (self.max_vals - self.min_vals)

    def inverse_transform(self, scaled_data: np.ndarray) -> np.ndarray:
        if self.min_vals is None or self.max_vals is None:
            raise RuntimeError("Scaler must be fitted before inverse_transform().")
        return (scaled_data * (self.max_vals - self.min_vals)) + self.min_vals

    def inverse_transform_targets(self, scaled_targets: np.ndarray) -> np.ndarray:
        """Inverse scales interleaved multi-horizon [cases_h1, deaths_h1, cases_h2, deaths_h2, ...] arrays."""
        arr = np.asarray(scaled_targets, dtype=float)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        out = np.empty_like(arr)
        span_cases = float(self.max_vals[0] - self.min_vals[0])
        min_cases = float(self.min_vals[0])
        span_deaths = float(self.max_vals[1] - self.min_vals[1])
        min_deaths = float(self.min_vals[1])
        for col in range(0, arr.shape[1], 2):
            out[:, col] = np.clip((arr[:, col] * span_cases) + min_cases, 0.0, None)
            out[:, col + 1] = np.clip((arr[:, col + 1] * span_deaths) + min_deaths, 0.0, None)
        return out

    def to_dict(self) -> Dict[str, Any]:
        return {
            "min_vals": self.min_vals.tolist() if self.min_vals is not None else [],
            "max_vals": self.max_vals.tolist() if self.max_vals is not None else [],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict())

    def from_json(self, json_str: str) -> None:
        payload = json.loads(json_str)
        self.min_vals = np.array(payload["min_vals"], dtype=float)
        self.max_vals = np.array(payload["max_vals"], dtype=float)


def build_supervised_windows(
    scaled_matrix: np.ndarray,
    lookback_window: int,
    horizons: Sequence[int],
) -> tuple[np.ndarray, np.ndarray]:
    """
    Constructs sliding lookback windows X and multi-horizon targets y cleanly.
    Feature index 0 = active_cases, index 1 = daily_new_deaths.
    """
    max_horizon = max(horizons)
    if len(scaled_matrix) < lookback_window + max_horizon:
        return np.empty((0, lookback_window, scaled_matrix.shape[1])), np.empty((0, len(horizons) * 2))

    x_list = []
    y_list = []
    for i in range(len(scaled_matrix) - lookback_window - max_horizon + 1):
        x_list.append(scaled_matrix[i : i + lookback_window])
        targets = []
        for h in horizons:
            target_idx = i + lookback_window + h - 1
            targets.append(scaled_matrix[target_idx, 0])
            targets.append(scaled_matrix[target_idx, 1])
        y_list.append(targets)
    return np.asarray(x_list, dtype=float), np.asarray(y_list, dtype=float)


class LSTMTrainer:
    """
    Chronological, leak-free LSTM training and evaluation pipeline with reproducible persistence.
    """

    DEFAULT_FEATURES = ["active_cases", "daily_new_deaths", "vaccination_pct", "icu_occupancy_rate"]

    def __init__(
        self,
        db: Session,
        save_dir: Optional[str] = None,
        lookback_window: int = 14,
        horizons: Sequence[int] = (7, 14, 30),
        train_ratio: float = 0.75,
    ):
        if lookback_window < 3:
            raise ValueError("lookback_window must be >= 3 days.")
        if not horizons or any(h < 1 for h in horizons):
            raise ValueError("horizons must contain positive integer day offsets.")
        if not (0.5 <= train_ratio <= 0.9):
            raise ValueError("train_ratio must be between 0.5 and 0.9.")

        self.db = db
        self.save_dir = save_dir or resolve_ml_artifact_dir("backend/ml/lstm/saved_models")
        self.lookback_window = lookback_window
        self.horizons = sorted(set(int(h) for h in horizons))
        self.train_ratio = train_ratio
        self.last_report: Optional[Dict[str, Any]] = None
        os.makedirs(self.save_dir, exist_ok=True)

    def prepare_chronological_splits(
        self,
        country_code: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Loads continuous aligned telemetry, performs strict chronological train/test split BEFORE
        fitting the feature scaler, and returns separated train & held-out test windows.
        """
        country, df, prep_meta = load_country_multivariate_dataframe(self.db, country_code)
        if country is None or df is None:
            logger.warning("Cannot prepare LSTM dataset for %s: %s", country_code, prep_meta.get("error"))
            return None

        max_h = max(self.horizons)
        min_required = self.lookback_window + max_h + 4
        if len(df) < min_required:
            logger.warning(
                "Insufficient aligned timeline for %s (%d < %d days required for horizons=%s).",
                country_code,
                len(df),
                min_required,
                self.horizons,
            )
            return None

        raw_matrix = df[self.DEFAULT_FEATURES].to_numpy(dtype=float)
        if not np.all(np.isfinite(raw_matrix)):
            raise ValueError(f"Non-finite feature values remained after cleaning for {country_code}.")

        # Strict chronological boundary: scaler is fit ONLY on raw_matrix[:split_idx]
        min_train_len = self.lookback_window + max_h + 1
        split_idx = max(min_train_len, int(len(raw_matrix) * self.train_ratio))
        if len(raw_matrix) - split_idx < 1:
            split_idx = len(raw_matrix) - 1

        train_raw = raw_matrix[:split_idx]
        scaler = NumpyMinMaxScaler().fit(train_raw)

        scaled_train = scaler.transform(train_raw)
        X_train, y_train = build_supervised_windows(scaled_train, self.lookback_window, self.horizons)

        # Held-out test targets occur strictly AFTER split_idx (no target overlap with training)
        test_context_start = max(0, split_idx - self.lookback_window - max_h + 1)
        scaled_test_slice = scaler.transform(raw_matrix[test_context_start:])
        X_all_tail, y_all_tail = build_supervised_windows(scaled_test_slice, self.lookback_window, self.horizons)

        # Keep only windows whose earliest forecast horizon target index is >= split_idx
        min_first_horizon = min(self.horizons)
        X_test_list = []
        y_test_list = []
        for idx in range(len(X_all_tail)):
            global_first_target = test_context_start + idx + self.lookback_window + min_first_horizon - 1
            if global_first_target >= split_idx:
                X_test_list.append(X_all_tail[idx])
                y_test_list.append(y_all_tail[idx])

        X_test = (
            np.asarray(X_test_list, dtype=float)
            if X_test_list
            else np.empty((0, self.lookback_window, len(self.DEFAULT_FEATURES)))
        )
        y_test = (
            np.asarray(y_test_list, dtype=float)
            if y_test_list
            else np.empty((0, len(self.horizons) * 2))
        )

        return {
            "country": country,
            "raw_matrix": raw_matrix,
            "scaler": scaler,
            "X_train": X_train,
            "y_train": y_train,
            "X_test": X_test,
            "y_test": y_test,
            "split_idx": split_idx,
            "split_date": df["ds"].iloc[split_idx - 1].date().isoformat(),
            "prep_meta": prep_meta,
        }

    def train_model(self, country_code: str) -> bool:
        """
        Trains and evaluates the LSTM model using chronological split (zero leakage),
        refits the validated architecture on full observed timeline for future forecasting,
        and persists model weights, scaler, configuration, and evaluation metrics.
        """
        logger.info("Initializing leak-free LSTM training for %s (horizons=%s)...", country_code, self.horizons)
        splits = self.prepare_chronological_splits(country_code)
        if not splits or len(splits["X_train"]) == 0:
            self.last_report = {"success": False, "error": f"Insufficient chronological data for {country_code}."}
            return False

        X_train = splits["X_train"]
        y_train = splits["y_train"]
        X_test = splits["X_test"]
        y_test = splits["y_test"]
        train_scaler: NumpyMinMaxScaler = splits["scaler"]

        eval_model = build_lstm_model(
            lookback_window=self.lookback_window,
            num_features=len(self.DEFAULT_FEATURES),
            horizons=self.horizons,
        )
        if TENSORFLOW_AVAILABLE:
            eval_model.fit(X_train, y_train, epochs=10, batch_size=max(2, min(8, len(X_train))), verbose=0)
        else:
            eval_model.fit(X_train, y_train)

        # Out-of-sample evaluation on held-out chronological test windows
        horizon_evaluation: Dict[str, Any] = {}
        if len(X_test) > 0:
            y_pred_scaled = np.asarray(eval_model.predict(X_test), dtype=float)
            y_true_orig = train_scaler.inverse_transform_targets(y_test)
            y_pred_orig = train_scaler.inverse_transform_targets(y_pred_scaled)

            for idx, h in enumerate(self.horizons):
                cases_metrics = compute_regression_metrics(y_true_orig[:, idx * 2], y_pred_orig[:, idx * 2])
                deaths_metrics = compute_regression_metrics(y_true_orig[:, idx * 2 + 1], y_pred_orig[:, idx * 2 + 1])
                horizon_evaluation[f"{h}d"] = {
                    "cases": cases_metrics,
                    "deaths": deaths_metrics,
                }

        # Now fit deployable model + scaler on full aligned timeline for out-of-sample future forecasts
        full_scaler = NumpyMinMaxScaler().fit(splits["raw_matrix"])
        full_scaled = full_scaler.transform(splits["raw_matrix"])
        X_full, y_full = build_supervised_windows(full_scaled, self.lookback_window, self.horizons)

        final_model = build_lstm_model(
            lookback_window=self.lookback_window,
            num_features=len(self.DEFAULT_FEATURES),
            horizons=self.horizons,
        )
        if TENSORFLOW_AVAILABLE:
            final_model.fit(X_full, y_full, epochs=10, batch_size=max(2, min(8, len(X_full))), verbose=0)
            model_path = os.path.join(self.save_dir, f"lstm_{country_code.lower()}.h5")
            final_model.save(model_path)
        else:
            final_model.fit(X_full, y_full)
            model_path = os.path.join(self.save_dir, f"lstm_{country_code.lower()}.joblib")
            final_model.save(model_path)

        scaler_path = os.path.join(self.save_dir, f"scaler_{country_code.lower()}.json")
        with open(scaler_path, "w", encoding="utf-8") as f:
            f.write(full_scaler.to_json())

        config_report = {
            "success": True,
            "country_code": country_code.upper(),
            "backend_engine": "TensorFlow-Keras-LSTM" if TENSORFLOW_AVAILABLE else "Trainable-Ridge-Recurrent",
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "preprocessing": {
                "lookback_window": self.lookback_window,
                "horizons": self.horizons,
                "features": self.DEFAULT_FEATURES,
                "train_ratio": self.train_ratio,
                "split_date": splits["split_date"],
                "leakage_prevented": True,
                **splits["prep_meta"],
            },
            "dataset_counts": {
                "train_windows": int(len(X_train)),
                "test_windows": int(len(X_test)),
                "full_windows": int(len(X_full)),
            },
            "evaluation": horizon_evaluation,
            "artifacts": {
                "model_path": model_path,
                "scaler_path": scaler_path,
            },
            "medically_validated": False,
            "disclaimer": MEDICAL_DISCLAIMER,
        }
        config_path = os.path.join(self.save_dir, f"config_{country_code.lower()}.json")
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config_report, f, indent=2, default=str)

        self.last_report = config_report
        logger.info("LSTM training & evaluation complete for %s (test_windows=%d).", country_code, len(X_test))
        return True

    def train_all_countries(self) -> int:
        countries = self.db.query(Country).all()
        count = 0
        for country in countries:
            if self.train_model(country.code):
                count += 1
        return count


if __name__ == "__main__":
    db_session = SessionLocal()
    try:
        trainer = LSTMTrainer(db_session)
        trainer.train_all_countries()
    finally:
        db_session.close()
