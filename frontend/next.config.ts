import type { NextConfig } from "next";

// NEXT_PUBLIC_COMPTA_TARGET=tablet (npm run build:tablet) builds a static export for the tablet: there is no
// server there, so no rewrite. Any other value is the web app, unchanged.
const tablet = process.env.NEXT_PUBLIC_COMPTA_TARGET === "tablet";

const nextConfig: NextConfig = tablet
  ? { output: "export" }
  : {
      async rewrites() {
        return [
          {
            source: "/api/:path*",
            destination: `${process.env.BACKEND_URL ?? "http://localhost:8000"}/api/:path*`,
          },
        ];
      },
    };

export default nextConfig;
