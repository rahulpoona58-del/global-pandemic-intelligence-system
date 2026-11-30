"""
Unified Chronological Model Evaluation & Comparison Service (LSTM vs Prophet vs Naive Persistence).
Reports honest out-of-sample MAE, RMSE, and MAPE without fabricating metrics.
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional, Sequence

import numpy as np
from sqlalchemy.orm import Session

from backend.ml.evaluation import (
    MEDICAL_DISCLAIMER,
    compute_regression_metrics,
    get_ml_runtime_status,
    resolve_ml_artifact_dir,
    save_ml_artifact,
)
from backend.ml.lstm.trainer import LSTMTrainer
from backend.ml.preprocessing import load_country_multivariate_dataframe
from backend.ml.prophet.forecaster import ProphetForecaster


class ModelComparator:
    """Evaluates LSTM and Prophet fairly on the same chronological holdout window."""

    @staticmethod
    def compare_country_models(
        db: Session,
        country_code: str,
        *,
        lookback_window: int = 14,
        horizons: Sequence[int] = (7, 14, 30),
        train_ratio: float = 0.75,
        save_dir: Optional[str] = None,
    ) -> Dict[str, Any]:
        save_dir = save_dir or resolve_ml_artifact_dir("backend/ml/saved_comparisons")
        clean_horizons = sorted(set(int(h) for h in horizons if int(h) >= 1))
        country, df, prep_meta = load_country_multivariate_dataframe(db, country_code)
        if country is None or df is None:
            return {"evaluated": False, "error": prep_meta.get("error", "Country not found.")}

        trainer = LSTMTrainer(
            db,
            save_dir=os.path.join(save_dir, "lstm"),
            lookback_window=lookback_window,
            horizons=clean_horizons,
            train_ratio=train_ratio,
        )
        lstm_ok = trainer.train_model(country.code)
        lstm_report = trainer.last_report or {}

        dates = [ts.date() for ts in df["ds"]]
        cases_vals = df["active_cases"].to_numpy(dtype=float).tolist()
        prophet_fc = ProphetForecaster(dates, cases_vals)
        prophet_eval = prophet_fc.evaluate_holdout(train_ratio=train_ratio)

        # Compute aligned multi-horizon Prophet + Naive Persistence backtest on the same split date as Prophet holdout
        split_idx = max(10, int(len(df) * train_ratio))
        if len(df) - split_idx < 3:
            split_idx = max(1, len(df) - 3)
        train_cases = df["active_cases"].iloc[:split_idx].to_numpy(dtype=float)
        test_cases = df["active_cases"].iloc[split_idx:].to_numpy(dtype=float)
        naive_pred = np.full_like(test_cases, fill_value=float(train_cases[-1]))
        naive_metrics = compute_regression_metrics(test_cases, naive_pred)

        # Summarize LSTM average MAE/RMSE across evaluated horizons
        lstm_eval_horizons = lstm_report.get("evaluation", {})
        lstm_maes = [
            v["cases"]["mae"]
            for v in lstm_eval_horizons.values()
            if isinstance(v, dict) and v.get("cases", {}).get("mae") is not None
        ]
        lstm_rmses = [
            v["cases"]["rmse"]
            for v in lstm_eval_horizons.values()
            if isinstance(v, dict) and v.get("cases", {}).get("rmse") is not None
        ]
        lstm_summary = {
            "evaluated": bool(lstm_ok and lstm_maes),
            "engine": lstm_report.get("backend_engine"),
            "mean_horizon_mae": round(float(np.mean(lstm_maes)), 4) if lstm_maes else None,
            "mean_horizon_rmse": round(float(np.mean(lstm_rmses)), 4) if lstm_rmses else None,
            "by_horizon": lstm_eval_horizons,
            "artifacts": lstm_report.get("artifacts"),
        }

        candidates: dict[str, tuple[float, float]] = {}
        if lstm_summary["mean_horizon_mae"] is not None:
            candidates["LSTM"] = (lstm_summary["mean_horizon_mae"], lstm_summary["mean_horizon_rmse"])
        if prophet_eval.get("evaluated") and prophet_eval.get("mae") is not None:
            candidates["Prophet"] = (prophet_eval["mae"], prophet_eval["rmse"])
        if naive_metrics.get("mae") is not None:
            candidates["NaivePersistence"] = (naive_metrics["mae"], naive_metrics["rmse"])

        best_mae = min(candidates.items(), key=lambda kv: kv[1][0])[0] if candidates else None
        best_rmse = min(candidates.items(), key=lambda kv: kv[1][1])[0] if candidates else None

        comparison_payload = {
            "evaluated": bool(candidates),
            "country_code": country.code,
            "country_name": country.name,
            "runtime_backends": get_ml_runtime_status(),
            "preprocessing": prep_meta,
            "models": {
                "lstm": lstm_summary,
                "prophet": prophet_eval,
                "naive_persistence_baseline": naive_metrics,
            },
            "comparison_summary": {
                "best_model_by_mae": best_mae,
                "best_model_by_rmse": best_rmse,
            },
            "medically_validated": False,
            "disclaimer": MEDICAL_DISCLAIMER,
        }

        _, meta_path = save_ml_artifact(
            artifact_dir=save_dir,
            prefix=f"comparison_{country.code.lower()}",
            model_payload={"summary": comparison_payload["comparison_summary"]},
            metadata=comparison_payload,
        )
        comparison_payload["comparison_manifest_path"] = meta_path
        return comparison_payload
