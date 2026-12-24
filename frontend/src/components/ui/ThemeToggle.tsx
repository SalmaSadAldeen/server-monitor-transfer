"use client";

import { toggleTheme } from "@/hooks/useTheme";

export function ThemeToggle() {
  return (
    <button
      type="button"
      className="button quiet theme-toggle"
      onClick={toggleTheme}
      aria-label="Switch between light and dark"
      title="Light / dark"
    >
      <svg className="sun" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5" />
      </svg>
      <svg className="moon" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" />
      </svg>
    </button>
  );
}
