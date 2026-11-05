"""All Yahoo Finance access goes through this module.

Speed-ups compared with the old per-route code:
* Many tickers are fetched in ONE `yf.download` call (threads inside yfinance)
  instead of one `Ticker.info` round-trip per stock. Top gainers/losers went
  from ~500 sequential `.info` calls to a single batched download.
* Results are cached in memory for a short TTL (see config.py), so the
  dashboard's polling no longer reaches Yahoo on every request.
* Quotes are computed from daily bars, so company names come from the local
  NIFTY 500 CSV instead of the (missing) `info["name"]` field.
"""

import logging
import math
from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

import pandas as pd
import yfinance as yf

import config
from services import symbols as sym
from services.cache import disk_cache, ttl_cache

log = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")

# UI range -> (yfinance period, interval). Intervals that Yahoo really supports.
RANGES = {
    "1D": ("1d", "5m"),
    "1W": ("5d", "15m"),
    "1M": ("1mo", "1d"),
    "6M": ("6mo", "1d"),
    "1Y": ("1y", "1d"),
    "3Y": ("3y", "1wk"),
    "5Y": ("5y", "1wk"),
    "10Y": ("10y", "1mo"),
    "MAX": ("max", "1mo"),
}
INTRADAY_INTERVALS = {"1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h"}


class MarketDataError(Exception):
    """Raised when Yahoo returns nothing usable. `status` becomes the HTTP code."""

    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def _num(value, ndigits=2, scale=1.0):
    """float -> rounded float, NaN/None/non-numeric -> None (keeps JSON valid)."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(value) or math.isinf(value):
        return None
    return round(value * scale, ndigits)


def _int(value):
    num = _num(value, 0)
    return int(num) if num is not None else None


def _pct(new, old):
    if new is None or old in (None, 0):
        return None
    return round((new - old) / old * 100, 2)


def market_status(now=None):
    """NSE cash market: Mon-Fri 09:15-15:30 IST (exchange holidays not included)."""
    now = now or datetime.now(IST)
    return now.weekday() < 5 and dtime(9, 15) <= now.time() <= dtime(15, 30)


def _download(tickers, period, interval):
    intraday = interval in INTRADAY_INTERVALS
    try:
        df = yf.download(
            tickers=list(tickers),
            period=period,
            interval=interval,
            group_by="ticker",
            auto_adjust=True,
            progress=False,
            threads=True,
            ignore_tz=not intraday,
        )
    except Exception as exc:  # network errors, Yahoo format changes ...
        log.warning("yf.download failed for %s: %s", list(tickers)[:5], exc)
        raise MarketDataError("Market data provider is unavailable, try again shortly") from exc
    if df is None or df.empty:
        raise MarketDataError("No market data returned", status=404)
    return df


def _frame(df, ticker):
    """Extract one ticker's OHLCV frame from a (possibly multi-ticker) download."""
    if isinstance(df.columns, pd.MultiIndex):
        level0 = df.columns.get_level_values(0)
        if ticker in level0:
            out = df[ticker]
        elif ticker in df.columns.get_level_values(1):
            out = df.xs(ticker, axis=1, level=1)
        else:
            return pd.DataFrame()
    else:
        out = df
    return out.dropna(subset=["Close"]) if "Close" in out else pd.DataFrame()


def _ist_index(index):
    if getattr(index, "tz", None) is not None:
        return index.tz_convert(IST)
    return index


# --------------------------------------------------------------------------- #
# Quotes, movers, trending
# --------------------------------------------------------------------------- #
@ttl_cache(config.TTL_QUOTES)
def _quotes(symbols_tuple):
    tickers = [sym.nse_ticker(s) for s in symbols_tuple]
    df = _download(tickers, period="5d", interval="1d")
    out = []
    for symbol, ticker in zip(symbols_tuple, tickers):
        closes = _frame(df, ticker).get("Close")
        if closes is None or len(closes) == 0:
            continue
        price = _num(closes.iloc[-1])
        prev = _num(closes.iloc[-2]) if len(closes) > 1 else None
        out.append(
            {
                "symbol": symbol,
                "company_name": sym.company_name(symbol),
                "price": price,
                "prev_close": prev,
                "price_change": _num(price - prev) if None not in (price, prev) else None,
                "change": _pct(price, prev),  # percent
            }
        )
    return out


def quotes(symbols_list):
    """Latest price and % change for a list of NSE symbols (order preserved)."""
    unique = tuple(dict.fromkeys(symbols_list))
    return _quotes(unique) if unique else []


def trending(limit=10):
    rows = [q for q in quotes(sym.TRENDING_BASKET) if q["change"] is not None]
    rows.sort(key=lambda q: q["change"], reverse=True)
    is_open = market_status()
    return [dict(q, market_open=is_open) for q in rows[:limit]]


