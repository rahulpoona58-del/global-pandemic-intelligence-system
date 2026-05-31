import logging
import numpy as np
import pandas as pd
from datetime import date, timedelta

# Configure logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ProphetForecaster")

# Safe dual-mode Facebook Prophet import layer
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
    logger.info("Facebook Prophet library loaded successfully.")
except ImportError:
    PROPHET_AVAILABLE = False
    logger.warning("Facebook Prophet not found. Activating mathematical Additive Decomposition emulator.")

class ProphetForecaster:
    """
    Time-Series Forecaster using Facebook Prophet or a high-fidelity
    additive trend + weekly seasonality decomposition emulator.
    """
    def __init__(self, history_dates: list[date], history_values: list[float]):
        self.history_dates = history_dates
        self.history_values = history_values
        self.df = pd.DataFrame({
            "ds": pd.to_datetime(history_dates),
            "y": history_values
        })
        self.model = None

    def fit_and_predict(self, forecast_horizons: list[int] = [7, 14, 30]) -> dict[int, dict]:
        """
        Fits the time-series model and predicts case metrics for the designated horizons.
        Returns a dictionary mapping each horizon to predicted, lower, and upper bounds.
        """
        if len(self.df) < 14:
            logger.warning("Insufficient history length for time-series forecasting. Using basic extrapolation.")
            return self._basic_linear_extrapolate(forecast_horizons)

        if PROPHET_AVAILABLE:
            try:
                # Initialize Prophet with 95% confidence intervals and standard seasonal parameters
                self.model = Prophet(
                    interval_width=0.95,
                    growth="linear",
                    daily_seasonality=False,
                    weekly_seasonality=True,
                    yearly_seasonality=False
                )
                self.model.fit(self.df)

                # Create future dates dataframe
                max_horizon = max(forecast_horizons)
                future = self.model.make_future_dataframe(periods=max_horizon, freq="D")
                forecast = self.model.predict(future)

                results = {}
                base_date = self.df["ds"].max()

                for horizon in forecast_horizons:
                    target_dt = base_date + pd.Timedelta(days=horizon)
                    # Extract prediction details matching the target date
                    pred_row = forecast[forecast["ds"] == target_dt]
                    if not pred_row.empty:
                        yhat = pred_row["yhat"].values[0]
                        lower = pred_row["yhat_lower"].values[0]
                        upper = pred_row["yhat_upper"].values[0]
                        results[horizon] = {
                            "predicted": max(0.0, float(yhat)),
                            "lower_ci": max(0.0, float(lower)),
                            "upper_ci": max(0.0, float(upper)),
                            "trend_direction": "UPWARD" if yhat > self.df["y"].iloc[-1] else "DOWNWARD"
                        }
                return results
            except Exception as e:
                logger.error(f"Prophet execution encountered error: {e}. Defaulting to mathematical emulator.")

        # Fallback Additive Decomposition Engine
        return self._additive_decompose_predict(forecast_horizons)

    def _additive_decompose_predict(self, forecast_horizons: list[int]) -> dict[int, dict]:
        """
        Numpy-based additive time-series decomposition forecaster.
        Decomposes historical metrics into: y(t) = Trend(t) + Weekly_Seasonality(t) + Residuals.
        """
        logger.info("Executing additive decomposition time-series projections...")
        n = len(self.df)
        t = np.arange(n) # Time index
        y = self.df["y"].values

        # 1. Fit Quadratic Piecewise Trend: y_trend = a * t^2 + b * t + c
        # (This captures changing acceleration vectors, a key feature in outbreak waves!)
        coeffs = np.polyfit(t, y, 2)
        trend_fit = np.polyval(coeffs, t)

        # 2. Extract Weekly Seasonality
        # Calculate daily deviations from the overall trend
        detrended = y - trend_fit
        self.df["detrended"] = detrended
        self.df["weekday"] = self.df["ds"].dt.weekday # 0 = Monday, ..., 6 = Sunday

        # Calculate average detrended index per weekday (captures weekend testing gaps)
        weekly_seasonal = self.df.groupby("weekday")["detrended"].mean().to_dict()
        
        # Safe default fallback for missing days of week
        for d in range(7):
            if d not in weekly_seasonal:
                weekly_seasonal[d] = 0.0

        # 3. Calculate Residual standard error (for 95% confidence intervals)
        residuals = detrended - np.array([weekly_seasonal[w] for w in self.df["weekday"]])
        std_error = np.std(residuals)
        std_error = max(1.0, std_error) # Avoid division by zero

        results = {}
        last_val = y[-1]
        base_date = self.history_dates[-1]

        for horizon in forecast_horizons:
            future_t = n - 1 + horizon
            future_date = base_date + timedelta(days=horizon)
            future_weekday = future_date.weekday()

            # yhat = Trend + Seasonality
            pred_trend = np.polyval(coeffs, future_t)
            pred_seasonal = weekly_seasonal[future_weekday]
            yhat = pred_trend + pred_seasonal

            # Widen confidence intervals over time to reflect standard uncertainty curves
            horizon_uncertainty = np.sqrt(1 + (horizon / 14.0))
            lower = yhat - (1.96 * std_error * horizon_uncertainty)
            upper = yhat + (1.96 * std_error * horizon_uncertainty)

            # Trend direction analysis
            direction = "UPWARD" if yhat > last_val else "DOWNWARD"

            results[horizon] = {
                "predicted": max(0.0, round(float(yhat), 2)),
                "lower_ci": max(0.0, round(float(lower), 2)),
                "upper_ci": max(0.0, round(float(upper), 2)),
                "trend_direction": direction
            }

        return results

    def _basic_linear_extrapolate(self, forecast_horizons: list[int]) -> dict[int, dict]:
        """Simple linear progression fallback for short historical timelines."""
        y = self.df["y"].values
        last_val = y[-1] if len(y) > 0 else 100.0
        slope = (y[-1] - y[0]) / len(y) if len(y) > 1 else 0.0

        results = {}
        for horizon in forecast_horizons:
            yhat = last_val + (slope * horizon)
            lower = yhat * 0.8
            upper = yhat * 1.2
            results[horizon] = {
                "predicted": max(0.0, float(yhat)),
                "lower_ci": max(0.0, float(lower)),
                "upper_ci": max(0.0, float(upper)),
                "trend_direction": "UPWARD" if slope >= 0 else "DOWNWARD"
            }
        return results
