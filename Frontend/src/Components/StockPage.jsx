import { useState } from "react";
import { useParams } from "react-router-dom";
import { IoMdAdd, IoMdCheckmark } from "react-icons/io";
import { GrShare } from "react-icons/gr";
import useApi from "../hooks/useApi";
import useWatchlist from "../hooks/useWatchlist";
import { formatINR, formatNumber, formatVolume } from "../utils/format";
import { ChangePill, ErrorMessage, Loader, RangeBar, Skeleton, StatGrid, StockLogo } from "./common";
import PriceHistoryChart from "./PriceHistoryChart";
import "../Styles/stockPage.css";

const FIN_COLUMNS = [
  ["Sales", "Sales"],
  ["Expenses", "Expenses"],
  ["Operating Profit", "Operating profit"],
  ["Profit Before Tax", "Profit before tax"],
  ["Tax", "Tax"],
  ["Tax %", "Tax rate"],
  ["Net Profit", "Net profit"],
  ["Depreciation", "Depreciation"],
];

const pct = (n) => (n == null ? null : `${formatNumber(n)}%`);
const crore = (n) => (n == null ? null : `₹${formatNumber(n, 0)} Cr`);
const quarterLabel = (d) => new Date(d).toLocaleString("en-IN", { month: "short", year: "numeric" });

/**
 * Company page. The three parts load independently so nothing waits on the
 * slowest call: the price (fast) appears first, fundamentals and quarterly
 * results fill in when ready (instant on repeat visits, from the server's disk cache).
 */
const StockPage = () => {
  const { symbol } = useParams();
  const enc = encodeURIComponent(symbol);
  const { has, toggle } = useWatchlist();
  const [aboutOpen, setAboutOpen] = useState(false);

  const { data: quote, error: quoteError, loading: quoteLoading } = useApi(`/stock/quote/${enc}`, 30_000);
  const { data: profile, error: profileError, loading: profileLoading } = useApi(`/stock/details/${enc}`);
  const { data: fin, error: finError, loading: finLoading } = useApi(`/stock/financials/${enc}`);

  if (quoteLoading) return <Loader text={`Loading ${symbol}…`} />;
  if (!quote) return <ErrorMessage error={quoteError || new Error(`No data found for ${symbol}`)} />;

  const watched = has(quote.symbol);
  const dir = quote.change < 0 ? "down" : "up";
  const quarters = fin?.financials ?? [];

  return (
    <>
      <header className="panel stock-hero">
        <div className="stock-id">
          <StockLogo symbol={quote.symbol} size="lg" />
          <div>
            <h1>{profile?.company_name || quote.company_name}</h1>
            <div className="chips">
              <a
                className="chip"
                href={`https://www.nseindia.com/get-quotes/equity?symbol=${enc}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                NSE: {quote.symbol} <GrShare aria-hidden="true" />
              </a>
              {profile?.sector && <span className="chip">{profile.sector}</span>}
              {profile?.industry && <span className="chip">{profile.industry}</span>}
              {profile?.website && (
                <a className="chip" href={profile.website} target="_blank" rel="noopener noreferrer">
                  Website <GrShare aria-hidden="true" />
                </a>
              )}
            </div>
          </div>
        </div>

        <div className="stock-price">
          <span className="figure stock-price-value">{formatINR(quote.price)}</span>
          <span className="stock-price-change">
            <ChangePill value={quote.change} />
            <span className={`num text-${dir}`}>
              {quote.price_change > 0 ? "+" : ""}
              {formatNumber(quote.price_change)} today
            </span>
          </span>
          <span className="muted stock-asof">
            {quote.market_open ? "Live, delayed up to 15 min" : `Close of ${new Date(quote.date).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}`}
          </span>
        </div>

        <div className="stock-ranges">
          <RangeBar label="Today's range" low={quote.low} high={quote.high} value={quote.price} />
          <RangeBar label="52-week range" low={quote.fifty_two_week_low} high={quote.fifty_two_week_high} value={quote.price} />
        </div>

        <button
          type="button"
          className={`btn ${watched ? "is-on" : "btn-primary"} hero-watch`}
          onClick={() => toggle(quote)}
          aria-pressed={watched}
        >
          {watched ? <IoMdCheckmark /> : <IoMdAdd />}
          {watched ? "In watchlist" : "Add to watchlist"}
        </button>
      </header>

      <section aria-label="Key figures">
        {profileError && !profile ? (
          <ErrorMessage error={profileError} />
        ) : (
          <StatGrid
            loading={profileLoading}
            items={[
              ["Market cap", crore(profile?.market_cap)],
              ["P/E ratio", formatNumber(profile?.pe_ratio)],
              ["P/B ratio", formatNumber(profile?.pb_ratio)],
              ["EPS (TTM)", profile?.eps != null ? formatINR(profile.eps) : null],
              ["Book value", profile?.book_value != null ? formatINR(profile.book_value) : null],
              ["Return on equity", pct(profile?.roe)],
              ["Return on assets", pct(profile?.roa)],
              ["Dividend yield", pct(profile?.dividend_yield)],
              ["Volume today", formatVolume(quote.volume)],
              ["Previous close", formatINR(quote.prev_close)],
            ]}
          />
        )}
      </section>

      <PriceHistoryChart basePath={`/historical/${enc}`} priceLabel={quote.symbol} />

      <section className="panel" aria-labelledby="about-title">
        <div className="panel-head">
          <h2 id="about-title">About {quote.symbol}</h2>
          {profile?.employees && <p>{profile.employees.toLocaleString("en-IN")} employees</p>}
        </div>
        {profileLoading ? (
          <>
            <Skeleton />
            <Skeleton width="92%" style={{ marginTop: 8 }} />
            <Skeleton width="60%" style={{ marginTop: 8 }} />
          </>
        ) : profile?.description ? (
          <>
            <p className={`about-text ${aboutOpen ? "open" : ""}`}>{profile.description}</p>
            {profile.description.length > 360 && (
              <button type="button" className="link-btn" onClick={() => setAboutOpen((o) => !o)}>
                {aboutOpen ? "Show less" : "Read more"}
              </button>
            )}
          </>
        ) : (
          <p className="muted">No company description available.</p>
        )}
      </section>

      <section className="panel" aria-labelledby="results-title">
        <div className="panel-head">
          <h2 id="results-title">Quarterly results</h2>
          <p>₹ crore unless shown as a percentage</p>
        </div>
        {finLoading ? (
          <Skeleton height={220} />
        ) : quarters.length ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Item</th>
                  {quarters.map((q) => (
                    <th scope="col" key={q.date}>
                      {quarterLabel(q.date)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {FIN_COLUMNS.map(([key, label]) => (
                  <tr key={key}>
                    <th scope="row">{label}</th>
                    {quarters.map((q) => (
                      <td key={q.date}>{key === "Tax %" ? pct(q[key]) ?? "–" : q[key] != null ? formatNumber(q[key]) : "–"}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="muted">{finError?.message || "No quarterly results available for this company."}</p>
        )}
      </section>
    </>
  );
};

export default StockPage;
