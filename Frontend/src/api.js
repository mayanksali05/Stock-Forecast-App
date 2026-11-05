// Single place that knows where the Flask API lives.
export const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:5000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function getJSON(path, signal) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, { signal });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Cannot reach the server. Is the Flask API running?", 0);
  }
  let body = null;
  try {
    body = await response.json();
  } catch {
    // non-JSON body (e.g. proxy error page)
  }
  if (!response.ok) {
    throw new ApiError(body?.error || `Request failed (${response.status})`, response.status);
  }
  return body;
}

// Warm the server cache for a stock when the pointer rests on a link to it,
// so its page opens instantly. Each symbol is prefetched once per session.
const prefetched = new Set();

export function prefetchStock(symbol) {
  if (!symbol || prefetched.has(symbol)) return;
  prefetched.add(symbol);
  const enc = encodeURIComponent(symbol);
  for (const path of [`/stock/quote/${enc}`, `/stock/details/${enc}`, `/stock/financials/${enc}`]) {
    fetch(`${API_BASE}${path}`).catch(() => prefetched.delete(symbol));
  }
}
