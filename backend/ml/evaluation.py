"""
Shared ML Evaluation Metrics (MAE, RMSE, MAPE, PI Coverage), Model Comparison,
and Reproducible Joblib + JSON Artifact Persistence.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Sequence


def resolve_ml_artifact_dir(default_rel_path: str) -> str:
    """Uses /tmp/ml_artifacts when running in Vercel's read-only serverless filesystem."""
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        return os.path.join(tempfile.gettempdir(), "ml_artifacts", os.path.basename(default_rel_path.rstrip("/\\")))
    return default_rel_path

import joblib
import numpy as np

MEDICAL_DISCLAIMER = (
    "NOT MEDICALLY VALIDATED: Statistical and machine-learning outputs are experimental "
    "epidemiological decision-support estimates and must not replace clinical or public-health authority review."
)


def compute_regression_metrics(
    y_true: Sequence[float] | np.ndarray,
    y_pred: Sequence[float] | np.ndarray,
) -> Dict[str, Any]:
    """
    Computes honest out-of-sample MAE, RMSE, and MAPE (where mathematically defined).
    Never fabricates accuracy or hides zero-division edge cases in MAPE.
    """
    true_arr = np.asarray(y_true, dtype=float).ravel()
    pred_arr = np.asarray(y_pred, dtype=float).ravel()

    if len(true_arr) == 0 or len(true_arr) != len(pred_arr):
        return {
            "n_samples": 0,
            "mae": None,
            "rmse": None,
            "mape": None,
            "mape_applicable": False,
            "mape_note": "Insufficient or mismatched sample vectors.",
        }

    valid_mask = np.isfinite(true_arr) & np.isfinite(pred_arr)
    true_arr = true_arr[valid_mask]
    pred_arr = pred_arr[valid_mask]
    n = len(true_arr)
    if n == 0:
        return {
            "n_samples": 0,
            "mae": None,
            "rmse": None,
            "mape": None,
            "mape_applicable": False,
            "mape_note": "No finite evaluation pairs.",
        }

    abs_err = np.abs(true_arr - pred_arr)
    sq_err = (true_arr - pred_arr) ** 2
    mae_val = round(float(np.mean(abs_err)), 4)
    rmse_val = round(float(np.sqrt(np.mean(sq_err))), 4)

    # MAPE only mathematically valid on non-zero actual values
    nonzero_mask = np.abs(true_arr) > 1e-9
    nonzero_count = int(np.sum(nonzero_mask))
    if nonzero_count == 0:
        mape_val = None
        mape_applicable = False
        mape_note = "MAPE undefined because all ground-truth target values are zero."
    elif nonzero_count < n:
        excluded = n - nonzero_count
        mape_val = round(
            float(np.mean(abs_err[nonzero_mask] / np.abs(true_arr[nonzero_mask])) * 100.0),
            4,
        )
        mape_applicable = True
        mape_note = f"Computed across {nonzero_count}/{n} non-zero observations ({excluded} zero actuals excluded)."
    else:
        mape_val = round(float(np.mean(abs_err / np.abs(true_arr)) * 100.0), 4)
        mape_applicable = True
        mape_note = "Computed across all evaluation observations."

    return {
        "n_samples": n,
        "mae": mae_val,
        "rmse": rmse_val,
        "mape": mape_val,
        "mape_applicable": mape_applicable,
        "mape_note": mape_note,
    }


def compute_interval_coverage(
    y_true: Sequence[float] | np.ndarray,
    lower: Sequence[float] | np.ndarray,
    upper: Sequence[float] | np.ndarray,
) -> Optional[float]:
    """Fraction of held-out actuals falling inside [lower, upper] prediction intervals."""
    t = np.asarray(y_true, dtype=float).ravel()
    lo = np.asarray(lower, dtype=float).ravel()
    hi = np.asarray(upper, dtype=float).ravel()
    if len(t) == 0 or not (len(t) == len(lo) == len(hi)):
        return None
    inside = (t >= lo) & (t <= hi)
    return round(float(np.mean(inside) * 100.0), 2)


def save_ml_artifact(
    artifact_dir: str,
    prefix: str,
    model_payload: Any,
    metadata: Dict[str, Any],
) -> tuple[str, str]:
    """
    Reproducibly persists a trained model/preprocessor object via joblib alongside
    a human-readable JSON manifest containing preprocessing configuration & metrics.
    """
    os.makedirs(artifact_dir, exist_ok=True)
    model_path = os.path.join(artifact_dir, f"{prefix}.joblib")
    meta_path = os.path.join(artifact_dir, f"{prefix}.meta.json")

    joblib.dump(model_payload, model_path, compress=3)
    full_meta = {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "artifact_path": model_path,
        "medically_validated": False,
        "disclaimer": MEDICAL_DISCLAIMER,
        **metadata,
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(full_meta, f, indent=2, default=str)
    return model_path, meta_path


def load_ml_artifact(artifact_dir: str, prefix: str) -> tuple[Any, Dict[str, Any]]:
    """Loads a joblib artifact and its companion JSON manifest cleanly."""
    model_path = os.path.join(artifact_dir, f"{prefix}.joblib")
    meta_path = os.path.join(artifact_dir, f"{prefix}.meta.json")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Saved model artifact not found: {model_path}")

    payload = joblib.load(model_path)
    meta: Dict[str, Any] = {}
    if os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
    return payload, meta


def get_ml_runtime_status() -> Dict[str, Any]:
    """
    Reports actual installed ML dependencies and active runtime implementations
    (explicitly distinguishing fallback models from native TensorFlow/Prophet).
    """
    from backend.ml.anomaly_detection.detector import SKLEARN_AVAILABLE
    from backend.ml.lstm.model import TENSORFLOW_AVAILABLE
    from backend.ml.prophet.forecaster import PROPHET_AVAILABLE

    return {
        "optional_dependencies": {
            "tensorflow_installed": bool(TENSORFLOW_AVAILABLE),
            "prophet_installed": bool(PROPHET_AVAILABLE),
            "scikit_learn_installed": bool(SKLEARN_AVAILABLE),
        },
        "active_implementations": {
            "sequence_forecaster": (
                "TensorFlow-Keras-LSTM"
                if TENSORFLOW_AVAILABLE
                else "TrainableSequenceForecaster (Ridge-Recurrent fallback)"
            ),
            "seasonal_forecaster": (
                "Prophet"
                if PROPHET_AVAILABLE
                else "ProphetForecaster (Ridge-DampedTrend-WeeklySeasonal fallback)"
            ),
            "anomaly_detector": (
                "Scikit-Learn IsolationForest + DBSCAN"
                if SKLEARN_AVAILABLE
                else "NumPy Statistical Z-Score fallback"
            ),
        },
        "using_sequence_fallback": not TENSORFLOW_AVAILABLE,
        "using_seasonal_fallback": not PROPHET_AVAILABLE,
        "using_anomaly_fallback": not SKLEARN_AVAILABLE,
    }
