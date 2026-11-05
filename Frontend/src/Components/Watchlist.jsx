import { Link } from "react-router-dom";
import { IoClose } from "react-icons/io5";
import useApi from "../hooks/useApi";
import useWatchlist from "../hooks/useWatchlist";
import { prefetchStock } from "../api";
import { formatINR } from "../utils/format";
import { ChangePill, Skeleton, StockLogo } from "./common";

/** Watchlist with live prices from one batched /stocks/quotes request. */
const Watchlist = () => {
  const { watchlist, remove } = useWatchlist();
  const symbols = watchlist.map((s) => encodeURIComponent(s.symbol)).join(",");
  const { data: quotes } = useApi(symbols ? `/stocks/quotes?symbols=${symbols}` : null, 30_000);
  const bySymbol = Object.fromEntries((quotes ?? []).map((q) => [q.symbol, q]));

  return (
    <section className="panel watchlist" aria-labelledby="watchlist-title">
      <div className="panel-head">
        <h2 id="watchlist-title">Watchlist</h2>
        {watchlist.length > 0 && <p>{watchlist.length} stocks</p>}
      </div>

      {watchlist.length === 0 ? (
        <p className="empty">
          Nothing here yet. Use <strong>Add to watchlist</strong> on any stock to follow its price.
        </p>
      ) : (
        <ul className="watch-rows">
          {watchlist.map((stock) => {
            const quote = bySymbol[stock.symbol];
            return (
              <li key={stock.symbol} className="watch-row">
                <Link
                  to={`/stock/${encodeURIComponent(stock.symbol)}`}
                  className="name-block"
                  onMouseEnter={() => prefetchStock(stock.symbol)}
                >
                  <StockLogo symbol={stock.symbol} size="sm" />
                  <span>
                    <strong>{stock.symbol}</strong>
                    <span>{stock.company_name}</span>
                  </span>
                </Link>
                <span className="watch-price">
                  {quote ? (
                    <>
                      <span className="num">{formatINR(quote.price)}</span>
                      <ChangePill value={quote.change} />
                    </>
                  ) : (
                    <Skeleton width={90} />
                  )}
                </span>
                <button
                  type="button"
                  className="watch-remove"
                  onClick={() => remove(stock.symbol)}
                  aria-label={`Remove ${stock.symbol} from watchlist`}
                  title="Remove"
                >
                  <IoClose />
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
};

export default Watchlist;
