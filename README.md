# Stock Prediction Dashboard

React dashboard + Flask API for the Indian market: live index tiles, an intraday
chart, a watchlist, trending stocks, the top 30 NIFTY 500 gainers and losers,
company pages with price history and quarterly results, commodities, and
next-day LSTM forecasts for NIFTY 50, Sensex, Bank NIFTY and NIFTY Next 50.

Market data comes from Yahoo Finance (`yfinance`). Commodity prices come from
API-Ninjas.

## Run it

```bash
# 1. API  (Python 3.10-3.12)
cd Server
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # then put your API_NINJAS_KEY in .env
python server.py                 # http://127.0.0.1:5000

# 2. Frontend  (Node 18+)
cd Frontend
npm install
npm run dev                      # http://localhost:5173
```

**No internet, or Yahoo is rate-limiting you?** Run `python tests/mock_server.py`
instead of `server.py`. It serves the same API with synthetic prices. The
forecasts still use the real saved models.

## Tests

```bash
cd Server
python -m pytest -q              # 55 tests, run offline against fake market data
cd ../Frontend
npm run lint && npm run build
```

## Retraining the forecasting models

```bash
cd Server
python -m training.train_indices          # all four indices (about 5 years of data)
python -m training.train_indices ^NSEI    # just one
```

Training fits the scaler on the training split only. It writes test-set RMSE and
MAPE to `Models/metrics.json`, next to the score of a naive "tomorrow = today"
baseline. The forecast page shows both numbers. A model that can't beat the
naive baseline isn't adding any value.

## API

| Method & path | Returns |
|---|---|
| `GET /health` | `{status: "ok"}` |
| `GET /indices` | `{market_open, indices: [...]}`: price, OHLC, change and 52-week range for the 4 indices |
| `GET /indices/history/<name>?range=1M` | OHLCV bars. `name` is a display name like `NIFTY 50` |
| `GET /intraday/<nifty\|banknifty\|sensex>` | Today's 2-minute prices |
| `GET /stocks/nse` | NIFTY 500 symbols and names |
| `GET /stocks/trending` | Top 10 movers from a large-cap basket |
| `GET /stocks/gainers`, `/stocks/losers` | Top 30 of the NIFTY 500 |
| `GET /stocks/quotes?symbols=TCS,INFY` | Latest prices (watchlist) |
| `GET /stocks/intraday?symbols=TCS,INFY` | Intraday sparklines for many stocks in one call |
| `GET /stock/<symbol>` | Intraday 5-minute prices for one stock |
| `GET /stock/quote/<symbol>` | Fast price snapshot: price, change, day and 52-week range |
| `GET /stock/details/<symbol>` | Company fundamentals (disk-cached, see below) |
| `GET /stock/financials/<symbol>` | Quarterly results in ₹ crore |
| `GET /historical/<symbol>?range=1Y` | OHLCV bars |
| `GET /commodities[?names=gold,oat]` | Commodity prices in INR |
| `GET /predictions/indices` | Last 100 closes plus the next-trading-day forecast for each index |
| `GET /predictions/indices/<ticker or name>` | Forecast for one index |

`range` can be `1D`, `1W`, `1M`, `6M`, `1Y`, `3Y`, `5Y`, `10Y` or `MAX`. Every error is
returned as `{"error": "..."}` with a matching HTTP status code.

## Layout

```
Server/
  server.py              app factory and entry point
  config.py              settings (env vars / .env)
  routes/                HTTP layer: indices, stocks, stock, commodities, predictions
  services/
    market.py            all yfinance access (batched downloads, TTL cache)
    forecaster.py        LSTM loading, inference and training
    commodities.py       API-Ninjas and USD→INR conversion
    symbols.py           NIFTY 500 list, index tickers
    cache.py             thread-safe TTL cache
  training/train_indices.py
  Models/                saved .h5 models, .pkl scalers, metrics.json
  tests/                 pytest suite, fake market data, mock server
Frontend/
  src/api.js             API base URL (VITE_API_BASE_URL) and fetch helper
  src/hooks/             useApi (fetch + polling), useWatchlist (shared localStorage)
  src/Components/        pages and widgets
  src/Styles/
```

## Why the stock page is fast

Yahoo's company-fundamentals call (`Ticker.info`) often takes 2–5 seconds. The stock page therefore loads in three independent parts:

- **Price**: from `/stock/quote`, one fast chart request (well under a second). It shows first.
- **Fundamentals and quarterly results**: saved to `Server/.cache/` the first time they're fetched. Every later visit, including after a restart, is answered instantly from disk. Copies older than 12 hours (results: 24 hours) are still served immediately and refreshed in the background.
- **Hover prefetch**: resting the pointer on a stock in search, lists or the watchlist warms its cache, so the page is ready by the time you click.

Free APIs with Indian fundamentals were evaluated, but none had usable free limits: they offer roughly 20–50 calls a day, and Twelve Data's free plan covers US markets only. So Yahoo stays as the source.

## Known limitations

- Market-open status follows NSE hours (Mon–Fri, 09:15–15:30 IST) but doesn't account for exchange holidays.
- Yahoo changes its API from time to time. If data stops loading, upgrade first: `pip install -U yfinance`.
- The forecasts use past closing prices only. Treat them as a demonstration, not investment advice.
