import { useState } from "react";
import { ScaleLoader } from "react-spinners";
import { FaArrowUp, FaArrowDown } from "react-icons/fa6";
import { formatPct, formatNumber } from "../utils/format";

const FALLBACK_LOGO = "/default_logo.png";

/** Logo from /public/<SYMBOL>.png in a tile; falls back to the default logo. */
export function StockLogo({ symbol, size = "" }) {
  const [src, setSrc] = useState(`/${encodeURIComponent(symbol)}.png`);
  return (
    <span className={`logo ${size}`}>
      <img src={src} alt="" loading="lazy" onError={() => setSrc(FALLBACK_LOGO)} />
    </span>
  );
}

export function Loader({ text = "Loading…" }) {
  return (
    <div className="loader-container" role="status">
      <ScaleLoader color="#e59f2b" height={28} />
      <p>{text}</p>
    </div>
  );
}

export function ErrorMessage({ error }) {
  if (!error) return null;
  return (
    <p className="error-message" role="alert">
      {error.message || String(error)}
    </p>
  );
}

export function Skeleton({ width = "100%", height = 16, style }) {
  return <span className="skeleton" style={{ width, height, ...style }} aria-hidden="true" />;
}

/** Percent change with sign, arrow and colour. */
export function ChangePill({ value }) {
  if (value == null || Number.isNaN(value)) return <span className="pill flat">N/A</span>;
  const dir = value > 0 ? "up" : value < 0 ? "down" : "flat";
  return (
    <span className={`pill ${dir}`}>
      {dir === "up" && <FaArrowUp aria-hidden="true" />}
      {dir === "down" && <FaArrowDown aria-hidden="true" />}
      {formatPct(value)}
    </span>
  );
}

/** Where `value` sits between `low` and `high`. */
export function RangeBar({ label, low, high, value }) {
  const ok = [low, high, value].every((n) => typeof n === "number") && high > low;
  const pct = ok ? Math.min(100, Math.max(0, ((value - low) / (high - low)) * 100)) : 50;
  return (
    <div>
      <p className="range-label">{label}</p>
      <div className="range">
        <span className="num">{formatNumber(low)}</span>
        <div className="range-track">
          {ok && <span className="range-dot" style={{ left: `${pct}%` }} title={formatNumber(value)} />}
        </div>
        <span className="num">{formatNumber(high)}</span>
      </div>
    </div>
  );
}

/** <dl> grid of label/value pairs; shows skeletons while `loading`. */
export function StatGrid({ items, loading }) {
  return (
    <dl className="stat-grid">
      {items.map(([label, value]) => (
        <div className="stat" key={label}>
          <dt>{label}</dt>
          <dd>{loading ? <Skeleton width="70%" height={18} /> : value ?? "N/A"}</dd>
        </div>
      ))}
    </dl>
  );
}
