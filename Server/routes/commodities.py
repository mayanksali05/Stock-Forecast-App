import re

from flask import Blueprint, abort, jsonify, request

from services import commodities

bp = Blueprint("commodities", __name__, url_prefix="/commodities")

_NAME_RE = re.compile(r"^[a-z][a-z _-]{1,40}$")


def _clean(name):
    name = name.strip().lower()
    if not _NAME_RE.match(name):
        abort(400, description=f"Invalid commodity name: {name!r}")
    return name


@bp.get("")
def many():
    """?names=gold,platinum (defaults to the four shown on the Commodities page)."""
    raw = request.args.get("names")
    names = [_clean(n) for n in raw.split(",") if n.strip()] if raw else list(commodities.DEFAULT_COMMODITIES)
    return jsonify(commodities.many(names[:10]))


@bp.get("/<path:name>")
def one(name):
    return jsonify(commodities.commodity(_clean(name)))
