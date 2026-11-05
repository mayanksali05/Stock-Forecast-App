"""Static reference data: the NIFTY 500 list, the tracked indices and the
large-cap basket used for 'Trending stocks'."""

import csv
import functools
import re

import config

# Display name -> Yahoo ticker. The display name is what the frontend shows and
# uses in URLs (/index/NIFTY%2050), and also the logo file name in /public.
INDICES = {
    "NIFTY 50": "^NSEI",
    "BSE Sensex": "^BSESN",
    "Bank NIFTY": "^NSEBANK",
    "NIFTY Next 50": "^NSEMDCP50",
}
TICKER_TO_INDEX = {v: k for k, v in INDICES.items()}

# Short keys used by the dashboard's intraday chart dropdown.
INTRADAY_KEYS = {"nifty": "^NSEI", "banknifty": "^NSEBANK", "sensex": "^BSESN"}

INDEX_DESCRIPTIONS = {
    "NIFTY 50": (
        "The NIFTY 50 is a benchmark Indian stock market index that represents the "
        "weighted average of 50 of the largest Indian companies listed on the National "
        "Stock Exchange. It is owned and managed by NSE Indices, a wholly owned "
        "subsidiary of the NSE Strategic Investment Corporation Limited."
    ),
    "BSE Sensex": (
        "The BSE SENSEX is a free-float market-weighted stock market index of 30 "
        "well-established and financially sound companies listed on the Bombay Stock Exchange."
    ),
    "Bank NIFTY": (
        "The Nifty Bank Index comprises the most liquid and large Indian banking stocks. "
        "It provides a benchmark that captures the capital market performance of Indian "
        "banks, with a maximum of 12 companies listed on the National Stock Exchange (NSE)."
    ),
    "NIFTY Next 50": (
        "The NIFTY Next 50 Index represents the next 50 most liquid and large-cap stocks "
        "listed on the NSE after the NIFTY 50."
    ),
}

TRENDING_BASKET = [
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "HINDUNILVR", "BHARTIARTL",
    "KOTAKBANK", "LT", "ITC", "TITAN", "HCLTECH", "WIPRO", "ADANIENT", "BAJFINANCE",
    "ASIANPAINT", "ULTRACEMCO", "MARUTI", "SUNPHARMA", "TATAMOTORS", "NTPC", "NESTLEIND",
    "POWERGRID", "JSWSTEEL", "GRASIM", "HDFCLIFE", "TECHM", "INDUSINDBK", "TATASTEEL",
    "AXISBANK", "HINDALCO", "M&M", "BPCL", "ONGC", "CIPLA", "DIVISLAB", "BAJAJFINSV",
    "DRREDDY", "UPL", "SBILIFE", "COALINDIA", "HEROMOTOCO", "BRITANNIA", "EICHERMOT",
    "TATACONSUM", "SHREECEM",
]

# NSE symbols contain letters, digits, '&' and '-' (e.g. M&M, BAJAJ-AUTO).
_SYMBOL_RE = re.compile(r"^[A-Z0-9][A-Z0-9&\-]{0,19}$")


def normalize_symbol(raw):
    """Upper-case and validate an NSE symbol; returns None if invalid."""
    symbol = (raw or "").strip().upper()
    if symbol.endswith(".NS"):
        symbol = symbol[:-3]
    return symbol if _SYMBOL_RE.match(symbol) else None


def nse_ticker(symbol):
    return f"{symbol}.NS"


@functools.lru_cache(maxsize=1)
def nifty500():
    """[{symbol, company_name, industry}] read once from the CSV."""
    with open(config.NIFTY_500_CSV, newline="", encoding="utf-8-sig") as fh:
        return [
            {
                "symbol": row["Symbol"].strip(),
                "company_name": row["Company Name"].strip(),
                "industry": row.get("Industry", "").strip(),
            }
            for row in csv.DictReader(fh)
            if row.get("Symbol")
        ]


@functools.lru_cache(maxsize=1)
def company_names():
    return {row["symbol"]: row["company_name"] for row in nifty500()}


def company_name(symbol):
    return company_names().get(symbol, symbol)
