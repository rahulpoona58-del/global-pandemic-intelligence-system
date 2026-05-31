import os
import logging
import json
import numpy as np
from datetime import date, timedelta
from sqlalchemy.orm import Session
from backend.database.session import SessionLocal
from backend.database.models import Country, PandemicMetric, VaccinationMetric, HealthcareCapacity
from backend.ml.lstm.model import build_lstm_model, TENSORFLOW_AVAILABLE

logger = logging.getLogger("LSTMTrainer")

class NumpyMinMaxScaler:
    """
    Self-contained feature scaling matrix utility.
    Removes external scikit-learn dependency blocks to maximize safety in server production runtimes.
    """
    def __init__(self):
        self.min_vals = None
        self.max_vals = None

    def fit(self, data: np.ndarray):
        # Expects shape (N, num_features)
        self.min_vals = np.min(data, axis=0)
        self.max_vals = np.max(data, axis=0)
        # Avoid division by zero on flat columns
        self.max_vals = np.where(self.max_vals == self.min_vals, self.max_vals + 1e-8, self.max_vals)

    def transform(self, data: np.ndarray) -> np.ndarray:
        return (data - self.min_vals) / (self.max_vals - self.min_vals)

    def inverse_transform(self, scaled_data: np.ndarray) -> np.ndarray:
        return (scaled_data * (self.max_vals - self.min_vals)) + self.min_vals

    def to_json(self) -> str:
        return json.dumps({
            "min_vals": self.min_vals.tolist(),
            "max_vals": self.max_vals.tolist()
        })

    def from_json(self, json_str: str):
        payload = json.loads(json_str)
        self.min_vals = np.array(payload["min_vals"])
        self.max_vals = np.array(payload["max_vals"])


class LSTMTrainer:
    """
    Training pipeline scheduler that constructs time-series datasets and fits the LSTM model.
    """
    def __init__(self, db: Session, save_dir: str = "backend/ml/lstm/saved_models"):
        self.db = db
        self.save_dir = save_dir
        os.makedirs(self.save_dir, exist_ok=True)

    def prepare_multivariate_dataset(self, country_code: str) -> tuple[np.ndarray, np.ndarray, NumpyMinMaxScaler] | None:
        """
        Extracts joint cases, deaths, vaccines, and ICU occupancies.
        Prepares lookback windows of 14 days and targets for 7, 14, 30 days futures.
        """
        country = self.db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            logger.error(f"Country {country_code} not found.")
            return None

        # Fetch joined timeline records chronologically
        metrics = self.db.query(
            PandemicMetric.date,
            PandemicMetric.active_cases,
            PandemicMetric.daily_new_deaths,
            VaccinationMetric.population_vaccinated_pct,
            HealthcareCapacity.occupied_icu_beds
        ).join(
            VaccinationMetric,
            (PandemicMetric.country_id == VaccinationMetric.country_id) & (PandemicMetric.date == VaccinationMetric.date)
        ).join(
            HealthcareCapacity,
            (PandemicMetric.country_id == HealthcareCapacity.country_id) & (PandemicMetric.date == HealthcareCapacity.date)
        ).filter(
            PandemicMetric.country_id == country.id
        ).order_by(
            PandemicMetric.date.asc()
        ).all()

        if len(metrics) < 45:  # Require at least 45 historical data points to slide windows
            logger.warning(f"Insufficient history records ({len(metrics)}) for {country_code} training.")
            return None

        # Create numerical dataset matrix: [cases, deaths, vaccines, icu]
        data_matrix = np.array([
            [float(m[1]), float(m[2]), float(m[3]), float(m[4])] for m in metrics
        ])

        # Initialize and fit feature scaler
        scaler = NumpyMinMaxScaler()
        scaler.fit(data_matrix)
        scaled_data = scaler.transform(data_matrix)

        lookback = 14
        X_sequences = []
        y_targets = []

        # Prepare multivariate targets: 7, 14, 30 days ahead
        # y mapping features index: cases=0, deaths=1
        for i in range(len(scaled_data) - lookback - 30):
            # Input window
            X_sequences.append(scaled_data[i : i + lookback])
            
            # Future targets (scale values directly using MinMaxScaler metrics)
            target_7_cases = scaled_data[i + lookback + 7 - 1, 0]
            target_7_deaths = scaled_data[i + lookback + 7 - 1, 1]
            
            target_14_cases = scaled_data[i + lookback + 14 - 1, 0]
            target_14_deaths = scaled_data[i + lookback + 14 - 1, 1]
            
            target_30_cases = scaled_data[i + lookback + 30 - 1, 0]
            target_30_deaths = scaled_data[i + lookback + 30 - 1, 1]

            y_targets.append([
                target_7_cases, target_7_deaths,
                target_14_cases, target_14_deaths,
                target_30_cases, target_30_deaths
            ])

        return np.array(X_sequences), np.array(y_targets), scaler

    def train_model(self, country_code: str) -> bool:
        """Trains the LSTM forecaster for a specific country and saves it."""
        logger.info(f"[-] Initializing LSTM training pipeline for {country_code}...")
        dataset = self.prepare_multivariate_dataset(country_code)
        
        if not dataset:
            logger.error("Dataset preparation failed.")
            return False

        X, y, scaler = dataset
        logger.info(f"    - Dataset shape: X={X.shape}, y={y.shape}")

        # Build LSTM Forecaster
        model = build_lstm_model(lookback_window=14, num_features=4)

        if TENSORFLOW_AVAILABLE:
            # Train real Keras model (using low epochs for quick container startups)
            logger.info("    - Training stacked LSTM Keras model...")
            model.fit(X, y, epochs=5, batch_size=4, verbose=0)
            
            model_path = os.path.join(self.save_dir, f"lstm_{country_code.lower()}.h5")
            model.save(model_path)
            logger.info(f"    - Saved Keras model binary: {model_path}")
        else:
            # Save mathematical emulator weights
            logger.info("    - Saving NumPy mathematical emulator configuration...")
            model_path = os.path.join(self.save_dir, f"lstm_{country_code.lower()}")
            model.save(model_path)

        # Save Scaler configuration JSON
        scaler_path = os.path.join(self.save_dir, f"scaler_{country_code.lower()}.json")
        with open(scaler_path, "w") as f:
            f.write(scaler.to_json())
        logger.info(f"    - Saved scaling coefficients JSON: {scaler_path}")

        return True

    def train_all_countries(self) -> int:
        """Trains the forecasters for all countries."""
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
