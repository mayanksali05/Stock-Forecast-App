"""LSTM next-day forecasts for the four tracked indices.

Changes from the old `Models/ForecastIndicesModel.py`:
* Models and scalers are loaded once per process (they used to be re-read
  from disk on every request) and TensorFlow is imported lazily, so the rest
  of the API starts instantly.
* Inference calls the model directly instead of `model.predict`, which avoids
  Keras' per-call setup cost for a single sample.
* Training fits the scaler on the training split only (no test-data leakage),
  stops early on validation loss, and saves test metrics next to the models,
  including a naive "tomorrow = today" baseline for comparison.
"""

import json
import logging
import threading

import joblib
import numpy as np
import pandas as pd

import config
from services import symbols as sym
from services.cache import ttl_cache
from services.market import MarketDataError, _download, _frame, _num, _pct

log = logging.getLogger(__name__)

TIME_STEP = 60  # days of history the LSTM looks at
METRICS_FILE = config.MODEL_DIR / "metrics.json"


def _keras():
    try:
        import keras  # Keras 3 (TensorFlow >= 2.16)
    except ImportError:  # pragma: no cover
        from tensorflow import keras
    return keras


def make_windows(series, time_step=TIME_STEP):
    """1-D array -> (X[n, time_step, 1], y[n]) of sliding windows."""
    x = np.lib.stride_tricks.sliding_window_view(series[:-1], time_step)
    y = series[time_step:]
    return x[..., np.newaxis].astype("float32"), y.astype("float32")


class IndexForecaster:
    def __init__(self, model_dir=config.MODEL_DIR):
        self.model_dir = model_dir
        self._cache = {}
        self._lock = threading.Lock()

    def paths(self, ticker):
        return self.model_dir / f"model_{ticker}.h5", self.model_dir / f"scaler_{ticker}.pkl"

    def available(self, ticker):
        return all(p.exists() for p in self.paths(ticker))

    def _load(self, ticker):
        with self._lock:
            if ticker not in self._cache:
                model_path, scaler_path = self.paths(ticker)
                if not (model_path.exists() and scaler_path.exists()):
                    raise FileNotFoundError(
                        f"No trained model for {ticker}. Run: python -m training.train_indices"
                    )
                model = _keras().models.load_model(model_path, compile=False)
                self._cache[ticker] = (model, joblib.load(scaler_path))
            return self._cache[ticker]

    def predict_next(self, ticker, closes):
        closes = np.asarray(closes, dtype="float64").reshape(-1)
        if len(closes) < TIME_STEP:
            raise ValueError(f"Need at least {TIME_STEP} closing prices, got {len(closes)}")
        model, scaler = self._load(ticker)
        window = scaler.transform(closes[-TIME_STEP:].reshape(-1, 1)).reshape(1, TIME_STEP, 1)
        with self._lock:  # Keras models are not guaranteed thread-safe
            out = model(window.astype("float32"), training=False)
        scaled = out.numpy() if hasattr(out, "numpy") else np.asarray(out)
        return float(scaler.inverse_transform(scaled.reshape(1, 1))[0, 0])

    def warm_up(self):
        """Import TensorFlow and load every saved model ahead of the first request."""
        for ticker in sym.INDICES.values():
            try:
                self._load(ticker)
            except Exception as exc:  # missing model / TF not installed: log and carry on
                log.warning("Could not preload model for %s: %s", ticker, exc)

    # ------------------------------------------------------------------ #
    def train(self, ticker, closes, epochs=50, batch_size=32, train_frac=0.75):
        """Train, evaluate on the held-out tail, save model + scaler, return metrics."""
        from sklearn.preprocessing import MinMaxScaler

        keras = _keras()
        closes = np.asarray(closes, dtype="float64").reshape(-1)
        split = int(len(closes) * train_frac)
        if split <= TIME_STEP or len(closes) - split < 20:
            raise ValueError(f"Not enough data to train {ticker}: {len(closes)} rows")

        scaler = MinMaxScaler().fit(closes[:split].reshape(-1, 1))  # train split only
        scaled = scaler.transform(closes.reshape(-1, 1)).reshape(-1)
        x_train, y_train = make_windows(scaled[:split])
        # Test windows may look back into the training period for context.
        x_test, y_test = make_windows(scaled[split - TIME_STEP:])

        model = keras.Sequential(
            [
                keras.layers.Input(shape=(TIME_STEP, 1)),
                keras.layers.LSTM(50, return_sequences=True),
                keras.layers.Dropout(0.2),
                keras.layers.LSTM(50, return_sequences=True),
                keras.layers.Dropout(0.2),
                keras.layers.LSTM(50),
                keras.layers.Dropout(0.2),
                keras.layers.Dense(1),
            ]
        )
        model.compile(loss="mean_squared_error", optimizer="adam")
        model.fit(
            x_train,
            y_train,
            validation_data=(x_test, y_test),
            epochs=epochs,
            batch_size=batch_size,
            verbose=2,
            callbacks=[
                keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True)
            ],
        )

        pred = scaler.inverse_transform(model.predict(x_test, verbose=0)).reshape(-1)
        actual = scaler.inverse_transform(y_test.reshape(-1, 1)).reshape(-1)
        naive = closes[split - 1 : -1]  # "tomorrow = today" baseline
        metrics = {
            "test_days": int(len(actual)),
            "rmse": round(float(np.sqrt(np.mean((pred - actual) ** 2))), 2),
            "mae": round(float(np.mean(np.abs(pred - actual))), 2),
            "mape_pct": round(float(np.mean(np.abs((pred - actual) / actual)) * 100), 3),
            "naive_rmse": round(float(np.sqrt(np.mean((naive - actual) ** 2))), 2),
            "naive_mape_pct": round(float(np.mean(np.abs((naive - actual) / actual)) * 100), 3),
        }

        model_path, scaler_path = self.paths(ticker)
        model_path.parent.mkdir(parents=True, exist_ok=True)
        model.save(model_path)
        joblib.dump(scaler, scaler_path)
        with self._lock:
            self._cache.pop(ticker, None)
        save_metrics(ticker, metrics)
        return metrics