@ttl_cache(config.TTL_MOVERS)
def movers(limit=30):
    """Top gainers and losers of the NIFTY 500 from one batched download."""
    universe = [row["symbol"] for row in sym.nifty500()]
    rows = [q for q in quotes(universe) if q["change"] is not None]
    rows.sort(key=lambda q: q["change"], reverse=True)
    return {"gainers": rows[:limit], "losers": list(reversed(rows[-limit:]))}


# --------------------------------------------------------------------------- #
# Indices
# --------------------------------------------------------------------------- #
@ttl_cache(config.TTL_QUOTES)
def index_overview():
    df = _download(list(sym.INDICES.values()), period="1y", interval="1d")
    rows = []
    for name, ticker in sym.INDICES.items():
        f = _frame(df, ticker)
        if f.empty:
            continue
        last = f.iloc[-1]
        price = _num(last["Close"])
        prev = _num(f["Close"].iloc[-2]) if len(f) > 1 else _num(last["Open"])
        rows.append(
            {
                "symbol": name,
                "ticker": ticker,
                "current_price": price,
                "open": _num(last["Open"]),
                "high": _num(last["High"]),
                "low": _num(last["Low"]),
                "prev_close": prev,
                "change": _num(price - prev) if None not in (price, prev) else None,
                "percentage_change": _pct(price, prev),
                "volume": _int(last.get("Volume")),
                "fifty_two_week_high": _num(f["High"].max()),
                "fifty_two_week_low": _num(f["Low"].min()),
                "date": pd.Timestamp(f.index[-1]).strftime("%Y-%m-%d"),
                "description": sym.INDEX_DESCRIPTIONS.get(name),
            }
        )
    if not rows:
        raise MarketDataError("No index data available", status=404)
    return {"market_open": market_status(), "indices": rows}


# --------------------------------------------------------------------------- #
# Intraday & history
# --------------------------------------------------------------------------- #
def _intraday_points(frame, with_volume):
    idx = _ist_index(frame.index)
    points = []
    for ts, (_, row) in zip(idx, frame.iterrows()):
        point = {"time": ts.strftime("%H:%M"), "price": _num(row["Close"])}
        if with_volume:
            point["volume"] = _int(row.get("Volume"))
        points.append(point)
    return points


@ttl_cache(config.TTL_INTRADAY)
def intraday(ticker, interval="5m"):
    """Most recent session's intraday prices for one Yahoo ticker."""
    frame = _frame(_download([ticker], period="1d", interval=interval), ticker)
    if frame.empty:
        raise MarketDataError("No intraday data available", status=404)
    return _intraday_points(frame, with_volume=True)


@ttl_cache(config.TTL_INTRADAY)
def _intraday_many(symbols_tuple):
    tickers = [sym.nse_ticker(s) for s in symbols_tuple]
    df = _download(tickers, period="1d", interval="5m")
    out = {}
    for symbol, ticker in zip(symbols_tuple, tickers):
        frame = _frame(df, ticker)
        out[symbol] = _intraday_points(frame, with_volume=False) if not frame.empty else []
    return out


def intraday_many(symbols_list):
    """Sparkline data for many stocks in one request: {symbol: [{time, price}]}."""
    unique = tuple(dict.fromkeys(symbols_list))
    return _intraday_many(unique) if unique else {}


@ttl_cache(config.TTL_HISTORY)
def history(ticker, range_key):
    """OHLCV bars for a UI range ('1D', '1M', ..., 'MAX')."""
    period, interval = RANGES[range_key]
    frame = _frame(_download([ticker], period=period, interval=interval), ticker)
    if frame.empty:
        raise MarketDataError("No historical data available", status=404)
    intraday_bars = interval in INTRADAY_INTERVALS
    fmt = "%Y-%m-%dT%H:%M" if intraday_bars else "%Y-%m-%d"
    idx = _ist_index(frame.index) if intraday_bars else frame.index
    return [
        {
            "date": pd.Timestamp(ts).strftime(fmt),
            "open": _num(row["Open"]),
            "high": _num(row["High"]),
            "low": _num(row["Low"]),
            "close": _num(row["Close"]),
            "volume": _int(row.get("Volume")),
        }
        for ts, (_, row) in zip(idx, frame.iterrows())
    ]


