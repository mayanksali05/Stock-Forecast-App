"""Endpoints that return lists of stocks."""

from flask import Blueprint, jsonify

from routes import parse_symbols
from services import market
from services import symbols as sym

bp = Blueprint("stocks", __name__, url_prefix="/stocks")


@bp.get("/nse")
def nse_list():
    """All NIFTY 500 symbols and company names (used by the search box)."""
    return jsonify([{"symbol": r["symbol"], "company_name": r["company_name"]} for r in sym.nifty500()])


@bp.get("/trending")
def trending():
    """Top 10 movers from a basket of large caps."""
    return jsonify(market.trending())


@bp.get("/gainers")
def gainers():
    return jsonify(market.movers()["gainers"])


@bp.get("/losers")
def losers():
    return jsonify(market.movers()["losers"])


@bp.get("/quotes")
def quotes():
    """Latest prices for ?symbols=A,B,C (watchlist)."""
    return jsonify(market.quotes(parse_symbols()))


@bp.get("/intraday")
def intraday_many():
    """Intraday sparkline points for ?symbols=A,B,C in one request."""
    return jsonify(market.intraday_many(parse_symbols()))
