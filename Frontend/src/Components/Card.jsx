import { useNavigate } from "react-router-dom";
import useApi from "../hooks/useApi";
import { formatNumber } from "../utils/format";
import { ChangePill, ErrorMessage, Skeleton, StockLogo } from "./common";
import "../Styles/card.css";

const todayLabel = () =>
  new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });

/** Dashboard header and the four index tiles. */
const Card = () => {
  const { data, error, loading } = useApi("/indices", 30_000);
  const navigate = useNavigate();
  const indices = data?.indices ?? [];

  return (
    <section aria-labelledby="markets-title">
      <div className="page-head">
        <div>
          <h1 id="markets-title">Markets</h1>
          <p>{todayLabel()}</p>
        </div>
        {data && (
          <span className={`status ${data.market_open ? "open" : ""}`}>
            NSE is {data.market_open ? "open" : "closed"}
          </span>
        )}
      </div>

      <ErrorMessage error={error} />

      <div className="index-tiles">
        {loading &&
          [0, 1, 2, 3].map((i) => (
            <div className="index-tile" key={i}>
              <Skeleton width="50%" />
              <Skeleton width="80%" height={32} style={{ marginTop: 18 }} />
              <Skeleton width="40%" style={{ marginTop: 12 }} />
            </div>
          ))}
        {indices.map((index) => {
          const dir = index.change < 0 ? "down" : "up";
          const go = () => navigate(`/index/${encodeURIComponent(index.symbol)}`);
          return (
            <button type="button" className={`index-tile ${dir}`} key={index.symbol} onClick={go}>
              <span className="index-tile-head">
                <StockLogo symbol={index.symbol} size="sm" />
                <span className="index-tile-name">{index.symbol}</span>
              </span>
              <span className="figure index-tile-price">{formatNumber(index.current_price)}</span>
              <span className="index-tile-change">
                <ChangePill value={index.percentage_change} />
                <span className={`num text-${dir}`}>
                  {index.change > 0 ? "+" : ""}
                  {formatNumber(index.change)}
                </span>
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
};

export default Card;
