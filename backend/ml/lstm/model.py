import logging
import os
from typing import Any, Sequence

import joblib
import numpy as np
from sklearn.linear_model import Ridge

logger = logging.getLogger("LSTMModel")

# Safe dual-mode TensorFlow import layer
try:
    import tensorflow as tf
    from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
    from tensorflow.keras.models import Model
    from tensorflow.keras.optimizers import Adam

    TENSORFLOW_AVAILABLE = True
    logger.info("TensorFlow 2.x and Keras libraries loaded successfully.")
except ImportError:
    TENSORFLOW_AVAILABLE = False
    logger.warning("TensorFlow not detected. Activating trainable Ridge-Recurrent Sequence Forecaster.")


class TrainableSequenceForecaster:
    """
    Reproducible trainable sequence-to-multi-horizon forecaster used when TensorFlow is unavailable.
    Encodes fixed-length multivariate lookback sequences into recurrent gated state features
    (level, short/medium EMA, finite-difference velocity, volatility, and auxiliary interactions)
    and trains an L2-regularized Ridge regressor on training windows only.
    """

    def __init__(
        self,
        lookback_window: int = 14,
        num_features: int = 4,
        horizons: Sequence[int] = (7, 14, 30),
        alpha: float = 1.0,
    ):
        self.lookback_window = lookback_window
        self.num_features = num_features
        self.horizons = list(horizons)
        self.output_dim = len(self.horizons) * 2  # cases & deaths per horizon
        self.alpha = alpha
        self.regressor = Ridge(alpha=self.alpha, random_state=42)
        self.is_trained = False

    def _encode_sequences(self, x_input: np.ndarray) -> np.ndarray:
        """
        Deterministically summarizes (batch, lookback, features) sequence tensors into
        recurrent exponential state vectors without touching future data.
        """
        if x_input.ndim != 3:
            raise ValueError(f"Expected 3D sequence tensor (batch, lookback, features), got {x_input.shape}")

        batch_size = x_input.shape[0]
        encoded_rows = []
        weights_fast = np.exp(np.linspace(-2.0, 0.0, x_input.shape[1]))
        weights_fast /= np.sum(weights_fast)
        weights_slow = np.exp(np.linspace(-0.7, 0.0, x_input.shape[1]))
        weights_slow /= np.sum(weights_slow)

        for b in range(batch_size):
            seq = x_input[b]  # (L, F)
            last_step = seq[-1]
            first_step = seq[0]
            mean_step = np.mean(seq, axis=0)
            std_step = np.std(seq, axis=0)
            ema_fast = weights_fast @ seq
            ema_slow = weights_slow @ seq
            velocity = (last_step - first_step) / max(1, seq.shape[0] - 1)
            short_velocity = (seq[-1] - seq[max(0, seq.shape[0] - 4)]) / max(1, min(3, seq.shape[0] - 1))
            encoded_rows.append(
                np.concatenate(
                    [
                        last_step,
                        ema_fast,
                        ema_slow,
                        mean_step,
                        std_step,
                        velocity,
                        short_velocity,
                    ]
                )
            )
        return np.asarray(encoded_rows, dtype=float)

    def fit(self, x_train: np.ndarray, y_train: np.ndarray) -> "TrainableSequenceForecaster":
        if len(x_train) == 0:
            raise ValueError("Cannot train sequence forecaster on empty training batch.")
        features = self._encode_sequences(x_train)
        self.regressor.fit(features, y_train)
        self.is_trained = True
        return self

    def predict(self, x_input: np.ndarray) -> np.ndarray:
        if not self.is_trained:
            raise RuntimeError("TrainableSequenceForecaster must be fit before calling predict().")
        features = self._encode_sequences(x_input)
        preds = np.asarray(self.regressor.predict(features), dtype=float)
        if preds.ndim == 1:
            preds = preds.reshape(1, -1)
        return np.clip(preds, 0.0, None)

    def save(self, filepath: str) -> None:
        parent = os.path.dirname(filepath)
        if parent:
            os.makedirs(parent, exist_ok=True)
        out_path = filepath if filepath.endswith(".joblib") else f"{filepath}.joblib"
        joblib.dump(self, out_path, compress=3)
        logger.info("Saved TrainableSequenceForecaster artifact to %s", out_path)

    @classmethod
    def load(cls, filepath: str) -> "TrainableSequenceForecaster":
        in_path = filepath if filepath.endswith(".joblib") else f"{filepath}.joblib"
        return joblib.load(in_path)


def build_lstm_model(
    lookback_window: int = 14,
    num_features: int = 4,
    horizons: Sequence[int] = (7, 14, 30),
) -> Any:
    """
    Constructs a stacked, multivariate LSTM neural network model (or trainable Ridge-Recurrent
    sequence forecaster when TensorFlow is unavailable) supporting configurable horizons.
    """
    if not TENSORFLOW_AVAILABLE:
        return TrainableSequenceForecaster(
            lookback_window=lookback_window,
            num_features=num_features,
            horizons=horizons,
        )

    output_dim = len(horizons) * 2
    inputs = Input(shape=(lookback_window, num_features))
    x = LSTM(64, return_sequences=True, activation="tanh")(inputs)
    x = Dropout(0.2)(x)
    x = LSTM(32, return_sequences=False, activation="tanh")(x)
    x = Dropout(0.2)(x)
    outputs = Dense(output_dim, activation="linear")(x)

    model = Model(inputs=inputs, outputs=outputs, name="WHO_Command_LSTM_Forecaster")
    model.compile(
        optimizer=Adam(learning_rate=0.001),
        loss="mean_squared_error",
        metrics=["mean_absolute_error"],
    )
    return model