def load_metrics():
    try:
        return json.loads(METRICS_FILE.read_text())
    except (OSError, ValueError):
        return {}


def save_metrics(ticker, metrics):
    data = load_metrics()
    data[ticker] = metrics
    METRICS_FILE.write_text(json.dumps(data, indent=2))


forecaster = IndexForecaster()


@ttl_cache(config.TTL_PREDICTIONS)
def index_predictions(history_days=100):
    """{ticker: {...}} with recent closes and the next-trading-day forecast."""
    tickers = list(sym.INDICES.values())
    df = _download(tickers, period="1y", interval="1d")
    metrics = load_metrics()
    out = {}
    for ticker in tickers:
        name = sym.TICKER_TO_INDEX[ticker]
        closes = _frame(df, ticker).get("Close")
        if closes is None or len(closes) < TIME_STEP:
            out[ticker] = {"ticker": ticker, "name": name, "error": "Not enough data"}
            continue
        try:
            predicted = forecaster.predict_next(ticker, closes.to_numpy())
        except (FileNotFoundError, ValueError) as exc:
            out[ticker] = {"ticker": ticker, "name": name, "error": str(exc)}
            continue

        recent = closes.tail(history_days)
        last_date = pd.Timestamp(recent.index[-1])
        next_day = last_date + pd.offsets.BDay(1)  # skips weekends (not NSE holidays)
        last_close = _num(recent.iloc[-1])
        out[ticker] = {
            "ticker": ticker,
            "name": name,
            "historical": {
                "dates": [pd.Timestamp(d).strftime("%Y-%m-%d") for d in recent.index],
                "prices": [_num(p) for p in recent],
            },
            "forecast": {"date": next_day.strftime("%Y-%m-%d"), "price": _num(predicted)},
            "last_close": last_close,
            "last_date": last_date.strftime("%Y-%m-%d"),
            "predicted_value": _num(predicted),
            "predicted_change_pct": _pct(_num(predicted), last_close),
            "metrics": metrics.get(ticker),
        }
    if not any("forecast" in v for v in out.values()):
        raise MarketDataError("Predictions are unavailable: " + "; ".join(
            v.get("error", "") for v in out.values()), status=503)
    return out
