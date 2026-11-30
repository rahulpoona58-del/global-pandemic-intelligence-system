"""
Prophet Time-Series Forecasting Service coordinating missing-date handling, holdout evaluation,
reproducible model/config persistence, and Forecast table storage.
"""
from __future__ import annotations

import logging
import os
from datetime import date, timedelta
from typing import Any, Dict, Optional, Sequence
import uuid

from sqlalchemy.orm import Session

from backend.database.models import Country, Forecast, PandemicMetric
from backend.database.session import SessionLocal
from backend.ml.evaluation import resolve_ml_artifact_dir
from backend.ml.prophet.forecaster import ProphetForecaster

logger = logging.getLogger("ProphetForecastingService")


class ProphetForecastingService:
    """
    Time-Series Inferences and Analysis Service coordinating Prophet runs,
    holdout evaluation metrics, reproducible artifact persistence, and DB commitments.
    """

    def __init__(self, db: Session, save_dir: Optional[str] = None):
        self.db = db
        self.save_dir = save_dir or resolve_ml_artifact_dir("backend/ml/prophet/saved_models")
        os.makedirs(self.save_dir, exist_ok=True)
        self.last_evaluation_summary: Dict[str, Any] = {}

    def generate_forecasts(
        self,
        country_code: str,
        forecast_date: date,
        horizons: Sequence[int] = (7, 14, 30),
    ) -> Optional[list[Forecast]]:
        """
        Extracts historical timelines, validates and fills missing dates cleanly,
        evaluates on a chronological holdout slice, generates future projections + CI,
        saves reproducible artifacts, and upserts Forecast records.
        """
        country = self.db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            logger.error("Country %s not registered in command system.", country_code)
            return None

        start_date = forecast_date - timedelta(days=89)
        metrics = (
            self.db.query(
                PandemicMetric.date,
                PandemicMetric.active_cases,
                PandemicMetric.daily_new_deaths,
            )
            .filter(
                PandemicMetric.country_id == country.id,
                PandemicMetric.date >= start_date,
                PandemicMetric.date <= forecast_date,
            )
            .order_by(PandemicMetric.date.asc())
            .all()
        )

        if len(metrics) < 14:
            logger.warning(
                "Insufficient history records (%d) to run Prophet for %s.",
                len(metrics),
                country_code,
            )
            return None

        dates = [m[0] for m in metrics]
        cases_history = [float(m[1]) for m in metrics]
        deaths_history = [float(m[2]) for m in metrics]

        cases_forecaster = ProphetForecaster(dates, cases_history)
        cases_results = cases_forecaster.fit_and_predict(
            horizons,
            evaluate=True,
            save_dir=self.save_dir,
            artifact_prefix=f"prophet_cases_{country.code.lower()}",
        )

        deaths_forecaster = ProphetForecaster(dates, deaths_history)
        deaths_results = deaths_forecaster.fit_and_predict(
            horizons,
            evaluate=True,
            save_dir=self.save_dir,
            artifact_prefix=f"prophet_deaths_{country.code.lower()}",
        )

        self.last_evaluation_summary = {
            "country_code": country.code,
            "cases_evaluation": cases_forecaster.last_evaluation,
            "deaths_evaluation": deaths_forecaster.last_evaluation,
        }

        eval_info = cases_forecaster.last_evaluation or {}
        eval_text = (
            f"Holdout MAE={eval_info['mae']}, RMSE={eval_info['rmse']}."
            if eval_info.get("evaluated") and eval_info.get("mae") is not None
            else ""
        )

        forecasts: list[Forecast] = []
        last_observed_cases = cases_forecaster.history_values[-1]
        for horizon in sorted(set(int(h) for h in horizons)):
            target_date = forecast_date + timedelta(days=horizon)
            c_res = cases_results[horizon]
            d_res = deaths_results[horizon]

            trend_dir = c_res["trend_direction"]
            active_pct = (
                ((c_res["predicted"] - last_observed_cases) / last_observed_cases) * 100.0
                if last_observed_cases > 0
                else 0.0
            )
            engine_label = eval_info.get("engine") or "Additive"
            if "ridge" in engine_label.lower() and "fallback" not in engine_label.lower():
                engine_label = f"{engine_label} fallback; Prophet not installed"
            explanation = (
                f"Seasonal Time-Series ({engine_label}) projects {trend_dir.lower()} trajectory "
                f"({active_pct:+.1f}% at {horizon}d, 95% PI). {eval_text} "
                f"Statistical estimate only (not medically validated)."
            ).strip()

            existing_f = (
                self.db.query(Forecast)
                .filter(
                    Forecast.country_id == country.id,
                    Forecast.forecast_date == forecast_date,
                    Forecast.target_date == target_date,
                    Forecast.model_name == "Prophet-Ensemble",
                )
                .first()
            )

            if existing_f:
                existing_f.predicted_cases = int(round(c_res["predicted"]))
                existing_f.predicted_deaths = int(round(d_res["predicted"]))
                existing_f.confidence_interval_lower = int(round(c_res["lower_ci"]))
                existing_f.confidence_interval_upper = int(round(c_res["upper_ci"]))
                existing_f.trend_explanation = explanation
                forecasts.append(existing_f)
            else:
                new_f = Forecast(
                    id=uuid.uuid4(),
                    country_id=country.id,
                    forecast_date=forecast_date,
                    target_date=target_date,
                    predicted_cases=int(round(c_res["predicted"])),
                    predicted_deaths=int(round(d_res["predicted"])),
                    confidence_interval_lower=int(round(c_res["lower_ci"])),
                    confidence_interval_upper=int(round(c_res["upper_ci"])),
                    model_name="Prophet-Ensemble",
                    trend_explanation=explanation,
                )
                self.db.add(new_f)
                forecasts.append(new_f)

        self.db.commit()
        logger.info("Persisted %d Prophet forecasts for %s on %s.", len(forecasts), country.code, forecast_date)
        return forecasts

    @classmethod
    def forecast_all_countries(cls, db: Session, forecast_date: date) -> int:
        countries = db.query(Country).all()
        success_count = 0
        service = cls(db)
        for country in countries:
            res = service.generate_forecasts(country.code, forecast_date)
            if res:
                success_count += 1
        return success_count


if __name__ == "__main__":
    db_session = SessionLocal()
    try:
        service = ProphetForecastingService(db_session)
        service.generate_forecasts("USA", date(2026, 5, 30))
    finally:
        db_session.close()
