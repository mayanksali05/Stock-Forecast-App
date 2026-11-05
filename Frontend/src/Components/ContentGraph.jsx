import { useState } from "react";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";
import useApi from "../hooks/useApi";
import { formatNumber } from "../utils/format";
import { ErrorMessage, Skeleton } from "./common";
import Watchlist from "./Watchlist";
import "../Styles/contentGraph.css";

const INDEX_OPTIONS = { nifty: "Nifty 50", sensex: "Sensex", banknifty: "Bank Nifty" };

/** Dashboard: today's index chart next to the watchlist. */
const ContentGraph = () => {
  const [selected, setSelected] = useState("nifty");
  const { data, error, loading } = useApi(`/intraday/${selected}`, 60_000);
  const points = data ?? [];
  const first = points[0]?.price;
  const last = points.at(-1)?.price;
  const dir = last != null && first != null && last < first ? "down" : "up";

  return (
    <div className="dash-grid">
      <section className="panel intraday" aria-labelledby="intraday-title">
        <div className="panel-head">
          <div>
            <h2 id="intraday-title">{INDEX_OPTIONS[selected]} today</h2>
            <p>
              {last != null ? (
                <>
                  Last <span className="num">{formatNumber(last)}</span>, opened at{" "}
                  <span className="num">{formatNumber(first)}</span>
                </>
              ) : (
                "Intraday prices, every 2 minutes"
              )}
            </p>
          </div>
          <div className="seg" role="group" aria-label="Index">
            {Object.entries(INDEX_OPTIONS).map(([key, label]) => (
              <button key={key} aria-pressed={selected === key} onClick={() => setSelected(key)}>
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="intraday-chart">
          {loading ? (
            <Skeleton height={320} />
          ) : error ? (
            <ErrorMessage error={error} />
          ) : points.length === 0 ? (
            <p className="empty">No trades yet in this session.</p>
          ) : (
            <ResponsiveContainer width="100%" height={320}>
              <AreaChart data={points} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="intradayFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={`var(--${dir})`} stopOpacity={0.22} />
                    <stop offset="100%" stopColor={`var(--${dir})`} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
                <XAxis dataKey="time" minTickGap={40} tickLine={false} axisLine={false} />
                <YAxis
                  domain={["dataMin", "dataMax"]}
                  width={64}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={(v) => formatNumber(v, 0)}
                />
                <Tooltip formatter={(v) => [formatNumber(v), INDEX_OPTIONS[selected]]} />
                {first != null && <ReferenceLine y={first} stroke="var(--line-strong)" strokeDasharray="4 4" />}
                <Area
                  type="monotone"
                  dataKey="price"
                  stroke={`var(--${dir})`}
                  strokeWidth={2}
                  fill="url(#intradayFill)"
                  dot={false}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>
      </section>

      <Watchlist />
    </div>
  );
};

export default ContentGraph;
