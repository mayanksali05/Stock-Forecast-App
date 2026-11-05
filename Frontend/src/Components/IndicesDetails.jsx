import { useParams } from "react-router-dom";
import useApi from "../hooks/useApi";
import { formatNumber, formatVolume } from "../utils/format";
import { ChangePill, ErrorMessage, Loader, RangeBar, StatGrid, StockLogo } from "./common";
import PriceHistoryChart from "./PriceHistoryChart";
import "../Styles/stockPage.css";
import "../Styles/indicesDetails.css";

const IndexDetail = () => {
  const { symbol: name } = useParams(); // display name, e.g. "NIFTY 50"
  const { data, error, loading } = useApi("/indices", 30_000);

  if (loading) return <Loader text={`Loading ${name}…`} />;
  const index = data?.indices.find((i) => i.symbol === name);
  if (!index) return <ErrorMessage error={error || new Error(`Unknown index "${name}".`)} />;
  const dir = index.change < 0 ? "down" : "up";

  return (
    <>
      <header className="panel stock-hero index-hero">
        <div className="stock-id">
          <StockLogo symbol={index.symbol} size="lg" />
          <div>
            <h1>{index.symbol}</h1>
            <p className="index-desc">{index.description}</p>
          </div>
        </div>
        <div className="stock-price">
          <span className="figure stock-price-value">{formatNumber(index.current_price)}</span>
          <span className="stock-price-change">
            <ChangePill value={index.percentage_change} />
            <span className={`num text-${dir}`}>
              {index.change > 0 ? "+" : ""}
              {formatNumber(index.change)} pts
            </span>
          </span>
          <span className="muted stock-asof">
            {data.market_open ? "Live, delayed up to 15 min" : `Close of ${new Date(index.date).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}`}
          </span>
        </div>
        <div className="stock-ranges">
          <RangeBar label="Today's range" low={index.low} high={index.high} value={index.current_price} />
          <RangeBar
            label="52-week range"
            low={index.fifty_two_week_low}
            high={index.fifty_two_week_high}
            value={index.current_price}
          />
        </div>
      </header>

      <StatGrid
        items={[
          ["Open", formatNumber(index.open)],
          ["Previous close", formatNumber(index.prev_close)],
          ["Day high", formatNumber(index.high)],
          ["Day low", formatNumber(index.low)],
          ["52-week high", formatNumber(index.fifty_two_week_high)],
          ["52-week low", formatNumber(index.fifty_two_week_low)],
          ["Volume", index.volume ? formatVolume(index.volume) : "N/A"],
        ]}
      />

      <PriceHistoryChart
        title="Index history"
        basePath={`/indices/history/${encodeURIComponent(index.symbol)}`}
        priceLabel={index.symbol}
      />
    </>
  );
};

export default IndexDetail;
