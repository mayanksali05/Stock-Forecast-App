"""Forecasting tests: real saved LSTM models + synthetic price history."""

import numpy as np
import pytest

pytest.importorskip("keras")

from services import forecaster as fc  # noqa: E402
from services import symbols as sym  # noqa: E402


def test_make_windows_shapes():
    series = np.arange(100, dtype=float)
    x, y = fc.make_windows(series, time_step=60)
    assert x.shape == (40, 60, 1) and y.shape == (40,)
    assert x[0, -1, 0] == 59 and y[0] == 60  # target is the day after the window
    assert x[-1, -1, 0] == 98 and y[-1] == 99


def test_saved_models_exist():
    for ticker in sym.INDICES.values():
        assert fc.forecaster.available(ticker), ticker


def test_predict_next_is_close_to_recent_level():
    closes = np.linspace(23500, 24500, 120)
    pred = fc.IndexForecaster().predict_next("^NSEI", closes)
    assert np.isfinite(pred)
    assert 0.9 * closes[-1] < pred < 1.1 * closes[-1]


def test_predict_requires_60_days():
    with pytest.raises(ValueError):
        fc.IndexForecaster().predict_next("^NSEI", np.ones(30))


def test_models_loaded_once(monkeypatch):
    f = fc.IndexForecaster()
    loads = []
    real = fc._keras().models.load_model
    monkeypatch.setattr(fc._keras().models, "load_model", lambda *a, **k: loads.append(1) or real(*a, **k))
    for _ in range(3):
        f.predict_next("^NSEBANK", np.linspace(50000, 51000, 80))
    assert len(loads) == 1


def test_predictions_endpoint(client):
    body = client.get("/predictions/indices").get_json()
    assert set(body) == set(sym.INDICES.values())
    for ticker, item in body.items():
        assert "error" not in item, item
        assert len(item["historical"]["dates"]) == 100
        assert item["forecast"]["date"] > item["last_date"]
        assert abs(item["predicted_change_pct"]) < 10
    # next trading day never lands on a weekend
    import datetime as dt

    for item in body.values():
        assert dt.date.fromisoformat(item["forecast"]["date"]).weekday() < 5


def test_single_prediction_endpoint(client):
    assert client.get("/predictions/indices/%5ENSEI").get_json()["name"] == "NIFTY 50"
    assert client.get("/predictions/indices/BSE%20Sensex").get_json()["ticker"] == "^BSESN"
    assert client.get("/predictions/indices/DOW").status_code == 404


def test_training_pipeline(tmp_path, monkeypatch):
    """Train a tiny model end-to-end into a temp folder and check the metrics."""
    monkeypatch.setattr(fc, "METRICS_FILE", tmp_path / "metrics.json")
    f = fc.IndexForecaster(model_dir=tmp_path)
    rng = np.random.default_rng(0)
    closes = 20000 * np.exp(np.cumsum(rng.normal(0, 0.01, 400)))
    metrics = f.train("^TEST", closes, epochs=2)
    assert metrics["test_days"] == 100
    assert metrics["rmse"] > 0 and metrics["naive_rmse"] > 0
    assert f.available("^TEST")
    assert np.isfinite(f.predict_next("^TEST", closes))
    assert fc.load_metrics()["^TEST"] == metrics


def test_warm_up_loads_all_models():
    f = fc.IndexForecaster()
    f.warm_up()
    assert set(f._cache) == set(sym.INDICES.values())


def test_warm_up_tolerates_missing_models(tmp_path):
    f = fc.IndexForecaster(model_dir=tmp_path)
    f.warm_up()  # must not raise
    assert f._cache == {}
