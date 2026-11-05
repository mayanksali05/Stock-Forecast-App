const isNum = (n) => typeof n === "number" && Number.isFinite(n);

export function formatNumber(n, digits = 2) {
  return isNum(n)
    ? n.toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits })
    : "N/A";
}

export const formatINR = (n, digits = 2) => (isNum(n) ? `₹ ${formatNumber(n, digits)}` : "N/A");

export const formatPct = (n) => (isNum(n) ? `${n > 0 ? "+" : ""}${n.toFixed(2)}%` : "N/A");

export const changeClass = (n) => (isNum(n) && n < 0 ? "red" : "green");

export function formatVolume(n) {
  if (!isNum(n)) return "N/A";
  if (n >= 1e7) return `${(n / 1e7).toFixed(2)} Cr`;
  if (n >= 1e5) return `${(n / 1e5).toFixed(2)} L`;
  return n.toLocaleString("en-IN");
}
