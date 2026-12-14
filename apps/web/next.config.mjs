/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  // Keep production builds isolated from an active local preview server.
  distDir: process.env.TRACEBACK_NEXT_DIST_DIR || ".next",
};
export default nextConfig;
