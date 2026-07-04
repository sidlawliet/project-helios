import type { NextConfig } from "next";

const getBackendDest = () => {
  let url = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";
  // Replace localhost with 127.0.0.1 to avoid Windows IPv6 resolution issues
  url = url.replace("://localhost", "://127.0.0.1");
  // Normalize ending slash
  if (url.endsWith("/")) {
    url = url.slice(0, -1);
  }
  // Ensure the URL ends with /api/v1
  if (!url.endsWith("/api/v1")) {
    if (url.endsWith("/api")) {
      url = `${url}/v1`;
    } else {
      url = `${url}/api/v1`;
    }
  }
  return url;
};

const nextConfig: NextConfig = {
  output: "standalone",
  async rewrites() {
    const backendUrl = getBackendDest();
    return [
      {
        source: "/api/v1/:path*",
        destination: `${backendUrl}/:path*`,
      },
      {
        source: "/api/:path*",
        destination: `${backendUrl}/:path*`,
      },
    ];
  },
};

export default nextConfig;
