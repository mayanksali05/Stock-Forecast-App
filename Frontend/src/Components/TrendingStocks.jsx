import { useRef } from "react";
import { Link } from "react-router-dom";
import { TfiAngleLeft, TfiAngleRight } from "react-icons/tfi";
import { IoMdAdd, IoMdCheckmark } from "react-icons/io";
import useApi from "../hooks/useApi";
import useWatchlist from "../hooks/useWatchlist";
import { prefetchStock } from "../api";
import { formatINR } from "../utils/format";
import { ChangePill, ErrorMessage, Skeleton, StockLogo } from "./common";
import "../Styles/trendingStocks.css";

/** Horizontal strip of the day's top large-cap movers (dashboard). */
const TrendingStocks = () => {
  const scrollRef = useRef(null);
  const { has, toggle } = useWatchlist();
  const { data: stocks, error, loading } = useApi("/stocks/trending", 60_000);
  const scroll = (dx) => scrollRef.current?.scrollBy({ left: dx, behavior: "smooth" });

  return (
    <section className="panel" aria-labelledby="trending-title">
      <div className="panel-head">
        <div>
          <h2 id="trending-title">Trending today</h2>
          <p>Large caps with the biggest gains since yesterday’s close</p>
        </div>
        <span className="strip-nav">
          <button type="button" className="icon-btn" onClick={() => scroll(-320)} aria-label="Scroll left">
            <TfiAngleLeft />
          </button>
          <button type="button" className="icon-btn" onClick={() => scroll(320)} aria-label="Scroll right">
            <TfiAngleRight />
          </button>
        </span>
      </div>

      <ErrorMessage error={error} />
      <div className="trend-strip" ref={scrollRef}>
        {loading &&
          [0, 1, 2, 3, 4].map((i) => (
            <div className="trend-card" key={i}>
              <Skeleton width="60%" />
              <Skeleton width="80%" height={26} />
              <Skeleton width="40%" />
            </div>
          ))}
        {stocks?.map((stock) => {
          const watched = has(stock.symbol);
          return (
            <article className="trend-card" key={stock.symbol}>
              <Link
                to={`/stock/${encodeURIComponent(stock.symbol)}`}
                className="name-block trend-link"
                onMouseEnter={() => prefetchStock(stock.symbol)}
              >
                <StockLogo symbol={stock.symbol} size="sm" />
                <span>
                  <strong>{stock.symbol}</strong>
                  <span>{stock.company_name}</span>
                </span>
              </Link>
              <div className="trend-price">
                <span className="figure">{formatINR(stock.price)}</span>
                <ChangePill value={stock.change} />
              </div>
              <button
                type="button"
                className={`btn ${watched ? "is-on" : ""}`}
                onClick={() => toggle(stock)}
                aria-pressed={watched}
              >
                {watched ? <IoMdCheckmark /> : <IoMdAdd />}
                {watched ? "In watchlist" : "Add to watchlist"}
              </button>
            </article>
          );
        })}
      </div>
    </section>
  );
};

export default TrendingStocks;
