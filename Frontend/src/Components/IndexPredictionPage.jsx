import Chart from "react-apexcharts";
import useApi from "../hooks/useApi";
import useTheme from "../hooks/useTheme";
import { formatNumber } from "../utils/format";
import { ChangePill, ErrorMessage, Skeleton } from "./common";
import "../Styles/indexPredictionPage.css";

const shortDate = (d) => new Date(d).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });

function chartSeries(item) {
  return [
    {
      name: "Close",
      data: item.historical.dates.map((d, i) => ({ x: new Date(d).getTime(), y: item.historical.prices[i] })),
    },
    {
      name: "Forecast",
      // starts at the last real close so it reads as a continuation
      data: [
        { x: new Date(item.last_date).getTime(), y: item.last_close },
        { x: new Date(item.forecast.date).getTime(), y: item.forecast.price },
      ],
    },
  ];
}

function chartOptions(dark) {
  return {
    chart: {
      type: "line",
      background: "transparent",
      toolbar: { show: false },
      zoom: { enabled: false },
      animations: { enabled: false },
      fontFamily: "'Archivo Variable', Archivo, system-ui, sans-serif",
    },
    theme: { mode: dark ? "dark" : "light" },
    colors: [dark ? "#8fb3f0" : "#2c4a7a", "#e59f2b"],
    stroke: { width: [2, 3], curve: "straight", dashArray: [0, 5] },
    markers: { size: [0, 5], strokeWidth: 0 },
    grid: { borderColor: dark ? "#22314b" : "#e8edf3", strokeDashArray: 0 },
    dataLabels: { enabled: false },
    xaxis: { type: "datetime", labels: { datetimeUTC: false } },
    yaxis: { labels: { formatter: (v) => v?.toFixed(0) } },
    legend: { position: "top", horizontalAlign: "left" },
    tooltip: { x: { format: "dd MMM yyyy" } },
  };
}

const Metrics = ({ m }) =>
  m ? (
    <p className="forecast-metrics">
      On {m.test_days} held-out days the model was off by {m.mape_pct}% on average, against {m.naive_mape_pct}% for
      simply repeating the previous close.
    </p>
  ) : (
    <p className="forecast-metrics">
      Accuracy not measured yet. Retrain with <code>python -m training.train_indices</code> to record it.
    </p>
  );

const IndexPredictionPage = () => {
  const dark = useTheme();
  const { data, error, loading } = useApi("/predictions/indices");

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Index forecasts</h1>
          <p>
            Next-trading-day estimates from LSTM models trained on past closing prices. A project demonstration, not
            investment advice.
          </p>
        </div>
      </div>
      <ErrorMessage error={error} />

      <div className="forecast-grid">
        {loading &&
          [0, 1, 2, 3].map((i) => (
            <div className="panel" key={i}>
              <Skeleton width="40%" height={20} />
              <Skeleton height={300} style={{ marginTop: 16 }} />
            </div>
          ))}
        {Object.values(data ?? {}).map((item) =>
          item.error ? (
            <section key={item.ticker} className="panel">
              <h2>{item.name}</h2>
              <ErrorMessage error={new Error(item.error)} />
            </section>
          ) : (
            <section key={item.ticker} className="panel forecast-card" aria-label={`${item.name} forecast`}>
              <div className="forecast-head">
                <div>
                  <h2>{item.name}</h2>
                  <p className="muted">
                    Last close <span className="num">{formatNumber(item.last_close)}</span> on {shortDate(item.last_date)}
                  </p>
                </div>
                <div className="forecast-figure">
                  <span className="muted">Forecast for {shortDate(item.forecast.date)}</span>
                  <span className="figure">{formatNumber(item.predicted_value)}</span>
                  <ChangePill value={item.predicted_change_pct} />
                </div>
              </div>
              <Chart key={dark ? "d" : "l"} options={chartOptions(dark)} series={chartSeries(item)} type="line" height={300} />
              <Metrics m={item.metrics} />
            </section>
          )
        )}
      </div>
    </>
  );
};

export default IndexPredictionPage;
