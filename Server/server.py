"""Flask API for the stock prediction dashboard.

Run from anywhere:   python Server/server.py
Settings:            see config.py / .env.example
"""

import logging
import sys
import threading
from pathlib import Path

# Allow `python Server/server.py` from the project root as well as from Server/.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from flask import Flask, jsonify  # noqa: E402
from flask_cors import CORS  # noqa: E402
from werkzeug.exceptions import HTTPException  # noqa: E402

import config  # noqa: E402
from routes import register_blueprints  # noqa: E402
from services.market import MarketDataError  # noqa: E402

log = logging.getLogger("server")


def create_app():
    app = Flask(__name__)
    app.json.sort_keys = False
    CORS(app, origins=config.CORS_ORIGINS)
    register_blueprints(app)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.errorhandler(MarketDataError)
    def market_error(exc):
        return jsonify({"error": str(exc)}), exc.status

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return jsonify({"error": exc.description}), exc.code

    @app.errorhandler(Exception)
    def unexpected_error(exc):
        log.exception("Unhandled error")
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    from services.forecaster import forecaster

    # Load TensorFlow + the LSTM models in the background so the first
    # /predictions request does not have to wait for them.
    threading.Thread(target=forecaster.warm_up, daemon=True).start()
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG, threaded=True)
