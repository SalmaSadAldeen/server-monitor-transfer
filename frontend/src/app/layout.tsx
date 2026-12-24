import "@fontsource-variable/bricolage-grotesque";
import "@fontsource-variable/instrument-sans";
import type { Metadata } from "next";
import "./globals.css";

const logoSvg = `<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28" fill="none" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4v17m0 0-5-5m5 5 5-5" stroke="#23564e"/><path d="M19 24V7m0 0-5 5m5-5 5 5" stroke="#7e4d20"/></svg>`;
const logoIconUrl = `data:image/svg+xml,${encodeURIComponent(logoSvg)}`;

export const metadata: Metadata = {
  title: "Server Monitor",
  description: "Private file transfer and server monitoring",
  robots: { index: false, follow: false },
  icons: {
    icon: [{ url: logoIconUrl, type: "image/svg+xml" }],
    shortcut: [{ url: logoIconUrl, type: "image/svg+xml" }],
  },
};
// Runs before the first paint, so the page never flashes the wrong theme
const themeScript = `
  var t = null;
  try { t = localStorage.getItem("theme"); } catch (e) {}
  if (t !== "light" && t !== "dark")
    t = matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  document.documentElement.dataset.theme = t;
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>{children}</body>
    </html>
  );
}



