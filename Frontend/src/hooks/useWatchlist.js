import { useCallback, useSyncExternalStore } from "react";

// One shared watchlist for every component, persisted in localStorage.
// Only {symbol, company_name} is stored; prices are always fetched live.
const KEY = "watchlist";
const listeners = new Set();

function read() {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY));
    if (!Array.isArray(raw)) return [];
    const seen = new Set();
    return raw
      .filter((s) => s && s.symbol && !seen.has(s.symbol) && seen.add(s.symbol))
      .map((s) => ({ symbol: s.symbol, company_name: s.company_name || s.symbol }));
  } catch {
    return [];
  }
}

let snapshot = read();

function emit() {
  listeners.forEach((listener) => listener());
}

function write(list) {
  snapshot = list;
  try {
    localStorage.setItem(KEY, JSON.stringify(list));
  } catch {
    // storage full or disabled: keep the in-memory list
  }
  emit();
}

window.addEventListener("storage", (event) => {
  if (event.key === KEY) {
    snapshot = read();
    emit();
  }
});

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export default function useWatchlist() {
  const watchlist = useSyncExternalStore(subscribe, () => snapshot);

  const has = useCallback((symbol) => watchlist.some((s) => s.symbol === symbol), [watchlist]);

  const remove = useCallback((symbol) => write(snapshot.filter((s) => s.symbol !== symbol)), []);

  const toggle = useCallback((stock) => {
    if (snapshot.some((s) => s.symbol === stock.symbol)) {
      write(snapshot.filter((s) => s.symbol !== stock.symbol));
    } else {
      write([...snapshot, { symbol: stock.symbol, company_name: stock.company_name || stock.symbol }]);
    }
  }, []);

  return { watchlist, has, remove, toggle };
}
