"""Endpoints about a single NSE stock."""

from flask import Blueprint, abort, jsonify, request

from routes import require_symbol
from services import market
from services import symbols as sym

bp = Blueprint("stock", __name__)


@bp.get("/stock/<symbol>")
def intraday(symbol):
    """5-minute prices for the latest session: [{time, price, volume}]."""
    return jsonify(market.intraday(sym.nse_ticker(require_symbol(symbol)), "5m"))


@bp.get("/stock/quote/<symbol>")
def quote(symbol):
    """Fast: live price, day range and 52-week range (one chart request)."""
    return jsonify(market.stock_quote(require_symbol(symbol)))


@bp.get("/stock/details/<symbol>")
def details(symbol):
    """Slow the first time, then served from the disk cache: company fundamentals."""
    return jsonify(market.stock_profile(require_symbol(symbol)))


@bp.get("/stock/financials/<symbol>")
def financials(symbol):
    symbol = require_symbol(symbol)
    return jsonify({"symbol": symbol, "financials": market.financials(symbol)})


@bp.get("/historical/<symbol>")
def history(symbol):
    """OHLCV bars. ?range=1D|1W|1M|6M|1Y|3Y|5Y|10Y|MAX (default 1M)."""
    symbol = require_symbol(symbol)
    range_key = request.args.get("range", "1M").upper()
    if range_key not in market.RANGES:
        abort(400, description=f"range must be one of {', '.join(market.RANGES)}")
    return jsonify(market.history(sym.nse_ticker(symbol), range_key))
