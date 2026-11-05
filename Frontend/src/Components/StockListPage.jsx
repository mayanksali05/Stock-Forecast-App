import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { LineChart, Line, YAxis, ResponsiveContainer } from "recharts";
import { IoMdAdd, IoMdCheckmark } from "react-icons/io";
import useApi from "../hooks/useApi";
import useWatchlist from "../hooks/useWatchlist";
import { prefetchStock } from "../api";
import { formatINR } from "../utils/format";
import { ChangePill, ErrorMessage, Skeleton, StockLogo } from "./common";
import "../Styles/stockListPage.css";

/**
 * Shared page for Trending stocks, Top 30 gainers and Top 30 losers.
 * Sparklines for every row come from ONE batched /stocks/intraday request.
 */
const StockListPage = ({ title, subtitle, endpoint, refreshMs = 300_000 }) => {
  const [query, setQuery] = useState("");
  const { has, toggle } = useWatchlist();
  const { data: stocks, error, loading } = useApi(endpoint, refreshMs);

  const symbols = (stocks ?? []).map((s) => encodeURIComponent(s.symbol)).join(",");
  const { data: sparklines } = useApi(symbols ? `/stocks/intraday?symbols=${symbols}` : null, refreshMs);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (stocks ?? []).filter(
      (s) => !q || s.symbol.toLowerCase().includes(q) || s.company_name?.toLowerCase().includes(q)
    );
  }, [stocks, query]);

  return (
    <>
      <div className="page-head">
        <div>
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        <input
          type="search"
          className="input list-filter"
          placeholder="Filter this list"
          aria-label="Filter this list"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      <ErrorMessage error={error} />

      <section className="panel list-panel">
        <div className="list-row list-header" aria-hidden="true">
          <span>Company</span>
          <span className="right">Price</span>
          <span className="right">Change</span>
          <span className="hide-sm">Today</span>
          <span />
        </div>

        {loading &&
          Array.from({ length: 8 }, (_, i) => (
            <div className="list-row" key={i}>
              <Skeleton width="70%" height={32} />
              <Skeleton width="60%" />
              <Skeleton width="50%" />
              <Skeleton height={36} />
              <Skeleton width={110} height={32} />
            </div>
          ))}

        {filtered.map((stock) => {
          const points = sparklines?.[stock.symbol];
          const watched = has(stock.symbol);
          const dir = stock.change < 0 ? "down" : "up";
          return (
            <div className="list-row" key={stock.symbol}>
              <Link
                to={`/stock/${encodeURIComponent(stock.symbol)}`}
                className="name-block list-link"
                onMouseEnter={() => prefetchStock(stock.symbol)}
              >
                <StockLogo symbol={stock.symbol} />
                <span>
                  <strong>{stock.symbol}</strong>
                  <span>{stock.company_name}</span>
                </span>
              </Link>
              <span className="right figure list-price">{formatINR(stock.price)}</span>
              <span className="right">
                <ChangePill value={stock.change} />
              </span>
              <span className="spark hide-sm">
                {points?.length ? (
                  <ResponsiveContainer width="100%" height={40}>
                    <LineChart data={points}>
                      <YAxis hide domain={["dataMin", "dataMax"]} />
                      <Line
                        type="monotone"
                        dataKey="price"
                        stroke={`var(--${dir})`}
                        strokeWidth={1.6}
                        dot={false}
                        isAnimationActive={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                ) : sparklines ? (
                  <span className="muted">No trades today</span>
                ) : (
                  <Skeleton height={36} />
                )}
              </span>
              <button
                type="button"
                className={`btn ${watched ? "is-on" : ""}`}
                onClick={() => toggle(stock)}
                aria-pressed={watched}
                aria-label={watched ? `Remove ${stock.symbol} from watchlist` : `Add ${stock.symbol} to watchlist`}
              >
                {watched ? <IoMdCheckmark /> : <IoMdAdd />}
                <span className="hide-sm">{watched ? "Watching" : "Watch"}</span>
              </button>
            </div>
          );
        })}

        {!loading && !error && filtered.length === 0 && (
          <p className="empty">No stocks match “{query}”. Clear the filter to see all of them.</p>
        )}
      </section>
    </>
  );
};

export default StockListPage;
