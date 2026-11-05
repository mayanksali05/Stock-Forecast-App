import { useEffect, useState } from "react";
import { getJSON } from "../api";

/**
 * Fetch JSON from the API and optionally re-fetch every `intervalMs`.
 * - Polling pauses while the browser tab is hidden.
 * - In-flight requests are aborted when `path` changes or the component unmounts.
 * - On a failed refresh the last good data is kept.
 * Pass `null` as path to skip fetching.
 */
export default function useApi(path, intervalMs = 0) {
  const [result, setResult] = useState({ path: null, data: null, error: null });

  useEffect(() => {
    if (!path) return undefined;
    let active = true;
    const controller = new AbortController();

    const load = () =>
      getJSON(path, controller.signal).then(
        (data) => active && setResult({ path, data, error: null }),
        (error) => {
          if (!active || error.name === "AbortError") return;
          setResult((prev) => ({ path, data: prev.path === path ? prev.data : null, error }));
        }
      );

    load();
    const timer = intervalMs
      ? setInterval(() => {
          if (!document.hidden) load();
        }, intervalMs)
      : null;

    return () => {
      active = false;
      controller.abort();
      if (timer) clearInterval(timer);
    };
  }, [path, intervalMs]);

  const current = result.path === path;
  return {
    data: current ? result.data : null,
    error: current ? result.error : null,
    loading: Boolean(path) && !current,
  };
}
