from flask import Blueprint, abort, jsonify, request

from services import market
from services import symbols as sym

bp = Blueprint("indices", __name__)


@bp.get("/indices")
def overview():
    """Live snapshot of NIFTY 50, Sensex, Bank NIFTY and NIFTY Next 50."""
    return jsonify(market.index_overview())


@bp.get("/indices/history/<path:name>")
def history(name):
    """OHLCV for one index. `name` is the display name, e.g. 'NIFTY 50'."""
    ticker = sym.INDICES.get(name)
    if ticker is None:
        abort(404, description=f"Unknown index '{name}'. Use one of: {', '.join(sym.INDICES)}")
    range_key = request.args.get("range", "1M").upper()
    if range_key not in market.RANGES:
        abort(400, description=f"range must be one of {', '.join(market.RANGES)}")
    return jsonify(market.history(ticker, range_key))


@bp.get("/intraday/<key>")
def intraday(key):
    """Today's 2-minute prices for 'nifty', 'banknifty' or 'sensex'."""
    ticker = sym.INTRADAY_KEYS.get(key.lower())
    if ticker is None:
        abort(400, description=f"Unknown index '{key}'. Use one of: {', '.join(sym.INTRADAY_KEYS)}")
    return jsonify(market.intraday(ticker, "2m"))
