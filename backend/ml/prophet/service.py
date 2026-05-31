import logging
import uuid
from datetime import date, timedelta
from sqlalchemy.orm import Session
from backend.database.session import SessionLocal
from backend.database.models import Country, PandemicMetric, Forecast
from backend.ml.prophet.forecaster import ProphetForecaster

# Configure logs
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ProphetForecastingService")

class ProphetForecastingService:
    """
    Time-Series Inferences and Analysis Service coordinating Facebook Prophet runs,
    trend explanations, and PostgreSQL database commitments.
    """
    def __init__(self, db: Session):
        self.db = db

    def generate_forecasts(self, country_code: str, forecast_date: date) -> list[Forecast] | None:
        """
        Extracts historical timelines, trains Prophet, projects horizons,
        interprets trend components, and upserts Forecast records.
        """
        # 1. Resolve Country
        country = self.db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            logger.error(f"Country {country_code} not registered in command system.")
            return None

        # Fetch 60 days of chronological history to capture weekly and monthly cycles
        start_date = forecast_date - timedelta(days=59)

        metrics = self.db.query(
            PandemicMetric.date,
            PandemicMetric.active_cases,
            PandemicMetric.daily_new_deaths
        ).filter(
            PandemicMetric.country_id == country.id,
            PandemicMetric.date >= start_date,
            PandemicMetric.date <= forecast_date
        ).order_by(
            PandemicMetric.date.asc()
        ).all()

        if len(metrics) < 14:
            logger.warning(f"Insufficient history records ({len(metrics)}) to run Prophet for {country_code}.")
            return None

        # Extract dates and metrics
        dates = [m[0] for m in metrics]
        cases_history = [float(m[1]) for m in metrics]
        deaths_history = [float(m[2]) for m in metrics]

        # 2. Run cases forecasting
        logger.info(f"[-] Running Prophet case forecasting for {country_code}...")
        cases_forecaster = ProphetForecaster(dates, cases_history)
        cases_results = cases_forecaster.fit_and_predict([7, 14, 30])

        # 3. Run deaths forecasting
        logger.info(f"[-] Running Prophet death forecasting for {country_code}...")
        deaths_forecaster = ProphetForecaster(dates, deaths_history)
        deaths_results = deaths_forecaster.fit_and_predict([7, 14, 30])

        forecasts = []
        horizons = [7, 14, 30]

        for horizon in horizons:
            target_date = forecast_date + timedelta(days=horizon)
            
            c_res = cases_results[horizon]
            d_res = deaths_results[horizon]

            # Parse trend patterns to synthesize explanation summaries
            trend_dir = c_res["trend_direction"]
            active_pct = ((c_res["predicted"] - cases_history[-1]) / cases_history[-1]) * 100.0 if cases_history[-1] > 0 else 0.0
            
            explanation = (
                f"Prophet Time-Series model projects {trend_dir.lower()} caseload trends "
                f"({active_pct:+.1f}% change expected at {horizon} days out). "
                f"Weekly seasonals detect standard testing reporting variations. "
                f"Prediction threshold intervals mapped at 95% confidence bounds."
            )

            # Upsert Forecast record
            existing_f = self.db.query(Forecast).filter(
                Forecast.country_id == country.id,
                Forecast.forecast_date == forecast_date,
                Forecast.target_date == target_date,
                Forecast.model_name == "Prophet-Ensemble"
            ).first()

            if existing_f:
                existing_f.predicted_cases = int(c_res["predicted"])
                existing_f.predicted_deaths = int(d_res["predicted"])
                existing_f.confidence_interval_lower = int(c_res["lower_ci"])
                existing_f.confidence_interval_upper = int(c_res["upper_ci"])
                existing_f.trend_explanation = explanation
                forecasts.append(existing_f)
            else:
                new_f = Forecast(
                    id=uuid.uuid4(),
                    country_id=country.id,
                    forecast_date=forecast_date,
                    target_date=target_date,
                    predicted_cases=int(c_res["predicted"]),
                    predicted_deaths=int(d_res["predicted"]),
                    confidence_interval_lower=int(c_res["lower_ci"]),
                    confidence_interval_upper=int(c_res["upper_ci"]),
                    model_name="Prophet-Ensemble",
                    trend_explanation=explanation
                )
                self.db.add(new_f)
                forecasts.append(new_f)

        self.db.commit()
        logger.info(f"[-] Successfully generated and wrote Prophet forecasts for {country_code} on {forecast_date}.")
        return forecasts

    @classmethod
    def forecast_all_countries(cls, db: Session, forecast_date: date) -> int:
        """Runs Prophet forecaster for all registered countries."""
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
