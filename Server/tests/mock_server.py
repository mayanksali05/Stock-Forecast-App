"""Run the API with synthetic market data (no internet or Yahoo needed).

    python tests/mock_server.py          # serves http://127.0.0.1:5000
    FAKE_INFO_DELAY=3 python tests/mock_server.py   # make company info slow, like real Yahoo

Useful for demos when Yahoo is rate-limiting, and for the end-to-end tests.
All prices are fake random walks; the LSTM forecasts use the real saved models.
"""

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from tests import fake_market  # noqa: E402

fake_market.install()

from server import create_app  # noqa: E402

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("MOCK DATA MODE - prices are synthetic")
    import threading

    from services.forecaster import forecaster

    threading.Thread(target=forecaster.warm_up, daemon=True).start()
    create_app().run(host=config.HOST, port=config.PORT, threaded=True)
