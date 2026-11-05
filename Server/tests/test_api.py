"""Endpoint tests. Market data is faked (see fake_market.py), so these run offline."""

import math

import pytest


def _no_nans(obj):
    if isinstance(obj, float):
        return not math.isnan(obj)
    if isinstance(obj, dict):
        return all(_no_nans(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_no_nans(v) for v in obj)
    return True


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


# --- Indices ------------------------------------------------------------------
def test_indices_overview(client, fakes):
    body = client.get("/indices").get_json()
    assert isinstance(body["market_open"], bool)
    names = [i["symbol"] for i in body["indices"]]
    assert names == ["NIFTY 50", "BSE Sensex", "Bank NIFTY", "NIFTY Next 50"]
    nifty = body["indices"][0]
    for key in ("current_price", "open", "high", "low", "prev_close", "change",
                "percentage_change", "fifty_two_week_high", "fifty_two_week_low", "description"):
        assert nifty[key] is not None, key
    assert nifty["fifty_two_week_low"] <= nifty["current_price"] <= nifty["fifty_two_week_high"]
    expected = round((nifty["current_price"] - nifty["prev_close"]) / nifty["prev_close"] * 100, 2)
    assert nifty["percentage_change"] == pytest.approx(expected, abs=0.01)
    # all four indices come from ONE download call
    assert len(fakes[0].download_calls) == 1


def test_indices_overview_is_cached(client, fakes):
    for _ in range(5):
        client.get("/indices")
    assert len(fakes[0].download_calls) == 1


@pytest.mark.parametrize("range_key", ["1D", "1M", "6M", "1Y", "3Y", "5Y", "10Y", "MAX"])
def test_index_history_all_ranges(client, range_key):
    resp = client.get(f"/indices/history/NIFTY%2050?range={range_key}")
    assert resp.status_code == 200
    bars = resp.get_json()
    assert len(bars) > 1
    assert set(bars[0]) == {"date", "open", "high", "low", "close", "volume"}
    if range_key == "1D":
        assert "T" in bars[0]["date"]  # intraday bars keep their time
    assert _no_nans(bars)


def test_index_history_rejects_bad_input(client):
    assert client.get("/indices/history/NOPE?range=1M").status_code == 404
    assert client.get("/indices/history/NIFTY%2050?range=2Q").status_code == 400


def test_intraday_index(client):
    points = client.get("/intraday/nifty").get_json()
    assert points[0]["time"] == "09:15"
    assert points[-1]["time"] <= "15:30"
    assert client.get("/intraday/dowjones").status_code == 400


# --- Stock lists ------------------------------------------------------------------
def test_nse_list(client):
    rows = client.get("/stocks/nse").get_json()
    assert len(rows) == 500
    assert {"symbol": "TCS", "company_name": "Tata Consultancy Services Ltd."} in rows


def test_trending(client):
    rows = client.get("/stocks/trending").get_json()
    assert len(rows) == 10
    changes = [r["change"] for r in rows]
    assert changes == sorted(changes, reverse=True)
    assert all(r["company_name"] for r in rows)


def test_gainers_and_losers_share_one_download(client, fakes):
    gainers = client.get("/stocks/gainers").get_json()
    losers = client.get("/stocks/losers").get_json()
    assert len(gainers) == 30 and len(losers) == 30
    assert [g["change"] for g in gainers] == sorted((g["change"] for g in gainers), reverse=True)
    assert [x["change"] for x in losers] == sorted(x["change"] for x in losers)
    assert gainers[0]["change"] >= losers[0]["change"]
    # company names now come from the CSV instead of falling back to the symbol
    assert sum(g["company_name"] != g["symbol"] for g in gainers) == 30
    # 500 stocks fetched in a single batched call, reused for both endpoints
    assert len(fakes[0].download_calls) == 1
    assert len(fakes[0].download_calls[0][0]) == 500


def test_quotes(client):
    rows = client.get("/stocks/quotes?symbols=tcs,INFY,M%26M,TCS").get_json()
    assert [r["symbol"] for r in rows] == ["TCS", "INFY", "M&M"]
    assert all(r["price"] > 0 for r in rows)


def test_quotes_skips_unknown_symbols(client):
    rows = client.get("/stocks/quotes?symbols=TCS,ZZZFAKE").get_json()
    assert [r["symbol"] for r in rows] == ["TCS"]


@pytest.mark.parametrize("query", ["", "?symbols=", "?symbols=TC$", "?symbols=" + ",".join(["A"] * 61)])
def test_quotes_validation(client, query):
    assert client.get("/stocks/quotes" + query).status_code == 400


def test_batched_intraday(client, fakes):
    data = client.get("/stocks/intraday?symbols=TCS,INFY,SBIN").get_json()
    assert set(data) == {"TCS", "INFY", "SBIN"}
    assert all(len(points) > 50 for points in data.values())
    assert len(fakes[0].download_calls) == 1


# --- Single stock ---------------------------------------------------------------
def test_stock_intraday(client):
    points = client.get("/stock/TCS").get_json()
    assert {"time", "price", "volume"} <= set(points[0])


def test_stock_quote(client, fakes):
    q = client.get("/stock/quote/tcs").get_json()
    assert q["symbol"] == "TCS"
    assert q["company_name"] == "Tata Consultancy Services Ltd."
    assert q["fifty_two_week_low"] <= q["price"] <= q["fifty_two_week_high"]
    assert q["change"] == pytest.approx((q["price"] - q["prev_close"]) / q["prev_close"] * 100, abs=0.01)
    assert len(fakes[0].download_calls) == 1  # a single chart request


def test_stock_details(client):
    d = client.get("/stock/details/tcs").get_json()
    assert d["symbol"] == "TCS"
    assert d["company_name"] == "TCS Limited"
    assert d["roe"] == 18.3 and d["roa"] == 7.1
    assert d["dividend_yield"] == pytest.approx(1.2, abs=0.05)
    assert d["market_cap"] > 0
    assert d["fetched_at"].endswith("IST")


def test_stock_details_served_from_disk_after_first_fetch(client, monkeypatch):
    from services import market

    first = client.get("/stock/details/INFY").get_json()
    calls = []
    monkeypatch.setattr(market.yf, "Ticker", lambda t: calls.append(t) or (_ for _ in ()).throw(RuntimeError("Yahoo down")))
    from services.cache import clear_all_caches

    clear_all_caches()  # in-memory state gone, as after a server restart
    again = client.get("/stock/details/INFY")
    assert again.status_code == 200 and again.get_json() == first
    assert calls == []  # answered from disk, Yahoo not contacted


def test_stale_profile_returned_instantly_and_refreshed_in_background(client, monkeypatch):
    import json
    import time

    import config

    client.get("/stock/details/SBIN")
    path = config.CACHE_DIR / "profile" / "SBIN.json"
    entry = json.loads(path.read_text())
    entry["saved_at"] -= config.TTL_PROFILE + 10  # make it stale
    entry["value"]["pe_ratio"] = 1.0
    path.write_text(json.dumps(entry))

    stale = client.get("/stock/details/SBIN").get_json()
    assert stale["pe_ratio"] == 1.0  # stale copy served immediately
    for _ in range(50):  # background refresh rewrites the file
        if json.loads(path.read_text())["value"]["pe_ratio"] == 24.5:
            break
        time.sleep(0.05)
    assert client.get("/stock/details/SBIN").get_json()["pe_ratio"] == 24.5


def test_stock_details_unknown_symbol(client):
    resp = client.get("/stock/details/ZZZFAKE")
    assert resp.status_code == 404
    assert "error" in resp.get_json()


def test_invalid_symbol_rejected(client):
    assert client.get("/stock/details/../../etc").status_code in (400, 404)
    assert client.get("/stock/details/%3Cscript%3E").status_code == 400


def test_financials(client):
    body = client.get("/stock/financials/TCS").get_json()
    rows = body["financials"]
    assert len(rows) == 5
    first = rows[0]
    for key in ("Sales", "Expenses", "Operating Profit", "Profit Before Tax", "Tax", "Net Profit", "Depreciation"):
        assert first[key] is not None, key
    assert first["Tax %"] == 25.0


def test_financials_missing(client):
    assert client.get("/stock/financials/ZZZFAKE").status_code == 404


@pytest.mark.parametrize("range_key", ["1D", "1W", "1M", "1Y", "5Y", "max"])
def test_stock_history(client, range_key):
    resp = client.get(f"/historical/RELIANCE?range={range_key}")
    assert resp.status_code == 200
    assert _no_nans(resp.get_json())


def test_stock_history_unknown_symbol(client):
    assert client.get("/historical/ZZZFAKE?range=1M").status_code == 404


# --- Commodities ------------------------------------------------------------------
def test_commodities_default_set(client, fakes):
    rows = client.get("/commodities").get_json()
    assert [r["name"] for r in rows] == ["Gold", "Platinum", "Oat", "Aluminum"]
    gold = rows[0]
    assert gold["price"] == round(2650.4 * 84.0, 2)
    assert gold["change"] == round((2650.4 - 2638.1) / 2638.1 * 100, 2)
    # FX rate fetched once and cached
    assert sum("exchangerate" in u for u in fakes[1].calls) == 1


def test_commodity_single_and_unknown(client):
    assert client.get("/commodities/gold").get_json()["name"] == "Gold"
    assert client.get("/commodities/unobtainium").status_code == 400
    rows = client.get("/commodities?names=gold,unobtainium").get_json()
    assert "error" in rows[1]


def test_commodities_without_api_key(client, monkeypatch):
    import config

    monkeypatch.setattr(config, "API_NINJAS_KEY", "")
    resp = client.get("/commodities/gold")
    assert resp.status_code == 503
    assert "API_NINJAS_KEY" in resp.get_json()["error"]


# --- Errors -------------------------------------------------------------------------
def test_unknown_route_returns_json(client):
    resp = client.get("/does-not-exist")
    assert resp.status_code == 404
    assert "error" in resp.get_json()


def test_provider_outage_returns_502(client, monkeypatch):
    from services import market

    def boom(*a, **k):
        raise ConnectionError("Yahoo down")

    monkeypatch.setattr(market.yf, "download", boom)
    resp = client.get("/indices")
    assert resp.status_code == 502
    assert "unavailable" in resp.get_json()["error"]


def test_cors_header(client):
    resp = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", "http://localhost:5173")
