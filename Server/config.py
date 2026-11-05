"""Central configuration. Everything that varies between machines comes from
environment variables (optionally loaded from a .env file next to this one)."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

try:  # python-dotenv is optional; without it, real env vars still work
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass


def _int(name, default):
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


# --- Paths -------------------------------------------------------------------
MODEL_DIR = BASE_DIR / "Models"
CACHE_DIR = BASE_DIR / ".cache"  # persistent cache for slow company data
NIFTY_500_CSV = BASE_DIR / "Nifty_500_indices.csv"

# --- Server ------------------------------------------------------------------
HOST = os.getenv("HOST", "127.0.0.1")
PORT = _int("PORT", 5000)
DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
# Comma-separated list, e.g. "http://localhost:5173,http://127.0.0.1:5173"
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

# --- External APIs -----------------------------------------------------------
API_NINJAS_KEY = os.getenv("API_NINJAS_KEY", "")
HTTP_TIMEOUT = _int("HTTP_TIMEOUT", 10)

# --- Cache lifetimes (seconds) ------------------------------------------------
TTL_QUOTES = _int("TTL_QUOTES", 30)          # index cards, watchlist prices
TTL_INTRADAY = _int("TTL_INTRADAY", 60)      # intraday charts / sparklines
TTL_MOVERS = _int("TTL_MOVERS", 300)         # top 30 gainers / losers (500 stocks)
TTL_PROFILE = _int("TTL_PROFILE", 12 * 3600)  # company fundamentals (disk-cached)
TTL_HISTORY = _int("TTL_HISTORY", 300)       # historical charts
TTL_FINANCIALS = _int("TTL_FINANCIALS", 24 * 3600)  # quarterly results (disk-cached)
TTL_COMMODITY = _int("TTL_COMMODITY", 300)
TTL_FX = _int("TTL_FX", 3600)
TTL_PREDICTIONS = _int("TTL_PREDICTIONS", 1800)

# --- Limits ------------------------------------------------------------------
MAX_SYMBOLS_PER_REQUEST = 60
