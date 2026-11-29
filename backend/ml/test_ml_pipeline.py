import os
import tempfile
import unittest
import uuid
from datetime import date, timedelta

import numpy as np
from fastapi.testclient import TestClient

from backend.database.models import Alert, Country, Forecast, PandemicMetric
from backend.database.session import SessionLocal
from backend.main import app
from backend.ml.anomaly_detection.detector import AnomalyDetector
from backend.ml.anomaly_detection.service import AnomalyDetectionService
from backend.ml.comparison import ModelComparator
from backend.ml.evaluation import compute_interval_coverage, compute_regression_metrics
from backend.ml.lstm.model import TrainableSequenceForecaster
from backend.ml.lstm.predictor import LSTMPredictionService
from backend.ml.lstm.trainer import LSTMTrainer
from backend.ml.preprocessing import TimeSeriesValidationError, validate_and_align_univariate_series
from backend.ml.prophet.forecaster import ProphetForecaster
from backend.risk_engine.calculator import RiskCalculator


class TestMLPipelineAndRisk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["DISABLE_BACKGROUND_SCHEDULER"] = "true"
        cls.client = TestClient(app)

    def setUp(self):
        self.db = SessionLocal()
        self._temp_dir_obj = tempfile.TemporaryDirectory()
        self.temp_dir = self._temp_dir_obj.name
        self.created_country_codes: list[str] = []

    def tearDown(self):
        try:
            for code in self.created_country_codes:
                c = self.db.query(Country).filter(Country.code == code).first()
                if c:
                    self.db.query(Forecast).filter(Forecast.country_id == c.id).delete(synchronize_session=False)
                    self.db.query(Alert).filter(Alert.country_id == c.id).delete(synchronize_session=False)
                    self.db.query(PandemicMetric).filter(PandemicMetric.country_id == c.id).delete(synchronize_session=False)
                    self.db.delete(c)
            self.db.commit()
        finally:
            self.db.close()
            self._temp_dir_obj.cleanup()

    def _create_synthetic_country_series(
        self,
        code: str,
        days: int = 60,
        spike_on_last_day: bool = False,
        spike_on_tail_block: bool = False,
    ) -> tuple[Country, date]:
        country = Country(
            id=uuid.uuid4(),
            code=code,
            name=f"ML Test Sector {code}",
            latitude=10.0,
            longitude=20.0,
            population=10_000_000,
            region="TestRegion",
        )
        self.db.add(country)
        self.db.flush()
        self.created_country_codes.append(code)

        start_d = date(2026, 8, 1)
        for i in range(days):
            curr_d = start_d + timedelta(days=i)
            weekly_mod = 1.0 + 0.08 * np.sin(2.0 * np.pi * i / 7.0)
            active = int((1000 + i * 25) * weekly_mod)
            new_c = int((100 + i * 2) * weekly_mod)
            new_d = max(1, int(new_c * 0.02))

            if spike_on_tail_block and i >= days - 10:
                active = 999_999 if i == days - 1 else 250_000
                new_c = 15_000
            elif spike_on_last_day and i == days - 1:
                # Single-day reporting jump; earlier 3 days stay near baseline (~200)
                new_c = 5000

            self.db.add(
                PandemicMetric(
                    id=uuid.uuid4(),
                    country_id=country.id,
                    date=curr_d,
                    active_cases=active,
                    cumulative_cases=10000 + i * 120,
                    cumulative_deaths=200 + i * 2,
                    daily_new_cases=new_c,
                    daily_new_deaths=new_d,
                    recovered_cases=5000 + i * 90,
                    transmission_rate=1.05,
                    threat_level="ELEVATED",
                )
            )
        self.db.commit()
        return country, start_d + timedelta(days=days - 1)

    def test_evaluation_metrics_and_mape_zero_guards(self):
        # Exact MAE / RMSE / MAPE check
        metrics = compute_regression_metrics([100.0, 200.0], [110.0, 180.0])
        self.assertEqual(metrics["n_samples"], 2)
        self.assertEqual(metrics["mae"], 15.0)
        self.assertAlmostEqual(metrics["rmse"], 15.8114, places=3)
        self.assertEqual(metrics["mape"], 10.0)
        self.assertTrue(metrics["mape_applicable"])

        # All zero ground truths -> MAPE mathematically undefined (must return None, not divide by zero)
        zero_metrics = compute_regression_metrics([0.0, 0.0], [2.0, 4.0])
        self.assertEqual(zero_metrics["mae"], 3.0)
        self.assertIsNone(zero_metrics["mape"])
        self.assertFalse(zero_metrics["mape_applicable"])

        # PI coverage check
        cov = compute_interval_coverage([10.0, 25.0, 30.0, 50.0], [5.0, 20.0, 25.0, 40.0], [15.0, 30.0, 29.0, 60.0])
        self.assertEqual(cov, 75.0)

    def test_preprocessing_missing_dates_and_validation(self):
        base = date(2026, 9, 1)
        # Missing Sept 3 and Sept 4, unsorted input, duplicate Sept 2, negative value
        dates = [base + timedelta(days=4), base, base + timedelta(days=1), base + timedelta(days=1)]
        vals = [500.0, 100.0, 200.0, 220.0]

        rep = validate_and_align_univariate_series(dates, vals)
        self.assertEqual(rep.aligned_points, 5)
        self.assertEqual(rep.missing_dates_filled, 2)
        self.assertEqual(rep.duplicate_dates_collapsed, 1)
        self.assertTrue(np.all(np.isfinite(rep.df["y"].to_numpy())))

        with self.assertRaises(TimeSeriesValidationError):
            validate_and_align_univariate_series([base], [100.0], min_observed_points=2)

    def test_lstm_leakage_prevention_training_eval_and_reproducibility(self):
        code = f"T{uuid.uuid4().hex[:2].upper()}"
        country, last_date = self._create_synthetic_country_series(code, days=65, spike_on_tail_block=True)

        # 1. Verify chronological split prevents future test spike (999999) from leaking into training scaler
        trainer = LSTMTrainer(
            self.db,
            save_dir=self.temp_dir,
            lookback_window=10,
            horizons=(3, 7, 10),
            train_ratio=0.75,
        )
        splits = trainer.prepare_chronological_splits(code)
        self.assertIsNotNone(splits)
        self.assertGreater(len(splits["X_train"]), 5)
        self.assertGreater(len(splits["X_test"]), 1)
        self.assertLess(splits["scaler"].max_vals[0], 500_000.0)  # Must NOT include test spike 999,999!

        # 2. Train, evaluate, and save artifacts
        ok = trainer.train_model(code)
        self.assertTrue(ok)
        report = trainer.last_report
        self.assertTrue(report["preprocessing"]["leakage_prevented"])
        self.assertIn("3d", report["evaluation"])
        self.assertIsNotNone(report["evaluation"]["3d"]["cases"]["mae"])
        self.assertFalse(report["medically_validated"])
        self.assertTrue(os.path.exists(report["artifacts"]["model_path"]))
        self.assertTrue(os.path.exists(report["artifacts"]["scaler_path"]))

        # 3. Verify inference reproducibility across save/load and configurable horizons
        predictor = LSTMPredictionService(
            self.db,
            save_dir=self.temp_dir,
            lookback_window=10,
            horizons=(3, 7, 10),
        )
        forecasts = predictor.generate_and_save_forecasts(code, last_date)
        self.assertIsNotNone(forecasts)
        self.assertEqual([((f.target_date - f.forecast_date).days) for f in forecasts], [3, 7, 10])

        reloaded = TrainableSequenceForecaster.load(report["artifacts"]["model_path"])
        sample_x = np.ones((1, 10, 4), dtype=float)
        self.assertTrue(np.allclose(reloaded.predict(sample_x), reloaded.predict(sample_x)))

    def test_prophet_missing_dates_intervals_evaluation_and_persistence(self):
        start = date(2026, 7, 1)
        dates = []
        values = []
        for i in range(45):
            if i in (10, 11, 25):  # Introduce missing dates
                continue
            dates.append(start + timedelta(days=i))
            values.append(float(500 + 8 * i + 25 * np.sin(2.0 * np.pi * i / 7.0)))

        fc = ProphetForecaster(dates, values)
        self.assertEqual(fc.prep_report.missing_dates_filled, 3)

        preds = fc.fit_and_predict(
            [7, 14, 30],
            evaluate=True,
            save_dir=self.temp_dir,
            artifact_prefix="test_prophet",
        )
        for h in (7, 14, 30):
            self.assertIn(h, preds)
            self.assertLessEqual(preds[h]["lower_ci"], preds[h]["predicted"])
            self.assertLessEqual(preds[h]["predicted"], preds[h]["upper_ci"])

        self.assertIsNotNone(fc.last_evaluation)
        self.assertTrue(fc.last_evaluation["evaluated"])
        self.assertIsNotNone(fc.last_evaluation["mae"])
        self.assertIsNotNone(fc.last_evaluation["rmse"])
        self.assertTrue(os.path.exists(os.path.join(self.temp_dir, "test_prophet.joblib")))
        self.assertTrue(os.path.exists(os.path.join(self.temp_dir, "test_prophet.meta.json")))

    def test_isolation_forest_explanations_and_non_outbreak_classification(self):
        # 1. Detector unit test: feature drivers identify exact spiking column + persistence works
        rng = np.random.default_rng(42)
        normal = rng.normal(loc=[0.02, 0.01, 0.35, 0.002], scale=[0.03, 0.002, 0.04, 0.001], size=(28, 4))
        outlier = np.array([[2.50, 0.01, 0.36, 0.002], [0.02, 0.01, 0.96, 0.002]])
        matrix = np.vstack([normal, outlier])

        detector = AnomalyDetector(contamination=0.08)
        flags, scores, explanations = detector.fit_detect_and_explain(matrix)
        self.assertTrue(flags[-2])
        self.assertTrue(flags[-1])
        self.assertEqual(explanations[-2]["feature_drivers" if "feature_drivers" in explanations[-2] else "drivers"][0]["feature"], "daily_cases_pct_change")
        self.assertEqual(explanations[-1]["drivers"][0]["feature"], "icu_occupancy_rate")

        detector.save(self.temp_dir, "iforest_test")
        loaded = AnomalyDetector.load(self.temp_dir, "iforest_test")
        self.assertEqual(loaded.feature_names, AnomalyDetector.DEFAULT_FEATURES)

        # 2. Single-day reporting dump must NOT be classified as an outbreak signal
        code = f"A{uuid.uuid4().hex[:2].upper()}"
        _, last_date = self._create_synthetic_country_series(code, days=30, spike_on_last_day=True)
        svc = AnomalyDetectionService(self.db, save_dir=self.temp_dir)
        report = svc.inspect_country_anomalies(code, target_date=last_date, lookback_days=30, contamination=0.1)
        self.assertTrue(report["success"])
        self.assertGreaterEqual(report["flagged_anomalies_count"], 1)
        last_ev = next((a for a in report["anomalies"] if a["date"] == last_date.isoformat()), None)
        self.assertIsNotNone(last_ev)
        self.assertFalse(last_ev["is_outbreak_signal"])
        self.assertEqual(last_ev["anomaly_category"], "SINGLE_DAY_REPORTING_SPIKE")

        # 3. Multi-day sustained tail surge MUST be flagged as OUTBREAK_SURGE (is_outbreak_signal=True)
        code_surge = f"S{uuid.uuid4().hex[:2].upper()}"
        _, surge_date = self._create_synthetic_country_series(code_surge, days=30, spike_on_tail_block=True)
        surge_report = svc.inspect_country_anomalies(code_surge, target_date=surge_date, lookback_days=30, contamination=0.1)
        self.assertTrue(surge_report["success"])
        self.assertGreaterEqual(surge_report["outbreak_signals_count"], 1)

    def test_risk_transparency_model_comparison_and_ml_endpoints(self):
        # 1. Explainable risk engine output with missing healthcare/vax distinction
        explained = RiskCalculator.explain_country_risk_score(
            active_cases=5000,
            population=10_000_000,
            daily_deaths=15,
            yesterday_deaths=10,
            vaccination_pct=0.0,
            occupied_icu=0,
            total_icu=1000,
            hospital_stress_idx=0.0,
            has_healthcare_observation=False,
            has_vaccination_observation=False,
        )
        origins = {f["factor"]: f["data_origin"] for f in explained["factors"]}
        self.assertEqual(origins["active_caseload_density"], "OBSERVED")
        self.assertEqual(origins["icu_bed_pressure"], "DEFAULT_MISSING")
        self.assertEqual(origins["immunization_mitigation"], "DEFAULT_MISSING")

        # 2. Live API checks against seeded USA telemetry
        r_explain = self.client.get("/api/risk/explain/USA")
        self.assertEqual(r_explain.status_code, 200)
        exp_body = r_explain.json()
        self.assertIn("observed_risk_assessment", exp_body)
        self.assertIn("predicted_forecast_outlook", exp_body)
        self.assertEqual(exp_body["predicted_forecast_outlook"]["data_classification"], "PREDICTED")
        self.assertFalse(exp_body["medically_validated"])

        r_anom = self.client.get("/api/ml/anomalies/USA")
        self.assertEqual(r_anom.status_code, 200)
        anom_json = r_anom.json()
        self.assertIn("anomalies", anom_json)
        self.assertIn("detector_backend", anom_json)

        # Verify ML dependency status endpoint honestly exposes optional TF/Prophet fallback state
        r_status = self.client.get("/api/ml/status")
        self.assertEqual(r_status.status_code, 200)
        st = r_status.json()
        self.assertIn("optional_dependencies", st)
        self.assertIn("active_implementations", st)
        self.assertTrue(st["optional_dependencies"]["scikit_learn_installed"])
        self.assertEqual(st["using_sequence_fallback"], not st["optional_dependencies"]["tensorflow_installed"])
        self.assertEqual(st["using_seasonal_fallback"], not st["optional_dependencies"]["prophet_installed"])

        # Chronological Model Comparison (LSTM vs Prophet vs Naive Persistence) on synthetic 55d series
        code = f"C{uuid.uuid4().hex[:2].upper()}"
        self._create_synthetic_country_series(code, days=55)
        comp = ModelComparator.compare_country_models(
            self.db,
            code,
            lookback_window=10,
            horizons=(3, 7),
            save_dir=self.temp_dir,
        )
        self.assertTrue(comp["evaluated"])
        self.assertIn("runtime_backends", comp)
        self.assertIn("lstm", comp["models"])
        self.assertIn("prophet", comp["models"])
        self.assertIn("naive_persistence_baseline", comp["models"])
        self.assertIsNotNone(comp["comparison_summary"]["best_model_by_mae"])

        r_eval = self.client.get("/api/ml/evaluate/USA?lookback_window=7&horizons=3,7")
        self.assertEqual(r_eval.status_code, 200)
        eval_json = r_eval.json()
        self.assertFalse(eval_json["medically_validated"])
        self.assertIn("runtime_backends", eval_json)


if __name__ == "__main__":
    unittest.main()
