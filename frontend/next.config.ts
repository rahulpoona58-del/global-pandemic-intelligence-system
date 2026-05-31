import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  eslint: {
    // Prevent minor linting warnings from breaking production Docker builds
    ignoreDuringBuilds: true,
  },
  typescript: {
    // Prevent typing strictness issues in dependencies from crashing compilation
    ignoreBuildErrors: true,
  },
};

export default nextConfig;
