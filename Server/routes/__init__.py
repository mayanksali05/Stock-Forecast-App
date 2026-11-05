"""HTTP layer. Each module owns one Blueprint; `register_blueprints` wires them up."""

from flask import abort, request

import config
from services import symbols as sym


def parse_symbols(param="symbols"):
    """?symbols=TCS,INFY -> ['TCS', 'INFY'] (validated, de-duplicated)."""
    raw = request.args.get(param, "")
    parts = [p for p in raw.split(",") if p.strip()]
    if not parts:
        abort(400, description=f"Query parameter '{param}' is required, e.g. ?{param}=TCS,INFY")
    if len(parts) > config.MAX_SYMBOLS_PER_REQUEST:
        abort(400, description=f"At most {config.MAX_SYMBOLS_PER_REQUEST} symbols per request")
    symbols = [sym.normalize_symbol(p) for p in parts]
    bad = [p for p, s in zip(parts, symbols) if s is None]
    if bad:
        abort(400, description=f"Invalid symbol(s): {', '.join(bad)}")
    return list(dict.fromkeys(symbols))


def require_symbol(raw):
    symbol = sym.normalize_symbol(raw)
    if symbol is None:
        abort(400, description=f"Invalid symbol: {raw}")
    return symbol


def register_blueprints(app):
    from routes import commodities, indices, predictions, stock, stocks

    for module in (indices, stocks, stock, commodities, predictions):
        app.register_blueprint(module.bp)
