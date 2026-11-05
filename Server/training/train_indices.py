"""Retrain the four index LSTMs on 5 years of daily closes.

Usage (from the Server folder):
    python -m training.train_indices            # all four indices
    python -m training.train_indices ^NSEI      # just one

Writes Models/model_<ticker>.h5, Models/scaler_<ticker>.pkl and Models/metrics.json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services import symbols as sym  # noqa: E402
from services.forecaster import forecaster  # noqa: E402
from services.market import _download, _frame  # noqa: E402


def main(tickers):
    df = _download(tickers, period="5y", interval="1d")
    for ticker in tickers:
        closes = _frame(df, ticker)["Close"].to_numpy()
        print(f"\n=== {sym.TICKER_TO_INDEX[ticker]} ({ticker}): {len(closes)} days ===")
        metrics = forecaster.train(ticker, closes)
        print(
            f"Test RMSE {metrics['rmse']} (naive {metrics['naive_rmse']}), "
            f"MAPE {metrics['mape_pct']}% (naive {metrics['naive_mape_pct']}%)"
        )


if __name__ == "__main__":
    requested = sys.argv[1:] or list(sym.INDICES.values())
    unknown = [t for t in requested if t not in sym.TICKER_TO_INDEX]
    if unknown:
        sys.exit(f"Unknown ticker(s): {unknown}. Choose from {list(sym.TICKER_TO_INDEX)}")
    main(requested)
