import { useSyncExternalStore } from "react";

// Light/dark theme shared by every component (charts need it for their colours).
const KEY = "theme";
const listeners = new Set();

function readInitial() {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) return saved === "dark";
  } catch {
    // storage disabled
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
}

let dark = readInitial();
document.body.classList.toggle("dark-mode", dark);

export function toggleTheme() {
  dark = !dark;
  document.body.classList.toggle("dark-mode", dark);
  try {
    localStorage.setItem(KEY, dark ? "dark" : "light");
  } catch {
    // ignore
  }
  listeners.forEach((l) => l());
}

export default function useTheme() {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => dark
  );
}
