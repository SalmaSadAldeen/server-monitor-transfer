import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "export", // static files in out/, no Node.js server in production
  trailingSlash: true, // /login/ -> login/index.html, which Nginx serves directly
  images: { unoptimized: true },
};

export default nextConfig;
