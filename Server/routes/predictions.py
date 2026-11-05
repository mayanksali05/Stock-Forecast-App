from flask import Blueprint, abort, jsonify

from services import symbols as sym
from services.forecaster import index_predictions

bp = Blueprint("predictions", __name__, url_prefix="/predictions")


@bp.get("/indices")
def all_indices():
    """Next-trading-day LSTM forecast plus the last 100 closes for each index."""
    return jsonify(index_predictions())


@bp.get("/indices/<path:key>")
def one_index(key):
    """Accepts a Yahoo ticker (^NSEI) or a display name (NIFTY 50)."""
    ticker = key if key in sym.TICKER_TO_INDEX else sym.INDICES.get(key)
    if ticker is None:
        abort(404, description=f"Unknown index '{key}'")
    item = index_predictions()[ticker]
    if "error" in item:
        return jsonify(item), 503
    return jsonify(item)
