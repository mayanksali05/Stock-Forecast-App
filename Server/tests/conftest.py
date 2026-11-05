import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from server import create_app  # noqa: E402
from services.cache import clear_all_caches  # noqa: E402
from tests import fake_market  # noqa: E402


@pytest.fixture()
def fakes(monkeypatch, tmp_path):
    import config

    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    clear_all_caches()
    fake_yf, fake_http = fake_market.install(monkeypatch)
    yield fake_yf, fake_http
    clear_all_caches()


@pytest.fixture()
def client(fakes):
    app = create_app()
    app.testing = True
    return app.test_client()