# --------------------------------------------------------------------------- #
# Company information
# --------------------------------------------------------------------------- #
@ttl_cache(config.TTL_QUOTES)
def stock_quote(symbol):
    """Fast price snapshot from one chart request (~0.3 s): the stock page header."""
    ticker = sym.nse_ticker(symbol)
    frame = _frame(_download([ticker], period="1y", interval="1d"), ticker)
    if frame.empty:
        raise MarketDataError(f"No data found for {symbol}", status=404)
    last = frame.iloc[-1]
    price = _num(last["Close"])
    prev = _num(frame["Close"].iloc[-2]) if len(frame) > 1 else None
    return {
        "symbol": symbol,
        "company_name": sym.company_name(symbol),
        "price": price,
        "prev_close": prev,
        "price_change": _num(price - prev) if None not in (price, prev) else None,
        "change": _pct(price, prev),
        "open": _num(last["Open"]),
        "high": _num(last["High"]),
        "low": _num(last["Low"]),
        "volume": _int(last.get("Volume")),
        "fifty_two_week_high": _num(frame["High"].max()),
        "fifty_two_week_low": _num(frame["Low"].min()),
        "date": pd.Timestamp(frame.index[-1]).strftime("%Y-%m-%d"),
        "market_open": market_status(),
    }


@disk_cache("profile", config.TTL_PROFILE)
def stock_profile(symbol):
    """Company fundamentals from Yahoo's slow quoteSummary call (`Ticker.info`).

    Disk-cached: the first visit to a stock waits for Yahoo once, every later
    visit is instant and the copy is refreshed in the background every 12 h.
    """
    try:
        info = yf.Ticker(sym.nse_ticker(symbol)).info or {}
    except Exception as exc:
        log.warning("Ticker.info failed for %s: %s", symbol, exc)
        raise MarketDataError("Market data provider is unavailable, try again shortly") from exc

    price = _num(info.get("currentPrice") or info.get("regularMarketPrice"))
    if price is None:
        raise MarketDataError(f"No data found for {symbol}", status=404)
    dividend_rate = _num(info.get("dividendRate"), 4)

    return {
        "symbol": symbol,
        "company_name": info.get("longName") or info.get("shortName") or sym.company_name(symbol),
        "market_cap": _num(info.get("marketCap"), scale=1e-7),  # rupees -> crore
        "pe_ratio": _num(info.get("trailingPE")),
        "pb_ratio": _num(info.get("priceToBook")),
        "eps": _num(info.get("trailingEps")),
        "book_value": _num(info.get("bookValue")),
        "roe": _num(info.get("returnOnEquity"), scale=100),
        "roa": _num(info.get("returnOnAssets"), scale=100),
        # dividendRate / price is unambiguous; Yahoo changed the unit of
        # `dividendYield` in 2025, so it is not used.
        "dividend_yield": round(dividend_rate / price * 100, 2) if dividend_rate else 0.0,
        "beta": _num(info.get("beta")),
        "website": info.get("website") or "",
        "sector": info.get("sector") or None,
        "industry": info.get("industry") or None,
        "employees": _int(info.get("fullTimeEmployees")),
        "description": info.get("longBusinessSummary") or "",
        "fetched_at": datetime.now(IST).strftime("%d %b %Y, %H:%M IST"),
    }


# Yahoo has renamed some income-statement rows over time; first match wins.
_FIN_ROWS = {
    "Sales": ["Total Revenue", "Operating Revenue"],
    "Expenses": ["Total Expenses", "Operating Expense", "Total Operating Expenses"],
    "Operating Profit": ["Operating Income", "EBIT"],
    "Profit Before Tax": ["Pretax Income", "Income Before Tax"],
    "Tax": ["Tax Provision", "Income Tax Expense"],
    "Net Profit": ["Net Income", "Net Income Common Stockholders"],
    "Depreciation": [
        "Reconciled Depreciation",
        "Depreciation And Amortization In Income Statement",
        "Depreciation Amortization Depletion Income Statement",
        "Depreciation Amortization",
    ],
}


@disk_cache("financials", config.TTL_FINANCIALS)
def financials(symbol, quarters=12):
    try:
        ticker = yf.Ticker(sym.nse_ticker(symbol))
        table = getattr(ticker, "quarterly_income_stmt", None)
        if table is None or table.empty:
            table = ticker.quarterly_financials
    except Exception as exc:
        log.warning("financials failed for %s: %s", symbol, exc)
        raise MarketDataError("Market data provider is unavailable, try again shortly") from exc
    if table is None or table.empty:
        raise MarketDataError("No financial data available", status=404)

    rows = []
    for col in list(table.columns)[:quarters]:
        entry = {"date": pd.Timestamp(col).strftime("%Y-%m-%d")}
        for label, candidates in _FIN_ROWS.items():
            name = next((c for c in candidates if c in table.index), None)
            entry[label] = _num(table.at[name, col], scale=1e-7) if name else None  # crore
        pbt, tax = entry["Profit Before Tax"], entry["Tax"]
        entry["Tax %"] = round(tax / pbt * 100, 2) if tax is not None and pbt else None
        rows.append(entry)
    return rows
