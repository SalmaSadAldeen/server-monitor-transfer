"use client";

import { useSyncExternalStore } from "react";
import { palettes } from "@/lib/chart";

export type Theme = "dark" | "light";

// The <html data-theme> attribute is the single source of truth
const read = (): Theme =>
  document.documentElement.dataset.theme === "light" ? "light" : "dark";

function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributeFilter: ["data-theme"] });
  return () => observer.disconnect();
}

export function toggleTheme() {
  const next: Theme = read() === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try {
    localStorage.setItem("theme", next);
  } catch {
    // Storage can be blocked: the choice then lasts until reload
  }
}

/** Chart colours for the current theme (canvas cannot use CSS variables). */
export function useChartColors() {
  const theme = useSyncExternalStore(subscribe, read, (): Theme => "dark");
  return palettes[theme];
}
