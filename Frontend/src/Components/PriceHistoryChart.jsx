import { useState } from "react";
import { XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Bar, ComposedChart, Area } from "recharts";
import Chart from "react-apexcharts";
import { RiLineChartLine } from "react-icons/ri";
import { FcCandleSticks } from "react-icons/fc";
import useApi from "../hooks/useApi";
import useTheme from "../hooks/useTheme";
import { formatNumber, formatVolume, formatPct } from "../utils/format";
import { ErrorMessage, Skeleton } from "./common";

const RANGES = ["1D", "1W", "1M", "6M", "1Y", "3Y", "5Y", "10Y", "MAX"];

function tickFormatter(range) {
  return (value) => {
    const date = new Date(value);
    if (range === "1D") return date.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
    if (range === "1W" || range === "1M") return date.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
    if (range === "6M" || range === "1Y" || range === "3Y")
      return date.toLocaleDateString("en-GB", { month: "short", year: "2-digit" });
    return date.toLocaleDateString("en-GB", { year: "numeric" });
  };
}

function candleOptions(dark) {
  return {
    chart: {
      type: "candlestick",
      background: "transparent",
      toolbar: { show: true, tools: { download: false } },
      zoom: { enabled: true, type: "x", autoScaleYaxis: true },
      fontFamily: "'Archivo Variable', Archivo, system-ui, sans-serif",
    },
    theme: { mode: dark ? "dark" : "light" },
    grid: { borderColor: dark ? "#22314b" : "#e8edf3" },
    plotOptions: {
      candlestick: { colors: { upward: dark ? "#3fc28e" : "#0e8a5f", downward: dark ? "#f07474" : "#c93c3c" } },
    },
    xaxis: { type: "datetime", labels: { datetimeUTC: false } },
    yaxis: { tooltip: { enabled: true }, labels: { formatter: (v) => v?.toFixed(0) } },
  };
}

/**
 * Price history with range buttons and a line/candlestick switch.
 * `basePath` is the history endpoint without the query string.
 */
const PriceHistoryChart = ({ title = "Price history", basePath, priceLabel = "Close" }) => {
  const dark = useTheme();
  const [range, setRange] = useState("1Y");
  const [chartType, setChartType] = useState("line");
  const { data, error, loading } = useApi(`${basePath}?range=${range}`, range === "1D" ? 60_000 : 0);
  const bars = data ?? [];
  const hasVolume = bars.some((b) => b.volume > 0);
  const first = bars[0]?.close;
  const last = bars.at(-1)?.close;
  const periodChange = first && last ? ((last - first) / first) * 100 : null;
  const dir = periodChange != null && periodChange < 0 ? "down" : "up";

  return (
    <section className="panel" aria-labelledby="history-title">
      <div className="panel-head">
        <div>
          <h2 id="history-title">{title}</h2>
          <p>
            {periodChange != null ? (
              <>
                <span className={`num text-${dir}`}>{formatPct(periodChange)}</span> over{" "}
                {range === "MAX" ? "all available history" : range}
              </>
            ) : (
              "Daily closing prices"
            )}
          </p>
        </div>
        <div className="chart-controls">
          <div className="seg" role="group" aria-label="Time range">
            {RANGES.map((r) => (
              <button key={r} aria-pressed={range === r} onClick={() => setRange(r)}>
                {r === "MAX" ? "Max" : r}
              </button>
            ))}
          </div>
          <button
            type="button"
            className={`icon-btn ${chartType === "candlestick" ? "is-active" : ""}`}
            onClick={() => setChartType((t) => (t === "line" ? "candlestick" : "line"))}
            aria-label={chartType === "line" ? "Show candlesticks" : "Show line chart"}
            title={chartType === "line" ? "Candlesticks" : "Line chart"}
          >
            {chartType === "line" ? <FcCandleSticks /> : <RiLineChartLine />}
          </button>
        </div>
      </div>

      <div className="line-graph">
        {loading ? (
          <Skeleton height={380} />
        ) : error ? (
          <ErrorMessage error={error} />
        ) : chartType === "line" ? (
          <ResponsiveContainer width="100%" height={380}>
            <ComposedChart data={bars} margin={{ top: 8, right: 4, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="historyFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="var(--chart-line)" stopOpacity={0.22} />
                  <stop offset="100%" stopColor="var(--chart-line)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
              <XAxis dataKey="date" tickFormatter={tickFormatter(range)} minTickGap={40} tickLine={false} axisLine={false} />
              <YAxis
                yAxisId="price"
                domain={["auto", "auto"]}
                tickFormatter={(v) => formatNumber(v, 0)}
                width={68}
                tickLine={false}
                axisLine={false}
              />
              {hasVolume && <YAxis yAxisId="vol" hide domain={[0, (max) => max * 4]} />}
              <Tooltip
                labelFormatter={(v) => new Date(v).toLocaleString("en-IN", { dateStyle: "medium", ...(range === "1D" || range === "1W" ? { timeStyle: "short" } : {}) })}
                formatter={(v, name) => [name === "Volume" ? formatVolume(v) : formatNumber(v), name]}
              />
              {hasVolume && (
                <Bar yAxisId="vol" dataKey="volume" name="Volume" fill="var(--volume)" isAnimationActive={false} />
              )}
              <Area
                yAxisId="price"
                type="monotone"
                dataKey="close"
                name={priceLabel}
                stroke="var(--chart-line)"
                strokeWidth={2}
                fill="url(#historyFill)"
                dot={false}
                isAnimationActive={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        ) : (
          <Chart
            key={dark ? "dark" : "light"}
            options={candleOptions(dark)}
            series={[{ name: priceLabel, data: bars.map((b) => ({ x: new Date(b.date).getTime(), y: [b.open, b.high, b.low, b.close] })) }]}
            type="candlestick"
            height={380}
          />
        )}
      </div>
    </section>
  );
};

export default PriceHistoryChart;
