/** Two opposite strokes: data coming in and going out. */
export function Logo() {
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
      <path d="M9 4v17m0 0-5-5m5 5 5-5" stroke="var(--incoming)" />
      <path d="M19 24V7m0 0-5 5m5-5 5 5" stroke="var(--outgoing)" />
    </svg>
  );
}
