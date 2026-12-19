/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  devIndicators: false,
  output: "standalone",
  // Keep development chunks separate from production and release output so
  // one running preview/build cannot invalidate another server's asset URLs.
  distDir: process.env.TRACEBACK_NEXT_DIST_DIR || (process.env.NODE_ENV === "development" ? ".next-dev" : ".next"),
};
export default nextConfig;
