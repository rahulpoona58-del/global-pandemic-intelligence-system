"""
Prophet Time-Series Forecaster with input validation, continuous-calendar missing-date handling,
calibrated uncertainty intervals, chronological holdout evaluation (MAE, RMSE, MAPE, PI coverage),
and reproducible joblib/JSON artifact persistence.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any, Dict, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from backend.ml.evaluation import (
    MEDICAL_DISCLAIMER,
    compute_interval_coverage,
    compute_regression_metrics,
    save_ml_artifact,
)
from backend.ml.preprocessing import PreparedSeriesReport, validate_and_align_univariate_series

logger = logging.getLogger("ProphetForecaster")

try:
    from prophet import Prophet

    PROPHET_AVAILABLE = True
    logger.info("Facebook Prophet library loaded successfully.")
except ImportError:
    PROPHET_AVAILABLE = False
    logger.warning("Facebook Prophet library not installed. Using calibrated Ridge Damped-Trend + Weekly Seasonal decomposition.")


class ProphetForecaster:
    """
    Validated time-series forecaster supporting Prophet (when installed) or a reproducible
    damped linear-trend + weekly-seasonality additive model with residual uncertainty intervals.
    """

    def __init__(
        self,
        history_dates: Sequence[date],
        history_values: Sequence[Optional[float]],
        *,
        interval_width: float = 0.95,
        damping_factor: float = 0.96,
    ):
        self.interval_width = interval_width
        self.damping_factor = damping_factor
        self.prep_report: PreparedSeriesReport = validate_and_align_univariate_series(
            history_dates,
            history_values,
            min_observed_points=2,
        )
        self.df = self.prep_report.df.copy()
        self.history_dates = [ts.date() for ts in self.df["ds"]]
        self.history_values = self.df["y"].tolist()
        self.model: Any = None
        self.fitted_params: Optional[Dict[str, Any]] = None
        self.last_evaluation: Optional[Dict[str, Any]] = None

    @staticmethod
    def _fit_additive_params(df_train: pd.DataFrame, damping_factor: float) -> Dict[str, Any]:
        """Fits trend + zero-mean weekday seasonality strictly on df_train."""
        base_ds = df_train["ds"].min()
        t_days = (df_train["ds"] - base_ds).dt.days.to_numpy(dtype=float)
        y = df_train["y"].to_numpy(dtype=float)

        # Weighted/regularized trend over continuous day index (recent window carries slight higher weight)
        recency_weights = np.linspace(0.6, 1.4, len(t_days))
        reg = Ridge(alpha=1.0, random_state=42)
        reg.fit(t_days.reshape(-1, 1), y, sample_weight=recency_weights)
        slope = float(reg.coef_[0])
        intercept = float(reg.intercept_)
        trend_fit = reg.predict(t_days.reshape(-1, 1))

        detrended = y - trend_fit
        weekdays = df_train["ds"].dt.weekday.to_numpy()
        raw_seasonal = {}
        for wd in range(7):
            mask = weekdays == wd
            raw_seasonal[wd] = float(np.mean(detrended[mask])) if np.any(mask) else 0.0
        # Enforce zero-mean constraint across weekdays so seasonality doesn't shift baseline level
        mean_season = float(np.mean(list(raw_seasonal.values())))
        weekly_seasonal = {wd: val - mean_season for wd, val in raw_seasonal.items()}

        fitted_values = np.array(
            [trend_fit[i] + weekly_seasonal[int(weekdays[i])] for i in range(len(df_train))],
            dtype=float,
        )
        residuals = y - fitted_values
        # Unbiased RMSE estimate across training residuals
        dof = max(1, len(y) - 2)
        residual_std = float(np.sqrt(np.sum(residuals ** 2) / dof))
        residual_std = max(residual_std, 1.0 if float(np.mean(y)) > 1.0 else 0.05)

        return {
            "base_date": base_ds.date().isoformat(),
            "last_date": df_train["ds"].max().date().isoformat(),
            "last_y": float(y[-1]),
            "last_t": float(t_days[-1]),
            "last_trend_level": float(trend_fit[-1]),
            "slope": slope,
            "intercept": intercept,
            "damping_factor": damping_factor,
            "weekly_seasonal": weekly_seasonal,
            "residual_std": residual_std,
            "n_train": len(df_train),
        }

    @staticmethod
    def _predict_from_additive_params(
        params: Dict[str, Any],
        horizons: Sequence[int],
        z_value: float = 1.96,
    ) -> Dict[int, Dict[str, Any]]:
        last_date = date.fromisoformat(params["last_date"])
        last_y = params["last_y"]
        last_level = params["last_trend_level"]
        slope = params["slope"]
        phi = params["damping_factor"]
        seasonal = params["weekly_seasonal"]
        res_std = params["residual_std"]

        results: Dict[int, Dict[str, Any]] = {}
        for h in horizons:
            target_date = last_date + timedelta(days=h)
            # Geometric damped trend accumulation: sum_{k=1..h} phi^k = phi * (1 - phi^h) / (1 - phi)
            if abs(1.0 - phi) > 1e-6:
                damped_steps = phi * (1.0 - (phi ** h)) / (1.0 - phi)
            else:
                damped_steps = float(h)

            trend_proj = last_level + (slope * damped_steps)
            season_effect = seasonal.get(target_date.weekday(), 0.0)
            yhat = max(0.0, trend_proj + season_effect)

            horizon_scale = float(np.sqrt(1.0 + (h / 7.0)))
            margin = z_value * res_std * horizon_scale
            lower = max(0.0, yhat - margin)
            upper = max(yhat, yhat + margin)

            results[int(h)] = {
                "predicted": round(float(yhat), 2),
                "lower_ci": round(float(lower), 2),
                "upper_ci": round(float(upper), 2),
                "trend_direction": "UPWARD" if yhat >= last_y else "DOWNWARD",
                "target_date": target_date.isoformat(),
            }
        return results

    def _fit_and_predict_frame(
        self,
        df_source: pd.DataFrame,
        horizons: Sequence[int],
    ) -> tuple[Dict[int, Dict[str, Any]], str]:
        if len(df_source) < 7:
            y = df_source["y"].to_numpy(dtype=float)
            last_y = float(y[-1])
            slope = float((y[-1] - y[0]) / max(1, (df_source["ds"].iloc[-1] - df_source["ds"].iloc[0]).days))
            last_dt = df_source["ds"].max().date()
            spread = max(1.0, float(np.std(y)) * 1.96)
            res = {}
            for h in horizons:
                yhat = max(0.0, last_y + slope * h)
                margin = spread * float(np.sqrt(1.0 + h / 7.0))
                res[int(h)] = {
                    "predicted": round(yhat, 2),
                    "lower_ci": round(max(0.0, yhat - margin), 2),
                    "upper_ci": round(yhat + margin, 2),
                    "trend_direction": "UPWARD" if slope >= 0 else "DOWNWARD",
                    "target_date": (last_dt + timedelta(days=h)).isoformat(),
                }
            self.fitted_params = {"mode": "linear_short_fallback", "last_date": last_dt.isoformat(), "slope": slope}
            return res, "Linear-Short-Fallback"

        if PROPHET_AVAILABLE and len(df_source) >= 14:
            try:
                model = Prophet(
                    interval_width=self.interval_width,
                    growth="linear",
                    daily_seasonality=False,
                    weekly_seasonality=True,
                    yearly_seasonality=False,
                )
                model.fit(df_source[["ds", "y"]])
                max_h = max(horizons)
                future = model.make_future_dataframe(periods=max_h, freq="D")
                fcst = model.predict(future)
                base_dt = df_source["ds"].max()
                last_y = float(df_source["y"].iloc[-1])

                results: Dict[int, Dict[str, Any]] = {}
                for h in horizons:
                    target_dt = base_dt + pd.Timedelta(days=h)
                    row = fcst[fcst["ds"] == target_dt]
                    if not row.empty:
                        yhat = max(0.0, float(row["yhat"].values[0]))
                        lo = max(0.0, float(row["yhat_lower"].values[0]))
                        hi = max(yhat, float(row["yhat_upper"].values[0]))
                        results[int(h)] = {
                            "predicted": round(yhat, 2),
                            "lower_ci": round(lo, 2),
                            "upper_ci": round(hi, 2),
                            "trend_direction": "UPWARD" if yhat >= last_y else "DOWNWARD",
                            "target_date": target_dt.date().isoformat(),
                        }
                self.model = model
                self.fitted_params = {"mode": "Prophet", "interval_width": self.interval_width}
                return results, "Prophet"
            except Exception as exc:
                logger.warning("Prophet runtime failed (%s); falling back to Ridge Additive Decomposition.", exc)

        params = self._fit_additive_params(df_source, self.damping_factor)
        self.fitted_params = {"mode": "Ridge-Damped-Additive", **params}
        return self._predict_from_additive_params(params, horizons), "Ridge-Damped-Additive"

    def evaluate_holdout(self, train_ratio: float = 0.75) -> Dict[str, Any]:
        """
        Evaluates out-of-sample forecasting accuracy on a chronological holdout tail
        without touching held-out values during trend/seasonality fitting.
        """
        n = len(self.df)
        if n < 14:
            return {
                "evaluated": False,
                "reason": f"Need at least 14 aligned days for chronological evaluation (got {n}).",
            }

        split_idx = max(10, int(n * train_ratio))
        if n - split_idx < 3:
            split_idx = n - 3

        train_df = self.df.iloc[:split_idx].copy()
        test_df = self.df.iloc[split_idx:].copy()
        test_horizons = [int((ts - train_df["ds"].max()).days) for ts in test_df["ds"]]

        preds_map, engine_name = self._fit_and_predict_frame(train_df, test_horizons)
        y_true = test_df["y"].to_numpy(dtype=float)
        y_pred = np.array([preds_map[h]["predicted"] for h in test_horizons], dtype=float)
        lower_ci = np.array([preds_map[h]["lower_ci"] for h in test_horizons], dtype=float)
        upper_ci = np.array([preds_map[h]["upper_ci"] for h in test_horizons], dtype=float)

        metrics = compute_regression_metrics(y_true, y_pred)
        coverage = compute_interval_coverage(y_true, lower_ci, upper_ci)

        report = {
            "evaluated": True,
            "engine": engine_name,
            "train_points": len(train_df),
            "test_points": len(test_df),
            "split_date": train_df["ds"].max().date().isoformat(),
            **metrics,
            "interval_coverage_pct": coverage,
            "medically_validated": False,
            "disclaimer": MEDICAL_DISCLAIMER,
        }
        self.last_evaluation = report
        return report

    def fit_and_predict(
        self,
        forecast_horizons: Sequence[int] = (7, 14, 30),
        *,
        evaluate: bool = True,
        save_dir: Optional[str] = None,
        artifact_prefix: Optional[str] = None,
    ) -> Dict[int, Dict[str, Any]]:
        """
        Runs chronological holdout evaluation (if requested & enough data), then fits on
        full aligned history and generates future point predictions + uncertainty bounds.
        Optionally persists the fitted configuration reproducibly.
        """
        horizons = sorted(set(int(h) for h in forecast_horizons if int(h) >= 1))
        if not horizons:
            raise ValueError("forecast_horizons must contain at least one positive day horizon.")

        if evaluate and len(self.df) >= 14:
            self.evaluate_holdout()

        predictions, engine_name = self._fit_and_predict_frame(self.df, horizons)

        if save_dir and artifact_prefix:
            save_ml_artifact(
                artifact_dir=save_dir,
                prefix=artifact_prefix,
                model_payload=self.fitted_params,
                metadata={
                    "model_type": engine_name,
                    "horizons": horizons,
                    "preprocessing": {
                        "raw_points": self.prep_report.raw_points,
                        "aligned_points": self.prep_report.aligned_points,
                        "missing_dates_filled": self.prep_report.missing_dates_filled,
                        "missing_values_imputed": self.prep_report.missing_values_imputed,
                        "duplicate_dates_collapsed": self.prep_report.duplicate_dates_collapsed,
                        "negative_values_clamped": self.prep_report.negative_values_clamped,
                    },
                    "evaluation": self.last_evaluation,
                },
            )

        return predictions
