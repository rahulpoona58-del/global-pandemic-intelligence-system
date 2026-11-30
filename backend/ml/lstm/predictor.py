"""
Operational LSTM Prediction Service: loads saved trained model + preprocessing configuration,
handles missing dates/values cleanly, computes calibrated prediction intervals using held-out
residual errors (when available), and persists configurable Forecast horizons.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import date, timedelta
from typing import Any, Dict, Optional, Sequence
import uuid

import numpy as np
from sqlalchemy.orm import Session

from backend.database.models import Country, Forecast
from backend.ml.evaluation import resolve_ml_artifact_dir
from backend.ml.lstm.model import TENSORFLOW_AVAILABLE, TrainableSequenceForecaster
from backend.ml.lstm.trainer import LSTMTrainer, NumpyMinMaxScaler
from backend.ml.preprocessing import load_country_multivariate_dataframe

logger = logging.getLogger("LSTMPredictionService")


class LSTMPredictionService:
    """
    Operational prediction service supporting configurable lookback and horizons,
    reproducible model loading, and honest non-medical-validation metadata.
    """

    def __init__(
        self,
        db: Session,
        save_dir: Optional[str] = None,
        lookback_window: int = 14,
        horizons: Sequence[int] = (7, 14, 30),
    ):
        self.db = db
        self.save_dir = save_dir or resolve_ml_artifact_dir("backend/ml/lstm/saved_models")
        self.lookback_window = lookback_window
        self.horizons = sorted(set(int(h) for h in horizons))
        self.last_metadata: Dict[str, Any] = {}

    def get_or_train_model(self, country_code: str) -> tuple[Any, Optional[NumpyMinMaxScaler], Dict[str, Any]]:
        """
        Loads saved model + scaler + config JSON. Re-trains automatically if missing or
        if saved configuration does not match requested lookback_window / horizons.
        """
        code = country_code.lower()
        model_path = os.path.join(self.save_dir, f"lstm_{code}.h5" if TENSORFLOW_AVAILABLE else f"lstm_{code}.joblib")
        scaler_path = os.path.join(self.save_dir, f"scaler_{code}.json")
        config_path = os.path.join(self.save_dir, f"config_{code}.json")

        needs_train = not (os.path.exists(scaler_path) and os.path.exists(model_path) and os.path.exists(config_path))
        config_data: Dict[str, Any] = {}
        if not needs_train:
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    config_data = json.load(f)
                prep = config_data.get("preprocessing", {})
                if (
                    prep.get("lookback_window") != self.lookback_window
                    or list(prep.get("horizons", [])) != list(self.horizons)
                ):
                    needs_train = True
            except Exception:
                needs_train = True

        if needs_train:
            logger.info("Training LSTM forecaster for %s (lookback=%d, horizons=%s)...", country_code, self.lookback_window, self.horizons)
            trainer = LSTMTrainer(
                self.db,
                save_dir=self.save_dir,
                lookback_window=self.lookback_window,
                horizons=self.horizons,
            )
            if not trainer.train_model(country_code):
                return None, None, trainer.last_report or {}
            config_data = trainer.last_report or {}

        scaler = NumpyMinMaxScaler()
        try:
            with open(scaler_path, "r", encoding="utf-8") as f:
                scaler.from_json(f.read())
        except Exception as exc:
            logger.error("Error loading LSTM scaler for %s: %s", country_code, exc)
            return None, None, {}

        try:
            if TENSORFLOW_AVAILABLE:
                import tensorflow as tf

                model = tf.keras.models.load_model(model_path)
            else:
                model = TrainableSequenceForecaster.load(model_path)
            self.last_metadata = config_data
            return model, scaler, config_data
        except Exception as exc:
            logger.error("Error loading LSTM model for %s: %s", country_code, exc)
            return None, None, {}

    def prepare_input_window(self, country_code: str, forecast_date: date) -> Optional[np.ndarray]:
        """Builds clean continuous lookback window up to forecast_date with left-joined auxiliary telemetry."""
        _, df, meta = load_country_multivariate_dataframe(
            self.db,
            country_code,
            end_date=forecast_date,
        )
        if df is None or len(df) == 0:
            return None

        sub = df.tail(self.lookback_window)
        matrix = sub[LSTMTrainer.DEFAULT_FEATURES].to_numpy(dtype=float)
        if len(matrix) < self.lookback_window:
            padding_needed = self.lookback_window - len(matrix)
            pad_block = np.repeat(matrix[:1], padding_needed, axis=0)
            matrix = np.vstack([pad_block, matrix])
            logger.warning(
                "Incomplete history window (%d/%d) for %s; backward edge-padded.",
                len(sub),
                self.lookback_window,
                country_code,
            )
        return matrix

    def generate_and_save_forecasts(
        self,
        country_code: str,
        forecast_date: date,
    ) -> Optional[list[Forecast]]:
        """Runs trained LSTM inference across configured horizons and persists Forecast rows."""
        country = self.db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            logger.error("Country %s not registered.", country_code)
            return None

        model, scaler, config_data = self.get_or_train_model(country_code)
        if model is None or scaler is None:
            return None

        input_window = self.prepare_input_window(country.code, forecast_date)
        if input_window is None:
            logger.error("No history telemetry available for %s up to %s.", country.code, forecast_date)
            return None

        scaled_input = np.expand_dims(scaler.transform(input_window), axis=0)
        scaled_pred = np.asarray(model.predict(scaled_input), dtype=float)
        orig_pred = scaler.inverse_transform_targets(scaled_pred)[0]

        evaluation_map = config_data.get("evaluation", {})
        forecasts: list[Forecast] = []
        latest_cases = float(input_window[-1, 0])

        for i, horizon in enumerate(self.horizons):
            target_date = forecast_date + timedelta(days=horizon)
            cases = max(0, int(round(orig_pred[i * 2])))
            deaths = max(0, int(round(orig_pred[i * 2 + 1])))

            # Use empirical held-out RMSE for interval sizing when evaluated, else horizon-scaled margin
            eval_h = evaluation_map.get(f"{horizon}d", {}).get("cases", {})
            rmse_val = eval_h.get("rmse")
            if rmse_val is not None and rmse_val > 0:
                half_width = int(round(1.96 * rmse_val))
            else:
                half_width = int(round(cases * min(0.35, 0.05 + 0.005 * horizon)))

            lower_cases = max(0, cases - half_width)
            upper_cases = max(cases, cases + half_width)

            slope = cases / latest_cases if latest_cases > 0 else 1.0
            if slope > 1.15:
                direction_txt = f"projects escalation ({(slope - 1.0) * 100:+.1f}%)"
            elif slope < 0.85:
                direction_txt = f"projects decline ({(slope - 1.0) * 100:+.1f}%)"
            else:
                direction_txt = "projects stable near-baseline trajectory"

            mae_val = eval_h.get("mae")
            eval_note = f"Holdout MAE={mae_val:.1f}, RMSE={rmse_val:.1f}." if mae_val is not None and rmse_val is not None else "Holdout metrics pending larger series."
            engine_label = config_data.get(
                "backend_engine",
                "TensorFlow-Keras-LSTM" if TENSORFLOW_AVAILABLE else "Trainable-Ridge-Recurrent (TensorFlow fallback)",
            )
            if not TENSORFLOW_AVAILABLE and "fallback" not in engine_label.lower():
                engine_label = f"{engine_label} fallback; TensorFlow not installed"
            trend = (
                f"Sequence model ({engine_label}) {direction_txt} at {horizon}d horizon. "
                f"{eval_note} Statistical estimate only (not medically validated)."
            )

            existing_f = (
                self.db.query(Forecast)
                .filter(
                    Forecast.country_id == country.id,
                    Forecast.forecast_date == forecast_date,
                    Forecast.target_date == target_date,
                    Forecast.model_name == "LSTM-Neural",
                )
                .first()
            )

            if existing_f:
                existing_f.predicted_cases = cases
                existing_f.predicted_deaths = deaths
                existing_f.confidence_interval_lower = lower_cases
                existing_f.confidence_interval_upper = upper_cases
                existing_f.trend_explanation = trend
                forecasts.append(existing_f)
            else:
                new_f = Forecast(
                    id=uuid.uuid4(),
                    country_id=country.id,
                    forecast_date=forecast_date,
                    target_date=target_date,
                    predicted_cases=cases,
                    predicted_deaths=deaths,
                    confidence_interval_lower=lower_cases,
                    confidence_interval_upper=upper_cases,
                    model_name="LSTM-Neural",
                    trend_explanation=trend,
                )
                self.db.add(new_f)
                forecasts.append(new_f)

        self.db.commit()
        return forecasts
