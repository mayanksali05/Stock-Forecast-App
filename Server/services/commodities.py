"""Commodity prices from API-Ninjas, converted from USD to INR."""

import logging
from concurrent.futures import ThreadPoolExecutor

import requests

import config
from services.cache import ttl_cache
from services.market import MarketDataError, _num

log = logging.getLogger(__name__)

COMMODITY_URL = "https://api.api-ninjas.com/v1/commodityprice"
FX_URL = "https://api.exchangerate-api.com/v4/latest/USD"
DEFAULT_COMMODITIES = ("gold", "platinum", "oat", "aluminum")

_session = requests.Session()


@ttl_cache(config.TTL_FX)
def usd_to_inr():
    try:
        resp = _session.get(FX_URL, timeout=config.HTTP_TIMEOUT)
        resp.raise_for_status()
        rate = resp.json().get("rates", {}).get("INR")
    except (requests.RequestException, ValueError) as exc:
        raise MarketDataError("Could not fetch the USD to INR exchange rate") from exc
    if not rate:
        raise MarketDataError("Exchange rate response had no INR rate")
    return float(rate)


@ttl_cache(config.TTL_COMMODITY)
def commodity(name):
    if not config.API_NINJAS_KEY:
        raise MarketDataError(
            "API_NINJAS_KEY is not set. Add it to Server/.env to enable commodities.", status=503
        )
    try:
        resp = _session.get(
            COMMODITY_URL,
            params={"name": name},
            headers={"X-Api-Key": config.API_NINJAS_KEY},
            timeout=config.HTTP_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise MarketDataError("Commodity price service is unavailable") from exc
    if resp.status_code != 200:
        try:
            message = resp.json().get("error") or resp.json().get("message")
        except ValueError:
            message = None
        raise MarketDataError(message or f"Commodity '{name}' not found", status=resp.status_code)

    data = resp.json() or {}
    usd_price = _num(data.get("price"), 6)
    if usd_price is None:
        raise MarketDataError(f"Invalid response for commodity '{name}'")
    previous = _num(data.get("previous_close"), 6)

    return {
        "name": data.get("name", name),
        "category": data.get("category", "N/A"),
        "price": round(usd_price * usd_to_inr(), 2),  # INR
        "change": round((usd_price - previous) / previous * 100, 2) if previous else None,
        "exchange": data.get("exchange", "MCX"),
        "updated": data.get("updated", "N/A"),
    }


def many(names):
    """Fetch several commodities in parallel; failures become {name, error}."""

    def safe(name):
        try:
            return commodity(name)
        except MarketDataError as exc:
            return {"name": name, "error": str(exc)}

    with ThreadPoolExecutor(max_workers=min(8, len(names) or 1)) as pool:
        return list(pool.map(safe, names))
