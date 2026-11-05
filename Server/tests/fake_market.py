"""Deterministic stand-ins for yfinance and the commodity HTTP APIs.

Used by the pytest suite and by `tests/mock_server.py`, so the whole app can
be tested and demonstrated without internet access or Yahoo rate limits.
Prices are synthetic random walks seeded by ticker, NOT real market data.
"""

import os
import time
import zlib
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

IST = ZoneInfo("Asia/Kolkata")
FIELDS = ["Open", "High", "Low", "Close", "Volume"]

# Index levels chosen inside the range the saved scalers were fitted on.
INDEX_LEVELS = {"^NSEI": 24000.0, "^BSESN": 79000.0, "^NSEBANK": 51000.0, "^NSEMDCP50": 15000.0}

_DAILY_ROWS = {"5d": 5, "1mo": 22, "6mo": 126, "1y": 250, "3y": 750, "5y": 1250, "10y": 2500, "max": 5000}
_STEP = {"1d": 1, "1wk": 5, "1mo": 21}
_INTRADAY_MIN = {"1m": 1, "2m": 2, "5m": 5, "15m": 15, "30m": 30, "60m": 60, "1h": 60}


def _seed(ticker):
    return zlib.crc32(ticker.encode())


def _last_session(now=None):
    day = (now or datetime.now(IST)).date()
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def _index_for(period, interval):
    if interval in _INTRADAY_MIN:
        days = 5 if period == "5d" else 1
        sessions, day = [], _last_session()
        while len(sessions) < days:
            if day.weekday() < 5:
                sessions.append(day)
            day -= timedelta(days=1)
        stamps = []
        for d in reversed(sessions):
            start = datetime(d.year, d.month, d.day, 9, 15, tzinfo=IST)
            stamps += list(pd.date_range(start, start + timedelta(hours=6, minutes=15),
                                         freq=f"{_INTRADAY_MIN[interval]}min"))
        return pd.DatetimeIndex(stamps)
    rows = max(2, _DAILY_ROWS.get(period, 22) // _STEP.get(interval, 1))
    freq = {"1d": "B", "1wk": "W-MON", "1mo": "MS"}.get(interval, "B")
    return pd.date_range(end=pd.Timestamp(_last_session()), periods=rows, freq=freq)


def ohlcv(ticker, period, interval):
    idx = _index_for(period, interval)
    rng = np.random.default_rng(_seed(ticker + period + interval))
    base = INDEX_LEVELS.get(ticker) or 100 + _seed(ticker) % 2900
    steps = rng.normal(0, 0.004 if interval in _INTRADAY_MIN else 0.01, len(idx))
    close = base * np.exp(np.cumsum(steps - steps.mean()))
    open_ = close * (1 + rng.normal(0, 0.002, len(idx)))
    high = np.maximum(open_, close) * (1 + abs(rng.normal(0, 0.003, len(idx))))
    low = np.minimum(open_, close) * (1 - abs(rng.normal(0, 0.003, len(idx))))
    vol = rng.integers(1e5, 5e6, len(idx)).astype(float)
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": vol}, index=idx)


class FakeTicker:
    def __init__(self, ticker):
        self.ticker = ticker
        self.symbol = ticker.removesuffix(".NS")

    @property
    def info(self):
        # Simulate Yahoo's slow quoteSummary call (seconds), e.g. FAKE_INFO_DELAY=3
        time.sleep(float(os.getenv("FAKE_INFO_DELAY", "0")))
        if self.symbol.startswith("ZZZ"):
            return {"trailingPegRatio": None}  # what Yahoo returns for unknown symbols
        df = ohlcv(self.ticker, "1y", "1d")
        price, prev = float(df.Close.iloc[-1]), float(df.Close.iloc[-2])
        return {
            "longName": f"{self.symbol} Limited",
            "currentPrice": price,
            "regularMarketPreviousClose": prev,
            "marketCap": price * 1.2e9,
            "trailingPE": 24.5,
            "bookValue": price / 5,
            "returnOnEquity": 0.183,
            "returnOnAssets": 0.071,
            "priceToBook": 4.9,
            "trailingEps": round(price / 24.5, 2),
            "beta": 0.82,
            "fullTimeEmployees": 52000,
            "dividendRate": round(price * 0.012, 2),
            "fiftyTwoWeekHigh": float(df.High.max()),
            "fiftyTwoWeekLow": float(df.Low.min()),
            "website": f"https://www.{self.symbol.lower()}.example",
            "sector": "Technology",
            "industry": "Information Technology Services",
            "longBusinessSummary": f"{self.symbol} is a synthetic company used for offline testing.",
            "regularMarketTime": int(datetime.now(IST).timestamp()),
        }

    @property
    def quarterly_income_stmt(self):
        if self.symbol.startswith("ZZZ"):
            return pd.DataFrame()
        cols = pd.date_range(end="2026-09-30", periods=5, freq="QE")[::-1]
        base = 1e11 + _seed(self.symbol) % 10 * 1e10
        rows = {
            "Total Revenue": base,
            "Total Expenses": base * 0.78,
            "Operating Income": base * 0.22,
            "Pretax Income": base * 0.2,
            "Tax Provision": base * 0.05,
            "Net Income": base * 0.15,
            "Reconciled Depreciation": base * 0.03,
        }
        return pd.DataFrame({c: {k: v * (1 - i * 0.02) for k, v in rows.items()} for i, c in enumerate(cols)})

    quarterly_financials = quarterly_income_stmt


class FakeYF:
    """Drop-in for the subset of the yfinance API the app uses."""

    def __init__(self):
        self.download_calls = []

    def download(self, tickers, period, interval, group_by="column", **_):
        tickers = [tickers] if isinstance(tickers, str) else list(tickers)
        self.download_calls.append((tuple(tickers), period, interval))
        frames = {}
        for t in tickers:
            df = ohlcv(t, period, interval)
            if t.startswith("ZZZ"):  # unknown symbol -> all-NaN columns, like yfinance
                df[:] = np.nan
            frames[t] = df
        out = pd.concat(frames, axis=1)  # MultiIndex (ticker, field)
        if group_by != "ticker":
            out = out.swaplevel(axis=1).sort_index(axis=1)
        return out

    @staticmethod
    def Ticker(ticker):  # noqa: N802 - mirrors yfinance's API
        return FakeTicker(ticker)


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests

            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeHTTP:
    """Replaces the requests.Session used for API-Ninjas and the FX rate."""

    PRICES = {"gold": (2650.4, 2638.1), "platinum": (968.2, 975.0), "oat": (3.55, 3.51), "aluminum": (2.52, 2.55)}

    def __init__(self):
        self.calls = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append(url)
        if "exchangerate" in url:
            return FakeResponse(200, {"rates": {"INR": 84.0}})
        name = (params or {}).get("name", "")
        if name not in self.PRICES:
            return FakeResponse(400, {"error": f"Commodity {name} not found"})
        price, prev = self.PRICES[name]
        return FakeResponse(200, {"name": name.title(), "price": price, "previous_close": prev,
                                  "exchange": "NYMEX", "updated": 1793700000})


def install(monkeypatch=None):
    """Patch the app's services to use the fakes. Returns (fake_yf, fake_http)."""
    import config
    from services import commodities, market

    fake_yf, fake_http = FakeYF(), FakeHTTP()
    if monkeypatch:
        monkeypatch.setattr(market, "yf", fake_yf)
        monkeypatch.setattr(commodities, "_session", fake_http)
        monkeypatch.setattr(config, "API_NINJAS_KEY", "test-key")
    else:
        market.yf, commodities._session, config.API_NINJAS_KEY = fake_yf, fake_http, "test-key"
        # keep synthetic company data out of the real server's disk cache
        config.CACHE_DIR = config.BASE_DIR / ".cache-mock"
    return fake_yf, fake_http
